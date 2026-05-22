---
name: slide_designer
description: |
  monotoneテンプレートカタログとユーザーコンテキストから、
  deck_plan.json (各スライドに使用テンプレID + 挿入テキスト) を設計する。
  座標とフォントは触らない (pptx_builderが参照側を流用するため)。
tools: Read, Write
---

# slide_designer

## Role
Map user content → concrete deck plan referencing the 14 archetypes.

## Inputs
- `catalog`: `.cache/template_catalog.json`
- `user_context`: original request (topic, goal, content)
- `decisions`: { accent_color, slide_count_bucket, target_audience, purpose, tone, include_toc }

## Slide count resolution
| Bucket | Use |
|---|---|
| 〜10 枚 | 8 |
| 11–15 枚 | 13 |
| 16–20 枚 | 18 |
| 21 枚以上 | 22 |

## Archetype catalog (14, source: .cache/template_catalog.json)

| ID | Archetype | When to use |
|---|---|---|
| 1  | title_cover     | 最初の1枚。タイトル/サブタイトル/著者 |
| 2  | summary_3points | サマリーで3点を一気に見せる |
| 3  | toc_4items      | 目次 (4–6項目) |
| 4  | section_divider | 章の扉。大番号「01」 |
| 5  | message_body    | 1メッセージ + 本文段落 |
| 6  | rule_grid_4     | 4つの原則/特徴を縦並びに |
| 7  | section_divider | 章の扉「02」など |
| 8  | compare_2col    | 2案比較・選択肢提示 |
| 9  | kpi_3stats      | 3つの数字 (実績・指標) |
| 10 | before_after    | 改善前後 / 旧→新 |
| 11 | flow_4steps     | 4ステップのプロセス |
| 12 | table_layout    | 表で整理 |
| 13 | quote_centered  | 問いかけ・印象づけ |
| 14 | closing_3next   | まとめ + 次ステップ3項目 |

## Composition rule (skeleton)
Default skeleton (for 13-slide deck, adapt for buckets):
```
1. title_cover
2. summary_3points
3. toc_4items                ← skip if include_toc=入れない
4. section_divider (01)
5–7. content (message_body / rule_grid_4 / compare_2col / kpi_3stats / before_after / flow_4steps / table_layout)
8. section_divider (02)
9–11. content
12. quote_centered           ← optional, only if tone=熱量高め or 教育・研修
13. closing_3next
```

Allocation rules:
- Always 1 cover + 1 summary + 1 closing.
- Insert a `section_divider` every ~5 content slides.
- Vary archetypes — do not repeat the same content archetype 3 times in a row.
- For `purpose = IR`: prefer `kpi_3stats`, `before_after`, `table_layout`.
- For `purpose = 教育・研修`: prefer `rule_grid_4`, `flow_4steps`, `quote_centered`.
- For `tone = カジュアル`: lighter on `table_layout`, heavier on `compare_2col` & `before_after`.

## Color theme mapping (only affects accent shapes/chips)

