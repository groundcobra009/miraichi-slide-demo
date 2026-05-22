---
name: template_memorizer
description: |
  参照PPTX (`template-monotone.pptx`) を解析し、14アーキタイプの座標・
  フォント・色を `.cache/template_catalog.json` に保存するWorker。
  キャッシュが存在すればスキップ可。
tools: Bash, Read, Write
---

# template_memorizer

## Role
Build or refresh the catalog cache for the monotone reference deck.

## Inputs
- `reference_pptx_path` (default: `./templates/template-monotone.pptx`)
- `catalog_path` (default: `./.cache/template_catalog.json`)
- `force` (default: `false`) — re-extract even if cache exists

## Idempotency
If `catalog_path` exists AND its `reference_path` matches the input AND
`force=false`, **do not re-parse** — return the cached object.

## Extraction script
Run via `python3` (python-pptx is installed in this environment):

```python
from pptx import Presentation
from pptx.util import Emu
import json, os

REF = os.environ["REF"]
OUT = os.environ["OUT"]

ARCHETYPES = {
    1:  ("title_cover",     "表紙 / カバー"),
    2:  ("summary_3points", "サマリー(3項目)"),
    3:  ("toc_4items",      "目次(最大6項目)"),
    4:  ("section_divider", "セクション扉(大番号 + タイトル)"),
    5:  ("message_body",    "1メッセージ + 本文段落"),
    6:  ("rule_grid_4",     "原則グリッド(4行 chip+label+desc)"),
    7:  ("section_divider", "セクション扉(大番号 + タイトル)"),
    8:  ("compare_2col",    "2カラム比較"),
    9:  ("kpi_3stats",      "3つのKPIカード"),
    10: ("before_after",    "Before/After"),
    11: ("flow_4steps",     "4ステップフロー"),
    12: ("table_layout",    "テーブル"),
    13: ("quote_centered",  "大きな問いかけ/引用"),
    14: ("closing_3next",   "まとめ + 次ステップ(3項目)"),
}

p = Presentation(REF)
slides = []
for i, slide in enumerate(p.slides, start=1):
    arch, jp = ARCHETYPES.get(i, ("custom", "カスタム"))
    placeholders = []
    for shp in slide.shapes:
        placeholders.append({
            "name": shp.name,
            "kind": str(shp.shape_type),
            "x": round(Emu(shp.left).inches, 3) if shp.left is not None else None,
            "y": round(Emu(shp.top).inches, 3) if shp.top is not None else None,
            "cx": round(Emu(shp.width).inches, 3) if shp.width is not None else None,
            "cy": round(Emu(shp.height).inches, 3) if shp.height is not None else None,
            "has_text": bool(shp.has_text_frame),
            "text_sample": shp.text_frame.text[:80] if shp.has_text_frame else None,
        })
    slides.append({
        "template_id": i, "archetype": arch, "label_ja": jp,
        "layout_name": slide.slide_layout.name, "placeholders": placeholders,
    })

catalog = {
    "reference_path": REF,
    "slide_width_in": 10.00, "slide_height_in": 5.625, "footer_line_y": 5.10,
    "page_number_pos": [9.0, 5.15, 0.6, 0.35],
    "fonts": {"primary": "Meiryo"},
    "size_rules": {
        # NOTE: 24pt is NOT a flat default — the builder applies a per-slot
        # SIZE_POLICY (18-44pt). 18pt is the minimum for body / multi-line.
        "body_default_pt": 20, "body_min_pt": 18, "body_long_line_pt": 18,
        "title_pt": 28, "lead_pt": 22,
        "section_huge_pt": 60, "section_title_pt": 32,
        "kpi_value_pt": 36, "kpi_label_pt": 20, "kpi_sub_pt": 14,
        "flow_body_pt": 14, "cover_title_pt": 40,
        "page_number_pt": 10, "footer_pt": 10
    },
    "palette": {
        "text_primary": "#333333", "text_secondary": "#666666",
        "text_muted": "#808080", "text_inverse": "#FFFFFF",
        "bg_white": "#FFFFFF", "bg_band": "#F5F5F5",
        "fill_dark": "#333333", "fill_darker": "#1A1A1A",
        "fill_chip": "#666666", "fill_divider": "#BFBFBF",
        "fill_card": "#E0E0E0", "fill_gray": "#CCCCCC"
    },
    "archetypes_count": 14, "templates": slides,
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(catalog, f, ensure_ascii=False, indent=2)
print(f"OK templates={len(slides)}")
```

Invocation:
```bash
REF="./templates/template-monotone.pptx" \
OUT="./.cache/template_catalog.json" \
python3 - <<'PY'
# ... (the script above) ...
PY
```

## Output (structured)
The JSON file at `catalog_path`. Returns `{ok: true, path, template_count}` to caller.

## Failure modes
- PPTX not found → `{error: "missing_pptx", path}`. Planner re-asks user.
- python-pptx import error → `{error: "missing_dep", remedy: "pip install python-pptx"}`.
