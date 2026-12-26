# AGENTS.md — 个人主脑知识库写入与维护契约

本仓库是基于 **Obsidian 1.12+ 原生格式（Markdown + Properties + `.base` 数据库视图）** 构建的个人主脑知识库。

任何 AI Agent（Antigravity、Claude Code、OpenAI Codex、Cursor、Hermes）或内置技能 `knowledge-capture` 在读取、写入、更新本库时，**必须严格遵守本契约**。

---

## 1. 核心设计原则与防膨胀边界

1. **与业务代码仓「总控提取 + 链接溯源」，拒绝双份搬运**：
   - 业务源码、构建脚本与大型二进制工程素材保留在各自的独立代码仓库中。
   - 知识库专注沉淀：**项目总控指标、跨项目可复用 SOP 方法论、作品/曲目元数据台账、竞品拆解与阶段复盘**，并通过 `repo_url` / `local_path` 关联原工程。
2. **多媒体零膨胀红线**：
   - **严禁**往仓库内写入 `.wav`、`.mp3`、`.flac`、`.mp4`、`.zip` 等重型二进制文件或 `> 2 MB` 的单文件（已由 `.gitignore` 与 `mykb validate` 双重拦截）。
   - 轻量架构截图统一放入 `90-系统与模板/92-轻量附件/`；大型音视频资产一律通过在线链接或外部路径引用。

---

## 2. 目录路由表（Johnny.Decimal 严格两级浅目录）

> **铁律**：文件夹深度**绝对不超过 2 层**（禁止在二级目录下再建子文件夹），细分维度一律通过 YAML Frontmatter 属性与 `.base` 视图表达。

| 目标路径 | `domain` | `type` | 适用内容 |
| :--- | :--- | :--- | :--- |
| `00-收集箱/` | `inbox` / 对应领域 | `inbox` | 碎片灵感、归类尚不确定的记录、或 AI 提炼后需人工二次确认的草稿（`review: "pending"`） |
| `10-游戏项目/11-自研项目/` | `game` | `project` | 自研游戏项目总控卡（定位、核心指标、架构概览、里程碑） |
| `10-游戏项目/12-研发方法论/` | `game` | `playbook` | 跨项目可复用的游戏研发/商业化/资产管线/合规 SOP |
| `10-游戏项目/13-游戏拆解与鉴赏/` | `game` | `game-review` | 竞品核心机制拉片、关卡/数值拆解、游玩测评笔记 |
| `20-音乐知识库/21-创作与制作/` | `music` | `playbook` / `project` | 音乐企划总控、Prompt/编曲配方、模型盲测结论、混音母带 SOP |
| `20-音乐知识库/22-原创曲目台账/` | `music` | `music-track` | 原创单曲档案或曲库总表（工具/模型、发行状态、播放与听感复盘） |
| `20-音乐知识库/23-鉴赏与参考曲库/` | `music` | `music-ref` | 标杆 Reference 单曲/专辑质感拆解、配乐 BGM 参考索引 |
| `30-AI与技术基建/31-Agent架构与工具链/` | `tech` | `playbook` / `note` | 单/多 Agent 架构、AI SDLC、插件与 Skill 定制、开发工具竞品横评 |
| `30-AI与技术基建/32-AIGC视觉与生图/` | `tech` | `playbook` / `note` | 视觉风格拆解、去 AI 味生图 Prompt 词典、多模型实测对比 |
| `30-AI与技术基建/33-云基建与账号运维/` | `tech` | `playbook` / `note` | 云服务器与 CI/CD 架构、工具订阅运维 SOP、知识库架构分工 |
| `40-求职成长与学习/41-AI产品求职与商业探索/` | `career` | `project` / `playbook` / `note` | 求职总控、作品集包装、面试故事卡、Offer 算账模型、副业点子验证 |
| `40-求职成长与学习/42-语言与课程备考/` | `learning` | `project` / `note` | 语言备考、专业课程学习计划与阶段复盘索引 |
| `90-系统与模板/91-笔记模板/` | — | `template` | 标准笔记模板（以 `TPL-` 开头，所有 `.base` 看板均已排除此目录） |
| `90-系统与模板/92-轻量附件/` | — | — | 轻量级 PNG/JPG/WebP 配图（单张建议 `< 500 KB`） |

---

## 3. 统一 YAML Frontmatter 属性规范（Kepano 双链属性范式）

每篇正式 Markdown 笔记顶部**必须**包含以下必填字段：

```yaml
---
title: "笔记清晰标题"
type: "project"            # 枚举: project | playbook | game-review | music-track | music-ref | note | inbox
domain: "game"             # 枚举: game | music | tech | career | learning | inbox
status: "active"           # 枚举: active | verified | published | testing | rejected | paused | archived
review: "approved"         # 枚举: approved (已核准正式内容) | pending (AI草拟待人工审阅)
created: 2026-12-24        # YYYY-MM-DD
updated: 2026-12-24        # YYYY-MM-DD
tags:
  - game/project
summary: "一句话核心结论摘要（将在 .base 数据库看板中直接作为摘要列展示）"
---
```

### 关键语法约束与领域扩展字段
- **检索别名（强烈推荐，共享 `mykb` 标题最高权重 `+12` 与 Obsidian `Cmd+O` / 双链弹窗联想）**：
  - `aliases:` 多行列表（可填写旧标题、英文缩写、工具名或高频子主题检索词）
- **双链属性必须加双引号**：如 `project: "[[示例自研游戏项目]]"`（严禁裸写 `project: [[...]]`，否则 YAML 会解析为嵌套数组导致属性损坏）。
- **Markdown 表格内双链别名必须转义竖线**：如 `[[笔记名\|显示别名]]`。
- **常用领域扩展字段**：
  - 工程溯源：`repo_url`、`local_path`
  - 游戏领域：`platform`、`engine`、`monetization`、`rating`（1–10 分）
  - 音乐领域：`track_id`、`genre`、`persona`、`ai_model`、`plays`（数字）、`paid_index`（数字）、`rating`（1–10 分）

---

## 4. AI 技能双向读写协议（`mykb` 全局 CLI + Karpathy LLM Wiki 模式）

本库在 `.agents/` 内置零依赖 CLI `mykb`（短别名 `kb`）：

1. **空白新会话读取上下文**：
   - 运行 `mykb index` 获取全库两级目录与一句话摘要地图，或运行 `mykb context "<关键词>"` 一键打包最相关笔记全文与双向链接邻居（后台每 5 分钟自动非阻塞静默拉取远端更新）。
2. **写入前同步与查重**：
   - 执行 `mykb pull` 拉取远端多设备更新，再执行 `mykb search "<关键词>"` 检查是否已有同主题卡片。
3. **三选一写入模式**：
   - **增量更新（`Update`，最高优先级）**：已有同一项目/SOP/曲目卡片时直接在原笔记补充、更新 `updated` 日期并追加 `## 迭代日志`，拒绝制造碎片孤岛。
   - **结构化新建（`Create`）**：全新明确主题可用 `mykb new --type <类型> --title "<标题>"` 按 `90-系统与模板/91-笔记模板/TPL-*.md` 创建，并织入至少 1–2 个相关笔记的 `[[双链]]`。
   - **收集箱暂存（`Stage`）**：临时灵感或未经确认的草稿可用 `mykb inbox "<内容>"` 写入 `00-收集箱/`（`review: "pending"`）。
4. **强制校验与同步**：执行 `mykb validate` 全绿后，使用 `mykb sync -m "docs(<domain>): ..."` 提交同步。
