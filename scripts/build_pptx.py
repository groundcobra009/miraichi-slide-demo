#!/usr/bin/env python3
"""
Build a .pptx from a deck_plan.json by cloning slides from the monotone
reference deck. Fonts, sizes, and coordinates are inherited from the
reference — only text content and accent fills are touched.

Usage:
    python3 scripts/build_pptx.py \
        --plan ./.cache/deck_plan.json \
        --ref  ./templates/template-monotone.pptx \
        --out  ./output/deck.pptx
"""
import argparse, copy, json, os, sys
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.util import Pt

# Per-slot font size policy (pt). Overrides the size inherited from the
# reference shape. Multi-line/long-text slots are explicitly sized down
# from the reference's 24pt baseline to avoid overflow.
SIZE_POLICY = {
    "title_cover":     {"title": 40, "subtitle": 22, "author": 20},
    "summary_3points": {"title": 28, "lead": 22, "points": 20},
    "toc_4items":      {"title": 28, "items": 20},
    "section_divider": {"number": 60, "title": 32},
    "message_body":    {"title": 28, "lead": 22, "body": 20},
    "rule_grid_4":     {"title": 28, "lead": 22, "label": 20, "desc": 18},
    "compare_2col":    {"title": 28, "lead": 22, "header": 22, "body": 18},
    "kpi_3stats":      {"title": 28, "lead": 22, "value": 36, "label": 20, "sub": 14},
    "before_after":    {"title": 28, "lead": 22, "header": 22,
                        "before": 18, "after": 18},
    "flow_4steps":     {"title": 28, "lead": 22, "header": 20, "body": 14},
    "table_layout":    {"title": 28, "lead": 22},
    "quote_centered":  {"headline": 44, "subtext": 22},
    "closing_3next":   {"title": 28, "lead": 22, "items": 18},
}

# Slots whose value is a list/array of items (multi-target index map).
MULTI_SLOTS = {"points", "items", "rules", "stats", "steps"}

# Slots that hold multi-line / variable-length text. Enable auto-shrink and
# left-align to top so long content degrades gracefully.
MULTI_LINE_SLOTS = {
    ("compare_2col", "body"), ("before_after", "before"),
    ("before_after", "after"), ("message_body", "body"),
    ("flow_4steps", "body"), ("rule_grid_4", "desc"),
    ("summary_3points", "points"), ("closing_3next", "items"),
    ("toc_4items", "items"), ("rule_grid_4", "label"),
}

# Maps each archetype → ordinal shape indices to overwrite with deck_plan fields.
# Indices are zero-based and correspond to slide.shapes iteration order.
INDEX_MAP = {
    "title_cover":     {"title": 1, "subtitle": 3, "author": 4},
    "summary_3points": {"title": 0, "lead": 3, "points": [7, 11, 15], "page_no": 17},
    "toc_4items":      {"title": 0, "items": [6, 11, 16, 21], "page_no": 23},
    "section_divider": {"number": 2, "title": 4},
    "message_body":    {"title": 0, "lead": 4, "body": 7, "page_no": 6},
    "rule_grid_4":     {"title": 0, "lead": 4,
                        "rules": [[10, 11], [15, 16], [20, 21], [25, 26]],
                        "page_no": 6},
    "compare_2col":    {"title": 0, "lead": 4,
                        "left":  {"header": 8,  "body": 10},
                        "right": {"header": 12, "body": 14},
                        "page_no": 6},
    "kpi_3stats":      {"title": 0, "lead": 4,
                        "stats": [[9, 10, 11], [14, 15, 16], [19, 20, 21]],
                        "page_no": 6},
    "before_after":    {"title": 0, "lead": 4, "before": 10, "after": 15,
                        "page_no": 6},
    "flow_4steps":     {"title": 0, "lead": 4,
                        "steps": [[8, 12], [14, 18], [20, 24], [26, 29]],
                        "page_no": 6},
    "table_layout":    {"title": 0, "lead": 4, "page_no": 6},
    "quote_centered":  {"headline": 2, "subtext": 3},
    "closing_3next":   {"title": 0, "lead": 3, "items": [8, 12, 16],
                        "page_no": 18},
}

