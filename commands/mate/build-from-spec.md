---
name: mate-build-from-spec
description: "从流程描述文件导入规格，校验可行性与依赖后打包成 Skill"
argument-hint: "[流程描述文件路径] [--project 项目名]"
---

# /mate-build-from-spec — 从流程描述文件打包 Skill

## 概述

读取用户提供的详细流程描述文件，按 mate-skill 模板转换为 `.mate/` 项目规格。打包前必须完成可行性校验、I/O 全链校验、外部依赖 Skill 正确性校验、产物清单校验和指令输出契约校验。所有阻断项通过并经用户确认后，才允许调用 `/mate-build` 打包成 Skill。

推荐描述模板：`templates/FLOW-DESCRIPTION.md`。如果输入文件是 `.xlsx`，必须路由到 `/mate-build-from-excel`，不得按 Markdown 猜测解析。

参考 `workflows/build-from-spec.md`。

## 工作流

1. 读取流程描述文件。
2. 按 `templates/FLOW-DESCRIPTION.md` 解析项目、流程、依赖、规则、命令、产物和质量门禁。
3. 生成 `.mate/import/spec-analysis.md` 和 `.mate/import/feasibility-report.md`。
4. 生成或更新 `.mate/PROJECT.md`、`.mate/flows/*.md`、`.mate/skills/*.md`、`.mate/RULES.md`、`.mate/gates/*.md`。
5. 校验可行性和外部依赖 Skill 正确性。
6. 展示打包计划和风险清单。
7. 为每个启用步骤生成真实测试计划；缺少可构造输入时请求用户协作。
8. 执行全部步骤测试并保存证据，覆盖率和通过率必须均为 100%。
9. **BLOCKING gate**：用户明确确认后才运行 `/mate-build`。

## 产出物

- `.mate/import/spec-analysis.md` — 流程描述解析报告
- `.mate/import/feasibility-report.md` — 可行性与依赖校验报告
- `.mate/PROJECT.md` — 项目描述文件
- `.mate/flows/*.md` — 流程阶段规格
- `.mate/skills/*.md` — 外部 Skill 集成规格
- `.mate/RULES.md` — 执行规则
- `.mate/gates/*.md` — 质量门禁
- `.mate/tests/test-plan.md` — 逐步骤真实测试计划
- `.mate/tests/test-results.md` — 实际执行结果与证据索引
- `exports/` — 用户确认后由 `/mate-build` 生成的 Skill 文件

## 关键规则

- 流程描述文件缺失或格式不可解析时必须阻断。
- 外部依赖 Skill 的名称、调用时机、I/O、检测命令、安装策略和降级方案必须完整。
- 可行性报告存在 P0 阻断项时不得打包。
- 打包前必须展示生成计划、依赖状态、风险项和待补充项。
- 用户确认前不得执行 `/mate-build`。
- 每个启用步骤必须有实际执行证据；纯静态检查、mock 或 Agent 自评不得放行。
- 无法安全构造测试输入时必须进入 `waiting_user` 并请求用户提供具体输入。
