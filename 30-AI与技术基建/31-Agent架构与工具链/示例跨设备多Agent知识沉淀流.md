---
title: "示例跨设备多Agent知识沉淀流"
aliases:
  - "多Agent自动上下文召回SOP"
  - "mykb跨设备同步工作流"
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
summary: "【模板示例卡片】演示多台电脑、空白新会话如何通过内置 mykb CLI 与全局 10 行指针实现自动上下文召回与无冲突同步"
---

# 示例跨设备多 Agent 知识沉淀流

## 1. 新电脑三步接入
1. 完成一次 GitHub 认证（桌面执行 `gh auth login`，服务器配置 SSH Key）；
2. `git clone` 你的私有知识库仓库；
3. 运行 `./.agents/install-skill.sh`（Windows 运行 `install-skill.ps1`）自动注册动态路径、挂载全局 `mykb`/`kb` 命令，并向本机各 Agent 注入新会话自动触发指针。

## 2. 空白新会话双向闭环
- **自动读上下文**：新窗口缺背景时，Agent 自动执行只读命令 `mykb index` 或 `mykb context "<关键词>"`（后台非阻塞静默拉取远端更新），零手动复制粘贴；
- **增量写沉淀**：触发归档时，执行 `mykb search` 查重更新，经 `mykb validate` 校验 YAML 双链引号、两级目录深度与 2MB 体积红线后，通过 `mykb sync` 提交推送。

## 迭代日志
- 2026-12-24：升级 `mykb` 全局 CLI 与新会话自动上下文说明。
