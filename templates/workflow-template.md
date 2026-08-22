# {{WORKFLOW_NAME}} — 工作流

## 概述

{{WORKFLOW_OVERVIEW}}

**核心流程**:

```
{{CORE_FLOW_STEP_1}} → {{CORE_FLOW_STEP_2}} → {{CORE_FLOW_STEP_3}}
            │                           │
            ▼                           ▼
      {{CORE_FLOW_BRANCH_1}}       {{CORE_FLOW_BRANCH_2}}
```

**调用命令**: `/{{SKILL_PREFIX}}-{{COMMAND_REF}}`

## 前置条件

- {{PRECONDITION_1}}
- {{PRECONDITION_2}}
- {{PRECONDITION_3}}

## 运行保障协议

本工作流按节点状态机执行。每个节点执行前必须确认前置节点状态为 `passed`，或存在用户确认的 `skipped` 记录。

| 状态 | 含义 | 是否允许进入下游 |
|------|------|:---:|
| pending | 尚未开始 | 否 |
| running | 正在执行 | 否 |
| waiting_user | 等待用户确认或补充 | 否 |
| retrying | 正在重试 | 否 |
| passed | 已通过成功判定和质量门禁 | 是 |
| failed | 已失败且无自动修复路径 | 否 |
| skipped | 用户确认跳过并记录影响 | 有条件 |
| rolled_back | 已回滚，需重新校验 | 否 |

每个步骤完成后记录：

```yaml
node_id: "{{WORKFLOW_NAME}}.{{NODE_ID}}"
status: "passed | failed | retrying | waiting_user"
input_check: "{{INPUT_CHECK_RESULT}}"
output_check: "{{OUTPUT_CHECK_RESULT}}"
quality_score: "{{QUALITY_SCORE}}"
retry_count: "{{RETRY_COUNT}}"
next_action: "{{NEXT_ACTION}}"
```

## 步骤产物清单

本工作流的每一步必须按清单交付产物。必需产物未生成、为空、格式错误、引用不可解析或质量未达标时，必须将当前节点标记为 `failed` 或 `waiting_user`，不得进入下游。

| 步骤 | 产物 ID | 必需 | 产物路径/位置 | 格式 | 验收标准 | 缺失处理 |
|------|---------|:---:|---------------|------|----------|----------|
| {{STEP_1_NODE_ID}} | {{STEP_1_ARTIFACT_ID_1}} | 是 | {{STEP_1_ARTIFACT_PATH_1}} | {{STEP_1_ARTIFACT_FORMAT_1}} | {{STEP_1_ARTIFACT_ACCEPTANCE_1}} | {{STEP_1_ARTIFACT_MISSING_ACTION_1}} |
| {{STEP_2_NODE_ID}} | {{STEP_2_ARTIFACT_ID_1}} | 是 | {{STEP_2_ARTIFACT_PATH_1}} | {{STEP_2_ARTIFACT_FORMAT_1}} | {{STEP_2_ARTIFACT_ACCEPTANCE_1}} | {{STEP_2_ARTIFACT_MISSING_ACTION_1}} |
| {{STEP_3_NODE_ID}} | {{STEP_3_ARTIFACT_ID_1}} | 是 | {{STEP_3_ARTIFACT_PATH_1}} | {{STEP_3_ARTIFACT_FORMAT_1}} | {{STEP_3_ARTIFACT_ACCEPTANCE_1}} | {{STEP_3_ARTIFACT_MISSING_ACTION_1}} |

## 指令输出契约

本工作流向用户、Agent 或工具发出的指令必须可追踪、可验证、可复现。每条指令必须包含目标、输入、执行边界、预期输出和验收方式。

