---
name: mate-build
description: "生成所有数字员工 Skill 文件（6 批并行 Agent）"
argument-hint: ""
---

# /mate-build — 生成数字员工 Skill 文件

## 概述

基于前 5 轮收集的全部信息，使用 Agent 并行生成完整的 Skill 文件体系并导出到 `exports/` 目录。这是第 6 轮（生成轮）的核心操作。全部文件分 6 个批次由并行 Agent 生成，第 3 批完成后启动交叉校验。

参考 `workflows/build-skill.md`。

## 工作流

### 第 1 步：预检（Pre-flight Check）

检查所有必需规格文件是否存在：

```
## 生成前预检

| 检查项 | 状态 | 路径 |
|--------|------|------|
| 项目元信息 | 待检查 | .mate/PROJECT.md |
| 状态追踪 | 待检查 | .mate/STATE.md |
| 流程阶段规格 | 待检查 | .mate/flows/*.md |
| 外部 Skill 集成 | 待检查 | .mate/skills/*.md |
| 质量门禁 | 待检查 | .mate/gates/*.md |
| 执行规则 | 待检查 | .mate/RULES.md |
| 步骤测试计划 | 待检查 | .mate/tests/test-plan.md |
| 步骤实测结果 | 待检查 | .mate/tests/test-results.md |
```

