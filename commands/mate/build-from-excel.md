---
name: mate-build-from-excel
description: "从标准 Excel 配置导入、逐步骤实测并打包真实可用的 Skill"
argument-hint: "<Excel路径> [--project 项目名] [--yes]"
---

# /mate-build-from-excel — 从 Excel 直构建 Skill

## 概述

读取 `templates/mate-skill-config-template.xlsx` 填写后的工作簿，完整转换为 `.mate/` 规格，执行静态校验、外部依赖探测和逐步骤真实测试。只有所有启用步骤都有测试用例、全部实际执行通过并留存证据后，才允许生成暂存 Skill、复测并发布到 `exports/`。

本命令支持 Excel 中的多个工作流、阶段和步骤，不缩减现有 mate-skill 的任何配置能力。字段映射以 `templates/MATE-SKILL-EXCEL-SCHEMA.md` 为准。

参考 `workflows/build-from-excel.md`。

## 工作流

1. 检查 `.xlsx` 文件、模板版本和必需工作表。
2. 运行 `scripts/parse_excel_spec.py`，生成规范化 JSON 和结构校验报告。
3. 将全部工作表映射到 `.mate/` 规格，并保留 Excel 单元格来源。
4. 校验 I/O 全链、规则、门禁、工具治理、产物清单、指令契约和测试覆盖。
5. 逐个探测外部工具或 Skill，并运行每个启用步骤的真实测试。
6. 无法安全构造输入时，写入用户输入请求并进入 `waiting_user`。
7. 全部步骤测试通过后，生成暂存 Skill 并按相同用例执行封装后复测。
8. 用户已通过 `--yes` 预先确认，或在最终 BLOCKING gate 明确确认后，将暂存结果发布到 `exports/`。
9. 运行 `/mate-validate`，验证结构和测试证据。

## 产出物

- `.mate/import/excel-normalized.json` — Excel 无损规范化数据
- `.mate/import/excel-validation-report.md` — 工作簿结构与引用校验
- `.mate/import/source-map.md` — Excel 单元格到 `.mate/` 的来源映射
- `.mate/tests/test-plan.md` — 覆盖全部启用步骤的测试计划
- `.mate/tests/test-results.md` — 实际测试结果与证据索引
- `.mate/tests/user-input-requests.md` — 需要用户提供的输入或测试环境
- `.mate/tests/evidence/` — 命令、工具调用、输出、断言和哈希证据
- `.mate/PROJECT.md`、`.mate/flows/*.md`、`.mate/skills/*.md`
- `.mate/RULES.md`、`.mate/gates/*.md`、`.mate/STATE.md`
- `exports/` — 所有测试通过后的最终 Skill

## BLOCKING gate

以下任一情况必须停止：

- 工作簿缺少必需工作表、字段或引用关系。
- Excel 模板版本不受支持。
- 启用步骤没有至少一个启用测试用例。
- 工具或 Skill 不可用，且降级路径未实际验证。
- 测试输入无法安全构造，需要用户提供文件、账号、凭据、样本或业务判断。
- 任一步骤测试或封装后复测未通过。
- 测试只有静态检查、模拟描述或 LLM 推断，没有真实执行证据。
- 存在未经用户授权的外部发送、生产写入、删除、付费或其他高影响测试动作。

## 关键规则

- Excel 是导入规格的单一来源，任何字段都不得静默丢弃。
- 空白必填字段、无效外键和重复 ID 必须报出工作表及单元格位置。
- 每个启用步骤测试覆盖率必须为 `100%`，最终结果必须全部为 `passed`。
- 用户输入请求每轮最多 2-3 个问题，并写入 `.mate/tests/user-input-requests.md`。
- 用户提供输入后只重跑受影响步骤和下游步骤，同时保留历史证据。
- 纯 mock、仅阅读配置、仅让 Agent 判断“看起来正确”不得计为实际测试通过。
- 所有测试默认在隔离目录、测试账号或沙箱中执行；高影响动作必须先获得用户确认。
- `--yes` 只表示预先确认最终打包，不跳过用户输入、安全确认、依赖检查或测试门禁。
- 最终 `exports/` 只能由通过封装后复测的暂存目录发布。