| 指令 ID | 发给谁 | 允许动作 | 必含输入 | 预期输出 | 禁止事项 | 完成回执 |
|---------|--------|----------|----------|----------|----------|----------|
| {{INSTRUCTION_ID_1}} | {{INSTRUCTION_TARGET_1}} | {{INSTRUCTION_ALLOWED_ACTION_1}} | {{INSTRUCTION_REQUIRED_INPUT_1}} | {{INSTRUCTION_EXPECTED_OUTPUT_1}} | {{INSTRUCTION_FORBIDDEN_1}} | {{INSTRUCTION_ACK_1}} |
| {{INSTRUCTION_ID_2}} | {{INSTRUCTION_TARGET_2}} | {{INSTRUCTION_ALLOWED_ACTION_2}} | {{INSTRUCTION_REQUIRED_INPUT_2}} | {{INSTRUCTION_EXPECTED_OUTPUT_2}} | {{INSTRUCTION_FORBIDDEN_2}} | {{INSTRUCTION_ACK_2}} |

禁止输出以下指令：

- 未列入本契约的工具调用或 Agent 任务。
- 没有明确输入、输出、路径或验收标准的泛化指令。
- 要求跳过 BLOCKING gate、跳过产物清单校验或绕过质量阈值的指令。
- 只说“继续处理”“自行判断”“补充完整”但没有明确产物格式的指令。

## 发行前逐步骤真实测试

| 测试 ID | 步骤 ID | 场景 | 输入来源 | 实际执行方法 | 预期输出 | 断言 | 证据 | 清理 |
|---------|---------|------|----------|--------------|----------|------|------|------|
| {{TEST_ID_1}} | {{STEP_1_NODE_ID}} | {{TEST_SCENARIO_1}} | {{TEST_INPUT_SOURCE_1}} | {{TEST_EXECUTION_1}} | {{TEST_EXPECTED_1}} | {{TEST_ASSERTIONS_1}} | {{TEST_EVIDENCE_1}} | {{TEST_CLEANUP_1}} |

每个启用步骤至少对应一个启用用例。测试必须实际运行命令、工具、文件转换或交互；静态检查、mock 或 Agent 自评不得计为 passed。无法安全构造输入时将步骤置为 `waiting_user` 并请求用户提供具体输入。

## 执行步骤

### 步骤 0: 前提检查

1. 验证当前项目目录结构是否完整
2. 检查必要文件是否存在
3. 确认 STATE.md 中当前阶段为 {{REQUIRED_PHASE}}

**诊断命令**:

```bash
{{DIAG_COMMAND}}
```

如果前提不满足，展示缺失项并停止：

> **STOP and WAIT** — 前提条件不满足，无法继续。
> 缺失: {{MISSING_ITEMS}}
> 建议先执行: {{PREREQ_COMMAND}}

---

### 步骤 1: {{STEP_1_NAME}}

**目标**: {{STEP_1_GOAL}}

**节点控制**:
- 节点 ID: `{{STEP_1_NODE_ID}}`
- 前置节点: `{{STEP_1_UPSTREAM}}`
- 成功判定: {{STEP_1_SUCCESS_CRITERIA}}
- 失败判定: {{STEP_1_FAILURE_CRITERIA}}
- 超时策略: {{STEP_1_TIMEOUT_POLICY}}
- 重试策略: 最多 {{STEP_1_MAX_RETRIES}} 次；每次重试前执行 {{STEP_1_RETRY_ACTION}}
- 质量阈值: `quality_score >= {{STEP_1_QUALITY_THRESHOLD}}`

**本步骤必需产物**:

| 产物 | 路径/位置 | 格式 | 验收标准 |
|------|-----------|------|----------|
| {{STEP_1_REQUIRED_ARTIFACT_1}} | {{STEP_1_REQUIRED_ARTIFACT_PATH_1}} | {{STEP_1_REQUIRED_ARTIFACT_FORMAT_1}} | {{STEP_1_REQUIRED_ARTIFACT_ACCEPTANCE_1}} |
| {{STEP_1_REQUIRED_ARTIFACT_2}} | {{STEP_1_REQUIRED_ARTIFACT_PATH_2}} | {{STEP_1_REQUIRED_ARTIFACT_FORMAT_2}} | {{STEP_1_REQUIRED_ARTIFACT_ACCEPTANCE_2}} |

**本步骤允许指令**:

