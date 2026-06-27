# 示例：审批助手 — 数字员工输出展示

> **说明**：本目录展示 mate-skill 第 6 轮生成后的完整数字员工项目结构。这是一个最小但完整的示例，展示了"审批助手"（approval-bot）数字员工的最终形态。
>
> **完整构建过程**请参考 `playbooks/create-approval-flow.md`。

---

## 一、项目目录结构

生成的数字员工项目位于 `exports/` 目录，结构如下：

```
approval-bot/
├── SKILL.md                        # 总章程 + 规则 + 命令路由
├── CLAUDE.md                       # Claude Code 轻入口
├── AGENTS.md                       # 多 Agent 支持入口
├── commands/approval/              # 8 条命令定义
│   ├── apply.md                    # 提交请假申请
│   ├── pending.md                  # 查看待审批列表
│   ├── review.md                   # 审批决策
│   ├── status.md                   # 查看申请状态
│   ├── history.md                  # 查看审批链
│   ├── rule.md                     # 查看审批规则
│   ├── archive.md                  # 触发归档
│   └── notify.md                   # 重新发送通知
├── workflows/                      # 工作流文件
│   ├── apply.md
│   ├── pending.md
│   ├── review.md
│   ├── status.md
│   ├── history.md
│   ├── rule.md
│   ├── archive.md
│   └── notify.md
├── templates/
│   ├── apply-form.md.tmpl          # 申请表单模板
│   ├── approval-result.md.tmpl     # 审批结果模板
│   └── notification.md.tmpl        # 通知模板
├── references/
│   ├── methodology.md
│   ├── quality-gates.md
│   └── approval-rules.md
├── playbooks/
│   └── usage.md
└── scripts/
    └── install.sh                  # 安装脚本
```

**文件统计**：

| 类型 | 数量 |
|------|:----:|
| 入口文件 (SKILL.md, CLAUDE.md, AGENTS.md) | 3 |
| 命令文件 (commands/) | 8 |
| 工作流文件 (workflows/) | 8 |
| 模板文件 (templates/) | 3 |
| 参考文件 (references/) | 3 |
| 场景剧本 (playbooks/) | 1 |
| 脚本 (scripts/) | 1 |
| **总计** | **27** |

---

## 二、核心文件预览

### 1. SKILL.md（总章程，约 90 行）

SKILL.md 是数字员工的"宪法"，定义了规则、命令路由、执行协议。

