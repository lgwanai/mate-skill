---
name: mate-extract-history
description: "从当前 Agent 对话历史萃取 mate-skill 描述文件"
argument-hint: "[项目名] [--from transcript.md]"
---

# /mate-extract-history — 从对话历史萃取描述文件

## 概述

读取当前 Agent 可见的对话历史，将用户目标、业务流程、规则、工具依赖、产物要求和待确认问题萃取为符合 mate-skill 的 `.mate/` 描述文件。该命令不直接打包 Skill，只负责把非结构化对话沉淀成可校验的项目规格。

参考 `workflows/extract-history.md`。

## 工作流

1. 加载当前对话历史；如果宿主无法提供完整历史，要求用户提供导出的 transcript 文件或粘贴对话内容。
2. 识别项目名称、目标用户、业务场景、流程阶段、输入输出、外部依赖、规则、门禁和缺口。
3. 生成 `.mate/intake/conversation-analysis.md`。
4. 生成或更新 `.mate/PROJECT.md`、`.mate/STATE.md`、`.mate/flows/*.md`、`.mate/skills/*.md`、`.mate/RULES.md`、`.mate/gates/*.md`。
5. 执行完整性校验和 I/O 初检。
6. 展示萃取报告并进入 BLOCKING gate，等待用户确认是否进入 `/mate-build`。

## 产出物

- `.mate/intake/conversation-analysis.md` — 对话萃取分析报告
- `.mate/PROJECT.md` — 项目描述文件
- `.mate/STATE.md` — 状态追踪文件
- `.mate/flows/*.md` — 流程阶段规格
- `.mate/skills/*.md` — 外部 Skill 集成规格
- `.mate/RULES.md` — 执行规则
- `.mate/gates/*.md` — 质量门禁

## 关键规则

- 不得只总结对话，必须落盘为 mate-skill 规格文件。
- 所有推断必须标注来源：用户明确说过 / 从上下文推断 / 待用户确认。
- 信息不足时写入待补充项，不得编造。
- 产物缺失或 I/O 断链时不得建议打包。
- 用户确认前不得执行 `/mate-build`。
