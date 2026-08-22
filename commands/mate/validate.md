---
name: mate-validate
description: "交叉质检已生成的 Skill 文件（一致性 + 完整性）"
argument-hint: ""
---

# /mate-validate — 交叉质检已生成的 Skill 文件

## 概述

启动两个独立 Agent 对已生成的 Skill 文件做交叉校验。Agent A 检查一致性（命令路由是否与 commands/ 目录一致），Agent B 检查完整性（BLOCKING gate、降级方案、I/O 链路）。输出通过/警告/失败评级和具体修复建议。

参考 `workflows/validate-skill.md`。

## 工作流

### 第 1 步：检查生成产物

1. 如果没有活动项目，提示先执行 `/mate-init` 或 `/mate-select`
2. 验证 `exports/` 目录是否存在且包含已生成的文件
3. 如果 exports/ 为空或不存在，提示「尚未生成 Skill 文件，请先执行 `/mate-build`」
4. 读取 `.mate/STATE.md` 获取上次构建记录，确认构建版本

### 第 2 步：启动 Agent A — 一致性检查

启动一个独立 Agent 对以下维度做一致性检查：

**维度 1：命令路由一致性**
- SKILL.md 中「命令路由」节列出的命令是否与 `exports/commands/{prefix}/` 下的文件一一对应？
- 是否存在有文件但 SKILL.md 未列出的命令？
- 是否存在 SKILL.md 列出但缺少文件的命令？

**维度 2：Workflow 与命令一致性**
- 每个命令文件引用的 workflow 是否在 `exports/workflows/` 中存在？
- 命令文件中的步骤描述是否与对应 workflow 文件内容一致？

**维度 3：命令前缀一致性**
- 所有命令文件是否使用统一的前缀（如 `digit-`）？
- 命令名称格式是否一致（全小写连字符式）？

**维度 4：引用完整性**
- 所有跨文件引用（相对路径、文件名）是否有效？
- 是否存在死链或引用不存在的文件？

Agent A 输出格式：

```json
{
  "findings": [
    {
      "dimension": "命令路由一致性",
      "severity": "error|warning|pass",
      "detail": "SKILL.md 列出了命令 /mate-doctor，但 exports/commands/mate/ 下缺少 doctor.md",
      "file": "exports/SKILL.md",
      "suggest": "创建 commands/mate/doctor.md 或在 SKILL.md 中移除该路由"
    }
  ],
  "summary": {
    "pass": 8,
    "warning": 2,
    "error": 1,
    "overall": "has_errors"
  }
}
```

### 第 3 步：启动 Agent B — 完整性检查

启动另一个独立 Agent 对以下维度做完整性检查：

**维度 1：BLOCKING gate 配置**
- 每个命令文件中需要 BLOCKING gate 的位置是否都有「✋ STOP and WAIT」标记？
- 每个 BLOCKING gate 是否有明确的确认提示词？
- 确认后是否有「继续」或「终止」的分支处理？

**维度 2：外部 Skill 降级方案**
- 每个外部 Skill 调用是否有对应的检测代码或检测命令？
- 每个调用点是否有降级方案（fallback plan）？
- 降级方案是否具体可执行（拒绝「手动处理」类模糊描述）？

**维度 3：I/O 链路完整性**
- 从输入到输出的全链路是否有断点？
- 每个阶段的 I/O 是否前后衔接（上一阶段输出 = 下一阶段输入）？
- 是否有输入未定义来源或输出未定义去向的情况？

**维度 4：文件结构完整性**
- 每个文件是否包含 YAML frontmatter（name, description, argument-hint）？
- 每个文件是否包含「概述」「工作流」「产出物」「关键规则」四个必要节？
- Workflow 文件是否有明确的步骤编号？

**维度 5：逐步骤真实测试证据**
- `.mate/tests/test-plan.md` 是否覆盖 exports 中所有启用 workflow 步骤？
- `.mate/tests/test-results.md` 的覆盖率、执行率和通过率是否均为 100%？
- 每个 passed 用例是否有实际执行方法、断言、证据路径和 SHA-256？
- 是否存在只做静态检查、mock 或 Agent 自评却标记 passed 的用例？
- `.mate/tests/package-replay-results.md` 是否证明暂存 Skill 已逐步骤复测通过？

