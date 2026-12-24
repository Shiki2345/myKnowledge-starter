---
title: "myKnowledge-starter · Obsidian 原生 + 多 Agent 知识主脑模板"
type: "note"
domain: "tech"
status: "active"
review: "approved"
created: 2026-12-24
updated: 2026-12-24
tags:
  - system/home
summary: "零第三方插件依赖的 Obsidian 1.12+ 原生知识库开箱模板，内置 Johnny.Decimal 两级浅目录、原生 .base 看板与跨设备多 Agent 写入技能"
---

# 🧠 myKnowledge-starter

> **Obsidian 1.12+ 原生 Bases 数据库 + Johnny.Decimal 两级浅目录 + 跨设备多 Agent 自动沉淀技能（Repo-as-a-Bundle）**

一套专为**多项目创作者与开发者**（游戏研发、音乐制作、AI 工程、终身学习）设计的开源个人主脑知识库架构模板。**100% 零第三方社区插件依赖**，纯本地 Markdown + 原生 `.base` 视图，GitHub 网页端与 Obsidian 客户端阅读同样清爽。

---

## ✨ 三合一核心架构理念

本模板融合了社区三大经典知识管理范式的优点：

1. **Johnny.Decimal 两级浅层目录（人类与 GitHub 友好）**
   严格限制目录层级**不超过 2 层**（`00-收集箱` / `10-游戏项目` / `20-音乐知识库` / `30-通用知识` / `90-系统与模板`），彻底告别深层文件夹迷宫，保证在 Obsidian 侧边栏、终端与 GitHub 网页端排序永远一致。
2. **Kepano 双链属性 + Obsidian 1.12 原生 `.base` 视图（零插件数据库）**
   摒弃易碎的重型插件，使用标准化 YAML Frontmatter（含双链属性如 `project: "[[示例自研游戏项目]]"`）驱动 4 套原生 `.base` 动态表格与卡片墙，开箱自带四色关系图谱（Graph View）。
3. **Karpathy「LLM Wiki」增量编译协议 + 随仓便携技能（AI Agent 友好）**
   根目录内置 [AGENTS.md](./AGENTS.md) / [CLAUDE.md](./CLAUDE.md) 契约与 `.agents/skills/knowledge-capture/` 便携技能包。触发写入时强制执行**「先检索查重 → 优先增量更新已有卡片 → 织入双向链接 → YAML 与体积门禁校验 → Git 同步」**，让知识越积越厚而非堆成孤岛。

```mermaid
flowchart LR
    Input["日常研发 / 创作 / 复盘对话"] --> Skill["触发 knowledge-capture 技能"]
    Skill --> Pull["git pull --rebase (多端防冲突)"]
    Pull --> Check{"检索库内已有卡片"}
    Check -->|"已有同主题"| Update["增量更新 + 追加迭代日志"]
    Check -->|"全新明确主题"| Create["按 TPL 模板建卡 + 织入双链"]
    Check -->|"灵感/待核草稿"| Stage["写入 00-收集箱 (review: pending)"]
    Update --> Validate["kb_helper.py validate 校验"]
    Create --> Validate
    Stage --> Validate
    Validate --> Bases["原生 .base 看板自动聚合 + git push"]
```

---

## 🚀 1 分钟快速上手（支持多设备 & 多 Agent）

### 1. 基于模板创建你的私有知识库
点击本仓库右上角的 **`Use this template` → `Create a new repository`**，建议选择 **Private** 创建你自己的私人知识库（如 `myKnowledge`），然后克隆到本地：

```bash
git clone git@github.com:<你的用户名>/myKnowledge.git
cd myKnowledge
```

### 2. 一键挂载跨 Agent 全局写入技能
在克隆下来的仓库根目录执行一次安装脚本（零第三方 Python 依赖，仅需 Python 3）：

- **macOS / Linux / WSL**：
  ```bash
  ./.agents/install-skill.sh
  ```
