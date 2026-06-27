# FLOW-SPEC: {{STAGE_NAME}} — 流程阶段规格

> **项目**: {{PROJECT_DIR}} | **阶段位置**: 第 {{STAGE_POSITION}} 阶段 / 共 {{TOTAL_STAGES}} 阶段
> **版本**: v{{VERSION}} | **创建日期**: {{DATE}} | **最后更新**: {{DATE}}

## 1. 阶段标识

| 属性 | 内容 |
|------|------|
| 阶段名称 | {{STAGE_NAME}} |
| 阶段编号 | {{STAGE_NUM}} |
| 上一个阶段 | {{PREV_STAGE}} |
| 下一个阶段 | {{NEXT_STAGE}} |
| 阶段类型 | 自动执行 / 人工判断 / 混合 |
| 执行频率 | 每次流程 / 按条件触发 / 用户手动触发 |

## 1.1 节点状态与流转控制

| 控制项 | 内容 |
|--------|------|
| 节点 ID | {{NODE_ID}} |
| 初始状态 | pending |
| 允许进入条件 | {{ENTRY_CONDITION}} |
| 前置节点状态要求 | {{UPSTREAM_STATUS_REQUIREMENT}} |
| 成功状态判定 | {{SUCCESS_CRITERIA}} |
| 失败状态判定 | {{FAILURE_CRITERIA}} |
| 下游放行条件 | {{DOWNSTREAM_RELEASE_CONDITION}} |
| 状态记录位置 | `.mate/STATE.md` / `.mate/gates/node-status.md` |

### 状态流转

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> running: 前置节点 passed
    running --> passed: 成功判定通过且质量达标
    running --> retrying: 可重试失败
    retrying --> running: 重试次数未超限
    running --> waiting_user: 需要用户确认或输入
    waiting_user --> running: 用户确认
    running --> failed: 不可重试或重试超限
    running --> rolled_back: 触发回滚
```

## 2. 输入规格

### 2.1 输入来源

| 输入项 | 来源阶段 | 来源文件/路径 | 格式要求 |
|--------|---------|-------------|---------|
| {{INPUT_1_NAME}} | {{INPUT_1_SOURCE}} | {{INPUT_1_PATH}} | {{INPUT_1_FORMAT}} |
| {{INPUT_2_NAME}} | {{INPUT_2_SOURCE}} | {{INPUT_2_PATH}} | {{INPUT_2_FORMAT}} |
| {{INPUT_3_NAME}} | {{INPUT_3_SOURCE}} | {{INPUT_3_PATH}} | {{INPUT_3_FORMAT}} |

### 2.2 输入检查

- **必填项**: {{REQUIRED_INPUTS}}
- **可选默认值**: {{OPTIONAL_INPUTS}}
- **格式校验规则**: {{INPUT_VALIDATION}}
- **缺失默认行为**: {{MISSING_BEHAVIOR}}

### 2.3 依赖关系

```mermaid
flowchart LR
    A["{{PREV_STAGE}}"] -->|"{{INPUT_1_NAME}}"| B["{{STAGE_NAME}}"]
    C["{{DEP_SOURCE_1}}"] -->|"{{DEP_DATA_1}}"| B
    D["{{DEP_SOURCE_2}}"] -->|"{{DEP_DATA_2}}"| B
```

## 3. 处理逻辑

### 3.1 步骤分解

```
Step {{S1_NUM}}: {{S1_NAME}}
    ├── 条件: [{{S1_CONDITION}}]
    ├── 操作: {{S1_ACTION}}
    ├── 执行者: {{S1_ACTOR}}
    └── 输出: {{S1_OUTPUT}}

Step {{S2_NUM}}: {{S2_NAME}}
    ├── 条件: [{{S2_CONDITION}}]
    ├── 操作: {{S2_ACTION}}
    ├── 执行者: {{S2_ACTOR}}
    └── 输出: {{S2_OUTPUT}}