Agent B 输出格式：

```json
{
  "findings": [
    {
      "dimension": "外部 Skill 降级方案",
      "severity": "error|warning|pass",
      "detail": "文件 edit-flow.md 中调用了 lark-im Skill，但没有检测命令和降级方案",
      "file": "exports/workflows/edit-flow.md",
      "suggest": "添加 lark-im 的可用性检测命令和具体降级方案"
    }
  ],
  "summary": {
    "pass": 6,
    "warning": 3,
    "error": 2,
    "overall": "has_errors"
  }
}
```

### 第 4 步：汇总校验结果

收集两个 Agent 的输出，合并展示：

```
## 交叉质检报告
总体评级: ⚠️ 有警告 | 一致性: ✅ Pass | 完整性: ⚠️ Warning

Agent A:
| 维度 | 结果 | 说明 |
|------|------|------|
| 命令路由 | ✅ 8/8 | SKILL.md 与 commands/ 一致 |
| Workflow 一致性 | ✅ 5/5 | 所有引用有效 |
| 前缀一致性 | ✅ | 全部 digit- |
| 引用完整性 | ✅ | 无死链 |

Agent B:
| 维度 | 结果 | 说明 |
|------|------|------|
| BLOCKING gate | ✅ 6/6 | 全部正确配置 |
| 外部 Skill 降级 | ⚠️ | 2 处缺少检测命令 |
| I/O 链路完整性 | ✅ 5/5 | 全部连通 |
| 文件结构 | ✅ | YAML + 4 节齐全 |

⚠️ 修复建议:
1. workflows/edit-flow.md → 添加 lark-im 检测命令
   /mate-add-skill lark-im --stage 审批流程 --step 通知
```

### 第 5 步：处理校验结果

根据校验结果执行不同操作：

**全部通过（Pass）**：
- 输出「恭喜，所有检查通过！」
- 标记项目为已校验状态
- 更新 STATE.md 记录校验通过
- 提示用户下一步可使用 `/mate-install` 安装或 `/mate-export` 导出

**有警告（Warning）**：
- 输出警告详情和修复建议
- 询问用户是否要立即修复
- 如果用户选择修复，引导使用对应的命令修复
- 修复后重新运行 `/mate-validate`

**有失败（Error）**：
- 输出失败详情和影响
- 标记为「不可发行」
- 建议用户按修复建议逐一修复
- 修复后必须重新运行 `/mate-validate`

### 第 6 步：更新 STATE.md

```markdown
## 校验记录
- 校验时间: {ISO 时间戳}
- 构建版本: {版本号}
- Agent A（一致性）: {通过 / 有警告 / 有失败}
- Agent B（完整性）: {通过 / 有警告 / 有失败}
- 总体评级: {全部通过 / 有警告 / 有失败}
- 校验状态: {已校验 / 待修复}
```

递增版本号。如果全部通过，在 STATE.md 中添加 `validated: true` 标记，否则标记 `validated: false`。

## 产出物

- 控制台输出交叉质检报告（通过/警告/失败 + 修复建议）
- `.mate/STATE.md` — 更新校验记录和状态标记
- `.mate/tests/test-results.md` — 逐步骤真实测试证据
- `.mate/tests/package-replay-results.md` — 封装后复测证据

## 关键规则

- 两个 Agent 必须独立运行，互不干扰，Agent A 和 Agent B 的检查维度不同
- Agent 输出必须结构化（JSON 格式），便于汇总展示
- 每个发现项必须有 severity（pass/warning/error）、detail 和 suggest（修复建议）
- 有 error 时标记为「不可发行」，必须修复后才能安装或导出
- 测试覆盖率、执行率、通过率或证据完整率低于 100% 时必须标记为「不可发行」
- 修复建议必须可操作（包含具体命令或文件修改路径）
- 校验不覆盖项目本身，只检查 exports/ 中的生成文件
- 如果 exports/ 为空，必须提示先执行 `/mate-build`，不得直接报告 0 个问题
- 如果多个批次有校验问题，按严重级别排序展示（error 优先于 warning）