预检内容包括：
1. **PROJECT.md** 是否存在，包含项目名、命令前缀、核心场景
2. **STATE.md** 是否存在，包含 phase、version 字段
3. **flows/** 至少有一个阶段规格文件
4. **RULES.md** 至少有一条规则
5. **skills/**（可选）如果有外部依赖，每个依赖必须有降级方案
6. **gates/**（可选）如果有阶段，建议至少有一个阶段有门禁
7. **test-plan.md** 覆盖每个启用步骤，且每个步骤至少有一个启用测试用例
8. **test-results.md** 中步骤覆盖率、实际执行率和最终通过率均为 100%
9. 每个通过用例都有真实执行方法、断言、证据路径和 SHA-256
10. 不存在 `waiting_user / retrying / failed` 测试节点或未清理的高影响测试数据

✋ **STOP and WAIT** — 如果预检失败，列出缺失项并要求用户补充后再生成。

### 第 2 步：展示生成计划

预检通过后，展示完整的生成计划：

```
## 生成计划

共生成 N 个文件，分 6 个批次：

批 1: SKILL.md + CLAUDE.md + AGENTS.md（3 个文件）
批 2: commands/{prefix}/*.md 命令文件（N 个文件）
批 3: workflows/*.md 工作流文件（N 个文件）
    → 完成后启动跨批交叉校验
批 4: references/methodology.md + references/quality-gates.md（2 个文件）
批 5: templates/*.md 模板文件（N 个文件）
批 6: playbooks/*.md 场景剧本（按需）

所有文件导出到: exports/
总预计生成时间: ~X 秒（并行生成）
```

询问用户是否确认开始生成。

### 第 2.5 步：真实测试发行门禁

如果 `.mate/tests/` 不存在，必须从 `.mate/flows/*.md` 为每个启用步骤生成测试计划，并按 `workflows/build-from-excel.md` 的步骤 4-7 执行真实测试。

- 测试必须实际运行命令、工具调用、文件转换或业务交互。
- 只做静态检查、mock 或 Agent 自评不得标记 passed。
- 测试输入无法安全构造时，写入 `.mate/tests/user-input-requests.md`，将节点置为 `waiting_user` 并请求用户配合。
- 任一启用步骤未覆盖、未执行、未通过或无证据，必须 STOP，不得进入 Batch 1。

### 第 3 步：Batch 1 — 核心配置文件（并行）

启动 3 个并行 Agent，分别生成以下文件到 `exports/.staging-{version}/`：

**Agent A — SKILL.md**
- 从 PROJECT.md 提取技能名称、描述、命令路由
- 从 RULES.md 提取「必须遵守」清单
- 从流程阶段提取命令路由表
- 使用 `templates/SKILL.md` 模板

**Agent B — CLAUDE.md**
- 从 PROJECT.md 提取项目概述
- 从 RULES.md 提取必要行为
- 引用 command 目录和 workflow 目录
- 包含安装指引

**Agent C — AGENTS.md**
- 从流程阶段提取需要 Agent 协作的步骤
- 定义每个 Agent 的职责、输入、输出
- 包含 Agent 间通信协议

### 第 4 步：Batch 2 — 命令文件（并行）

根据 PROJECT.md 中的命令路由表，为每个命令生成对应的 MD 文件：

1. 清点命令路由表中的每个命令（如 `/mate-edit-flow`, `/mate-select` 等）
2. 为每个命令启动一个 Agent（或分批受限启动）
3. 每个 Agent 生成 `commands/{prefix}/{name}.md`
4. 使用 `templates/COMMAND.md` 模板
5. 确保命令名称前缀与项目命令前缀一致
6. 所有命令文件写入 `exports/.staging-{version}/commands/{prefix}/`

### 第 5 步：Batch 3 — 工作流文件（并行）

根据流程阶段的规格文件（`.mate/flows/*.md`），为每个阶段生成对应的工作流文件：

1. 读取每个流程阶段的规格文件（I/O、分支、门禁、异常处理）
2. 为每个阶段启动一个 Agent 生成对应 workflow
3. 使用 `templates/WORKFLOW.md` 模板
4. 所有 workflow 文件写入 `exports/.staging-{version}/workflows/`

### 第 6 步：交叉校验（After Batch 3）

Batch 3 完成后，启动两个独立 Agent 做交叉校验（详见 `/mate-validate`）：

- **Agent A（一致性检查）**：命令路由是否与 commands/ 匹配，workflow 步骤是否与命令描述一致
- **Agent B（完整性检查）**：BLOCKING gate 配置、降级方案、I/O 链路完整性

收集校验结果：
- 如果不通过，停止生成，展示问题清单并要求修复
- 如果通过，继续后续批次

### 第 7 步：Batch 4 — 参考文档（并行）

启动并行 Agent 生成：

1. `references/methodology.md` — 从流程阶段抽取方法论描述
2. `references/quality-gates.md` — 从 `.mate/gates/*.md` 汇总门禁配置

### 第 8 步：Batch 5 — 模板文件（并行）

从 `.mate/` 中的规格数据，生成供外部使用的模板文件：

1. 读取 PROCESS.md、flows/*.md、skills/*.md 等规格文件
2. 生成可复用的模板文件
3. 所有模板文件写入 `exports/templates/`

### 第 9 步：Batch 6 — 场景剧本（按需）

如果项目需要 playbooks（根据 PROJECT.md 中的场景复杂度判断）：

1. 从流程阶段推导典型使用场景
2. 生成 playbook 剧本
3. 写入 `exports/playbooks/`

### 第 10 步：生成报告与更新 STATE.md

生成报告前，必须使用 `.mate/tests/test-plan.md` 对暂存 Skill 执行封装后复测。所有启用步骤至少重放一个实际用例，覆盖率和通过率必须均为 100%。复测结果写入 `.mate/tests/package-replay-results.md`。

复测通过后，用户已明确确认本次构建或使用上游命令的 `--yes` 预授权，才将暂存版本发布到正式 `exports/`。

展示构建结果摘要：

```
## 构建完成报告
总文件数: {N} | 总行数: {N} | 命令数: {N} | 工作流数: {N}
规则数: {N} | 外部 Skill 数: {N}

质量摘要:
- 交叉校验: {通过 / 有警告 / 未通过}
- I/O 链路完整性: {N} 条链路
- BLOCKING gate 覆盖: {N} 处

建议下一步: /mate-validate → /mate-install → /mate-export
```

更新 `.mate/STATE.md`：

在 `.mate/STATE.md` 中记录构建结果：

```markdown
## 构建记录
- 构建时间: {ISO 时间戳}
- 版本: {版本号}
- 总文件数: {N}
- 状态: {成功 / 部分成功 / 失败}
- 输出目录: exports/
- 最后校验: {校验结果}
```

递增版本号。

## 产出物

- `exports/SKILL.md` — 数字员工主技能定义文件
- `exports/CLAUDE.md` — Claude Code 行为引导文件
- `exports/AGENTS.md` — Agent 协作定义文件
- `exports/commands/{prefix}/*.md` — 斜杠命令文件（N 个）
- `exports/workflows/*.md` — 工作流文件（N 个）
- `exports/references/methodology.md` — 方法论文档
- `exports/references/quality-gates.md` — 质量门禁参考
- `exports/templates/*.md` — 模板文件（N 个）
- `exports/playbooks/*.md` — 场景剧本（按需）
- `.mate/STATE.md` — 更新构建记录
- `.mate/tests/test-results.md` — 构建前逐步骤真实测试结果
- `.mate/tests/package-replay-results.md` — 封装后复测结果

## 关键规则

- 预检不通过不得开始生成，必须修复所有缺失项
- 步骤测试覆盖率、实际执行率和通过率必须全部为 100%，且每个用例都有真实证据
- 无法安全构造测试输入时必须进入 waiting_user 请求用户配合，不得伪造输入或测试结果
- 所有文件必须基于 `templates/` 中的模板生成，不自由发挥格式
- Batch 1-5 使用 Agent 并行生成，每批 Agent 同时启动
- Batch 3 完成后必须启动交叉校验（两个独立 Agent），校验不通过停止后续批次
- 生成的每一个文件都必须包含版本信息
- 所有生成文件先写入 `exports/.staging-{version}/`，封装后复测通过才发布到正式 `exports/`
- 生成后 `STATE.md` 必须记录构建版本、时间和结果
- 如果某批次中某个 Agent 生成失败，记录失败原因并继续其他 Agent，不整体终止
