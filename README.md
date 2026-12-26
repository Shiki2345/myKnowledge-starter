---
title: "myKnowledge-starter · Obsidian 原生 + mykb CLI + 多 Agent 知识主脑模板"
type: "note"
domain: "tech"
status: "active"
review: "approved"
created: 2026-12-24
updated: 2026-12-26
tags:
  - system/home
summary: "零第三方依赖的 Obsidian 1.12+ 原生知识库开箱模板，内置 mykb/kb 全局 CLI、原生 .base 看板与空白新会话自动上下文召回引擎"
---

# 🧠 myKnowledge-starter

> **Obsidian 1.12+ 原生 Bases 数据库 + 零依赖 `mykb` 全局 CLI + 跨电脑空白新会话自动上下文召回与增量沉淀引擎**

一套专为**多项目创作者与开发者**（游戏研发、音乐制作、AI 工程、终身学习）设计的开源个人主脑知识库架构模板。**100% 零第三方 Obsidian 插件依赖、100% 零第三方 Python `pip` 依赖**，随仓库自带跨平台 CLI 与多 Agent 自动触发规则。

---

## ✨ 四大核心架构亮点

1. **Johnny.Decimal 两级浅层目录（人类与 GitHub 友好）**
   严格限制目录层级**不超过 2 层**（`00-收集箱` / `10-游戏项目` / `20-音乐知识库` / `30-AI与技术基建` / `40-求职成长与学习` / `90-系统与模板`），彻底告别深层文件夹迷宫，Obsidian 侧边栏与 GitHub 网页端排序永远一致。
2. **Kepano 双链属性 + `aliases` 高权重别名 + Obsidian 1.12 原生 `.base` 视图（零插件数据库）**
   使用标准化 YAML Frontmatter（含双链属性如 `project: "[[示例自研游戏项目]]"` 与多别名 `aliases`）驱动 5 套原生 `.base` 动态表格与卡片墙，开箱预置五色关系图谱（Graph View）。
3. **随仓内置零依赖 `mykb`（别名 `kb`）全局知识库 CLI**
   纯 Python 3 标准库实现，支持毫秒级后台异步静默 `git pull`、全景摘要输出（`mykb index`）、支持 `title` + `aliases` 最高权重（`+12`）与双向链接图谱的上下文打包（`mykb context`）、终端 1 秒记闪念（`mykb inbox`）、唤起桌面 Obsidian（`mykb open`）与跨电脑体检（`mykb doctor`）。
4. **空白新会话「零上下文自动触发」+ Karpathy「LLM Wiki」增量写入**
   一键安装脚本自动向本机 **Antigravity、Claude Code、OpenAI Codex、Hermes** 挂载双向技能并注入 10 行轻量全局指针：
   - **读（零上下文自动召回）**：在任意目录开启空白新对话聊到相关业务领域时，AI 自动先调 `mykb index` / `mykb context` 载入历史背景，无需每次手动粘贴；
   - **写（增量演进防孤岛）**：遵循 [AGENTS.md](./AGENTS.md) 契约，强制执行**「先查重 → 优先增量更新已有卡片 → 织入双链 → YAML 与 2MB 体积门禁校验 → Git 同步」**。

```mermaid
sequenceDiagram
    participant U as 👤 任意电脑 / 空白新会话
    participant A as 🤖 AI Agent (全局10行指针 + 双向技能)
    participant CLI as ⚡ mykb CLI (零依赖 + 异步静默 git pull)
    participant V as 🧠 Obsidian Vault <-> GitHub

    U->>A: 新窗口直接提问 (无需手动喂背景)
    A->>CLI: 自动触发 mykb index 或 mykb context "<关键词>"
    CLI->>V: 后台非阻塞拉取其他电脑最新提交 + 检索本地图谱
    V-->>A: 返回匹配笔记全文 + 反向双链邻居摘要
    A-->>U: 基于真实历史经验作答
    U->>A: "把这次新结论归档进知识库"
    A->>CLI: mykb search 查重 -> 增量更新/建卡 -> mykb sync 校验推送
```

---

## 🚀 跨电脑 1 分钟快速上手（macOS / Linux / WSL / Windows）

### Step 1：创建并克隆你的私有知识库
1. 点击本仓库右上角 **`Use this template` → `Create a new repository`**，建议设为 **Private（私有仓库）** 以保护个人项目数据。
2. 在任意新电脑上完成一次 GitHub 认证（桌面推荐 `gh auth login`，服务器配置 SSH Key），然后克隆仓库：
   ```bash
   gh auth login
   git clone git@github.com:<你的用户名>/<你的私有知识库名>.git
   cd <你的私有知识库名>
   ```