- **Windows PowerShell**：
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\.agents\install-skill.ps1
  ```

该脚本会自动动态记录当前设备上的知识库路径（**无任何硬编码路径**），并将 `knowledge-capture` 写入技能挂载到本机已安装的 **Antigravity (`~/.gemini/config/skills`)、Claude Code (`~/.claude/skills`)、OpenAI Codex (`~/.codex/skills`)、Hermes (`~/.hermes/skills`) 及通用 `~/.agents/skills`**。

此后，你在**这台设备的任意代码仓库**中工作时，只需对 AI 说：
> *“把这次的踩坑复盘归档进知识库”* / *“把这首歌的制作参数记入音乐库台账”*

Agent 就会自动拉取最新仓库、查重、按模板写入并推送到你的私有 GitHub 仓库！换新电脑时同样只需 `git clone` + 运行一次安装脚本即可无缝接力。

### 3. 用 Obsidian 打开
打开 **Obsidian（建议 v1.12.0 及以上版本）** → `打开本地仓库（Open folder as vault）` → 选择该目录。原生 `Bases`、`Templates`、附件路径与四色关系图谱均已在 `.obsidian/` 中预配置完毕，开箱即用。

---

## 📂 目录结构一览

```text
.
├── AGENTS.md & CLAUDE.md                 # AI 写入契约（目录路由、YAML Schema、防覆盖协议）
├── .obsidian/                            # 开箱即用的原生配置（已通过 .gitignore 屏蔽 workspace*.json 防冲突）
├── .agents/
│   ├── install-skill.sh / .ps1           # 跨平台多 Agent 全局技能一键挂载器
│   └── skills/knowledge-capture/         # 便携写入技能定义与 kb_helper.py 校验同步工具
├── 00-收集箱/                            # 临时闪念与 AI 待审草稿缓冲区 (review: pending)
├── 10-游戏项目/
│   ├── 游戏总控看板.base                  # 原生数据库视图（全览 / 自研项目 / SOP / 拆解卡片墙）
│   ├── 11-自研项目/
│   ├── 12-研发方法论/
│   └── 13-游戏拆解与鉴赏/
├── 20-音乐知识库/
│   ├── 音乐总控看板.base                  # 原生数据库视图（全览 / 曲目台账求和 / 创作SOP / 参考曲库）
│   ├── 21-创作与制作/
│   ├── 22-原创曲目台账/
│   └── 23-鉴赏与参考曲库/
├── 30-通用知识/
│   ├── 通用知识看板.base                  # 原生数据库视图（AI与研发工程 / 语言与课程学习）
│   ├── 31-AI与研发工程/
│   └── 32-语言与课程学习/
└── 90-系统与模板/
    ├── 待审阅与全局近期更新.base          # 全局 AI 草稿审阅池与最近更新监控
    ├── 91-笔记模板/                       # 6 套标准 YAML Frontmatter 模板
    └── 92-轻量附件/                       # 轻量示意图存放区（重型音视频已由 .gitignore 自动拦截）
```

> **定制你自己的领域分区**：如果你不涉及游戏或音乐，只需重命名 `10-xxx` / `20-xxx` 目录，并同步调整对应 `.base` 文件中的 `domain` 过滤值与 `AGENTS.md` 路由表即可。

---

## 📊 示例动态看板（在 Obsidian 中直接交互渲染）

### 1. 待审阅区（`review: pending` / 收集箱）
![[待审阅与全局近期更新.base#待审阅区 (AI草稿与收集箱)]]

### 2. 游戏项目与方法论示例
![[游戏总控看板.base#游戏知识库全览]]

### 3. 音乐创作与曲目台账示例
![[音乐总控看板.base#音乐知识库全览]]

### 4. 通用技术与学习示例
![[通用知识看板.base#通用知识全览]]

---

## 📄 开源协议
基于 [MIT License](./LICENSE) 开源，欢迎 Fork 与自由改造。
