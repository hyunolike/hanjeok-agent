<div align="center">

<a href="https://agent.hanjeok.com"><img src="docs/media/hanjeok-guide.jpg" alt="Hanjeok Agent — 一只手持卡片的绿色叶子角色,下方是名称和地址 agent.hanjeok.com" width="820"></a>

# Hanjeok Agent

**问哪里拥挤,也看到答案从何而来。**

旅行服务 [Hanjeok(韩寂)](https://hanjeok.com) 的导览智能体。它把查询的每一步展示在屏幕上,<br/>
并且只引用为这个问题实际取到的内容来回答。

[English](./README.md) · [한국어](./README.ko.md) · [日本語](./README.ja.md) · **中文**

[![演示](https://img.shields.io/badge/演示-agent.hanjeok.com-172033?style=for-the-badge&logo=googlechrome&logoColor=white)](https://agent.hanjeok.com/en/ask)

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Deep Agents](https://img.shields.io/badge/Deep_Agents-0.7.46-161F34)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langchain&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![Render](https://img.shields.io/badge/Render_Free-000000?logo=render&logoColor=white)
![Cloudflare Pages](https://img.shields.io/badge/Cloudflare_Pages-F38020?logo=cloudflarepages&logoColor=white)

<sub>这是旧部署录制的20秒演示。当前架构与验证结果见下文。</sub>

</div>

<br/>

<div align="center">

<a href="docs/media/hanjeok-guide.mp4"><img src="docs/media/hanjeok-guide.gif" alt="在线上站点提出一个问题。步骤逐个出现,随后是带引用标签的回答、按排名排列的替代地点路径,以及评估表格。" width="760"></a>

<sub>20 秒,录自运行在真实 Hanjeok 数据上的线上站点。<b><a href="docs/media/hanjeok-guide.mp4">带声音观看 →</a></b></sub>

</div>

<br/>

## 🆕 v1.1.0 有什么变化

**LangGraph 继续控制整体流程，Deep Agents 负责比较问题的有限调查。** 已解析的不同地点至少2个，或不同日期至少2个时使用新路径。其他问题继续使用现有查询循环。

<p align="center"><img src="docs/images/guide/deep-agents-evolution.png" alt="可爱的3D叶子角色对比导入前后。LangGraph 内新增 Deep Agents 调查父代理与可选子代理，SQLite、NVIDIA、证据验证和 SSE 保持共用。" width="1000"></p>

<p align="center"><img src="docs/images/guide/tech-logos.svg" alt="Deep Agents, LangGraph, FastAPI, NVIDIA, SQLite, Python, Next.js" width="1000"></p>

| 部分 | 之前 | 现在 |
| :-- | :-- | :-- |
| 调查 | 一个查询循环 | 比较问题使用 Deep Agents 父代理、可选计划和最多一次子代理委派 |
| 普通问题 | 现有循环 | 同一路径 |
| 证据和回答 | 已验证查询、引用/日期/排名检查、一次修复、SSE | 保留外层 LangGraph 检查。子代理文字不能作为引用证据 |
| 数据和模型 | SQLite + NVIDIA + Hanjeok API | 同样的服务 |
| 限制 | 60秒、3次查询、一次修复 | 父子共享，不按代理增加预算 |

[更新前 README](docs/archive/guide-before-deep-agents/README.zh.md) · [设计](docs/features/deep-agents/design.md) · [v1.1.0](https://github.com/hyunolike/hanjeok-agent/releases/tag/v1.1.0)

<br/>

## 🧭 它回答什么问题

"这周六不去景福宫,有没有安静一点的地方?"

搜索框答不了这个问题。它需要连续做三件事:找到地点,查看那一天的拥挤预报,再取得服务为该地点排出的替代地点。答案回来之后,还会剩下一个问题:**这是谁说的?**

| 架在数据库上的聊天框 | Hanjeok Agent |
| :-- | :-- |
| 模型写出答案,用户只能相信 | 走过的每一步都在屏幕上,并写明每一步取到了什么 |
| 模型挑选听起来不错的 | 排名由服务决定,模型既不重排也不挑选 |
| 流畅的答案可能毫无依据 | 只能引用本次问题取到的内容,否则不显示答案 |
| "没有数据"悄悄变成"大概没问题" | 没有预报的地点如实说不知道,绝不说它清静 |

<br/>

## ✨ 可以做什么

<table>
  <tr>
    <td width="52%" valign="top"><img src="docs/images/guide/screens/steps.png" alt="正在处理问题的提问界面:读取问题、查找地点两个步骤已完成。"></td>
    <td valign="top">

### 提问,并看它如何查找

- 带上地点和日期,用平常的话来问。
- 问题**先按规则**读取:是哪个地点、哪一天、是不是它能回答的问题。这一步不调用模型。
- 每完成一次查询就出现一个步骤。被拒绝的查询也会显示,并附上原因。

</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/guide/screens/answer.png" alt="一张回答卡片,带有一个标着 Hanjeok record 的引用标签。"></td>
    <td valign="top">

### 得到可以核对的答案

- 引用分两种:事实由 **Hanjeok 记录**支撑,服务为何这样看待该事实由**政策文档**支撑。
- 答案在显示前要经过检查。引用了本次问题没有取到的内容就无法通过;允许重写一次,仍不通过则什么都不显示。
- 票价、营业时间、"帮我改一下排名"这类请求会被拒绝,并告诉你可以改问什么。

</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/guide/screens/path.png" alt="路径视图:最上方是景福宫,下面是带排名编号的替代地点,右侧是地区,左侧是政策文档。"></td>
    <td valign="top">

### 查看答案走过的路径

- 以图和列表展示答案涉及的地点、关联和文档。
- 替代地点**按 Hanjeok 给出的排名**排列,界面不会重新排序。
- 只画取到的内容,不会为了让图更饱满而添加。

</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/guide/screens/eval.png" alt="评估页面:分数表中未能评分的单元格写着 Not scored 及原因。"></td>
    <td valign="top">

### 读懂它答得怎么样

- 同一批问题用两种检索方式作答:**仅文本相似度**,以及**再沿关联链接走一步**。
- 每个分数都标明是由多少道题算出的。
- 算不出的分数写作**"Not scored"**并说明原因,绝不写成 0。

</td>
  </tr>
</table>

也可以不提问,直接[浏览某个地点的相邻地点](https://agent.hanjeok.com/en/graph?place=10000028)。

<br/>

## ⚙️ 一个问题的处理流程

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

模型从7种固定且验证输入的查询中选择。不能生成查询语句、修改服务排名或猜测未解析的地点 ID。只有本次问题实际获取的资料才能支持回答。引用验证通过后一次性发送答案，最多修复一次。

**调查、子代理和最终回答/修复的共享预算：** 60秒、包括失败/拒绝在内的3次查询尝试、8次工具调用、6次逻辑模型调用（为最终回答/修复保留2次）、包括嵌入在内的12次实际提供者请求，以及一次子代理委派。todo 限16 KiB，保留状态总计128 KiB。无法访问主机文件、shell、任意 URL，也不允许子代理再次委派。

HTTP 默认 `GUIDE_RESEARCH_RUNTIME=deepagents`。改为 `langgraph` 后，后续请求使用原执行器。失败时不会自动换执行器重跑。直接 Agent / 评估调用若未明确配置，默认仍是原路径。

## 🏗 系统与部署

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

数据后端、提供者和公开页面均未变更。镜像携带经过验证的只读 SQLite 快照，日期预测与替代地点来自 Hanjeok 只读 API。检查点存于 `/tmp` 的独立 SQLite，访问状态和限额存在内存中。公开进程使用一个 worker，同时处理一个问题。

**2026-12-12 上线：** [API](https://hanjeok-guide.onrender.com/guide/ready) 使用 Render Free（512 MiB），版本 `v1.1.0` / `e4e358d`。发布流程更新了 `production`；未观察到 Render 自动部署启动后，使用现有 CLI 部署了已验证 SHA。[页面](https://agent.hanjeok.com/zh/ask) 仍在 Cloudflare Pages Free。已检查公开 API/SSE 与 CORS，本次未重新运行浏览器 UI 测试。

[Deployment](docs/deploy.md) · [512 MiB / snapshot](deployment/guide-free/README.md) · [SQLite implementation](bench/src/guide/sqlite_store.py)

## 📊 验证结果与剩余质量问题

截至2026-12-12。以下是独立检查，不合并评分。

| 检查 | 结果 |
| :-- | :-- |
| 离线 / CI | 后端592项通过，排除43项集成/真实提供者检查；4项 CI 工作通过。 |
| 512 MiB 验收 | native amd64、零 swap、50次普通问题和合成 SDK 父子运行，内核峰值203.19 MiB，无 OOM。使用模拟提供者与独立数据 fixture，并非 Render 内存或并发测量。 |
| 最初真实提供者60题 | 回答37、拒绝12、失败11。预期来源/无警告严格成功 **37/60**，含10个预期范围外拒绝。仅10个日期比较题选择 SDK 调查。 |
| 引用检查修复后的独立日期重跑 | **10/10** 引用两个预期日期来源且无警告；最慢54.971秒。不替代最初60题结果。 |
| 部署后公开 API | **3/3**：两个地点20.912秒、两个日期14.503秒、普通预测8.508秒。检查来源 ID、引用、一个 terminal done 和 Ultra 模型。仅为单次观察，不是延迟基准。 |
| 相同快照 | 2026-11-23 export：地点12,106 / 关系43,087 / 活动209 / 地区229；wiki `7fc19c0`，18文档 / 83块。 |

**整体质量标准尚未通过。** 最初运行仍有政策/相关地点的预期来源缺失和提供者错误。多数 `multi_place` 题只提到一个基准地点加地区，走的是原路径。独立日期重跑与公开3题不能证明整体质量提高。

[Release / verification](docs/features/deep-agents/reviews/2026-12-12-release.md) · [60 questions](docs/features/deep-agents/reviews/2026-12-12-provider-60-before-colon.json) · [Date rerun](docs/features/deep-agents/reviews/2026-12-12-provider-dates-final.json) · [Public API](docs/features/deep-agents/reviews/2026-12-12-production.json) · [Memory](docs/features/deep-agents/reviews/2026-12-12-ci-memory.json)

## 🛠 技术栈

| 领域 | 当前配置 |
| :-- | :-- |
| 代理 | Python 3.13、FastAPI、外层 LangGraph + LangChain、**Deep Agents 0.7.46** |
| 数据/搜索 | 只读 SQLite、sqlite-vec 精确余弦搜索、固定 SQL、Hanjeok API |
| 模型 | NVIDIA `nvidia/nemotron-3-ultra-550b-a55b`：调查使用 native tools，最终回答/原路径使用结构化 JSON |
| 嵌入 | NVIDIA `nvidia/nemotron-3.5-embed-1b`、1024维、HTTP |
| 页面/部署 | Next.js 16、React 19、Tailwind 4、vinext；Cloudflare Pages Free + Render Free |
| 其他工具 | 保留 Neo4j 适配器和 MCP CLI；运维评估/RAGAS 在公开 API 外；可选 Langfuse |

<br/>

## 🗂 仓库导览

| 路径 | 内容 |
| :-- | :-- |
| [`bench/src/guide/`](bench/src/guide/) | 智能体本体:范围规则、查询、LangGraph 循环、引用关卡、API、MCP 服务器、评估 |
| [`bench/tests/`](bench/tests/) | 单元、契约与 Neo4j 集成测试,以及用虚构地点制作的合成导出文件 |
| [`bench/Dockerfile.api`](bench/Dockerfile.api) · [`bench/deploy/`](bench/deploy/) | 当前只读 SQLite API 镜像及数据准备/验证工具；`bench/Dockerfile` 保留旧 Neo4j 同容器配置 |
| [`frontend/`](frontend/) | 四个界面,以及用动态架构图介绍代理的首页 |
| [`specs/002-hanjeok-guide-agent/`](specs/002-hanjeok-guide-agent/) | 规格、调研决策、数据模型、契约、任务 |
| [`docs/prd/`](docs/prd/hanjeok-guide-agent.md) | 产品需求(韩语) |
| [`docs/deploy.md`](docs/deploy.md) | 当前 Render/Cloudflare 部署及旧部署记录链接 |
| [`server/`](server/) | 早先的行程解说服务(Kotlin、Spring AI),见下文 |

### 在代码中阅读核心思路

- [`scope.py`](bench/src/guide/scope.py):调用模型之前对问题所做的判断
- [`lookups.py`](bench/src/guide/lookups.py):七种查询及各自拒绝的情况
- [`agent.py`](bench/src/guide/agent.py):LangGraph 循环、暂停、预算
- [`deep_research.py`](bench/src/guide/deep_research.py), [`research_budget.py`](bench/src/guide/research_budget.py), [`research_claims.py`](bench/src/guide/research_claims.py) — 调查父子、共享预算、证据声明检查
- [`citations.py`](bench/src/guide/citations.py):引用关卡
- [`export.py`](bench/src/guide/export.py):拒绝与清单不符的导出文件
- [`forbidden.py`](bench/src/guide/forbidden.py):按规则统计的八种禁止行为

<br/>

## 🚀 在本地运行

只启动界面,回放预先录制的响应。需要 Node 22 和 pnpm。

```bash
cd frontend
pnpm install
pnpm dev          # http://localhost:3000/en/ask
```

从仓库根目录运行当前 SQLite API。先将[环境变量示例](deployment/guide-free/env.example)复制到仓库之外，并配置 NVIDIA 密钥及本地 CORS origin。

```bash
docker build -f bench/Dockerfile.api -t hanjeok-guide:api bench
docker run --rm --memory 512m --memory-swap 512m --cpus 1 \
  --env-file /path/outside-repository/guide.env -e GUIDE_STORE=sqlite \
  -p 127.0.0.1:8090:8000 hanjeok-guide:api
```

也保留了用合成数据运行旧 Neo4j 适配器的方法，需要 Python 3.13、uv 和 Docker。

```bash
cd bench
docker compose up -d
uv sync
uv run guide refresh --export tests/fixtures/hanjeok-export
GUIDE_LIVE_MODE=replay uv run uvicorn guide.api:app --port 8090   # 回答需要 NVIDIA_API_KEY

uv run pytest                    # offline tests
uv run guide mcp                 # 以 MCP 方式提供同一个智能体(stdio)
```

要让界面连接服务,请用 `NEXT_PUBLIC_GUIDE_BASE_URL=http://localhost:8090 pnpm dev` 启动。

<br/>

## ⚠️ 已知限制与图片来源

- 免费实例会休眠；本次未重新测量冷启动。提供者错误和共享密钥限额仍可能导致失败。
- 两字地名采用保守匹配。证据或文字不明确时可能暂不回答。
- 访问状态和限额随进程重启重置，不是长期个人记忆。目前使用单实例。
- 比较图由现有叶子角色与标志参考通过 AI 生成；独立 SVG 图例保留原标志。[提示词和来源](design/readme-deep-agents/v1/provenance.json)。LangChain：[官方品牌素材](https://www.langchain.com/brand-assets)；其他：[Simple Icons](https://simpleicons.org) (CC0)。
- 旧图片记录：[角色](design/guide-character/v1/provenance.json)、[首页](design/home-intro/v1/)、[流程](design/agent-flow/v1/)。

## 📚 README 历史

- [Deep Agents 之前：SQLite / NVIDIA](docs/archive/guide-before-deep-agents/README.zh.md) — `de4621d` 存档与[当时原文](https://github.com/hyunolike/hanjeok-agent/blob/de4621df17029a7aa1d171f712ca3b968108673f/README.zh.md)。
- [更早的 Cloud Run / Neo4j 架构](docs/archive/guide-before-sqlite/README.zh.md)。
- [最初 Kotlin / Spring AI 行程解说](docs/explainer/README.md)。
- [所有 README 提交](https://github.com/hyunolike/hanjeok-agent/commits/main/README.zh.md)。

<br/>

## 👤 作者

<div align="center">

| <img src="https://github.com/hyunolike.png" width="120" height="120"> |
| :---: |
| [hyunolike](https://github.com/hyunolike) |

</div>

本项目是 2026 年开源 AI 智能体全栈课程的项目作品。后续事项在 [issues](https://github.com/hyunolike/hanjeok-agent/issues) 中跟踪。

## 📄 许可证

[MIT](LICENSE) — © 2026 hyunolike.
