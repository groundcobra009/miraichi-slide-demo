---
name: template-slide-creator_workflow
description: monotone テンプレ参照 PPTX 生成のシーケンシャル契約。
---

# Workflow: template-slide-creator

Reference PPTX (固定): `./templates/template-monotone.pptx`
Pre-cached catalog:    `./.cache/template_catalog.json`
Builder script:        `./scripts/build_pptx.py`

## Sequence

```
[user input]
    │
    ▼
(0) slide_planner
    - read .cache/template_catalog.json
    - figure out which decision fields are missing
    │
    ▼
(1) template_memorizer       (skip if cache fresh)
    in : { reference_pptx_path }
    out: .cache/template_catalog.json  (14 archetypes)
    │
    ▼
(2) requirement_interviewer  (skip if no fields missing)
    in : { missing_fields }
    out: { accent_color, slide_count_bucket, target_audience, purpose, tone, include_toc }
    │
    ▼
(3) slide_designer
    in : { catalog, user_context, decisions }
    out: .cache/deck_plan.json
    │
    ▼
(4) pptx_builder
    in : { deck_plan, catalog, reference_pptx_path, output_path }
    runs: python3 scripts/build_pptx.py --plan … --ref … --out …
    out: { output_path, slides_written, template_ids_used, ok }
    │
    ▼
[final reply: path + slide titles + accent color]
```

## Step contracts

| Step | Must produce | Must NOT do |
|---|---|---|
| 1 | catalog with ≥14 archetypes | call AskUserQuestion |
| 2 | structured decisions JSON | invent answers |
| 3 | deck_plan with valid archetypes (14 set) | change fonts/coords |
| 4 | real .pptx on disk | resize shapes / replace fonts |

## Locked constants (do NOT override)
- Font family: **Meiryo**
- Slide canvas: **10.00 × 5.625 in (16:9)**
- Footer line: **y = 5.10 in** (no content body shape below)
- Body text color: **#333333**
- Background: **#FFFFFF**

## Font size policy (per slot, NOT a flat 24pt)
Applied by `scripts/build_pptx.py` → `SIZE_POLICY`:

| Range | Use |
|---|---|
| **40–60 pt** | title_cover.title, section_divider.number, quote_centered.headline |
| **28–36 pt** | section_divider.title, slide title, kpi_3stats.value |
| **22 pt**    | (any).lead, subtitle, compare_2col.header, quote.subtext |
| **20 pt**    | summary_3points.points, toc_4items.items, rule.label, flow.header |
| **18 pt**    | compare_2col.body, before_after.body, rule.desc, closing.items |
| **14 pt**    | flow_4steps.body, kpi_3stats.sub |
| **10 pt**    | page number, footer text |

Multi-line slots (compare body, before/after, rule desc, items, points)
also get **`MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE`** for safety — PowerPoint will
auto-shrink if the writer exceeds the length budget.

## Failure handling
- Cache missing → run step (1) first.
- User picks "Other" → free text flows through verbatim.
- Builder error → planner reports stderr, does not retry blindly.
- Slide count drift > 1 → re-run step (3) with corrected bucket.

## Re-entry
Stateless. Same `deck_plan.json` + same reference → identical `.pptx` output.
