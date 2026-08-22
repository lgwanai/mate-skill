# {{SKILL_NAME}} — 逐步骤真实测试计划

> **版本**: v{{VERSION}} | **来源**: {{SPEC_SOURCE}} | **最后更新**: {{DATE}}

## 发行标准

| 指标 | 要求 |
|------|------|
| 启用步骤覆盖率 | 100% |
| 启用用例执行率 | 100% |
| 最终通过率 | 100% |
| 证据完整率 | 100% |
| `waiting_user / retrying / failed` | 0 |

纯静态检查、mock 或 Agent 自评不得计为真实测试通过。

## 测试用例

### {{TEST_ID}} — {{TEST_SCENARIO}}

```yaml
test_id: "{{TEST_ID}}"
step_id: "{{STEP_ID}}"
test_type: "{{TEST_TYPE}}"
status: "pending"
preconditions: "{{PRECONDITIONS}}"
input_source: "{{INPUT_SOURCE}}"
input_data_or_request: "{{INPUT_DATA_OR_REQUEST}}"
execution_method: "{{EXECUTION_METHOD}}"
expected_output: "{{EXPECTED_OUTPUT}}"
assertions:
  - "{{ASSERTION_1}}"
  - "{{ASSERTION_2}}"
evidence_required:
  - "{{EVIDENCE_1}}"
cleanup: "{{CLEANUP}}"
destructive: {{DESTRUCTIVE}}
approval_required: {{APPROVAL_REQUIRED}}
timeout_seconds: {{TIMEOUT_SECONDS}}
retry_limit: {{RETRY_LIMIT}}
```

## 用户输入请求

| 测试 ID | 步骤 ID | 所需输入 | 格式 | 无法构造原因 | 保存位置 | 清理方式 | 状态 |
|---------|---------|----------|------|--------------|----------|----------|------|
| {{TEST_ID}} | {{STEP_ID}} | {{REQUIRED_INPUT}} | {{INPUT_FORMAT}} | {{WHY_USER_REQUIRED}} | {{INPUT_PATH}} | {{CLEANUP}} | pending |

---

*本文件由 mate-skill 自动生成。每个启用步骤至少对应一个启用测试用例。*
