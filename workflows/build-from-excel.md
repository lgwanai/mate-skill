# 从 Excel 配置实测并打包 Skill 工作流

## 概述

本工作流把标准 Excel 工作簿转换为完整 `.mate/` 规格，自动执行可安全运行的步骤测试，并在缺少真实输入时向用户请求协作。所有步骤测试和封装后复测通过后，才允许发布最终 Skill。

**调用命令**：`/mate-build-from-excel <Excel路径> [--project 项目名] [--yes]`

**Excel 模板**：`templates/mate-skill-config-template.xlsx`

**字段规范**：`templates/MATE-SKILL-EXCEL-SCHEMA.md`

## 前置条件

- 输入文件存在、可读，扩展名为 `.xlsx`。
- 当前工作区可写。
- Python 3 可用；解析器只使用 Python 标准库。
- 工作簿声明的 schema 为 `mate-skill-excel/v1`。

## 运行保障协议

每个节点使用 `pending / running / waiting_user / retrying / passed / failed / skipped / rolled_back` 状态。只有 `passed` 节点允许下游启动。实测节点不得 `skipped`。

所有状态变化写入 `.mate/STATE.md`，测试状态同时写入 `.mate/tests/test-results.md`。

## 步骤产物清单

| 节点 | 产物 ID | 必需 | 路径 | 格式 | 验收标准 | 缺失处理 |
|------|---------|:---:|------|------|----------|----------|
| excel.import | normalized-spec | 是 | `.mate/import/excel-normalized.json` | JSON | 所有非空单元格保留工作表、行号、列名 | failed |
| excel.validate | validation-report | 是 | `.mate/import/excel-validation-report.md` | Markdown | 无 P0；外键和 ID 全部有效 | waiting_user |
| excel.map | source-map | 是 | `.mate/import/source-map.md` | Markdown | 每个 `.mate/` 字段可追溯到 Excel | failed |
| test.plan | test-plan | 是 | `.mate/tests/test-plan.md` | Markdown | 启用步骤覆盖率 100% | waiting_user |
| test.execute | test-results | 是 | `.mate/tests/test-results.md` | Markdown | 每个用例有真实执行证据且 passed | waiting_user / failed |
| build.stage | staged-skill | 是 | `exports/.staging-{version}/` | 目录 | 生成文件完整、无占位符 | failed |
| test.replay | replay-results | 是 | `.mate/tests/package-replay-results.md` | Markdown | 暂存 Skill 的步骤复测 100% passed | failed |
| build.release | released-skill | 是 | `exports/` | 目录 | 内容来自已复测的暂存版本 | failed |

## 指令输出契约

| 指令 ID | 发给谁 | 允许动作 | 必含输入 | 预期输出 | 禁止事项 | 完成回执 |
|---------|--------|----------|----------|----------|----------|----------|
| excel.parse | 解析器 | 读取并规范化工作簿 | Excel 路径、输出目录 | JSON、校验报告 | 不修改原 Excel；不丢弃未知列 | 状态、文件路径、错误数 |
| test.run | 工具/Skill | 在测试环境执行已登记用例 | test_id、step_id、脱敏输入、超时 | 可验证的实际输出 | 不调用未登记工具；不写生产 | 状态、证据、断言 |
| input.request | 用户 | 请求无法构造的测试输入 | 字段、格式、用途、安全说明 | 文件/值/测试账号/确认 | 不索取不必要秘密 | 输入位置、适用用例 |
| build.stage | Agent | 按 `.mate/` 生成暂存 Skill | 完整规格、测试通过记录 | 暂存目录 | 不直接覆盖正式 exports | 文件清单、版本 |
| release.promote | 文件系统 | 发布已复测暂存目录 | 暂存路径、版本、用户确认 | 正式 exports | 不发布未测试版本 | 发布路径、哈希 |

## 执行步骤

### 步骤 0：输入与版本检查

1. 解析命令参数，解析为绝对路径。
2. 检查文件存在、可读、扩展名为 `.xlsx`。
3. 读取 `00_填写说明!A1`，确认包含 `mate-skill-excel/v1`。
4. 确定项目目录：
   - 有 `--project` 时使用该项目。
   - 无参数时优先使用 Excel `01_项目` 的 `project_name`。
5. 创建 `.mate/import/`、`.mate/tests/evidence/` 和隔离测试目录 `.mate/tests/workspace/`。
6. 在覆盖既有 `.mate/` 前按版本管理规则创建快照。