Step {{S3_NUM}}: {{S3_NAME}}
    ├── 条件: [{{S3_CONDITION}}]
    ├── 操作: {{S3_ACTION}}
    ├── 执行者: {{S3_ACTOR}}
    └── 输出: {{S3_OUTPUT}}
```

### 3.2 条件分支

| 分支 | 触发条件 | 路径 A | 路径 B | 判断依据 |
|------|---------|--------|--------|---------|
| {{BRANCH_1}} | {{BRANCH_1_COND}} | {{BRANCH_1_A}} | {{BRANCH_1_B}} | {{BRANCH_1_BASIS}} |
| {{BRANCH_2}} | {{BRANCH_2_COND}} | {{BRANCH_2_A}} | {{BRANCH_2_B}} | {{BRANCH_2_BASIS}} |

### 3.3 人工判断节点

| 节点 | 判断内容 | 展示给用户的信息 | 用户可选操作 | 超时处理 |
|------|---------|----------------|------------|---------|
| {{JUDGE_1}} | {{JUDGE_1_WHAT}} | {{JUDGE_1_DISPLAY}} | {{JUDGE_1_OPTIONS}} | {{JUDGE_1_TIMEOUT}} |
| {{JUDGE_2}} | {{JUDGE_2_WHAT}} | {{JUDGE_2_DISPLAY}} | {{JUDGE_2_OPTIONS}} | {{JUDGE_2_TIMEOUT}} |

## 4. 输出规格

### 4.1 输出定义

| 输出项 | 格式 | 目标文件/路径 | 下游使用 |
|--------|------|-------------|---------|
| {{OUTPUT_1_NAME}} | {{OUTPUT_1_FORMAT}} | {{OUTPUT_1_PATH}} | {{OUTPUT_1_DOWNSTREAM}} |
| {{OUTPUT_2_NAME}} | {{OUTPUT_2_FORMAT}} | {{OUTPUT_2_PATH}} | {{OUTPUT_2_DOWNSTREAM}} |

### 4.2 输出一致性要求

- {{OUTPUT_CONSISTENCY_1}}
- {{OUTPUT_CONSISTENCY_2}}
- {{OUTPUT_CONSISTENCY_3}}

### 4.3 输出质量门禁

| 检查项 | 阈值 | 检查方式 | 未通过处理 |
|--------|------|----------|------------|
| 结构完整性 | {{STRUCTURE_THRESHOLD}} | {{STRUCTURE_CHECK}} | {{STRUCTURE_FAIL_ACTION}} |
| I/O 兼容性 | {{IO_THRESHOLD}} | {{IO_CHECK}} | {{IO_FAIL_ACTION}} |
| 规则一致性 | {{RULE_THRESHOLD}} | {{RULE_CHECK}} | {{RULE_FAIL_ACTION}} |
| 业务质量 | {{BUSINESS_THRESHOLD}} | {{BUSINESS_CHECK}} | {{BUSINESS_FAIL_ACTION}} |

**综合质量分**: `{{QUALITY_FORMULA}}`
**自动放行阈值**: `quality_score >= {{QUALITY_PASS_SCORE}}`
**人工确认区间**: `{{QUALITY_REVIEW_RANGE}}`
**必须修复区间**: `quality_score < {{QUALITY_FAIL_SCORE}}`

## 5. 门禁点（Gate Points）

| 门禁点 | 位置 | 确认内容 | 确认形式 | 用户选项 | 未确认处理 |
|--------|------|---------|---------|---------|----------|
| {{GATE_1}} | Step {{GATE_1_STEP}} | {{GATE_1_CONFIRM}} | BLOCKING | {{GATE_1_OPTIONS}} | {{GATE_1_DENY}} |
| {{GATE_2}} | Step {{GATE_2_STEP}} | {{GATE_2_CONFIRM}} | BLOCKING | {{GATE_2_OPTIONS}} | {{GATE_2_DENY}} |

## 6. 异常处理

### 6.1 输入异常

| 异常场景 | 检测条件 | 处理策略 | 恢复方式 |
|---------|---------|---------|---------|
| {{EX_INPUT_1}} | {{EX_INPUT_1_DETECT}} | {{EX_INPUT_1_HANDLE}} | {{EX_INPUT_1_RECOVER}} |
| {{EX_INPUT_2}} | {{EX_INPUT_2_DETECT}} | {{EX_INPUT_2_HANDLE}} | {{EX_INPUT_2_RECOVER}} |

### 6.2 工具异常

| 异常场景 | 检测条件 | 处理策略 | 恢复方式 |
|---------|---------|---------|---------|
| {{EX_TOOL_1}} | {{EX_TOOL_1_DETECT}} | {{EX_TOOL_1_HANDLE}} | {{EX_TOOL_1_RECOVER}} |
| {{EX_TOOL_2}} | {{EX_TOOL_2_DETECT}} | {{EX_TOOL_2_HANDLE}} | {{EX_TOOL_2_RECOVER}} |

### 6.2.1 重试策略

| 场景 | 是否重试 | 最大次数 | 退避策略 | 每次重试前动作 | 超限后动作 |
|------|:-------:|:-------:|----------|----------------|------------|
| {{RETRY_SCENE_1}} | {{RETRYABLE_1}} | {{MAX_RETRY_1}} | {{BACKOFF_1}} | {{PRE_RETRY_ACTION_1}} | {{RETRY_EXHAUSTED_ACTION_1}} |
| {{RETRY_SCENE_2}} | {{RETRYABLE_2}} | {{MAX_RETRY_2}} | {{BACKOFF_2}} | {{PRE_RETRY_ACTION_2}} | {{RETRY_EXHAUSTED_ACTION_2}} |

### 6.2.2 工具依赖治理

| 工具/Skill | 检测命令 | 最低要求 | 自动安装 | 安装确认 | 不可用降级 | 安全影响 |
|------------|----------|----------|:-------:|----------|------------|----------|
| {{TOOL_1}} | `{{TOOL_1_DETECT}}` | {{TOOL_1_REQUIREMENT}} | {{TOOL_1_AUTO_INSTALL}} | {{TOOL_1_INSTALL_CONFIRM}} | {{TOOL_1_FALLBACK}} | {{TOOL_1_SECURITY}} |
| {{TOOL_2}} | `{{TOOL_2_DETECT}}` | {{TOOL_2_REQUIREMENT}} | {{TOOL_2_AUTO_INSTALL}} | {{TOOL_2_INSTALL_CONFIRM}} | {{TOOL_2_FALLBACK}} | {{TOOL_2_SECURITY}} |

### 6.3 回滚方案

- **回滚触发条件**: {{ROLLBACK_TRIGGER}}
- **回滚范围**: {{ROLLBACK_SCOPE}}
- **回滚步骤**:
  1. {{ROLLBACK_STEP_1}}
  2. {{ROLLBACK_STEP_2}}
  3. {{ROLLBACK_STEP_3}}
- **回滚验证**: {{ROLLBACK_VERIFY}}

## 7. I/O 兼容性检查表

| 检查项 | 上游确认 | 本阶段确认 | 下游确认 | 状态 |
|--------|:-------:|:---------:|:-------:|:---:|
| 输入格式与上游输出匹配 | ✅ | — | — | {{IO_CHECK_1}} |
| 本阶段输出声明匹配 | — | ✅ | — | {{IO_CHECK_2}} |
| 本阶段输出可被下游消费 | — | — | ✅ | {{IO_CHECK_3}} |
| 所有字段定义一致 | ✅ | ✅ | ✅ | {{IO_CHECK_4}} |
| 可选字段有默认值 | — | ✅ | — | {{IO_CHECK_5}} |

---

*本文件由 mate-skill 自动生成，最后更新于 {{DATE}}。*
