---
name: knowledge-capture
description: >-
  主动将游戏项目经验、音乐创作配方与曲目台账、竞品拆解、技术/AI踩坑复盘或日常灵感结构化写入并同步到个人 Obsidian + GitHub 主脑知识库。当用户提到「写入知识库」「记入知识库」「归档到知识库/Obsidian」「沉淀SOP」「收录这首歌/游戏拆解」或要求把当前对话结论总结存入知识库时触发。
---

# Knowledge Capture — 个人主脑知识库增量写入技能

本技能随知识库仓库（`.agents/skills/knowledge-capture/`）便携分发，支持在**任意设备**与**任意工作目录**下将高价值经验按 Karpathy「LLM Wiki」增量编译模式沉淀进 Obsidian + GitHub 知识库。

辅助脚本路径（相对本 `SKILL.md` 同级目录）：[kb_helper.py](./scripts/kb_helper.py)（纯 Python 3 标准库实现，自动通过符号链接或 `~/.config/myknowledge/vault_path` 定位本机知识库根目录，无硬编码路径）。

---

## 标准五步写入流程（每次触发必须按序执行）

### Step 1：定位知识库、拉取远端更新并读取契约
在动笔前先与远端对齐（防止多设备/多 Agent 并发冲突），并确认仓库契约：
```bash
python3 "<本技能目录>/scripts/kb_helper.py" info
python3 "<本技能目录>/scripts/kb_helper.py" pull
```
首次在当前会话写入时，阅读知识库根目录下的 `AGENTS.md`，获取两级目录路由表与字段枚举。

### Step 2：先查重，拒绝制造孤岛笔记
用核心实体名或主题词检索库内已有笔记：
```bash
python3 "<本技能目录>/scripts/kb_helper.py" search "<项目名/曲名/主题关键词>"
```
根据检索结果选择以下**三种写入模式**之一：
1. **增量更新（`Update`，最高优先级）**：若库内已有同一项目、同一 SOP 或同一单曲笔记，**直接编辑原文件**补充新结论/新数据，更新顶部 `updated: YYYY-MM-DD`，并在文末 `## 迭代日志` 追加一行变更说明（不得静默删除用户手写判断）。
2. **结构化新建（`Create`）**：确属全新独立主题且分类明确时，参照 `90-系统与模板/91-笔记模板/TPL-*.md` 写入对应二级目录（**严禁新建超过 2 层的子目录**）。
3. **收集箱暂存（`Stage`）**：若为碎片灵感、跨领域混杂速记或尚未验证的草稿，写入 `00-收集箱/YYYY-MM-DD-<标题>.md`，并设 `type: "inbox"`、`review: "pending"`。

### Step 3：遵守 Obsidian Properties 与双链硬规范
- **必填 YAML 属性**：`title`、`type`、`domain`、`status`、`review`（用户明确拍板填 `"approved"`，AI 主动草拟填 `"pending"`）、`created`、`updated`、`tags`、`summary`。
- **YAML 双链必加双引号**：如 `project: "[[示例自研游戏项目]]"`（裸写 `[[...]]` 会导致 YAML 解析失败）。
- **表格内双链别名必转义竖线**：如 `[[笔记名\|显示名]]`。
- **织入知识图谱**：正文中至少建立 1–2 个指向库内相关笔记的 `[[双链]]`；严禁拷入 `> 2 MB` 的音频/视频/压缩包二进制文件。

### Step 4：强制运行校验器
写入或修改完成后，必须执行语法与结构校验：
```bash
python3 "<本技能目录>/scripts/kb_helper.py" validate
```
若报错立即修复，直至输出 `VALIDATION PASSED`。

### Step 5：Git 提交与同步汇报
使用语义化提交信息一键完成校验、提交与远端同步（若用户要求仅本地保存则加 `--no-push`）：
```bash
python3 "<本技能目录>/scripts/kb_helper.py" sync -m "docs(<game|music|tech|learning|inbox>): <简明变更说明>"
```
最后向用户简明汇报：**写入模式（更新/新建/暂存收集箱）+ 目标文件链接 + 织入的双链 + Git 同步状态**。