失败时标记 `failed` 并停止。

### 步骤 1：解析工作簿

运行：

```bash
python3 scripts/parse_excel_spec.py "{excel_path}" \
  --json "{project}/.mate/import/excel-normalized.json" \
  --report "{project}/.mate/import/excel-validation-report.md"
```

解析器必须：

- 保留每个非空值的 `sheet / row / column / header / value`。
- 保留未知列和未知 `config_key`，并产生警告。
- 输出重复 ID、缺失必填字段、无效外键和禁止的模糊降级方案。
- 校验每个启用步骤的输入、输出、产物、指令契约和测试覆盖。

任何 P0 错误进入 BLOCKING gate；不得根据上下文猜测并静默补齐。

### 步骤 2：映射为 `.mate/` 规格

依据 `99_字段映射` 和 `templates/MATE-SKILL-EXCEL-SCHEMA.md` 生成：

- `.mate/PROJECT.md`
- `.mate/STATE.md`
- `.mate/flows/{workflow_id}-{stage_id}.md`
- `.mate/skills/{tool_id}.md`
- `.mate/RULES.md`
- `.mate/gates/{gate_id}.md`
- `.mate/import/source-map.md`

映射要求：

1. 每个字段旁或章节末记录来源，例如 `来源: 03_步骤!第 8 行/action`。
2. Excel 中无法直接放入现有模板的扩展列，写入对应文件的“扩展配置”节。
3. `16_全局配置` 重建为 `.mate/config.json`，类型按 `value_type` 转换。
4. 未知键原样保留在 `.mate/config.json` 的层级路径中，并记录 warning。
5. 多工作流不得合并为一个含糊阶段；保持 workflow、stage、step 三层结构。
6. `08_工具调用` 中同一工具的多条调用映射必须分别写入对应步骤，不得合并丢失场景、命令或 I/O 示例。
7. `18_风险与决策` 中的风险、决策、变更和信息来源必须写入对应项目、流程或工具规格的相关章节。

### 步骤 3：静态可行性和依赖检查

检查：

- 至少一个工作流、至少两个阶段、至少两个启用步骤。
- 所有 ID 唯一，所有外键存在。
- I/O 全链贯通；不匹配链路有可执行转换逻辑。
- 每个步骤有状态控制、成功/失败判定、重试、产物和指令契约。
- 每个工具有检测、安装、验证、运行失败策略、具体降级和安全影响。
- 所有规则无未裁决冲突。
- 所有 BLOCKING gate 有明确提示、选项和失败处理。
- 测试用例覆盖全部启用步骤。

随后逐个实际执行工具检测命令和验证命令。结果写入 `.mate/tests/evidence/dependency-{tool_id}.log`。

工具缺失时：

- 支持自动安装：展示安装计划并 STOP 等待确认。
- 不支持自动安装：请求用户准备测试环境或执行已登记降级。
- 降级路径也必须在后续步骤中实际测试。

### 步骤 4：生成测试计划

从 `15_测试用例` 生成 `.mate/tests/test-plan.md`。

每个测试节点包括：

```yaml
test_id: "{test_id}"
step_id: "{step_id}"
status: "pending"
input_source: "agent_construct | user_provide | existing_file | test_account | test_environment"
execution_method: "{实际命令或工具调用}"
assertions:
  - "{可判定断言}"
evidence_required:
  - "{日志/响应/文件/截图/哈希}"
destructive: false
approval_required: false
```

覆盖率必须为：

```text
有启用测试用例的唯一步骤数 / 启用步骤总数 = 100%
```

### 步骤 5：准备测试输入

按输入来源分类：

1. `Agent构造`：在 `.mate/tests/workspace/{test_id}/` 生成最小、有效、非敏感输入。
2. `已有文件`：检查路径、格式、可读性和内容非空。
3. `测试账号` / `测试环境`：执行连接和权限探测，不打印秘密。
4. `用户提供`：写入 `.mate/tests/user-input-requests.md`。

用户输入请求必须说明：

- 对应 `test_id` / `step_id`。
- 需要的字段或文件、格式、大小和脱敏要求。
- 为什么无法安全构造。
- 输入保存位置和测试完成后的清理方式。
- 收到输入后将执行的命令/工具和断言。

每轮最多询问 2-3 个问题。

