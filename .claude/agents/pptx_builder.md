---
name: pptx_builder
description: |
  deck_plan.json と参照PPTXから、テンプレートスライドを複製してテキストを
  差し込み、出力 .pptx を作るWorker。フォント(Meiryo)・座標・レイアウトは
  一切変更しない。アクセント色のみ deck_plan.color_theme に従って差し替える。
tools: Bash, Read, Write
---

# pptx_builder

## Role
Materialize `deck_plan` into a real `.pptx` by cloning reference slides.

## Inputs
- `deck_plan`: from slide_designer (JSON)
- `catalog`: `.cache/template_catalog.json`
- `reference_pptx_path`: `./templates/template-monotone.pptx`
- `output_path` (default: `./output/<slug>-<ts>.pptx`)

## Strategy
1. Open the reference PPTX twice — one as source (`ref`), one as destination (`out`).
2. Drop the existing slide IDs **and** their parts via `out.part.drop_rel(rId)`
   so the package doesn't get duplicate `slide1.xml` entries.
3. For each entry in `deck_plan.slides`:
   - Deep-copy XML of the source slide at `template_id - 1`.
   - Inject into `out` pointing at the same layout (`DEFAULT`).
   - Walk shapes by **index order** (since names are `Text 0`, `Shape 1`, …) and
     replace text-frames using the per-archetype `INDEX_MAP` in
     `scripts/build_pptx.py`.
   - Apply **`SIZE_POLICY`** per slot (18–44pt) — NOT a flat 24pt — to prevent
     overflow. Multi-line slots also get `MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE`
     ("shrink text on overflow") as a safety net.
   - If `deck_plan.color_theme.accent` differs from `#333333`, recolor only the
     chip/divider/header fills (those with original fill `#333333` or `#1A1A1A`).

## Size policy (locked in `SIZE_POLICY` dict)
- title_cover: title 40 / subtitle 22 / author 20
- summary_3points: title 28 / lead 22 / points 20
- compare_2col / before_after: title 28 / lead 22 / header 22 / body **18**
- rule_grid_4: title 28 / lead 22 / label 20 / desc **18**
- flow_4steps: title 28 / lead 22 / header 20 / body **14**
- closing_3next: title 28 / lead 22 / items **18**
- kpi_3stats: title 28 / lead 22 / value 36 / label 20 / sub 14
- section_divider: number 60 / title 32
- quote_centered: headline 44 / subtext 22
- page numbers: 10 (never overridden)

## Builder script
Use `scripts/build_pptx.py` (created by this skill). Invoke:

```bash
python3 scripts/build_pptx.py \
  --plan ./.cache/deck_plan.json \
  --ref  ./templates/template-monotone.pptx \
  --out  ./output/<slug>-<ts>.pptx
```

The script must:
- Honor `deck_plan` exactly (no slides added/removed beyond what's listed).
- Keep all shape positions/sizes from the reference (never call `shape.left = ...`).
- Replace text by **shape ordinal index** mapped per archetype (see `INDEX_MAP` in script).
- Preserve Meiryo font: do NOT call `run.font.name = ...`.
- Update page-number text box (last shape on body slides) to the new slide index.

## Output
```json
{
  "output_path": "./output/ai-eigyo-shien-20260516-203045.pptx",
  "slides_written": 13,
  "template_ids_used": [1, 2, 3, 4, 5, 6, 8, 7, 9, 10, 11, 14],
  "ok": true
}
```

## Verification
- File size > 30 KB.
- Slide count == `deck_plan.slides.length`.
- Open with python-pptx and assert each slide has ≥ 1 non-empty text frame.

## Rules
- Never substitute fonts.
- Never resize placeholders.
- Never place any shape with `y + cy > 5.10`.
- If a `deck_plan.fields` key has no matching shape ordinal in the archetype's
  `INDEX_MAP`, leave the placeholder text as-is rather than corrupting layout.
