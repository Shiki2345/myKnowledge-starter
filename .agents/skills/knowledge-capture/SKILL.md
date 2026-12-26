---
name: knowledge-capture
description: >-
  个人主脑知识库（Obsidian + GitHub）双向自动上下文召回与增量归档技能（基于全局 CLI `mykb` / `kb`）。【何时必须触发】1. 新会话读取上下文：当当前会话缺少背景信息，或话题涉及用户的游戏研发项目（小游戏、IAA变现、AI音画管线、软著备案、Godot）、音乐创作与发行（AI生曲、听众画像、Prompt配方、单曲台账、BGM参考）、云服务器基建、语言/课程学习计划，或提到「查知识库」「结合我之前的项目/经验」时，立即运行 `mykb index` 或 `mykb context "<关键词>"` 召回知识库上下文；2. 写入沉淀知识：当用户提到「写入/记入/归档到知识库」「沉淀SOP」「收录单曲/游戏拆解」或要求把对话结论存入 Obsidian 时，先查重增量更新再执行 `mykb sync` 同步远端。
---

# Knowledge Base CLI (`mykb`) — 零上下文自动召回与增量写入技能

本技能随知识库仓库（`.agents/skills/knowledge-capture/`）便携分发，配套零依赖全局 CLI **`mykb`**（短别名 `kb`，源码位于 [mykb.py](./scripts/mykb.py)），支持在**任意电脑、任意目录、零上下文空白新会话**中双向读写个人主脑知识库。

> 若当前终端尚未将 `mykb` 加入 `PATH`，可直接调用 `python3 "<本技能目录>/scripts/mykb.py" <子命令>`。

---

## 场景 A：空白新会话读取知识库作为上下文（只读召回流）

当新会话涉及用户的研发/创作/基建/学习领域但缺少背景上下文时，**严禁凭空猜测**，按两阶段渐进式召回（CLI 会在后台自动静默执行带超时保护的 `git pull` 拉取其他电脑最新提交）：

1. **看全景地图（或一键打包上下文）**：
   ```bash
   # 方式 1：不知道具体文件名时，1 秒获取全库两级目录 + 所有卡片的一句话摘要（仅 ~1k Tokens）
   mykb index

   # 方式 2：已知讨论主题时，一键打包最相关的 Top 3 篇笔记全文 + 双向链接邻居摘要
   mykb context "<关键词1>" "<关键词2>" --max 3
   ```
2. **按需精读单篇卡片（含反向双链）**：
   ```bash
   mykb read "<笔记名或关键词片段>"
   ```

---

## 场景 B：将新经验、项目进展或灵感写入知识库（增量沉淀流）

### Step 1：先同步并检索查重（拒绝制造碎片孤岛）
```bash
mykb pull
mykb search "<项目名/曲名/SOP关键词>"
```
首次在当前会话执行写入时，用 `read_file` 阅读知识库根目录下的 `AGENTS.md`（可通过 `mykb info` 查看 `Vault Root` 路径），确认字段枚举与两级目录路由表。

### Step 2：三选一写入模式
1. **增量演进更新（`Update`，最高优先级）**：若库内已有同一项目、同一 SOP 或同一单曲卡片，**直接编辑原文件**补充新结论/新数据，更新顶部 `updated: YYYY-MM-DD`，并在文末 `## 迭代日志` 追加变更说明（保留用户原有判断）。
2. **结构化新建（`Create`）**：确属全新独立主题且分类明确时，优先用 CLI 从标准模板生成骨架，再编辑正文并织入至少 1–2 个 `[[双链]]`：
   ```bash
   mykb new --type <project|playbook|game-review|music-track|music-ref|note> --title "<标题>" --domain <game|music|tech|career|learning>
   ```
3. **收集箱速记暂存（`Stage`）**：碎片闪念或待人工二次核对的草稿，一键写入 `00-收集箱/`（自动设 `review: "pending"`）：
   ```bash
   mykb inbox "<速记正文>" --title "<简短标题>" --sync
   ```

### Step 3：遵守 Obsidian Properties 硬规范
- **YAML 双链必加英文双引号**：如 `project: "[[项目名称]]"`。
- **Markdown 表格内双链别名必转义竖线**：如 `[[笔记名\|显示名]]`。
- **零重型二进制膨胀**：严禁拷入 `> 2 MB` 的音频/视频/压缩包（改用 `repo_url`、在线链接或外部路径引用）。

### Step 4：强制语法校验与 Git 同步
```bash
mykb validate
mykb sync -m "docs(<game|music|tech|career|learning|inbox>): <简明变更说明>"
```
（若新电脑尚未登录 GitHub 导致 push 失败，可先 `mykb sync -m "..." --no-push` 本地提交，并运行 `mykb doctor` 提示用户执行 `gh auth login`）。
