# チャットヒストリー — miraichi-slide-demo 開発ログ

このリポジトリを Claude Code (Claude Sonnet 4.5 / Opus) と対話しながら作った
ときの「プロンプト ↔ レスポンス」の逐次記録。

実コードは [.claude/](.claude/) と [scripts/](scripts/)、設計の意図は
[README.md](README.md) を参照。

---

## Turn 1 — Skill アーキテクチャ設計

### User

> step1 {} のPPTXのファイルをを参照して、このルールテンプレート23個のテンプレートを覚え、フォントとかを全て記憶すること。
> step2 ユーザーが入れたコンテキストに対してステップ1で覚えたデザインでPowerPointを作成すると
> で、コーポレートカラーはモノトーンが基本だけど4種類ぐらいAsk User Questionでユーザーに聞くと枚数とかもAsk User Questionで聞くとさらに対象とか何か判断できないのは全てAsk User Questionで聞いて4択ぐらいの選択式で聞くようなスキルにしたいです。

> (システムプロンプトとして「Router Skill → Planner Agent → Worker Agents」
> という Claude Agent 設計テンプレも添えられている)

### Claude (要約)

`.claude/{skills, agents, workflows}` を新規作成し、以下のファイルを設計:

- `skills/template-slide-creator.md` — Router (≤ 15 行、ロジック無し)
- `agents/slide_planner.md` — Planner (AskUserQuestion で不足要件を確定)
- `agents/template_memorizer.md` — Worker: PPTX 解析
- `agents/requirement_interviewer.md` — Worker: 4 択質問専門
- `agents/slide_designer.md` — Worker: deck_plan 設計
- `agents/pptx_builder.md` — Worker: 実 PPTX 出力
- `workflows/template-slide-creator_workflow.md` — 順序契約

この時点では PPTX の実パスが `{}` プレースホルダのままだったので、Planner が
最初に `reference_pptx_path` を聞く設計。

---

## Turn 2 — 参照 PPTX の指定 & スキル再設計

### User

> @/Users/keitaro_aigc/Downloads/template-monotone.pptx
> ごめんなさい、このパワーポイントのこのフォーマットを参照したスキルにしたかったです。ユーザーが入れた項目に対して、このテンプレートに従って、このテンプレートのようなものが出力されるスキルにしてほしいです。もう一回直しましょう。

### Claude

`python-pptx` で参照 PPTX を解析し、次を確定:

- **スライド**: 14 枚 (= 14 アーキタイプ)
- **キャンバス**: 10.00 × 5.625 in (16:9)
- **フォント**: **Meiryo** (110 / 110 占有 — 完全に統一)
- **本文サイズ**: 24pt が最多 (59 回)、ただし KPI 値 32pt / フロー本文 14pt 等
  slot ごとに異なる
- **パレット (monotone)**: `#000 / #1A1A1A / #333 / #666 / #808080 / #999
  / #BFBFBF / #CCC / #E0E0E0 / #F5F5F5 / #FFF` + 唯一のアクセント `#E46C0A`
- **フッター線**: y = 5.10 in (本文はこの線を越えない)

これを `.cache/template_catalog.json` に事前抽出して保存。

各スライドを 14 アーキタイプに分類:

| ID | archetype | 用途 |
|---|---|---|
| 1 | title_cover | 表紙 |
| 2 | summary_3points | サマリー (3 項目) |
| 3 | toc_4items | 目次 |
| 4, 7 | section_divider | 章扉 (大番号 + タイトル) |
| 5 | message_body | 1 メッセージ + 本文段落 |
| 6 | rule_grid_4 | 原則グリッド (4 行) |
| 8 | compare_2col | 2 カラム比較 |
| 9 | kpi_3stats | 3 つの KPI |
| 10 | before_after | Before / After |
| 11 | flow_4steps | 4 ステップフロー |
| 12 | table_layout | テーブル |
| 13 | quote_centered | 大きな問いかけ |
| 14 | closing_3next | まとめ + 次ステップ (3 項目) |

