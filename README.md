# miraichi-slide-demo

「けいたろう式 monotone テンプレート」(`templates/template-monotone.pptx`) を
参照して、ユーザーが入力したコンテキストから **16:9 PowerPoint (.pptx)** を
自動生成する Claude Agent Skill のデモ実装。

フォント・配色・座標はテンプレート側を**完全継承**し、テキストとアクセント色
だけを差し替えるアプローチで、見た目崩れを構造的に防ぐ。

## なぜ作ったか

- LLM に PPTX を 1 枚 1 枚レイアウトさせるとフォント／余白／配置が壊れる
- Marp や pptxgenjs だけだと「コーポレートテンプレート遵守」が難しい
- そこで「14 アーキタイプを持つ単一の参照 PPTX」を**鋳型**にして、テンプレを
  完全クローン → 中身だけ書き換える方針にした

## アーキテクチャ

```
Router Skill  ─→  Planner Agent  ─→  Worker Agents
(.claude/skills) (.claude/agents)    (.claude/agents)
                       │
                       ├── template_memorizer    : 参照PPTX → catalog 抽出
                       ├── requirement_interviewer: 4択 AskUserQuestion
                       ├── slide_designer         : context → deck_plan
                       └── pptx_builder           : deck_plan → .pptx
                                                    via scripts/build_pptx.py
```

- **Skill** はルーティングのみ (≤ 15 行、ロジック無し)
- **Planner** が `AskUserQuestion` で不足要件 (色 / 枚数 / 対象 / 目的) を確定
- **Worker** が独立した責務で順次実行 (失敗時の再計画は Planner 担当)
- **共有状態は無し** — JSON in / JSON out で疎結合

## ディレクトリ構成

```
miraichi-slide-demo/
├── .claude/
│   ├── skills/template-slide-creator.md          # Router (≤ 15 lines)
│   ├── agents/
│   │   ├── slide_planner.md                      # Planner (AskUserQuestion 4 択)
│   │   ├── template_memorizer.md                 # PPTX → catalog 抽出
│   │   ├── requirement_interviewer.md            # 4 択質問専門
│   │   ├── slide_designer.md                     # context → deck_plan
│   │   └── pptx_builder.md                       # deck_plan → .pptx
│   └── workflows/template-slide-creator_workflow.md
├── scripts/build_pptx.py                         # 実ビルダー (python-pptx)
├── templates/template-monotone.pptx              # 参照 (14 アーキタイプ)
├── .cache/
│   ├── template_catalog.json                     # 事前抽出済みカタログ
│   └── sample_deck_plan.json                     # 動作テスト用 deck_plan
├── output/sample-deck.pptx                       # 動作確認用の生成サンプル
├── chat-history.md                               # 開発時の対話ログ
└── README.md
```

## 14 アーキタイプ

参照 PPTX の各スライドが 1 アーキタイプに対応。

| ID | archetype         | 用途                          |
|----|-------------------|-------------------------------|
| 1  | title_cover       | 表紙 / カバー                 |
| 2  | summary_3points   | サマリー (3 項目)             |
| 3  | toc_4items        | 目次 (4–6 項目)               |
| 4  | section_divider   | 章扉 (大番号 + タイトル)      |
| 5  | message_body      | 1 メッセージ + 本文段落       |
| 6  | rule_grid_4       | 原則 4 つグリッド             |
| 7  | section_divider   | 章扉 (連番)                   |
| 8  | compare_2col      | 2 カラム比較                  |
| 9  | kpi_3stats        | 3 つの KPI カード             |
| 10 | before_after      | Before / After                |
| 11 | flow_4steps       | 4 ステップフロー              |
| 12 | table_layout      | テーブル                      |
| 13 | quote_centered    | 大きな問いかけ / 引用         |
| 14 | closing_3next     | まとめ + 次ステップ (3 項目)  |

## ロックした仕様 (参照 PPTX から抽出)