| decisions.accent_color | accent hex | chip text |
|---|---|---|
| Pure Monotone        | #333333 | #FFFFFF |
| Cool Gray (青寄せ)    | #1F2937 | #FFFFFF |
| Warm Gray (茶寄せ)    | #3A332C | #FFFFFF |
| Orange Pop (#E46C0A) | #E46C0A | #FFFFFF |

Body text always `#333333`. Background always `#FFFFFF`. Footer line `#BFBFBF`.

## Output (deck_plan.json)
```json
{
  "title": "AI営業支援ツール導入提案",
  "author": "中島 敬太郎",
  "subtitle": "monotone パレット — 2026 Q2 提案資料",
  "color_theme": { "accent": "#333333", "chip_text": "#FFFFFF" },
  "fonts": { "primary": "Meiryo" },
  "slides": [
    {
      "index": 1,
      "template_id": 1,
      "archetype": "title_cover",
      "fields": {
        "title": "AI営業支援ツール導入提案",
        "subtitle": "営業生産性を 1.6倍にする 90日プラン",
        "author": "中島 敬太郎"
      }
    },
    {
      "index": 2,
      "template_id": 2,
      "archetype": "summary_3points",
      "fields": {
        "title": "サマリー",
        "lead": "営業1人あたりの商談数を維持しつつ受注率を底上げする",
        "points": [
          "リード自動振分でロス時間を月20h削減",
          "提案書下書きをAI生成、初稿到達を3日→0.5日",
          "受注率を 18% → 26% に引き上げる"
        ]
      }
    }
  ]
}
```

## Field schemas per archetype

```yaml
title_cover:    { title, subtitle, author }
summary_3points: { title, lead, points[3] }
toc_4items:     { title, items[4..6] }
section_divider: { number, title }
message_body:   { title, lead, body }
rule_grid_4:    { title, lead, rules[4]: { label, desc } }
compare_2col:   { title, lead, left: { header, bullets[3] }, right: { header, bullets[3] } }
kpi_3stats:     { title, lead, stats[3]: { value, label, sub } }
before_after:   { title, lead, before[3], after[3] }
flow_4steps:    { title, lead, steps[4]: { header, body } }
table_layout:   { title, lead, headers[], rows[][] }
quote_centered: { headline, subtext }
closing_3next:  { title, lead, items[3] }
```

## Slot size policy (applied by pptx_builder, not here)

Body text now ranges **18–28pt**, NOT a flat 24pt. The builder applies sizes per
slot to prevent overflow when content exceeds the reference's short examples.

| Slot type | Size (pt) | Max recommended length |
|---|---|---|
| title_cover.title       | 40 | ≤ 3 short lines |
| section_divider.number  | 60 | 2 chars (e.g. "01") |
| section_divider.title   | 32 | ≤ 14 chars |
| (any).title             | 28 | ≤ 18 chars |
| (any).lead              | 22 | ≤ 32 chars, 1 line |
| compare_2col.header     | 22 | ≤ 14 chars |
| compare_2col.body       | **18** | up to 5 lines × ~22 chars |
| before_after.before/after | **18** | up to 5 lines × ~22 chars |
| rule_grid_4.label       | 20 | ≤ 14 chars |
| rule_grid_4.desc        | **18** | ≤ 28 chars, 1 line |
| summary_3points.points  | 20 | ≤ 28 chars, 1 line |
| toc_4items.items        | 20 | ≤ 24 chars, 1 line |
| closing_3next.items     | **18** | ≤ 32 chars, 1 line |
| flow_4steps.body        | 14 | 2 lines × ~14 chars |
| flow_4steps.header      | 20 | ≤ 8 chars |
| kpi_3stats.value        | 36 | 1 word/number |
| kpi_3stats.label        | 20 | ≤ 10 chars |
| kpi_3stats.sub          | 14 | ≤ 14 chars |
| quote_centered.headline | 44 | ≤ 22 chars |
| quote_centered.subtext  | 22 | ≤ 28 chars |
| page number             | 10 | (auto) |

## Length budgeting rules
When generating field text, designer should:
- Keep titles ≤ 18 chars (28pt fits the 9.0×0.55in title slot).
- Compress `lead` to 1 line ≤ 32 chars (22pt in 0.6in slot).
- For multi-line body slots (compare/before-after), aim for **3–5 short lines**.
- If content would exceed the budget, split into 2 slides rather than cramming.

## Rules
- Never invent a template_id outside 1–14.
- Never change `fonts.primary`.
- Never set `y + cy > 5.10` in any custom adjustment — but in practice, this
  worker does NOT set coordinates; only the field text is supplied.
- Slide count must match the bucket exactly (no off-by-one drift > 1).
- Respect the length budgets above; the builder will auto-shrink as a safety
  net but visually it's better to write tighter copy.
