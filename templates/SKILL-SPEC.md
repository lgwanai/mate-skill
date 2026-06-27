# SKILL-SPEC: {{SKILL_NAME}} — 外部技能集成规格

> **项目**: {{PROJECT_DIR}} | **技能名**: {{SKILL_NAME}}
> **版本**: v{{VERSION}} | **创建日期**: {{DATE}} | **最后更新**: {{DATE}}

## 1. 技能标识

| 属性 | 内容 |
|------|------|
| 技能名称 | {{SKILL_NAME}} |
| 技能类型 | 内置 / 社区 / MCP / 外部项目 |
| 来源仓库 | {{SKILL_REPO}} |
| 仓库路径 | {{SKILL_PATH}} |
| SKILL.md 路径 | {{SKILL_MD_PATH}} |
| 核心入口文件 | {{SKILL_ENTRY}} |
| 依赖项 | {{SKILL_DEPS}} |
| 所属阶段 | {{SKILL_PHASES}} |

## 2. 调用时机

### 2.1 调用映射

| 调用场景 | 阶段 | 步骤编号 | 调用频率 | 同步/异步 |
|---------|------|:-------:|:-------:|:--------:|
| {{CALL_SCENE_1}} | {{CALL_PHASE_1}} | Step {{CALL_STEP_1}} | {{CALL_FREQ_1}} | {{CALL_MODE_1}} |
| {{CALL_SCENE_2}} | {{CALL_PHASE_2}} | Step {{CALL_STEP_2}} | {{CALL_FREQ_2}} | {{CALL_MODE_2}} |

### 2.2 调用条件

- {{CALL_CONDITION_1}}
- {{CALL_CONDITION_2}}
- {{CALL_CONDITION_3}}

### 2.3 调用方式

```bash
# {{CALL_SCENE_1}}
{{CALL_COMMAND_1}}

# {{CALL_SCENE_2}}
{{CALL_COMMAND_2}}
```

## 3. I/O 定义

### 3.1 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 | 来源 |
|------|------|:---:|:-----:|------|------|
| {{PARAM_1}} | {{PARAM_1_TYPE}} | {{PARAM_1_REQUIRED}} | {{PARAM_1_DEFAULT}} | {{PARAM_1_DESC}} | {{PARAM_1_SOURCE}} |
| {{PARAM_2}} | {{PARAM_2_TYPE}} | {{PARAM_2_REQUIRED}} | {{PARAM_2_DEFAULT}} | {{PARAM_2_DESC}} | {{PARAM_2_SOURCE}} |
| {{PARAM_3}} | {{PARAM_3_TYPE}} | {{PARAM_3_REQUIRED}} | {{PARAM_3_DEFAULT}} | {{PARAM_3_DESC}} | {{PARAM_3_SOURCE}} |

### 3.2 输出格式

| 输出字段 | 类型 | 说明 | 下游用途 |
|---------|------|------|---------|
| {{OUTPUT_FIELD_1}} | {{OUTPUT_FIELD_1_TYPE}} | {{OUTPUT_FIELD_1_DESC}} | {{OUTPUT_FIELD_1_USE}} |
| {{OUTPUT_FIELD_2}} | {{OUTPUT_FIELD_2_TYPE}} | {{OUTPUT_FIELD_2_DESC}} | {{OUTPUT_FIELD_2_USE}} |

### 3.3 输入输出示例

**输入示例**:

```json
{{INPUT_EXAMPLE}}
```

**输出示例**:

```json
{{OUTPUT_EXAMPLE}}
```

## 4. 安装状态与策略

### 4.1 当前安装状态

| 检查项 | 结果 |
|--------|:----:|
| SKILL.md 存在 | {{SKILL_MD_EXISTS}} |
| 入口文件存在 | {{SKILL_ENTRY_EXISTS}} |
| 依赖已安装 | {{SKILL_DEPS_INSTALLED}} |
| 可正常调用 | {{SKILL_CALLABLE}} |
| 整体状态 | {{SKILL_STATUS}} |