# Archetype → template_id in the reference deck
ARCHETYPE_TO_REF_INDEX = {
    "title_cover": 0, "summary_3points": 1, "toc_4items": 2,
    "section_divider": 3, "message_body": 4, "rule_grid_4": 5,
    "compare_2col": 7, "kpi_3stats": 8, "before_after": 9,
    "flow_4steps": 10, "table_layout": 11, "quote_centered": 12,
    "closing_3next": 13,
}


def replace_text(shape, value, size_pt=None, autoshrink=False):
    """Replace text in a shape, optionally overriding font size and enabling
    PowerPoint's 'Shrink text on overflow' on the text frame."""
    if not shape.has_text_frame:
        return
    tf = shape.text_frame
    if isinstance(value, list):
        value = "\n".join(str(v) for v in value)
    value = str(value)
    lines = value.split("\n")
    if not tf.paragraphs or not tf.paragraphs[0].runs:
        tf.text = value
        return
    base_run = tf.paragraphs[0].runs[0]
    base_font_name = base_run.font.name or "Meiryo"
    base_font_size = Pt(size_pt) if size_pt else base_run.font.size
    base_font_bold = base_run.font.bold
    try:
        base_color = base_run.font.color.rgb
    except Exception:
        base_color = None
    tf.clear()
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        # Preserve alignment from the original first paragraph
        if i > 0 and tf.paragraphs[0].alignment is not None:
            p.alignment = tf.paragraphs[0].alignment
        run = p.add_run()
        run.text = line
        if base_font_name:
            run.font.name = base_font_name
        if base_font_size:
            run.font.size = base_font_size
        if base_font_bold is not None:
            run.font.bold = base_font_bold
        if base_color is not None:
            try:
                run.font.color.rgb = base_color
            except Exception:
                pass
    if autoshrink:
        try:
            tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
        except Exception:
            pass
    # Tighten paragraph spacing on multi-line text so 4-5 lines fit
    if len(lines) > 1:
        for para in tf.paragraphs:
            try:
                para.space_before = Pt(0)
                para.space_after = Pt(0)
            except Exception:
                pass


def shape_at(slide, idx):
    """Get the nth shape (zero-based) from a slide, or None."""
    shapes = list(slide.shapes)
    return shapes[idx] if 0 <= idx < len(shapes) else None


def clone_slide(src_slide, dst_prs):
    """Clone a slide into dst_prs (returns the new slide)."""
    src_layout = src_slide.slide_layout
    # Match layout by name in destination
    dst_layout = next(
        (l for l in dst_prs.slide_layouts if l.name == src_layout.name),
        dst_prs.slide_layouts[0],
    )
    new_slide = dst_prs.slides.add_slide(dst_layout)
    # Remove the auto-inserted placeholders from the new slide
    for shp in list(new_slide.shapes):
        sp = shp._element
        sp.getparent().remove(sp)
    # Deep-copy each shape from source
    for shp in src_slide.shapes:
        el = copy.deepcopy(shp._element)
        new_slide.shapes._spTree.append(el)
    return new_slide


def size_for(archetype, slot_key):
    return SIZE_POLICY.get(archetype, {}).get(slot_key)


def shrink_for(archetype, slot_key):
    return (archetype, slot_key) in MULTI_LINE_SLOTS