| 指令 | 对象 | 输入 | 输出 | 验收 |
|------|------|------|------|------|
| {{STEP_1_ALLOWED_INSTRUCTION_1}} | {{STEP_1_INSTRUCTION_TARGET_1}} | {{STEP_1_INSTRUCTION_INPUT_1}} | {{STEP_1_INSTRUCTION_OUTPUT_1}} | {{STEP_1_INSTRUCTION_CHECK_1}} |

**子步骤**:

1.1. {{SUB_STEP_1_1}}

```bash
{{CMD_1_1}}
```

1.2. {{SUB_STEP_1_2}}

```bash
{{CMD_1_2}}
```

1.3. 校验 {{STEP_1_CHECK_NAME}}

```bash
{{CMD_1_3_CHECK}}
```

**用户选项**:
- 选项 A: {{OPTION_A}} — `{{OPTION_A_CMD}}`
- 选项 B: {{OPTION_B}} — `{{OPTION_B_CMD}}`

> **STOP and WAIT** — {{STEP_1_STOP_DESC}}
> 请用户确认: {{STEP_1_CONFIRM}}

---

### 步骤 2: {{STEP_2_NAME}}

**目标**: {{STEP_2_GOAL}}

**节点控制**:
- 节点 ID: `{{STEP_2_NODE_ID}}`
- 前置节点: `{{STEP_2_UPSTREAM}}`
- 成功判定: {{STEP_2_SUCCESS_CRITERIA}}
- 失败判定: {{STEP_2_FAILURE_CRITERIA}}
- 超时策略: {{STEP_2_TIMEOUT_POLICY}}
- 重试策略: 最多 {{STEP_2_MAX_RETRIES}} 次；每次重试前执行 {{STEP_2_RETRY_ACTION}}
- 质量阈值: `quality_score >= {{STEP_2_QUALITY_THRESHOLD}}`

**本步骤必需产物**:

| 产物 | 路径/位置 | 格式 | 验收标准 |
|------|-----------|------|----------|
| {{STEP_2_REQUIRED_ARTIFACT_1}} | {{STEP_2_REQUIRED_ARTIFACT_PATH_1}} | {{STEP_2_REQUIRED_ARTIFACT_FORMAT_1}} | {{STEP_2_REQUIRED_ARTIFACT_ACCEPTANCE_1}} |
| {{STEP_2_REQUIRED_ARTIFACT_2}} | {{STEP_2_REQUIRED_ARTIFACT_PATH_2}} | {{STEP_2_REQUIRED_ARTIFACT_FORMAT_2}} | {{STEP_2_REQUIRED_ARTIFACT_ACCEPTANCE_2}} |

**本步骤允许指令**:

| 指令 | 对象 | 输入 | 输出 | 验收 |
|------|------|------|------|------|
| {{STEP_2_ALLOWED_INSTRUCTION_1}} | {{STEP_2_INSTRUCTION_TARGET_1}} | {{STEP_2_INSTRUCTION_INPUT_1}} | {{STEP_2_INSTRUCTION_OUTPUT_1}} | {{STEP_2_INSTRUCTION_CHECK_1}} |

**子步骤**:

2.1. {{SUB_STEP_2_1}}

```bash
{{CMD_2_1}}
```

2.2. {{SUB_STEP_2_2}}

```bash
{{CMD_2_2}}
```

**迭代模式**:

如果 {{ITERATION_CONDITION}}，进入迭代模式：

```
循环: {{LOOP_START}} → {{LOOP_BODY}} → {{LOOP_CHECK}}
退出条件: {{LOOP_EXIT_CONDITION}}
每次迭代输出: {{LOOP_OUTPUT}}
```

2.3. {{SUB_STEP_2_3}}

```bash
{{CMD_2_3}}
```

> **BLOCKING gate**: {{STEP_2_GATE}}
> 确认内容: {{STEP_2_CONFIRM}}

---

### 步骤 3: {{STEP_3_NAME}}

**目标**: {{STEP_3_GOAL}}