### 4.2 检测命令

```bash
# 检测命令
{{DETECT_COMMAND}}

# 检测预期输出
{{DETECT_EXPECTED}}
```

### 4.3 安装策略

| 维度 | 策略 |
|------|------|
| 安装方式 | 自动安装 / 提示安装 / 跳过 |
| 安装命令 | {{INSTALL_COMMAND}} |
| 安装后的验证命令 | {{VERIFY_COMMAND}} |
| 是否需要用户配置 | {{NEEDS_CONFIG}} |
| 配置说明 | {{CONFIG_GUIDE}} |
| 预计安装耗时 | {{INSTALL_TIME}} |

### 4.4 安装步骤

```bash
# 步骤 1: 克隆仓库
{{INSTALL_STEP_1}}

# 步骤 2: 安装依赖
{{INSTALL_STEP_2}}

# 步骤 3: 配置（如需）
{{INSTALL_STEP_3}}

# 步骤 4: 验证
{{INSTALL_STEP_4}}
```

## 5. 降级方案

### 5.1 降级触发条件

| 触发条件 | 检测方式 | 优先级 |
|---------|---------|:-----:|
| {{FALLBACK_TRIGGER_1}} | {{FALLBACK_DETECT_1}} | {{FALLBACK_PRIORITY_1}} |
| {{FALLBACK_TRIGGER_2}} | {{FALLBACK_DETECT_2}} | {{FALLBACK_PRIORITY_2}} |

### 5.2 降级方案详述

**{{SKILL_NAME}} 不可用时的降级方案**:

| 等级 | 方案名称 | 具体操作 | 对输出的影响 | 是否需要用户确认 |
|:----:|---------|---------|:----------:|:--------------:|
| A | {{FALLBACK_A_NAME}} | {{FALLBACK_A_ACTION}} | {{FALLBACK_A_IMPACT}} | {{FALLBACK_A_CONFIRM}} |
| B | {{FALLBACK_B_NAME}} | {{FALLBACK_B_ACTION}} | {{FALLBACK_B_IMPACT}} | {{FALLBACK_B_CONFIRM}} |
| C | {{FALLBACK_C_NAME}} | {{FALLBACK_C_ACTION}} | {{FALLBACK_C_IMPACT}} | {{FALLBACK_C_CONFIRM}} |

### 5.3 降级执行脚本

```bash
# {{SKILL_NAME}} 降级脚本
# 由调用方在检测到不可用时执行

{{FALLBACK_SCRIPT}}
```

### 5.4 降级后的记录

每次降级执行后，在 `{{PROJECT_DIR}}/STATE.md` 中记录：

- **降级时间**: {{DATE}}
- **触发场景**: {{FALLBACK_SCENE}}
- **降级方案**: {{FALLBACK_USED}}
- **降级结果**: 成功 / 部分成功 / 失败
- **对后续阶段的影响**: {{FALLBACK_DOWNSTREAM_IMPACT}}

## 6. 风险评估

| 风险 | 概率 | 影响程度 | 缓解措施 |
|------|:----:|:-------:|---------|
| {{RISK_1}} | {{RISK_1_PROB}} | {{RISK_1_IMPACT}} | {{RISK_1_MITIGATION}} |
| {{RISK_2}} | {{RISK_2_PROB}} | {{RISK_2_IMPACT}} | {{RISK_2_MITIGATION}} |

## 7. 变更记录

| 版本 | 日期 | 变更内容 | 变更人 |
|:----:|:----:|---------|:-----:|
| v0.1 | {{DATE}} | 初始定义 | mate-skill |
| v{{VERSION}} | {{DATE}} | {{CHANGE_DESC}} | mate-skill |

---

*本文件由 mate-skill 自动生成，最后更新于 {{DATE}}。*
