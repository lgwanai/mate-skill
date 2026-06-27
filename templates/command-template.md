---
name: {{SKILL_PREFIX}}-{{COMMAND_NAME}}
description: "{{COMMAND_DESCRIPTION}}"
argument-hint: "{{COMMAND_ARGS}}"
---

# /{{SKILL_PREFIX}}-{{COMMAND_NAME}} — {{COMMAND_CN_NAME}}

## 概述

{{COMMAND_OVERVIEW}}

**在整个流程中的位置**: {{COMMAND_POSITION}}

**前置条件**: {{PRECONDITIONS}}

## 工作流

### 步骤 1: {{STEP_1_NAME}}

{{STEP_1_DESCRIPTION}}

```bash
{{STEP_1_COMMAND}}
```

**产出校验**:

{{STEP_1_CHECK}}

> **BLOCKING gate**: {{STEP_1_GATE}}
> 确认内容: {{STEP_1_CONFIRM}}

---

### 步骤 2: {{STEP_2_NAME}}

{{STEP_2_DESCRIPTION}}

```bash
{{STEP_2_COMMAND}}
```

**产出校验**:

{{STEP_2_CHECK}}

---

### 步骤 3: {{STEP_3_NAME}}

{{STEP_3_DESCRIPTION}}

**可选分支**:
- 分支 A (默认): {{BRANCH_A}}
- 分支 B (可选): {{BRANCH_B}}

```bash
{{STEP_3_COMMAND}}
```

> **BLOCKING gate**: {{STEP_3_GATE}}
> 确认内容: {{STEP_3_CONFIRM}}

---

### 步骤 4: 更新项目文件

1. 更新 `{{PROJECT_DIR}}/STATE.md`
   - 最近操作: {{COMMAND_CN_NAME}}
   - 当前阶段: {{CURRENT_PHASE}}
   - 版本号: v{{VERSION_NEXT}}
   - 下一步建议: {{NEXT_STEP}}

2. 保存全部变更文件

### 步骤 5: 完成

```
✅ {{COMMAND_CN_NAME}} 完成！

📊 本次操作摘要：
{{SUMMARY_LINE_1}}
{{SUMMARY_LINE_2}}
{{SUMMARY_LINE_3}}

📁 产出文件：
- {{OUTPUT_FILE_1}}
- {{OUTPUT_FILE_2}}

🚀 下一步：
 - {{NEXT_STEP_1}}
 - {{NEXT_STEP_2}}
```

## 产出物

- {{OUTPUT_FILE_1}} — {{OUTPUT_DESC_1}}
- {{OUTPUT_FILE_2}} — {{OUTPUT_DESC_2}}
- {{PROJECT_DIR}}/STATE.md — 状态更新

## 关键规则

- {{KEY_RULE_1}}
- {{KEY_RULE_2}}
- {{KEY_RULE_3}}
- {{KEY_RULE_4}}

## 错误处理

| 错误场景 | 处理方式 |
|---------|---------|
| {{ERR_SCENE_1}} | {{ERR_HANDLING_1}} |
| {{ERR_SCENE_2}} | {{ERR_HANDLING_2}} |
