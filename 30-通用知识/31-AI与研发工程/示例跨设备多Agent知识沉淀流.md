---
title: "示例跨设备多Agent知识沉淀流"
type: "playbook"
domain: "tech"
status: "verified"
review: "approved"
created: 2026-12-24
updated: 2026-12-24
tags:
  - tech/pkm
  - ai/agent-skill
  - demo
summary: "【模板示例卡片】演示多台电脑、多种 AI Agent 如何通过仓库内置技能与 git pull --rebase 协同维护同一知识库"
---

# 示例跨设备多 Agent 知识沉淀流

## 标准接入步骤
1. 在任意新设备 `git clone` 你的私有知识库仓库；
2. 执行 `./.agents/install-skill.sh`（或 Windows 下 `install-skill.ps1`）自动注册动态路径并软链到本机各 Agent；
3. 每次写入前由 `kb_helper.py pull` 自动拉取合并，经 `kb_helper.py validate` 校验 YAML 属性与大文件红线后推送远端。

## 迭代日志
- 2026-12-24：建立跨端工作流示例说明卡。