```markdown
---
name: approval-bot
description: "请假申请的多级审批流程管理，支持条件路由和状态跟踪"
---

# 审批助手

请假申请的多级审批流程管理。支持员工提交请假申请，经过直属上级审批、
部门负责人审批（超过 3 天）、HR 备案，最后通知员工审批结果。

## 必须遵守

1. **中文优先**：所有审批通知、命令交互使用中文
2. **先落盘再继续**：每步审批决策必须先写入本地文件再继续
3. **BLOCKING gate**：审批节点必须暂停等待用户决策
4. **I/O 全链校验**：申请人信息在 5 个阶段间传递无断裂
5. **强验证门禁**：审批决策必须有完整的审批意见
6. **外部技能降级**：飞书通知不可用时输出文本到控制台
7. **Agent 并行生成**：生成命令文件时使用并行 Agent
8. **版本管理**：每次审批记录更新保留版本快照

--- 自定义规则 ---
9. 超过 3 天需部门负责人审批（来源：公司请假制度）
10. 驳回必须填写原因（来源：管理要求）
11. 审批链留痕（来源：合规要求）
12. 48 小时内未处理自动升配（来源：效率保障）

## 命令路由

用户输入 `/approval-<name>` 时：

1. 读取 `commands/approval/<name>.md`
2. 读取命令中对应的 `workflows/*.md`
3. 按 workflow 执行
4. 更新 `.approval/STATE.md`

### 命令列表

| 命令 | 说明 |
|------|------|
| `/approval-apply` | 提交请假申请 |
| `/approval-pending` | 查看待审批列表 |
| `/approval-review` | 审批决策（同意/驳回） |
| `/approval-status` | 查看申请状态 |
| `/approval-history` | 查看审批链 |
| `/approval-rule` | 查看审批规则 |
| `/approval-archive` | 触发归档 |
| `/approval-notify` | 重新发送通知 |

## 关键参考

- 方法论：`references/methodology.md`
- 审批规则：`references/approval-rules.md`
- 模板：`templates/*.md.tmpl`
```

### 2. 命令文件示例（commands/approval/apply.md）

```markdown
---
name: approval-apply
description: "提交请假申请，包含请假类型、起止时间、天数、原因"
argument-hint: "[请假类型] [起止日期] [天数] [原因]"
---

# /approval-apply — 提交请假申请

## 概述

员工提交请假申请。系统会引导填写必填字段，验证合法性，
然后根据请假天数路由到正确的审批流程。

## 工作流

参考 `workflows/apply.md`。

### 第 1 步：收集申请信息

1. 引导用户输入：请假类型（年假/事假/病假/婚假/产假）
2. 引导用户输入：起止日期（格式：YYYY-MM-DD）
3. 引导用户输入：请假天数（自动计算或手动确认）
4. 引导用户输入：请假原因（必填）
5. 可选：上传附件（病假证明等）

### 第 2 步：验证信息

1. 验证必填字段完整性
2. 验证天数计算准确性
3. 验证请假类型合法性
4. 如有问题，**STOP and WAIT** 提示用户修正

### 第 3 步：写入申请记录

1. 生成申请记录 ID（格式：APP-{YYYYMMDD}-{序号}）
2. 写入 `.approval/applications/{id}.json`
3. 根据天数决定审批路由路径

## 产出物

- `.approval/applications/{id}.json` — 申请记录

## 关键规则

- 中文输出
- 必填字段缺失时阻止提交
- 天数以实际计算为准
```

### 3. 工作流示例（workflows/review.md）— 条件路由核心

```markdown
# 审批决策工作流

## 触发条件

输入 `/approval-review [申请ID]`

## 流程

### 步骤 1：加载申请上下文

1. 读取 `.approval/applications/{申请ID}.json`
2. 展示申请详情（申请人、天数、原因、当前状态）
3. 展示当前审批人信息及审批历史

### 步骤 2：【BLOCKING gate】录入审批决策

✋ **STOP and WAIT** 等待审批人输入：

1. 决策类型：同意 / 驳回
2. 如果驳回，必须填写驳回原因
3. 可选：填写审批备注

### 步骤 3：条件路由

检查 `application.duration`：

```
if decision == "驳回":
    状态 → "已驳回"
    转 通知员工

if decision == "同意":
    if duration > 3:
        状态 → "待部门负责人审批"
        转 阶段 3（部门负责人审批）
    else:
        状态 → "待 HR 备案"
        转 阶段 4（HR 备案）
```

### 步骤 4：写入审批记录

1. 更新 `.approval/applications/{id}.json`
2. 追加审批链记录
3. 更新 `.approval/STATE.md`
```

---

## 三、内部过程文件（.approval/ 目录）

生成过程中，mate-skill 在 `.approval/` 目录下维护内部状态：

```
.approval/
├── PROJECT.md          # 项目元信息
├── STATE.md            # 状态追踪
├── RULES.md            # 执行规则
├── flows/
│   ├── 提交申请.md
│   ├── 直属上级审批.md
│   ├── 部门负责人审批.md
│   ├── HR备案.md
│   └── 通知员工.md
├── skills/
│   ├── lark-im.md
│   └── lark-doc.md
└── gates/
    └── stage2-approval-gate.md
```

---

## 四、命令概览

| 命令 | 对应阶段 | 参数 | 说明 |
|------|---------|------|------|
| `/approval-apply` | 1 | `[类型] [日期] [天数] [原因]` | 提交新申请 |
| `/approval-pending` | 全局 | 无 | 列出当前待审批项 |
| `/approval-review` | 2, 3 | `[申请ID]` | 审批决策 |
| `/approval-status` | 全局 | `[申请ID]` | 查看申请状态 |
| `/approval-history` | 全局 | `[申请ID]` | 查看完整审批链 |
| `/approval-rule` | 全局 | 无 | 查看审批规则 |
| `/approval-archive` | 4 | `[申请ID]` | 手动触发归档 |
| `/approval-notify` | 5 | `[申请ID]` | 重新发送通知 |

---

## 五、从本示例学习

本示例展示了 mate-skill 生成的标准数字员工项目结构。你可以从中学习：

1. **文件命名规范**：命令、工作流、模板的命名规则
2. **条件路由实现**：`workflows/review.md` 中的 `if duration > 3` 分支
3. **降级方案**：通知阶段的飞书降级
4. **门禁点配置**：审批节点暂停等待决策的 BLOCKING gate

如需完整了解"审批助手"的**创建过程**（6 轮对话、5 阶段定义、规则配置），请查阅：

> `playbooks/create-approval-flow.md`

---

*本示例由 mate-skill 自动生成。最后更新于 2026-06-23。*
