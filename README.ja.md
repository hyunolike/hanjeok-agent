<div align="center">

<a href="https://agent.hanjeok.com"><img src="docs/media/hanjeok-guide.jpg" alt="Hanjeok Agent — カードを持った緑の葉のキャラクターと、その下に名前とアドレス agent.hanjeok.com" width="820"></a>

# Hanjeok Agent

**どこが混んでいるかを尋ね、その答えがどこから来たかを見る。**

旅行サービス [Hanjeok(ハンジョク)](https://hanjeok.com) の案内エージェントです。調べる手順を画面に出し、<br/>
その質問のために実際に取得したものだけを引用して答えます。

[English](./README.md) · [한국어](./README.ko.md) · **日本語** · [中文](./README.zh.md)

[![デモ](https://img.shields.io/badge/デモ-agent.hanjeok.com-172033?style=for-the-badge&logo=googlechrome&logoColor=white)](https://agent.hanjeok.com/en/ask)

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Deep Agents](https://img.shields.io/badge/Deep_Agents-0.7.46-161F34)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langchain&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![Render](https://img.shields.io/badge/Render_Free-000000?logo=render&logoColor=white)
![Cloudflare Pages](https://img.shields.io/badge/Cloudflare_Pages-F38020?logo=cloudflarepages&logoColor=white)

<sub>以前のデプロイで撮影した20秒のデモです。現在の構成と検証は以下を参照してください。</sub>

</div>

<br/>

<div align="center">

<a href="docs/media/hanjeok-guide.mp4"><img src="docs/media/hanjeok-guide.gif" alt="公開サイトで質問する。手順が一つずつ現れ、引用チップ付きの答え、順位どおりに並んだ代替地の経路、評価の表が続く。" width="760"></a>

<sub>20秒。実際の Hanjeok データで動く公開サイトを撮影したものです。<b><a href="docs/media/hanjeok-guide.mp4">音声付きで見る →</a></b></sub>

</div>

<br/>

## 🆕 v1.1.0 の変更点

**全体の制御は LangGraph のまま、比較質問の調査に Deep Agents を追加しました。** 解決済みの異なる場所が2件以上、または異なる日付が2件以上の場合に新しい経路を使います。それ以外は既存の照会ループを使います。

<p align="center"><img src="docs/images/guide/deep-agents-evolution.png" alt="かわいい3Dの葉のキャラクターによる導入前後の比較。LangGraph 内に Deep Agents の調査親と任意の子を追加し、SQLite、NVIDIA、根拠検証と SSE は共通のまま。" width="1000"></p>

<p align="center"><img src="docs/images/guide/tech-logos.svg" alt="Deep Agents, LangGraph, FastAPI, NVIDIA, SQLite, Python, Next.js" width="1000"></p>

| 項目 | 以前 | 現在 |
| :-- | :-- | :-- |
| 調査 | 一つの照会ループ | 比較質問には Deep Agents の親、任意の計画と最大1回の子への委譲 |
| 通常の質問 | 既存ループ | 同じ経路 |
| 根拠と回答 | 検証済み照会、引用/日付/順位検査、修正1回、SSE | 外側の LangGraph 検査を維持。子の文章は引用根拠にしない |
| データとモデル | SQLite + NVIDIA + Hanjeok API | 同じサービス |
| 制限 | 60秒、照会3回、修正1回 | 親子で共有。エージェントごとの追加予算なし |

[変更前の README](docs/archive/guide-before-deep-agents/README.ja.md) · [設計](docs/features/deep-agents/design.md) · [v1.1.0](https://github.com/hyunolike/hanjeok-agent/releases/tag/v1.1.0)

<br/>

## 🧭 どんな質問に答えるか

「今週の土曜、景福宮の代わりに静かな場所はある?」

検索窓では答えられない質問です。場所を見つけ、その日の混雑予報を確かめ、サービスがその場所に付けた代替地の順位を受け取る。この三つを順に行う必要があります。そして答えが返ってくると、もう一つの問いが残ります。**それは誰が言っているのか。**

| データベースに載せたチャット | Hanjeok Agent |
| :-- | :-- |
| モデルが答えを書き、利用者は信じるしかない | たどった手順がすべて画面にあり、手順ごとに何を取得したかが見える |
| モデルがもっともらしいものを選ぶ | 順位はサービスが決める。モデルは並べ替えも選択もしない |
| 滑らかな答えが根拠なしに出ることがある | この質問で取得したものだけを引用できる。できなければ答えを出さない |
| 「データなし」がいつの間にか「たぶん大丈夫」になる | 予報のない場所は不明と伝え、空いているとは言わない |

<br/>

## ✨ できること

<table>
  <tr>
    <td width="52%" valign="top"><img src="docs/images/guide/screens/steps.png" alt="質問を処理中の画面。質問を読む、場所を探すの二つの手順が完了している。"></td>
    <td valign="top">

### 尋ねて、調べる様子を見る

- 場所と日付を入れて、ふだんの言葉で尋ねます。
- 質問は**まず規則で**読みます。どの場所か、どの日付か、そもそも答えられる質問か。ここではモデルを呼びません。
- 照会が終わるたびに手順が一つずつ現れます。拒否された照会も理由とともに表示されます。

</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/guide/screens/answer.png" alt="Hanjeok record と書かれた引用チップが一つ付いた答えのカード。"></td>
    <td valign="top">

### 確かめられる答えを受け取る

- 引用は二種類です。事実は **Hanjeok のレコード**、サービスがその事実をなぜそう扱うかは**ポリシー文書**が支えます。
- 答えは表示前に検査されます。この質問で取得していないものを引用すると通りません。一度だけ書き直させ、それでも通らなければ何も表示しません。
- 料金、営業時間、「順位を変えて」といった依頼は断り、代わりに何を尋ねられるかを伝えます。

</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/guide/screens/path.png" alt="経路の表示。一番上に景福宮、その下に順位番号の付いた代替地、右に地域、左にポリシー文書。"></td>
    <td valign="top">

### 答えがたどった経路を見る

- 答えが触れた場所、つながり、文書を図と一覧で見られます。
- 代替地は **Hanjeok が付けた順位のまま**並びます。画面は並べ替えません。
- 取得したものだけを描きます。図を埋めるために足すことはしません。

</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/guide/screens/eval.png" alt="評価ページ。採点できなかったセルに理由付きで Not scored と書かれた表。"></td>
    <td valign="top">

### どれだけうまく答えるかを読む

- 同じ質問を二つの検索方式で解きます。**テキスト類似度のみ**と、**関連リンクまでたどる**方式です。
- すべてのスコアに、何問から計算したかが付いています。
- 計算できなかったスコアは理由とともに**「Not scored」**と表示します。0 とは書きません。

</td>
  </tr>
</table>

質問なしで[場所の近傍を見て回る](https://agent.hanjeok.com/en/graph?place=10000028)こともできます。

<br/>

## ⚙️ 一つの質問の処理

```mermaid
flowchart LR
    Q["Question"] --> S["LangGraph: scope + resolve places/dates"]
    S --> D["Decline / clarify"]
    S --> R{"2+ distinct resolved places<br/>OR 2+ distinct dates?"}
    R -->|No| L["Existing lookup loop"]
    R -->|Yes| P["Deep Agents research parent"]
    P <-->|"At most one delegation"| C["Optional evidence-researcher"]
    L --> E["Shared validated lookups + evidence ledger"]
    P --> E
    C --> E
    E --> A["LangGraph: answer + citation/date/rank gate"]
    A -->|"At most one repair"| A
    A -->|Pass| SSE["Answer + citations + path via SSE"]
```

モデルは入力を検証する固定照会7種から選びます。クエリの生成、サービス順位の変更、未解決の場所 ID の推測はできません。この質問で取得した資料だけを根拠にします。回答は引用検証の後にまとめて送り、修正は1回までです。

**調査、子、最終回答/修正の共通予算:** 60秒、失敗や拒否を含む照会試行3回、ツール8回、論理モデル呼び出し6回（最終回答/修正に2回予約）、埋め込みを含む実際の提供者リクエスト12回、子への委譲1回。保持状態は todo 16 KiB、合計128 KiB以内。ホストファイル、シェル、任意 URL、子からの再委譲は使えません。

HTTP の既定は `GUIDE_RESEARCH_RUNTIME=deepagents`。`langgraph` に変えると以降のリクエストは既存実行器を使います。失敗時に別実行器へ自動再実行はしません。直接の Agent / 評価呼び出しは明示しない限り既存経路が既定です。

## 🏗 システムとデプロイ

```mermaid
flowchart LR
    UI["Cloudflare Pages<br/>Next.js + vinext"] <-->|HTTPS / SSE| API["Render Free<br/>FastAPI /guide/*"]
    subgraph LG["Outer LangGraph"]
      Router["Scope + research routing"] --> Legacy["Existing lookup loop"]
      Router --> Deep["Deep Agents parent + optional child"]
      Legacy --> Gate["Answer + verification"]
      Deep --> Gate
    end
    API <--> Router
    Gate --> API
    Legacy & Deep --> Lookups["Validated fixed lookups"]
    Lookups --> DB[("Read-only SQLite<br/>places / links / wiki / vectors")]
    Lookups <-->|Forecasts / alternatives| Live["Hanjeok API"]
    Deep <-->|Native tool calls| NIM["NVIDIA Nemotron 3 Ultra"]
    Legacy & Gate <-->|Structured JSON| NIM
    Lookups <-->|1024-dimension embeddings| Embed["NVIDIA Nemotron 3.5 Embed 1B"]
```

データ基盤、提供者、公開画面は変更していません。イメージ内の検証済み読み取り専用 SQLite と、予報/日付別代替地を返す Hanjeok API を使います。チェックポイントは `/tmp` の別 SQLite、訪問と制限はメモリ内です。公開プロセスはワーカー1個、同時質問1件です。

**2026-12-12 公開:** [API](https://hanjeok-guide.onrender.com/guide/ready) は Render Free（512 MiB）、`v1.1.0` / `e4e358d`。リリース処理が `production` を更新し、Render の自動開始を確認できなかったため既存 CLI で検証済み SHA をデプロイしました。[画面](https://agent.hanjeok.com/ja/ask) は Cloudflare Pages Free のまま。公開 API/SSE と CORS を確認済みですが、今回ブラウザ UI テストは再実行していません。

[Deployment](docs/deploy.md) · [512 MiB / snapshot](deployment/guide-free/README.md) · [SQLite implementation](bench/src/guide/sqlite_store.py)

## 📊 検証と残る品質課題

2026-12-12 時点。別々の検査であり、点数を合算しません。

| 検査 | 結果 |
| :-- | :-- |
| オフライン / CI | バックエンド592件成功、統合/実提供者43件除外。CI 4ジョブ成功。 |
| 512 MiB 検査 | native amd64、swap 0、通常質問50回と合成 SDK 親子実行。カーネル最大203.19 MiB、OOM なし。仮の提供者と別データ fixture による結果で、Render のメモリ/同時負荷測定ではない。 |
| 実提供者の最初の60問 | 回答37、拒否12、失敗11。期待出典/警告なしの厳格成功 **37/60**。想定された対象外拒否10件を含む。SDK 調査は日付比較10問のみ。 |
| 引用検証修正後の別の日付再実行 | **10/10**、期待した両日付の出典を引用、警告なし。最長54.971秒。元の60問の結果を置き換えない。 |
| 公開 API | **3/3**。2場所20.912秒、2日付14.503秒、通常予報8.508秒。出典 ID、引用、terminal done 1件、Ultra 確認。個別観測であり速度ベンチマークではない。 |
| 同じスナップショット | 2026-11-23 export: 場所12,106 / 関係43,087 / 行事209 / 地域229。wiki `7fc19c0`、18文書 / 83チャンク。 |

**全体の品質基準は未達です。** 元の実行では政策/関連場所の出典不足と提供者エラーが残っています。`multi_place` の多くも基準場所一つと地域のみで既存経路でした。別の日付10問と公開3件から全般的な品質向上は主張しません。

[Release / verification](docs/features/deep-agents/reviews/2026-12-12-release.md) · [60 questions](docs/features/deep-agents/reviews/2026-12-12-provider-60-before-colon.json) · [Date rerun](docs/features/deep-agents/reviews/2026-12-12-provider-dates-final.json) · [Public API](docs/features/deep-agents/reviews/2026-12-12-production.json) · [Memory](docs/features/deep-agents/reviews/2026-12-12-ci-memory.json)

## 🛠 技術スタック

| 領域 | 現在の構成 |
| :-- | :-- |
| エージェント | Python 3.13、FastAPI、外側の LangGraph + LangChain、**Deep Agents 0.7.46** |
| データ/検索 | 読み取り専用 SQLite、sqlite-vec 正確コサイン検索、固定 SQL、Hanjeok API |
| モデル | NVIDIA `nvidia/nemotron-3-ultra-550b-a55b`: 調査は native tools、最終回答/既存経路は構造化 JSON |
| 埋め込み | NVIDIA `nvidia/nemotron-3.5-embed-1b`、1024次元、HTTP |
| 画面/配備 | Next.js 16、React 19、Tailwind 4、vinext。Cloudflare Pages Free + Render Free |
| 別ツール | Neo4j アダプター、MCP CLI 維持。運用者評価/RAGAS は公開 API 外。Langfuse は任意 |

<br/>

## 🗂 リポジトリの案内

| パス | 内容 |
| :-- | :-- |
| [`bench/src/guide/`](bench/src/guide/) | エージェント本体。スコープの規則、照会、LangGraph のループ、引用ゲート、API、MCP サーバー、評価 |
| [`bench/tests/`](bench/tests/) | 単体・契約・Neo4j 統合テストと、架空の場所で作った合成エクスポート |
| [`bench/Dockerfile.api`](bench/Dockerfile.api) · [`bench/deploy/`](bench/deploy/) | 現在の読み取り専用 SQLite API と運用者用準備・検証ツール。`bench/Dockerfile` は以前の Neo4j 同居構成として保存 |
| [`frontend/`](frontend/) | 四つの画面と、動く構成図でエージェントを紹介するホーム |
| [`specs/002-hanjeok-guide-agent/`](specs/002-hanjeok-guide-agent/) | 仕様、調査した決定、データモデル、契約、タスク |
| [`docs/prd/`](docs/prd/hanjeok-guide-agent.md) | 製品要件(韓国語) |
| [`docs/deploy.md`](docs/deploy.md) | 現在の Render/Cloudflare 手順と以前のデプロイ記録へのリンク |
| [`server/`](server/) | 以前のコース説明サービス(Kotlin、Spring AI)。下記参照 |

### 中心となる考えをコードで読む場所

- [`scope.py`](bench/src/guide/scope.py): モデルを呼ぶ前に質問について決めること
- [`lookups.py`](bench/src/guide/lookups.py): 七つの照会と、それぞれが拒否するもの
- [`agent.py`](bench/src/guide/agent.py): LangGraph のループ、一時停止、予算
- [`deep_research.py`](bench/src/guide/deep_research.py), [`research_budget.py`](bench/src/guide/research_budget.py), [`research_claims.py`](bench/src/guide/research_claims.py) — 調査親子、共通予算、根拠の主張検査
- [`citations.py`](bench/src/guide/citations.py): 引用ゲート
- [`export.py`](bench/src/guide/export.py): マニフェストと一致しないエクスポートを拒否する
- [`forbidden.py`](bench/src/guide/forbidden.py): 規則で数える八つの禁止行動

<br/>

## 🚀 ローカルで動かす

画面だけを起動し、録画済みの応答を再生します。Node 22 と pnpm が必要です。

```bash
cd frontend
pnpm install
pnpm dev          # http://localhost:3000/en/ask
```

現在と同じ SQLite API はリポジトリのルートで起動します。[環境変数例](deployment/guide-free/env.example) をリポジトリ外へコピーし、NVIDIA キーとローカル CORS origin を設定してください。

```bash
docker build -f bench/Dockerfile.api -t hanjeok-guide:api bench
docker run --rm --memory 512m --memory-swap 512m --cpus 1 \
  --env-file /path/outside-repository/guide.env -e GUIDE_STORE=sqlite \
  -p 127.0.0.1:8090:8000 hanjeok-guide:api
```

以前の Neo4j アダプターを合成データで動かす方法も残しています。Python 3.13、uv、Docker が必要です。

```bash
cd bench
docker compose up -d
uv sync
uv run guide refresh --export tests/fixtures/hanjeok-export
GUIDE_LIVE_MODE=replay uv run uvicorn guide.api:app --port 8090   # 回答には NVIDIA_API_KEY が必要

uv run pytest                    # offline tests
uv run guide mcp                 # 同じエージェントを MCP で(stdio)
```

画面をサービスにつなぐには `NEXT_PUBLIC_GUIDE_BASE_URL=http://localhost:8090 pnpm dev` で起動します。

<br/>

## ⚠️ 制限と画像の出典

- 無料インスタンスは休止します。起動時間は再測定していません。提供者エラーと共有キーの制限で失敗する場合があります。
- 2文字の地名は慎重に照合します。曖昧な根拠や文章では回答を保留することがあります。
- 訪問と制限は再起動でリセットされます。長期個人記憶ではなく、現在は1インスタンスです。
- 比較図は既存の葉のキャラクターとロゴを参照した AI 生成画像です。別の SVG 凡例は元のマークを保持。[プロンプトと出典](design/readme-deep-agents/v1/provenance.json)。LangChain: [公式素材](https://www.langchain.com/brand-assets)、他: [Simple Icons](https://simpleicons.org) (CC0)。
- 以前の画像記録: [キャラクター](design/guide-character/v1/provenance.json)、[ホーム](design/home-intro/v1/)、[フロー](design/agent-flow/v1/)。

## 📚 README の履歴

- [Deep Agents 前: SQLite / NVIDIA](docs/archive/guide-before-deep-agents/README.ja.md) — `de4621d` 保存版と[当時の原文](https://github.com/hyunolike/hanjeok-agent/blob/de4621df17029a7aa1d171f712ca3b968108673f/README.ja.md)。
- [Cloud Run / Neo4j 時代](docs/archive/guide-before-sqlite/README.ja.md)。
- [最初の Kotlin / Spring AI コース説明](docs/explainer/README.md)。
- [全コミット](https://github.com/hyunolike/hanjeok-agent/commits/main/README.ja.md)。

<br/>

## 👤 作者

<div align="center">

| <img src="https://github.com/hyunolike.png" width="120" height="120"> |
| :---: |
| [hyunolike](https://github.com/hyunolike) |

</div>

2026 年のオープンソース AI エージェント・フルスタック課程のプロジェクトとして作りました。残りの作業は [issues](https://github.com/hyunolike/hanjeok-agent/issues) で管理しています。

## 📄 ライセンス

[MIT](LICENSE) — © 2026 hyunolike.
