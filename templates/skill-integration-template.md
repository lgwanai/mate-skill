# {{SKILL_NAME}} — 外部技能集成文档

> **版本**: v{{VERSION}} | **最后更新**: {{DATE}} | **集成技能数**: {{SKILL_COUNT}}

## 一、集成总览

| # | Skill 名称 | 类型 | 调用阶段 | 安装状态 | 降级方案 | 检测命令 |
|---|-----------|------|---------|:-------:|---------|---------|
| {{S_NUM}} | {{S_NAME}} | {{S_TYPE}} | {{S_PHASE}} | {{S_INSTALLED}} | {{S_FALLBACK}} | `{{S_DETECT_CMD}}` |

## 一点五、工具治理登记

| Skill/工具 | 用途边界 | 最低要求 | 自动安装能力 | 安装确认策略 | 不可安装处理 | 运行时失败策略 | 安全影响 |
|------------|----------|----------|--------------|--------------|--------------|----------------|----------|
| {{S_NAME_1}} | {{S_SCOPE_1}} | {{S_REQUIREMENT_1}} | {{S_AUTO_INSTALL_1}} | {{S_INSTALL_CONFIRM_1}} | {{S_CANNOT_INSTALL_1}} | {{S_RUNTIME_FAILURE_1}} | {{S_SECURITY_1}} |
| {{S_NAME_2}} | {{S_SCOPE_2}} | {{S_REQUIREMENT_2}} | {{S_AUTO_INSTALL_2}} | {{S_INSTALL_CONFIRM_2}} | {{S_CANNOT_INSTALL_2}} | {{S_RUNTIME_FAILURE_2}} | {{S_SECURITY_2}} |

工具调用前必须按以下顺序执行：

1. 检查本登记表是否存在该工具。
2. 执行检测命令并确认版本/能力满足要求。
3. 如果缺失且支持自动安装，展示安装计划并 **STOP and WAIT** 等待用户确认。
4. 如果缺失且不能自动安装，输出安装命令并标记 `waiting_user_install`。
5. 如果用户拒绝安装、安装失败或无权限安装，执行已登记降级方案。
6. 将检测、安装、降级和调用结果写入 `STATE.md`。

## 二、检测脚本

### 一键检测所有依赖

```bash
#!/bin/bash
# {{SKILL_PREFIX}}-deps-check.sh — 一键检测所有外部技能可用性

PASS=0
FAIL=0

echo "===== {{SKILL_NAME}} 外部依赖检测 ====="
echo "检测时间: $(date)"
echo ""

# {{S_DETECT_DESC_1}}
{{S_DETECT_CMD_1}}
if [ $? -eq 0 ]; then
  echo "  ✅ {{S_NAME_1}} — 可用"
  PASS=$((PASS+1))
else
  echo "  ❌ {{S_NAME_1}} — 不可用"
  FAIL=$((FAIL+1))
fi

# {{S_DETECT_DESC_2}}
{{S_DETECT_CMD_2}}
if [ $? -eq 0 ]; then
  echo "  ✅ {{S_NAME_2}} — 可用"
  PASS=$((PASS+1))
else
  echo "  ❌ {{S_NAME_2}} — 不可用"
  FAIL=$((FAIL+1))
fi

echo ""
echo "===== 结果: $PASS 可用, $FAIL 不可用 ====="
exit $FAIL
```

### 逐 Skill 检测命令

| Skill | 检测命令 | 预期输出 |
|-------|---------|---------|
| {{S_NAME_1}} | `{{S_DETECT_1}}` | `{{S_EXPECTED_1}}` |
| {{S_NAME_2}} | `{{S_DETECT_2}}` | `{{S_EXPECTED_2}}` |
| {{S_NAME_3}} | `{{S_DETECT_3}}` | `{{S_EXPECTED_3}}` |

## 三、安装指南

### {{S_NAME_1}}

**安装方式**: {{S_INSTALL_METHOD_1}}

```bash
{{S_INSTALL_CMD_1}}
```

**验证安装**:

```bash
{{S_VERIFY_CMD_1}}
```

**最低版本要求**: {{S_MIN_VERSION_1}}

**自动安装计划**:

| 项 | 内容 |
|----|------|
| 是否支持自动安装 | {{S_AUTO_INSTALL_SUPPORTED_1}} |
| 安装动作 | {{S_INSTALL_ACTION_1}} |
| 写入路径/权限 | {{S_INSTALL_PERMISSION_1}} |
| 预计耗时 | {{S_INSTALL_TIME_1}} |
| 安装失败降级 | {{S_INSTALL_FAIL_FALLBACK_1}} |

---

### {{S_NAME_2}}

**安装方式**: {{S_INSTALL_METHOD_2}}

