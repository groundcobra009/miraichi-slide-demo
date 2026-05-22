---
name: template-slide-creator
description: |
  「けいたろう式 monotone テンプレート」を参照して、ユーザーが入れた
  コンテキストから16:9 PowerPoint(.pptx)を生成するルーター。
  フォント=Meiryo / 本文=24pt / 余白=footer y≦5.10in を厳守する。
  Trigger: 「スライド作って」「PowerPoint」「pptx 作成」「資料 生成」
  「テンプレ参照」「monotone スライド」など。
---

# template-slide-creator (Router Skill)

This skill is a router. It contains no logic.

Reference PPTX (固定):
`./templates/template-monotone.pptx`

Pre-cached catalog:
`./.cache/template_catalog.json`

When invoked:

1. Forward the user request as-is to `slide_planner`.
2. Pass the reference path + catalog path above.
3. Do not plan, do not design, do not build.

Hand-off:

> Use `Agent(subagent_type="slide_planner")` with the original user input,
> `reference_pptx_path` and `catalog_path` shown above.