### Step 2：运行一次跨平台安装器（挂载 `mykb` CLI + 全 Agent 自动触发）
- **macOS / Linux / WSL**：
  ```bash
  ./.agents/install-skill.sh
  ```
- **Windows PowerShell**：
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\.agents\install-skill.ps1
  ```
> 注：若你只想挂载 CLI 与技能、不想向全局 `CLAUDE.md` / `AGENTS.md` 注入 10 行自动触发指针，可加参数 `--no-global-rules`（Windows 为 `-NoGlobalRules`）。

### Step 3：用 Obsidian 打开
打开 **Obsidian（v1.12.0+）** → `打开本地仓库（Open folder as vault）` → 选择该目录即可交互浏览全部 `.base` 看板与四色关系图谱（或直接在终端敲 `mykb open` 一键唤起）。

---

## 🛠️ `mykb`（短别名 `kb`）CLI 命令速查

| 命令 | 用途说明 |
| :--- | :--- |
| `mykb doctor` | **跨电脑体检**：检查 Python、`PATH`、Git 身份、GitHub 登录连通性、各 Agent 挂载状态与全库 Schema |
| `mykb index [--domain ...]` | **全景摘要地图**：1 秒输出全库两级目录与每篇卡片的一句话 `summary`（仅 ~1k Tokens，AI 首选入口） |
| `mykb context <关键词...> [--max 3]` | **打包喂上下文**：按相关性权重输出 Top N 篇全文 + 正反向 `[[双链]]` 邻居摘要 |
| `mykb read <笔记名或别名片段>` | **免路径模糊读取**：支持标题与 YAML `aliases` 别名直达（如 `mykb read 示例单曲`），输出全文与反向双链 |
| `mykb search <关键词> [--tag ...]` | 全库标题、YAML 属性与正文行号片段搜索 |
| `mykb inbox "<内容>" [--sync]` | 终端 1 秒将灵感写入 `00-收集箱/YYYY-MM-DD-xxx.md`（可带 `--sync` 直接推上 GitHub） |
| `mykb new --type <类型> --title "<标题>"` | 基于 `91-笔记模板/` 生成带合法 YAML 头的新笔记，防止漏字段 |
| `mykb pending` / `mykb info` | 查看收集箱与 `review: pending` 待审草稿 / 查看全库统计与 Git 状态 |
| `mykb open [笔记名片段]` | 通过 `obsidian://open` 协议一键唤起桌面 Obsidian 跳转到目标卡片 |
| `mykb validate` / `mykb pull` / `mykb sync -m "..."` | 全库 YAML 双链引号 + 目录层级 + 2MB 体积门禁校验，以及多端 `pull --rebase` 同步推送 |

---

## 📂 目录结构一览

```text
.
├── AGENTS.md & CLAUDE.md                 # AI 读写契约（目录路由、YAML Schema、防覆盖协议）
├── .obsidian/                            # 开箱即用原生配置（已通过 .gitignore 屏蔽 workspace*.json 防冲突）
├── .agents/
│   ├── install-skill.sh / .ps1           # 跨平台 CLI + 多 Agent 技能 + 全局自动触发指针一键安装器
│   └── skills/knowledge-capture/         # 双向读写技能定义与零依赖 mykb.py 核心脚本
├── 00-收集箱/                            # 临时闪念与 AI 待审草稿缓冲区 (review: pending)
├── 10-游戏项目/                          # 含 游戏总控看板.base + 11自研 / 12方法论 / 13拆解
├── 20-音乐知识库/                        # 含 音乐总控看板.base + 21创作 / 22曲目台账 / 23参考曲库
├── 30-AI与技术基建/                      # 含 AI与技术基建看板.base + 31Agent与工具链 / 32AIGC视觉 / 33云基建与运维
├── 40-求职成长与学习/                    # 含 求职成长与学习看板.base + 41求职与商业探索 / 42语言与课程备考
└── 90-系统与模板/                        # 含 待审阅与全局近期更新.base + 91笔记模板(6套) + 92轻量附件
```

---

## 📊 示例动态看板（在 Obsidian 中直接交互渲染）

### 1. 待审阅区（`review: pending` / 收集箱）
![[待审阅与全局近期更新.base#待审阅区 (AI草稿与收集箱)]]

### 2. 游戏项目与方法论示例
![[游戏总控看板.base#游戏知识库全览]]

### 3. 音乐创作与曲目台账示例
![[音乐总控看板.base#音乐知识库全览]]

### 4. AI 与技术基建示例
![[AI与技术基建看板.base#AI与技术基建全览]]

### 5. 求职成长与学习示例
![[求职成长与学习看板.base#求职成长与学习全览]]

---

## 📄 开源协议
基于 [MIT License](./LICENSE) 开源，欢迎点右上角 **`Use this template`** 或 Fork 自由定制你自己的领域分区！