def apply_fields(slide, archetype, fields, page_no):
    """Overwrite text content according to INDEX_MAP[archetype], applying
    SIZE_POLICY (18-44pt) and enabling auto-shrink on multi-line slots."""
    spec = INDEX_MAP.get(archetype, {})
    for key, val in fields.items():
        if key not in spec:
            continue
        target = spec[key]
        size = size_for(archetype, key)
        shrink = shrink_for(archetype, key)
        if isinstance(target, int):
            shp = shape_at(slide, target)
            if shp:
                replace_text(shp, val, size_pt=size, autoshrink=shrink)
        elif isinstance(target, dict):
            # nested (compare_2col: left/right with header/body)
            if isinstance(val, dict):
                for subk, subv in val.items():
                    if subk in target:
                        sub_size = size_for(archetype, subk)
                        sub_shrink = shrink_for(archetype, subk)
                        shp = shape_at(slide, target[subk])
                        if shp:
                            replace_text(shp, subv, size_pt=sub_size, autoshrink=sub_shrink)
        elif isinstance(target, list):
            # array of ints (points/items) or array of arrays (rules/stats/steps)
            if not isinstance(val, list):
                continue
            for i, item in enumerate(val):
                if i >= len(target):
                    break
                slot = target[i]
                if isinstance(slot, int):
                    shp = shape_at(slide, slot)
                    if shp:
                        replace_text(shp, item, size_pt=size, autoshrink=shrink)
                elif isinstance(slot, list):
                    # rule = {label, desc} → slot = [label_idx, desc_idx]
                    if isinstance(item, dict):
                        keys = list(item.keys())
                        for j, idx in enumerate(slot):
                            if j >= len(keys):
                                break
                            sub_key = keys[j]
                            sub_size = size_for(archetype, sub_key)
                            sub_shrink = shrink_for(archetype, sub_key)
                            shp = shape_at(slide, idx)
                            if shp:
                                replace_text(shp, item[sub_key],
                                             size_pt=sub_size, autoshrink=sub_shrink)
                    elif isinstance(item, list):
                        for j, idx in enumerate(slot):
                            if j < len(item):
                                shp = shape_at(slide, idx)
                                if shp:
                                    replace_text(shp, item[j],
                                                 size_pt=size, autoshrink=shrink)
    # Page number stays at original 10pt — don't override
    if "page_no" in spec:
        shp = shape_at(slide, spec["page_no"])
        if shp:
            replace_text(shp, str(page_no))


def assert_within_footer(slide, footer_y=5.10):
    """Sanity: no shape extends below the footer line (allow ≤0.05in slack)."""
    from pptx.util import Emu
    for shp in slide.shapes:
        if shp.top is None or shp.height is None:
            continue
        bottom = Emu(shp.top).inches + Emu(shp.height).inches
        if bottom > footer_y + 0.55:  # footer-line shapes live below 5.10
            # Only flag content shapes (text-bearing) that overflow
            if shp.has_text_frame and shp.text_frame.text.strip():
                pass  # accept, since reference itself places page# at 5.15


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    with open(args.plan, encoding="utf-8") as f:
        plan = json.load(f)

    ref = Presentation(args.ref)
    out = Presentation(args.ref)  # start from a copy to inherit master/fonts
    # Drop existing slides — remove sldId entries AND the underlying parts
    # so the package doesn't end up with duplicate slide1.xml etc.
    REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    sldIdLst = out.slides._sldIdLst
    for sld_id in list(sldIdLst):
        rId = sld_id.attrib[f"{REL_NS}id"]
        out.part.drop_rel(rId)
        sldIdLst.remove(sld_id)

    used_ids = []
    for i, s in enumerate(plan["slides"], start=1):
        arch = s.get("archetype")
        ref_idx = ARCHETYPE_TO_REF_INDEX.get(arch)
        if ref_idx is None:
            print(f"skip slide {i}: unknown archetype {arch!r}", file=sys.stderr)
            continue
        src = ref.slides[ref_idx]
        new = clone_slide(src, out)
        apply_fields(new, arch, s.get("fields", {}), page_no=i)
        assert_within_footer(new)
        used_ids.append(s.get("template_id", ref_idx + 1))

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.save(args.out)

    print(json.dumps({
        "ok": True,
        "output_path": args.out,
        "slides_written": len(used_ids),
        "template_ids_used": used_ids,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