| 項目 | 値 |
|---|---|
| フォント | **Meiryo** (110/110 占有) |
| キャンバス | 10.00 × 5.625 in (16:9) |
| フッター線 | y = 5.10 in (本文はこの線を越えない) |
| 本文色 | `#333333` |
| 背景 | `#FFFFFF` |
| パレット | `#000 / #1A1A1A / #333 / #666 / #808080 / #999 / #BFBFBF / #CCC / #E0E0E0 / #F5F5F5 / #FFF` |

## フォントサイズポリシー (per-slot, NOT 24pt 固定)

| Range | 用途 |
|---|---|
| **40–60 pt** | 表紙タイトル / 章番号 / 引用ヘッドライン |
| **28–36 pt** | 章タイトル / KPI 数値 |
| **22 pt**    | サブタイトル / lead / 比較カードのヘッダ |
| **20 pt**    | サマリー points / 目次 items / 原則ラベル |
| **18 pt**    | 比較カード本文 / Before/After / 原則 desc / closing items |
| **14 pt**    | フローカード本文 / KPI サブラベル |
| **10 pt**    | ページ番号 / フッター |

マルチライン slot には `MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE` を ON にして、
PowerPoint 側の "Shrink text on overflow" が安全網として効くようにしている。

## AskUserQuestion で確認する 4 項目

すべて 4 択 (single-select)、第 1 オプションが Recommended。

| Field | 4 択 |
|---|---|
| `accent_color` | Pure Monotone *(Recommended)* / Cool Gray / Warm Gray / Orange Pop (#E46C0A) |
| `slide_count` | 〜10 *(Rec)* / 11–15 / 16–20 / 21+ |
| `target_audience` | 経営層 / 現場担当者 / 顧客向け営業 / 社内勉強会 |
| `purpose` | 提案 / 営業 / 社内報告 / 教育・研修 / 投資家向け |

## 動かし方 (ローカル)

### 前提
```bash
pip install python-pptx
```

### deck_plan を書く → ビルド
```bash
python3 scripts/build_pptx.py \
  --plan ./.cache/sample_deck_plan.json \
  --ref  ./templates/template-monotone.pptx \
  --out  ./output/my-deck.pptx
```

### Claude Code (Skill) として動かす
1. このリポジトリを Claude Code が走るプロジェクトに置く
2. `/template-slide-creator` を呼び出してコンテキストを入力
3. Planner が `AskUserQuestion` で 4 項目を確認
4. Worker 群がカタログ → deck_plan → .pptx の順に実行
5. `output/` に `.pptx` が生成される

## deck_plan.json の形

```jsonc
{
  "title": "AI営業支援ツール導入提案",
  "color_theme": { "accent": "#333333", "chip_text": "#FFFFFF" },
  "fonts": { "primary": "Meiryo" },
  "slides": [
    {
      "index": 1,
      "template_id": 1,
      "archetype": "title_cover",
      "fields": {
        "title": "...",
        "subtitle": "...",
        "author": "..."
      }
    },
    {
      "index": 2,
      "template_id": 2,
      "archetype": "summary_3points",
      "fields": {
        "title": "サマリー",
        "lead": "1行リード",
        "points": ["項目1", "項目2", "項目3"]
      }
    }
    // ...
  ]
}
```

アーキタイプ別の `fields` スキーマは
[`.claude/agents/slide_designer.md`](.claude/agents/slide_designer.md) を参照。

## 設計原則 (まとめ)

1. **Skill は薄く** (≤ 15 行、Router only)
2. **Planner が計画** (`AskUserQuestion` で不確実性を潰す)
3. **Worker が実行** (single responsibility, JSON I/O)
4. **テンプレを尊重する** — フォント／座標は触らない、テキストとアクセント色だけ
5. **文字数バジェット** — 各 slot に推奨 max 文字数があり、それを超えるなら
   1 枚に詰めずに 2 枚に分割

## 制約 / TODO

- 参照 PPTX のスライド構造に**強く依存**する (shape の ordinal index でテキストを差し込むため、参照デッキを編集すると INDEX_MAP の更新が必要)
- 現在は 14 アーキタイプのみ対応 (`table_layout` の表セル差し替えは未実装)
- フォントは Meiryo 前提 — 他フォントへ切り替えるなら参照 PPTX 側を差し替える

## ライセンス

MIT