```bash
{{S_INSTALL_CMD_2}}
```

**验证安装**:

```bash
{{S_VERIFY_CMD_2}}
```

**最低版本要求**: {{S_MIN_VERSION_2}}

**自动安装计划**:

| 项 | 内容 |
|----|------|
| 是否支持自动安装 | {{S_AUTO_INSTALL_SUPPORTED_2}} |
| 安装动作 | {{S_INSTALL_ACTION_2}} |
| 写入路径/权限 | {{S_INSTALL_PERMISSION_2}} |
| 预计耗时 | {{S_INSTALL_TIME_2}} |
| 安装失败降级 | {{S_INSTALL_FAIL_FALLBACK_2}} |

---

### {{S_NAME_3}}

**安装方式**: {{S_INSTALL_METHOD_3}}

```bash
{{S_INSTALL_CMD_3}}
```

**验证安装**:

```bash
{{S_VERIFY_CMD_3}}
```

**最低版本要求**: {{S_MIN_VERSION_3}}

## 四、降级策略

| Skill | 不可用时的影响 | 自动降级 | 可执行降级方案 | 降级验证 |
|-------|--------------|:-------:|----------------|----------|
| {{S_NAME_1}} | {{S_IMPACT_1}} | {{S_AUTO_FALLBACK_1}} | {{S_EXECUTABLE_FALLBACK_1}} | {{S_FALLBACK_VERIFY_1}} |
| {{S_NAME_2}} | {{S_IMPACT_2}} | {{S_AUTO_FALLBACK_2}} | {{S_EXECUTABLE_FALLBACK_2}} | {{S_FALLBACK_VERIFY_2}} |
| {{S_NAME_3}} | {{S_IMPACT_3}} | {{S_AUTO_FALLBACK_3}} | {{S_EXECUTABLE_FALLBACK_3}} | {{S_FALLBACK_VERIFY_3}} |

> 降级方案不得写「手动处理」。如果必须由用户补充信息，必须写清楚表单字段、保存路径、恢复命令和验证方式。

### 降级触发条件

- **安装检测失败**: 检测脚本返回非零退出码
- **运行时错误**: 调用外部 Skill 时工具返回错误
- **超时**: 外部 Skill 在 {{TIMEOUT_SECONDS}} 秒内无响应

### 降级执行流程

```mermaid
flowchart TB
    START["调用外部 Skill {{S_EXAMPLE_NAME}}"] --> CHECK{"安装检测通过？"}
    CHECK -->|"✅ 是"| EXEC["执行调用"]
    CHECK -->|"❌ 否"| FALLBACK["激活降级方案"]
    EXEC --> SUCCESS{"执行成功？"}
    SUCCESS -->|"✅ 是"| DONE["正常完成"]
    SUCCESS -->|"❌ 否"| FALLBACK
    FALLBACK --> NOTIFY{"需要通知用户？"}
    NOTIFY -->|"✅ 是"| STOP["STOP and WAIT<br/>展示降级方案<br/>等待用户确认"]
    NOTIFY -->|"❌ 否"| AUTO["自动执行降级<br/>记录到 STATE.md"]
    STOP --> USER_CONFIRM["用户确认"]
    AUTO --> DONE_FALLBACK["降级完成<br/>记录日志"]
    USER_CONFIRM --> DONE_FALLBACK
```

## 五、调用 I/O 定义

### {{S_NAME_1}}

| 属性 | 内容 |
|------|------|
| **调用命令** | `{{S_CALL_CMD_1}}` |
| **输入参数** | {{S_INPUT_1}} |
| **输出格式** | {{S_OUTPUT_1}} |
| **调用频率** | {{S_FREQ_1}} |
| **超时设置** | {{S_TIMEOUT_1}} |

**使用示例**:

```bash
{{S_EXAMPLE_CMD_1}}
```

### {{S_NAME_2}}

| 属性 | 内容 |
|------|------|
| **调用命令** | `{{S_CALL_CMD_2}}` |
| **输入参数** | {{S_INPUT_2}} |
| **输出格式** | {{S_OUTPUT_2}} |
| **调用频率** | {{S_FREQ_2}} |
| **超时设置** | {{S_TIMEOUT_2}} |

**使用示例**:

```bash
{{S_EXAMPLE_CMD_2}}
```

## 六、故障排查

| 症状 | 可能原因 | 排查步骤 |
|------|---------|---------|
| {{S_SYMPTOM_1}} | {{S_CAUSE_1}} | {{S_TROUBLESHOOT_1}} |
| {{S_SYMPTOM_2}} | {{S_CAUSE_2}} | {{S_TROUBLESHOOT_2}} |

---

*本文件由 mate-skill 自动生成，最后更新于 {{DATE}}。*
