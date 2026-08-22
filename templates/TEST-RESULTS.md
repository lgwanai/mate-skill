# {{SKILL_NAME}} — 逐步骤真实测试结果

> **版本**: v{{VERSION}} | **测试批次**: {{TEST_RUN_ID}} | **最后更新**: {{DATE}}

## 汇总

| 指标 | 结果 | 发行标准 | 状态 |
|------|------|----------|:----:|
| 启用步骤数 | {{STEP_COUNT}} | — | — |
| 已覆盖步骤数 | {{COVERED_STEP_COUNT}} | = 启用步骤数 | {{COVERAGE_STATUS}} |
| 步骤覆盖率 | {{STEP_COVERAGE}} | 100% | {{COVERAGE_STATUS}} |
| 启用用例数 | {{TEST_COUNT}} | — | — |
| 已执行用例数 | {{EXECUTED_TEST_COUNT}} | = 启用用例数 | {{EXECUTION_STATUS}} |
| 最终通过率 | {{PASS_RATE}} | 100% | {{PASS_STATUS}} |
| 证据完整率 | {{EVIDENCE_RATE}} | 100% | {{EVIDENCE_STATUS}} |
| 未清理高影响数据 | {{UNCLEANED_COUNT}} | 0 | {{CLEANUP_STATUS}} |

## 用例结果

### {{TEST_ID}} — {{STEP_ID}}

```yaml
test_id: "{{TEST_ID}}"
step_id: "{{STEP_ID}}"
status: "passed | failed | retrying | waiting_user"
started_at: "{{STARTED_AT}}"
ended_at: "{{ENDED_AT}}"
executor: "{{EXECUTOR}}"
input_source: "{{INPUT_SOURCE}}"
input_fingerprint: "{{INPUT_FINGERPRINT}}"
execution_method: "{{ACTUAL_EXECUTION_METHOD}}"
exit_status: "{{EXIT_STATUS}}"
actual_output: "{{ACTUAL_OUTPUT}}"
retry_count: {{RETRY_COUNT}}
cleanup_result: "{{CLEANUP_RESULT}}"
```

| 断言 | 预期 | 实际 | 状态 |
|------|------|------|:----:|
| {{ASSERTION_1}} | {{EXPECTED_1}} | {{ACTUAL_1}} | {{ASSERTION_STATUS_1}} |

| 证据 | 路径 | SHA-256 | 状态 |
|------|------|---------|:----:|
| {{EVIDENCE_NAME_1}} | {{EVIDENCE_PATH_1}} | `{{EVIDENCE_SHA256_1}}` | {{EVIDENCE_STATUS_1}} |

## 受影响重测

| 规格变更 | 直接受影响步骤 | 下游步骤 | 重测用例 | 结果 |
|----------|----------------|----------|----------|------|
| {{SPEC_CHANGE}} | {{DIRECT_STEPS}} | {{DOWNSTREAM_STEPS}} | {{RETEST_IDS}} | {{RETEST_RESULT}} |

## 发行判定

`{{RELEASE_TEST_STATUS}}`

只有覆盖率、执行率、通过率和证据完整率全部为 100%，且无未解决状态或高影响残留时，才能填写 `passed`。