> **STOP and WAIT — BLOCKING gate**  
> 存在无法安全构造的测试输入。当前节点置为 `waiting_user`，收到用户输入后从本步骤恢复。

### 步骤 6：逐步骤真实测试

按拓扑顺序执行每个启用步骤的全部启用用例：

1. 检查上游被测步骤状态为 `passed`。
2. 记录开始时间、输入来源和脱敏指纹。
3. 在隔离测试目录或测试租户执行 `execution_method`。
4. 调用步骤声明的真实工具/Skill；不得用“假设返回”代替。
5. 保存 stdout/stderr、API 响应摘要、输出文件或截图。
6. 逐条执行断言。
7. 执行清理动作并记录清理结果。
8. 计算证据文件 SHA-256。
9. 更新 `.mate/tests/test-results.md` 和 `.mate/STATE.md`。

实际测试的最低标准：

- 必须运行可复现命令、工具调用、文件转换或业务判断交互。
- 对工具步骤必须至少完成一次真实能力调用；只运行 `which` 或读取文档不算步骤通过。
- 对文件步骤必须生成实际文件并检查格式和内容。
- 对交互步骤必须真实走完请求和响应。
- 对异常/降级分支，若配置为发行必需，必须触发并验证。
- dry-run 只有在调用同一真实适配器并能验证请求构造时才可接受；否则需测试账号或用户协作。

失败处理：

- 可重试错误按用例策略重试，并保留每次证据。
- 修复规格后，只重跑受影响步骤和所有下游步骤。
- 不可重试、重试超限或断言失败时进入 BLOCKING gate。

### 步骤 7：实测门禁

生成汇总：

| 指标 | 发行标准 |
|------|----------|
| 启用步骤测试覆盖率 | 100% |
| 启用用例执行率 | 100% |
| 最终通过率 | 100% |
| 无证据用例数 | 0 |
| waiting_user / failed / retrying | 0 |
| 未清理的高影响测试数据 | 0 |

任一指标未达标时：

> **STOP and WAIT — BLOCKING gate**  
> 步骤实测未全部通过，禁止生成或发布 Skill。

### 步骤 8：生成暂存 Skill

调用 `workflows/build-skill.md` 的生成批次，但输出改为：

```text
exports/.staging-{version}/
```

不得在此阶段覆盖正式 `exports/`。生成完成后先运行结构交叉校验。

### 步骤 9：封装后复测

对暂存 Skill 重放测试矩阵：

1. 命令入口从暂存 `SKILL.md` 和 `commands/` 路由。
2. 工作流逻辑从暂存 `workflows/` 读取。
3. 使用步骤实测的同一安全输入；已清理输入需重新构造。
4. 所有启用步骤至少重放一个冒烟/正常用例。
5. 工具调用、输出产物、门禁、状态变化和回执必须与规格一致。

结果写入 `.mate/tests/package-replay-results.md`。覆盖率和通过率必须均为 100%。

### 步骤 10：发布确认

若命令含 `--yes`，视为用户已预先确认发布，但不豁免测试和安全门禁。

否则展示：

- 规格和依赖校验摘要。
- 每步骤测试状态、证据路径和重试次数。
- 封装后复测结果。
- 暂存版本、文件数和风险项。

> **STOP and WAIT — BLOCKING gate**  
> 请确认是否发布已通过全部实测的暂存 Skill。

### 步骤 11：发布与最终验证

用户确认后：

1. 对当前正式 `exports/` 创建版本快照。
2. 将已复测暂存版本发布为正式 `exports/`。
3. 运行 `/mate-validate`。
4. 将构建版本、文件哈希、测试摘要和发布时间写入 `.mate/STATE.md`。
5. 只有 `/mate-validate` 无 error 时标记 `release_status: passed`。

## 关键规则

- Excel 非空字段零丢失；任何未映射字段都作为扩展配置保留。
- 实测门禁是发行门禁，不能由文字确认、mock 或 Agent 自评替代。
- 无法构造输入时必须请求用户协作，不得伪造业务数据、账号、凭据或授权。
- 每轮最多请求 2-3 项输入，所有请求和回答必须落盘。
- 所有外部副作用遵守最小权限；发送、生产写入、删除和付费动作必须单独确认。
- 每个测试必须有可复现执行方法、断言和证据哈希。
- 测试失败后的规格修改必须触发受影响步骤和下游步骤重测。
- 未通过封装后复测的暂存 Skill 不得发布到 `exports/`。
