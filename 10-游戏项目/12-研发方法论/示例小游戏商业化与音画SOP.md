---
title: "示例小游戏商业化与音画SOP"
type: "playbook"
domain: "game"
status: "verified"
review: "approved"
project: "[[示例自研游戏项目]]"
rating: 9.0
created: 2026-12-24
updated: 2026-12-24
tags:
  - game/iaa
  - playbook
  - demo
summary: "【模板示例卡片】演示如何将项目实战经验提炼为跨项目可复用的研发/商业化 SOP，并通过双链属性反向关联主项目"
---

# 示例小游戏商业化与音画 SOP

> [!tip] 方法论沉淀原则
> 代码实现留在工程仓库，知识库只沉淀**跨项目可迁移的公式、风格锁定参数与避坑红线**。

## 1. 商业化算账基准公式
$$\text{日预计分成收入} = \text{DAU} \times \text{IPU} \times \frac{\text{eCPM}}{1000} \times \text{分成比例}$$

## 2. 美术与音频压包清单
1. 固定全局色板、视角与描边色值，阴影统一由渲染层程序化绘制。
2. 高频战斗贴图 256 色量化留主包，低频结算大图拆入异步分包。
3. 无缝循环配乐参考 [[示例配乐质感参考]]。

## 迭代日志
- 2026-12-24：建立模板示例 SOP。