`scripts/build_pptx.py` で実ビルダーを作成:

- 参照 PPTX を 2 つ開く (`ref` ＝ 元、`out` ＝ 書き換え先)
- `out` の既存スライドを `drop_rel()` で完全削除 (zip 内の duplicate name 警告を回避)
- 各 deck_plan エントリで `template_id - 1` のスライドを deepcopy → `out` へ
- 各アーキタイプの **INDEX_MAP** に従って ordinal index で text frame を書き換え
- フォント・座標は触らない

サンプル deck_plan (AI 営業支援ツール提案、13 枚) でスモークテスト → 成功。

---

## Turn 3 — 実コンテキストでスライド生成

### User

> 以下のコンテキストを参照してスライドを作ってください
> (Marp 形式の SHIFT AI ゼミ第 3 回 / フォーム構築術、46 セクション分のコンテンツ)

### Claude

Planner として `AskUserQuestion` (2 問) を発火:

- `accent_color`: Pure Monotone / Cool Gray / Warm Gray / Orange Pop
- `slide_count`: 〜10 / 11–15 / 16–20 / 21+

User の回答:

- **Pure Monotone (#333333)**
- **〜10 枚 (要約版)**

46 セクションを **8 スライド** に圧縮した deck_plan を書き、ビルド成功。

| # | template_id | archetype | 内容 |
|---|---|---|---|
| 1 | 1 | title_cover | 手直し不要！…最強のフォーム構築術 |
| 2 | 2 | summary_3points | 今日のゴール (3 takeaway) |
| 3 | 8 | compare_2col | メール/チャット vs フォーム |
| 4 | 6 | rule_grid_4 | フォーム設計の 4 原則 |
| 5 | 8 | compare_2col | 選択式 vs 自由記述 |
| 6 | 10 | before_after | ダメフォーム改善 |
| 7 | 11 | flow_4steps | フォーム → SS → 集計 → GAS×AI |
| 8 | 14 | closing_3next | まとめ + 宿題 |

---

## Turn 4 — フォントサイズポリシー導入

### User

> えーと、このスキルを見直してくださいと。なんか全体的に24ポイントというので、見た目がおかしいんで、18ポイントまで下げていいので、1回スキルを見直した上で、もう1回このコンテキストで作り直してくださいと。まずはスキルを見直して、バランスがおかしいので直しましょう。

### Claude

参照 PPTX を再解析して **slot ごとの実フォントサイズ**を抽出:

| Slot | 参照の実サイズ | 私が入れた内容 | 結果 |
|---|---|---|---|
| compare_2col body (h=2.5in) | 24pt (3 行用) | 5 行 | **オーバーフロー** |
| before_after body | 20pt (3 行) | 5 行 | キツい |
| rule_grid_4 desc (h=0.76in) | 24pt (1 行) | 長文 | 折り返し崩れ |
| closing_3next items (h=0.42in) | 24pt (1 行) | 長文 | 重なる |
| flow_4steps body | 14pt | OK | OK |

原因: 参照は「短い文」を前提に 24pt にしていて、私が文を詰め込んだので破綻。

`scripts/build_pptx.py` に `SIZE_POLICY` を導入:

```python
SIZE_POLICY = {
    "title_cover":     {"title": 40, "subtitle": 22, "author": 20},
    "summary_3points": {"title": 28, "lead": 22, "points": 20},
    "compare_2col":    {"title": 28, "lead": 22, "header": 22, "body": 18},
    "before_after":    {"title": 28, "lead": 22, "header": 22,
                        "before": 18, "after": 18},
    "rule_grid_4":     {"title": 28, "lead": 22, "label": 20, "desc": 18},
    "closing_3next":   {"title": 28, "lead": 22, "items": 18},
    "flow_4steps":     {"title": 28, "lead": 22, "header": 20, "body": 14},
    "kpi_3stats":      {"title": 28, "lead": 22, "value": 36,
                        "label": 20, "sub": 14},
    "section_divider": {"number": 60, "title": 32},
    "quote_centered":  {"headline": 44, "subtext": 22},
    ...
}
```

加えて:

- `MULTI_LINE_SLOTS` に該当する text frame は `MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE`
  (PowerPoint の "Shrink text on overflow") を ON
- マルチライン段落の `space_before/after = 0`
- 段落 alignment を継承

ドキュメント側も整合:

- `slide_designer.md` に slot サイズ表 + 文字数バジェット表
- `pptx_builder.md` に `SIZE_POLICY` 一覧
- `workflows/...md` の「Body 24pt 固定」を削除、レンジ表 (10pt〜60pt) に置換
- `template_catalog.json` の `size_rules` を新ポリシー値に更新

ビフォア / アフター:

| Slot | Before (24pt 強制) | After (新ポリシー) |
|---|---|---|
| 表紙タイトル | 44pt → 維持 | **40pt** |
| 章タイトル | 24pt | **28pt** |
| Lead | 24pt | **22pt** |
| compare body (5行) | 24pt → オーバーフロー | **18pt + auto-shrink** ✓ |
| before_after body | 20pt キツい | **18pt + auto-shrink** ✓ |
| rule desc | 24pt → 崩れ | **18pt + auto-shrink** ✓ |
| closing items | 24pt → 重なる | **18pt + auto-shrink** ✓ |

8 スライド全体が「Title 40 → Section 28 → Lead 22 → Body 18-20 → Caption 14-10」
の階層で一貫し、4 行以上の領域は **18pt + Shrink-to-fit** で安全に収まる構成に。

---

## Turn 5 — README & GitHub 公開

### User

> 今回の説明のReadMeを書いてGitHubにパブリックでコミットしてください。あと今日これを作ったチャット履歴もですね、MDファイルとして「チャットヒストリー」というファイルで作ってください。

### Claude

確認質問 (3 問) を発火:

- リポジトリ名: `miraichi-slide-demo`
- 同梱ファイル: 参照 PPTX と sample-deck のみ (SHIFT-AI デッキは除外)
- チャット履歴: プロンプトとレスポンスの逐次記録

その後:

1. `templates/template-monotone.pptx` を repo 内にコピー
2. 各ファイルの `/Users/keitaro_aigc/Downloads/...` を `./templates/...` に置換
3. `.gitignore` で SHIFT-AI デッキを除外
4. `README.md` を作成
5. この `chat-history.md` を作成
6. `git init` → `gh repo create groundcobra009/miraichi-slide-demo --public`
   → 初回 commit & push

---

## 結果

- **生成成功例**: `output/sample-deck.pptx` (13 枚, 31 KB)
- **アーキタイプ網羅**: 14 / 14
- **フォントサイズポリシー**: 10pt 〜 60pt のレンジで slot 別に最適化
- **スキル設計の独立性**: Skill (Router) / Planner / Worker の責務分離を維持
- **再現性**: 同じ deck_plan + 同じ参照 PPTX → 完全に同じ .pptx を出力

## 学び

1. **テンプレを尊重する** = フォント・座標は触らない。書き換えるのは
   テキストとアクセント色だけ。
2. **24pt 一律にしない** — slot ごとに参照デッキの実サイズを尊重し、
   オーバーフロー時の安全網として PowerPoint の autofit を併用する。
3. **Skill は本当に薄く** — ルーティングのみ。計画は Planner、実行は
   Worker。Skill にロジックを入れたくなったら設計を疑う。
4. **AskUserQuestion は 4 択固定 + Recommended マーク** — 「Other」は
   フォールバックとして自動で出るので、自由記述に逃げない。
5. **JSON I/O で疎結合** — `template_catalog.json`, `deck_plan.json` を
   ステップ間で受け渡すことで、各 Worker を独立して差し替え可能にする。