**节点控制**:
- 节点 ID: `{{STEP_3_NODE_ID}}`
- 前置节点: `{{STEP_3_UPSTREAM}}`
- 成功判定: {{STEP_3_SUCCESS_CRITERIA}}
- 失败判定: {{STEP_3_FAILURE_CRITERIA}}
- 超时策略: {{STEP_3_TIMEOUT_POLICY}}
- 重试策略: 最多 {{STEP_3_MAX_RETRIES}} 次；每次重试前执行 {{STEP_3_RETRY_ACTION}}
- 质量阈值: `quality_score >= {{STEP_3_QUALITY_THRESHOLD}}`

**本步骤必需产物**:

| 产物 | 路径/位置 | 格式 | 验收标准 |
|------|-----------|------|----------|
| {{STEP_3_REQUIRED_ARTIFACT_1}} | {{STEP_3_REQUIRED_ARTIFACT_PATH_1}} | {{STEP_3_REQUIRED_ARTIFACT_FORMAT_1}} | {{STEP_3_REQUIRED_ARTIFACT_ACCEPTANCE_1}} |
| {{STEP_3_REQUIRED_ARTIFACT_2}} | {{STEP_3_REQUIRED_ARTIFACT_PATH_2}} | {{STEP_3_REQUIRED_ARTIFACT_FORMAT_2}} | {{STEP_3_REQUIRED_ARTIFACT_ACCEPTANCE_2}} |

**本步骤允许指令**:

| 指令 | 对象 | 输入 | 输出 | 验收 |
|------|------|------|------|------|
| {{STEP_3_ALLOWED_INSTRUCTION_1}} | {{STEP_3_INSTRUCTION_TARGET_1}} | {{STEP_3_INSTRUCTION_INPUT_1}} | {{STEP_3_INSTRUCTION_OUTPUT_1}} | {{STEP_3_INSTRUCTION_CHECK_1}} |

**子步骤**:

3.1. {{SUB_STEP_3_1}}

```bash
{{CMD_3_1}}
```

3.2. 保存结果

```bash
{{CMD_3_2_SAVE}}
```

3.3. 更新 STATE.md

> key: "{{STATE_KEY}}"
> value: "{{STATE_VALUE}}"

---

### 步骤 4: 完成

```
✅ {{WORKFLOW_NAME}} 完成！

📁 产出文件：
  - {{OUTPUT_FILE_1}}
  - {{OUTPUT_FILE_2}}
  - {{PROJECT_DIR}}/STATE.md

🚀 下一步：
  - {{NEXT_SUGGESTION_1}}
  - {{NEXT_SUGGESTION_2}}
```

## 关键规则

- {{KEY_RULE_1}}
- {{KEY_RULE_2}}
- {{KEY_RULE_3}}
- {{KEY_RULE_4}}
- {{KEY_RULE_5}}
- 每个节点必须先通过输入检查、输出检查和质量阈值检查，才能进入下游节点
- 每个节点必须按步骤产物清单交付必需产物，缺失时阻断
- 每个节点只能发出指令输出契约中登记过的指令
- 外部工具调用前必须执行可用性检测；不可用时按安装策略或降级方案处理
- 自动重试最多 {{DEFAULT_MAX_RETRIES}} 次，超过后进入 BLOCKING gate 或降级路径
- 所有节点状态变化必须记录到 STATE.md

## 异常处理

| 异常场景 | 检测方式 | 处理策略 |
|---------|---------|---------|
| {{EX_SCENE_1}} | {{EX_DETECT_1}} | {{EX_HANDLE_1}} |
| {{EX_SCENE_2}} | {{EX_DETECT_2}} | {{EX_HANDLE_2}} |
| {{EX_SCENE_3}} | {{EX_DETECT_3}} | {{EX_HANDLE_3}} |
| 工具不存在 | 执行 `{{TOOL_DETECT_CMD}}` 返回失败 | 检查安装策略；可安装则 STOP 等待确认，不可安装则执行 `{{TOOL_FALLBACK_ACTION}}` |
| 输出质量低于阈值 | `quality_score < {{QUALITY_THRESHOLD}}` | 自动修复或重试；超过重试次数后进入 BLOCKING gate |
