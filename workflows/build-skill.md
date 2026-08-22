# Skill 文件构建工作流（build-skill）

## 概述

这是伙伴技能工厂最核心、最复杂的工作流。它接收经过 5 轮引导对话后收集的全部规格文件，通过**6 批次并行 Agent 调用**生成一个完整的 Claude Skill 文件系统。每个批次内部相互独立的任务使用 Agent 工具并行执行，批次之间通过前置依赖约束串行。

工作流的目标产物是一个结构完整、逻辑自洽、可直接安装到 Claude Code 的 Skill 目录，包含中央路由（SKILL.md）、命令文件（commands/）、工作流文件（workflows/）、参考文件（references/）、模板（templates/）和场景剧本（playbooks/）。

**操作入口**：由 `/mate-build` 命令触发，也可在 `/mate-init` 第 5 轮完成后由系统引导调用。

**核心原则**：每个生成任务使用 Agent 工具并行执行，Agent 接收完整的业务上下文和模板约束，减少人工干预和上下文切换。

**STATE 追踪**：每批次生成完成后立即更新 STATE.md；所有错误记录在 STATE.md 的当前待处理中。

**企业级保障要求**：生成出的目标 Skill 必须内置节点状态机、自动监控、重试升级、输出质量门禁、工具依赖治理、步骤产物清单和指令输出契约。任何 Agent 生成任务不得省略这些运行保障段落。

---

## 前置条件

以下 5 个目录/文件必须全部存在且内容完整，否则进入补充模式：

| 检查项 | 路径 | 完整性要求 |
|--------|------|-----------|
| 项目元信息 | `.mate/PROJECT.md` | 包含名称、前缀、描述、命令路由表 |
| 状态追踪 | `.mate/STATE.md` | 包含阶段、版本、已完成的 5 轮进度、待办 |
| 规则定义 | `.mate/RULES.md` | 至少包含规则名称和描述字段 |
| 流程规格 | `.mate/flows/*.md` | 每个阶段有完整 I/O 链和门禁点定义 |
| 技能集成 | `.mate/skills/*.md` | 每个外部 Skill 有降级方案 |
| 门禁定义 | `.mate/gates/*.md` | 每个门禁点有确认内容和用户选项 |
| 节点保障 | `.mate/flows/*.md` / `.mate/gates/*.md` | 每个节点有状态、成功判定、失败判定、重试策略、质量阈值 |
| 产物清单 | `.mate/flows/*.md` / `.mate/gates/*.md` | 每个步骤有必需产物、路径、格式、验收标准、缺失处理 |
| 指令契约 | `.mate/flows/*.md` / `.mate/gates/*.md` | 每个节点有允许指令、输入、输出、禁止事项、完成回执 |
| 步骤测试计划 | `.mate/tests/test-plan.md` | 每个启用步骤至少有一个启用测试用例 |
| 步骤实测结果 | `.mate/tests/test-results.md` | 覆盖率、执行率、通过率均为 100%，且证据完整 |

---

## 执行步骤

### 第 1 步：预检清单

逐一验证前置条件的每个文件：

```
## 预检清单

### 文件存在性检查
┌─────────────────────────────┬────────┬──────────┐
│ 文件路径                     │ 是否存 │ 完整性  │
├─────────────────────────────┼────────┼──────────┤
│ .mate/PROJECT.md           │ ✅/❌  │ ✅/⚠️/❌ │
│ .mate/STATE.md             │ ✅/❌  │ ✅/⚠️/❌ │
│ .mate/RULES.md             │ ✅/❌  │ ✅/⚠️/❌ │
│ .mate/flows/（目录）        │ ✅/❌  │ {N} 个   │
│ .mate/skills/（目录）       │ ✅/❌  │ {N} 个   │
│ .mate/gates/（目录）        │ ✅/❌  │ {N} 个   │
└─────────────────────────────┴────────┴──────────┘

### STATE.md 轮次完成状态
┌──────────┬──────────────────────┬──────────┐
│ 轮次     │ 关键产出             │ 状态     │
├──────────┼──────────────────────┼──────────┤
│ 第 1 轮  │ 命名、定位、场景     │ ✅/⬜    │
│ 第 2 轮  │ flows/*.md I/O 全链 │ ✅/⬜    │
│ 第 3 轮  │ skills/*.md 降级方案 │ ✅/⬜    │
│ 第 4 轮  │ RULES.md            │ ✅/⬜    │
│ 第 5 轮  │ 命令路由表          │ ✅/⬜    │
└──────────┴──────────────────────┴──────────┘
```

**如果存在缺失或完整性不足**：

1. 展示不通过的检查项列表
2. 每个不通过项标记缺失的具体字段
3. 引导用户：「存在 {N} 个检查项未通过。建议先执行对应命令补充，或运行 `/mate-supplement-info` 补全信息。」
4. **✋ STOP and WAIT** — 用户确认是否继续。不通过项超过 3 个时建议先补充再构建。

测试规格或证据缺失时，按 `workflows/build-from-excel.md` 的步骤 4-7 生成测试计划、准备输入并逐步骤真实执行。无法安全构造输入时进入 `waiting_user`；不得用静态检查、mock 或 Agent 自评替代。

**预检和实测门禁全部通过后**，展示生成计划概览。

### 第 2 步：生成计划展示

展示即将启动的生成计划：

```
## 生成计划

### 文件统计
┌──────────────────────────┬────────────┬────────────┐
│ 类别                     │ 文件数量   │ 生成方式  │
├──────────────────────────┼────────────┼────────────┤
│ SKILL.md + CLAUDE.md + AGENTS.md │ 3 个  │ Batch 1: 并行 Agent │
│ commands/{前缀}/目录      │ {N} 个    │ Batch 2: 并行 Agent │
│ workflows/目录            │ {N} 个    │ Batch 3: 并行 Agent │
│ references/目录           │ 2 个      │ Batch 4: 并行 Agent │
│ templates/目录            │ {N} 个    │ Batch 5: 并行 Agent │
│ playbooks/目录（可选）    │ {N} 个    │ Batch 6: 并行 Agent │
├──────────────────────────┼────────────┼────────────┤
│ 总计                     │ {N} 个文件 │ 6 批并行   │
└──────────────────────────┴────────────┴────────────┘

### 批次依赖关系
  Batch 1 (SKILL.md + CLAUDE.md + AGENTS.md)
     │
     ├──→ Batch 2 (commands/ — 依赖 Batch 1 的命令路由定义)
     │        │
     │        └──→ Batch 3 (workflows/ — 依赖 Batch 2 的命令结构)
     │                 │
     │                 ├──→ 交叉校验 (一致性 + 完整性) ← 关键质量门禁
     │                 │
     │                 ├──→ Batch 4 (references/ — 与 Batch 3 无依赖)
     │                 │
     │                 └──→ Batch 5 (templates/ — 独立)
     │                          │
     │                          └──→ Batch 6 (playbooks/ — 可选)
     │
     └──→ 所有批次完成后 → 构建完成展示

### 预计耗时
  - Batch 1: ~30 秒（3 个 Agent 并行）
  - Batch 2: ~60 秒（{N} 个 Agent 并行）
  - Batch 3: ~90 秒（{N} 个 Agent 并行）
  - 交叉校验: ~30 秒（2 个 Agent 并行）
  - Batch 4: ~20 秒（2 个 Agent 并行）
  - Batch 5: ~30 秒（{N} 个 Agent 并行）
  - Batch 6（可选）: ~30 秒
  - 总计预计: ~5 分钟

### 输出目录

所有批次先生成到 `exports/.staging-{version}/`。正式 `exports/` 只接收已经通过封装后复测的暂存版本。
  exports/.staging-{version}/
  ├── SKILL.md
  ├── CLAUDE.md
  ├── AGENTS.md
  ├── commands/{前缀}/
  ├── workflows/
  ├── references/
  ├── templates/
  └── playbooks/（可选）

是否开始生成？（yes 或 no）
```

**✋ STOP and WAIT** — 用户确认后才启动生成。

### 第 3 步：Batch 1 — 生成 SKILL.md + CLAUDE.md + AGENTS.md（并行）

同时启动 3 个 Agent，分别生成三个核心入口文件。

#### Agent 1.1：生成 SKILL.md

**角色定义**：你是 mate-skill 的文件生成 Agent，负责生成数字员工的中央路由文件 SKILL.md。

**模板路径**：`templates/SKILL-template.md`

**Agent 接收的上下文**：

```
## 项目上下文

项目名称: {从 PROJECT.md 提取}
命令前缀: {prefix}
项目描述: {SKILL_DESCRIPTION}

## 规则列表（从 RULES.md 提取）

1. {规则1}
2. {规则2}
...
{N}. {规则N}

## 命令路由表（从 PROJECT.md 提取）

| 命令 | 说明 | 引用的 workflow |
|------|------|----------------|
| {prefix}-init | {描述} | workflows/init-project.md |
| {prefix}-build | {描述} | workflows/build-skill.md |
...

## 流程阶段概要（从 flows/*.md 提取）

{阶段列表}

## 外部 Skill 清单（从 skills/*.md 提取）

{Skill 列表}

## 输出约束

1. 读取 templates/SKILL-template.md 作为模板填入占位符
2. 所有 {{PLACEHOLDER}} 必须被真实内容替换，不允许残留模板标记
3. 生成文件写入 exports/.staging-{version}/SKILL.md
4. 命令路由节必须包含 routes/commands/ 两个子节
5. 必须遵守：
   - 中文优先
   - BLOCKING gate 使用 ✋ STOP and WAIT 格式
   - 所有外部 Skill 引用必须有降级方案
   - 每个 workflow 必须按节点状态机执行，上游未 passed 不得流转
   - 必须包含重试策略、输出质量阈值、工具检测/安装/降级协议
   - 必须包含步骤产物清单和指令输出契约
   - 必需产物缺失、为空、格式错误或质量未达标时必须阻断
   - 引用 workflow 路径使用 exports/workflows/<文件名>.md
   - 引用命令路径使用 exports/commands/{prefix}/<文件名>.md
```

**输出文件**：`exports/.staging-{version}/SKILL.md`

#### Agent 1.2：生成 CLAUDE.md

**角色定义**：你是 mate-skill 的文件生成 Agent，负责生成数字员工在 Claude Code 环境下的轻薄入口文件 CLAUDE.md。

**模板路径**：`templates/CLAUDE-template.md`

**Agent 接收的上下文**：

```
## 项目上下文

项目名称: {从 PROJECT.md 提取}
命令前缀: {prefix}
项目描述: {SKILL_DESCRIPTION}

## 输出约束

1. 读取 templates/CLAUDE-template.md 作为模板填入占位符
2. 所有 {{PLACEHOLDER}} 必须被真实内容替换
3. 生成文件写入 exports/.staging-{version}/CLAUDE.md
4. 保持轻薄入口风格（不超过 60 行）
5. 包含基本的安装指引和命令路由说明
6. 不重复 SKILL.md 中的业务逻辑
7. 必须提示 `STATE.md` 是节点状态、重试、依赖检测和质量结果的权威状态文件
```

**输出文件**：`exports/.staging-{version}/CLAUDE.md`

#### Agent 1.3：生成 AGENTS.md

**角色定义**：你是 mate-skill 的文件生成 Agent，负责生成数字员工的多 Agent 支持入口文件 AGENTS.md。

**模板路径**：`templates/AGENTS-template.md`

**Agent 接收的上下文**：

```
## 项目上下文

项目名称: {从 PROJECT.md 提取}
命令前缀: {prefix}
项目描述: {SKILL_DESCRIPTION}
命令路由表: {从 PROJECT.md 提取}

## 输出约束

1. 读取 templates/AGENTS-template.md 作为模板填入占位符
2. 所有 {{PLACEHOLDER}} 必须被真实内容替换
3. 生成文件写入 exports/.staging-{version}/AGENTS.md
4. 命令列表以 Markdown 表格形式展示
5. 包含不可妥协的原则节
6. 支持 Codex 和 OpenCode Agent 入口说明
7. 包含节点状态机、BLOCKING gate、工具安装确认和降级执行的不可妥协原则
```

**输出文件**：`exports/.staging-{version}/AGENTS.md`

#### Batch 1 后处理

1. 等待全部 3 个 Agent 完成
2. 验证输出文件存在且非空
3. 如果任一文件生成失败，记录错误到 STATE.md，提示用户「存在文件生成失败，建议重新运行 `/mate-build`」
4. **✋ STOP and WAIT** — 展示 Batch 1 完成摘要，询问是否继续 Batch 2：

```
Batch 1 完成：
  ✅ SKILL.md — exports/.staging-{version}/SKILL.md（{行数} 行）
  ✅ CLAUDE.md — exports/.staging-{version}/CLAUDE.md（{行数} 行）
  ✅ AGENTS.md — exports/.staging-{version}/AGENTS.md（{行数} 行）

是否继续生成命令文件（Batch 2）？(yes/no)
```

### 第 4 步：Batch 2 — 生成所有命令文件（并行）

为命令路由表中的每一条命令生成对应的命令文件。

#### Agent 模板定义

每个命令文件生成的 Agent 接收结构化上下文：

**角色定义**：你是 mate-skill 的文件生成 Agent，负责生成数字员工的命令文件 `commands/{prefix}/{command-name}.md`。

**Agent 接收的上下文模板**：

```
## 项目上下文

项目名称: {SKILL_NAME}
命令前缀: {prefix}
项目描述: {SKILL_DESCRIPTION}

## 命令定义

命令名: {prefix}-{name}
命令描述: {来自命令路由表的描述}
参数说明: {参数提示}

## 所属流程阶段

阶段名: {flow-stage-name}
阶段输入: {input}
阶段处理: {processing}
阶段输出: {output}
门禁点: {gate}
异常处理: {exception}

## 相关外部 Skill

{相关的 skill 列表}

## 相关规则

{相关的规则列表}

## 输出约束

1. 文件格式：YAML 头部 + 命令文档体 + 工作流 + 产出物 + 关键规则
2. 命令文件头部 YAML 格式：
   ---
   name: {prefix}-{name}
   description: "{描述}"
   argument-hint: "{参数说明}"
   ---
3. 如果命令需要 BLOCKING gate，使用：
   **✋ STOP and WAIT — BLOCKING gate**：{确认内容}
4. 工作流步骤引用对应的 workflows/*.md 文件路径
5. 每条命令文件在「工作流」节中引用对应 workflow 路径
6. 产出物必须列出具体文件路径
7. 关键规则至少包含 5 条
8. 生成文件写入 exports/.staging-{version}/commands/{prefix}/{name}.md
9. 所有内容使用中文
10. 如果命令会执行多节点 workflow，必须说明每个节点的状态更新、重试上限和质量放行条件
11. 如果命令调用外部工具，必须引用检测命令、安装策略和降级方案
12. 命令文件必须列出该命令触发的关键产物，且产物路径必须与 workflow 中的步骤产物清单一致
13. 命令文件不得包含未在 workflow 指令输出契约中登记的 Agent/工具调用指令
```

#### 命令文件依赖分组

| 分组 | 命令 | 依赖关系 |
|------|------|---------|
| 独立组 | init, select, list, status, doctor, supplement-info | 无交叉依赖，可自由并行 |
| 流程组 | add-flow, insert-flow, del-flow, edit-flow, move-flow, validate-flow | 共享 flows/ 目录知识，可并行 |
| 技能组 | add-skill, del-skill, check-deps | 共享 skills/ 目录知识，可并行 |
| 规则组 | add-rule, del-rule, list-rules, add-gate | 共享 RULES.md 知识，可并行 |
| 构建组 | build, validate, export, install | 依赖前四组生成的 exports 目录 |

**并行策略**：同一分组内的命令共享上下文，可一次启动多个 Agent 并行生成。每个分组最多同时启动 5 个 Agent。

#### Batch 2 后处理

1. 验证所有命令文件已生成且非空
2. 检查文件名是否与路由表中的命令一一对应
3. 检查 YAML 头部的 name 字段是否与文件名一致
4. 如有遗漏或错误，自动重试生成（最多 3 次）
5. 展示 Batch 2 完成摘要：

```
Batch 2 完成：
  ✅ 生成了 {N} 个命令文件
  📂 输出: exports/.staging-{version}/commands/{prefix}/
  ⏱️ 耗时: {秒数}s

是否继续生成工作流文件（Batch 3）？(yes/no)
```

**✋ STOP and WAIT** — 用户确认后继续。

### 第 5 步：Batch 3 — 生成所有工作流文件（并行）

为每个命令文件生成对应的工作流文件。如果多个命令共享同一个 workflow，则不重复生成。

#### Agent 模板定义

每个工作流文件生成的 Agent 接收结构化上下文：

**角色定义**：你是 mate-skill 的文件生成 Agent，负责生成数字员工的工作流文件 `workflows/{name}.md`。

**Agent 接收的上下文模板**：

```
## 项目上下文

项目名称: {SKILL_NAME}
命令前缀: {prefix}
项目描述: {SKILL_DESCRIPTION}
相关规则: {相关规则列表}

## 关联命令

命令名: {prefix}-{name}
命令描述: {描述}
命令文件路径: exports/.staging-{version}/commands/{prefix}/{name}.md

## 业务流程上下文

{如果命令关联某个流程阶段，传递该阶段的完整规格}

## 外部 Skill 上下文

{如果命令关联外部 Skill，传递 Skill 集成详情}

## 输出约束

1. 工作流文件遵循以下结构：
   - 文件标题：直接说工作流名称，不要前缀
   - 概述节：2-3 句说明
   - 前置条件（如有）
   - 执行步骤：编号明细，每步包含具体操作命令或检查逻辑
   - 关键规则：至少 5 条
2. BLOCKING gate 使用以下格式：
   **✋ STOP and WAIT — BLOCKING gate**: {具体确认内容}
3. 工作流每一步必须具体可执行，不能有隐式步骤
4. 涉及外部文件操作时，给出具体的文件路径
5. 如果工作流包含外部 SKILL 检测写具体检测命令（如 `ls ~/workspace/xx-skill/SKILL.md`）
6. 降级方案必须具体可执行，不能只说「手动处理」
7. 每一步如有必要更新 STATE.md 必须在步骤中明确标注
8. 生成文件写入 exports/.staging-{version}/workflows/{name}.md
9. 所有内容使用中文
10. 每个执行步骤必须包含节点 ID、前置节点、成功判定、失败判定、超时策略、重试策略、质量阈值
11. 下游步骤必须显式检查上游状态为 `passed` 后才能继续
12. 每个外部工具调用前必须执行可用性检测；缺失时按自动安装确认或降级方案处理
13. 每个执行步骤必须包含「本步骤必需产物」表，列出产物名、路径/位置、格式、验收标准
14. 每个工作流必须包含「步骤产物清单」，覆盖所有步骤的必需产物
15. 每个工作流必须包含「指令输出契约」，限制允许发给用户、Agent 和工具的指令
16. 工作流完成前必须逐项校验产物清单；任何必需产物缺失必须标记 failed 并阻断
```

#### 并行策略

所有工作流文件在 Batch 2 生成后即可并行生成。每个 Agent 负责一个工作流文件，同时运行的 Agent 数量不超过 8 个。

需要生成的工作流文件包括（基于命令路由表自动推导）：

| 命令 | 需要的工作流 |
|------|-------------|
| init | workflows/init-project.md |
| select | workflows/select-project.md |
| add-flow | workflows/manage-flow.md（添加阶段子流程） |
| insert-flow | workflows/manage-flow.md（插入阶段子流程） |
| del-flow | workflows/manage-flow.md（删除阶段子流程） |
| edit-flow | workflows/manage-flow.md（编辑阶段子流程） |
| move-flow | workflows/manage-flow.md（移动阶段子流程） |
| validate-flow | workflows/manage-flow.md（I/O 校验子流程） |
| add-skill | workflows/manage-skills.md（添加技能子流程） |
| del-skill | workflows/manage-skills.md（删除技能子流程） |
| check-deps | workflows/manage-skills.md（依赖检查子流程） |
| add-rule | workflows/manage-rules.md（添加规则子流程） |
| del-rule | workflows/manage-rules.md（删除规则子流程） |
| list-rules | workflows/manage-rules.md（列出规则子流程） |
| add-gate | workflows/manage-rules.md（添加门禁子流程） |
| build | workflows/build-skill.md（本文件） |
| validate | workflows/validate-skill.md |
| export | workflows/export-skill.md |
| install | workflows/install-skill.md |
| doctor | workflows/doctor.md |
| status | workflows/status-check.md |
| supplement-info | workflows/supplement-info.md |

#### Batch 3 后处理

1. 验证所有工作流文件已生成且非空
2. 检查是否有遗漏 — 对比命令路由表 vs 实际生成文件
3. 检查工作流引用路径是否正确
4. 如有遗漏自动重试
5. 展示 Batch 3 完成摘要：

```
Batch 3 完成：
  ✅ 生成了 {N} 个工作流文件
  📂 输出: exports/.staging-{version}/workflows/
  ⏱️ 耗时: {秒数}s

进入交叉验证阶段...
```

### 第 6 步：交叉验证

在 Batch 3 完成后同时启动 2 个验证 Agent 进行交叉检验。这是项目的关键质量门禁。

#### Agent A：一致性检查

**角色定义**：你是 mate-skill 的交叉验证 Agent A，负责一致性检查。

**检查范围**：

1. **命令列表一致性**
   - 读取 `exports/.staging-{version}/SKILL.md` 中的命令路由表
   - 读取 `exports/.staging-{version}/commands/{prefix}/` 目录中的实际文件名
   - 检查：每条列出的命令都有对应的文件，每个文件都有对应的命令
   - 标记：存在但不匹配的命令名、多余文件、缺失文件

2. **命令-工作流引用一致性**
   - 对每个命令文件，提取其引用的 workflow 路径
   - 检查引用的 workflow 文件是否存在于 `exports/.staging-{version}/workflows/` 目录
   - 标记：引用了不存在的 workflow、路径错误

3. **命令名前缀一致性**
   - 检查所有命令文件名是否以 `{prefix}-` 开头
   - YAML 头部的 name 字段是否以 `{prefix}-` 开头
   - 工作流文件中引用的命令名是否使用正确的前缀

4. **SKILL.md 内容完整性**
   - 命令路由节是否包含所有命令
   - 规则的引用是否与 RULES.md 一致
   - 流程阶段的引用是否与 flows/*.md 一致
   - 外部 Skill 的引用是否与 skills/*.md 一致
   - 工作流保障节是否包含节点状态机、重试策略、质量阈值、工具治理
   - 每个 workflow 是否包含步骤产物清单和指令输出契约
   - 命令文件列出的产物是否与 workflow 产物清单一致

**输出格式**：

```
## 一致性检查报告

### ❌ 不通过项

| # | 问题类型 | 文件路径 | 预期 | 实际 | 严重程度 |
|---|---------|---------|------|------|:-------:|
| 1 | 缺失命令 | SKILL.md | init | ❌ | HIGH |

### ⚠️ 警告项

| # | 问题类型 | 文件路径 | 描述 | 建议修复 |
|---|---------|---------|------|---------|
| 1 | 引用路径 | commands/flow.md | 引用的 workflow 路径为 xxx，但实际路径为 yyy | 修改... |

### ✅ 通过项

- 命令-文件覆盖率: {N}/{N}
- 命令-工作流引用正确率: {N}/{N}
- 前缀一致性: {通过/不通过}
- 运行保障覆盖: {通过/不通过}
- 产物清单覆盖: {通过/不通过}
- 指令契约覆盖: {通过/不通过}
```

#### Agent B：完整性检查

**角色定义**：你是 mate-skill 的交叉验证 Agent B，负责完整性检查。

**检查范围**：

1. **BLOCKING gate 完整性**
   - 扫描所有 workflow 文件中的 `BLOCKING gate`
   - 检查：每个 gate 是否有明确的确认内容和用户选项
   - 标记：gate 缺失确认内容、gate 缺少选项（yes/no/cancel）、存在隐式 gate

2. **外部 Skill 降级方案完整性**
   - 扫描所有 workflow 文件中对外部 Skill 的引用
   - 检查：每个引用处是否有检测代码、具体降级方案
   - 标记：使用了「手动处理」等模糊降级方案、未提供检测命令

3. **I/O 链完整性**
   - 提取每个流程阶段的输入和输出
   - 检查：上阶段的输出是否可覆盖下阶段的输入
   - 标记：输入缺失来源、输出无去向、格式不匹配

4. **文件结构完整性**
   - 检查每条命令文件是否包含：概述、工作流、产出物、关键规则（4 个必需节）
   - 检查每个工作流文件是否包含：概述、执行步骤（含 BLOCKING gates）、关键规则
   - 检查模板文件是否含未解析的 {{PLACEHOLDER}}

5. **规则一致性**
   - 检查 RULES.md 中的规则在 SKILL.md 中是否有一致体现
   - 检查规则之间是否有逻辑矛盾
   - 检查规则的引用是否与适用阶段匹配

6. **STATE.md 更新点完整性**
   - 扫描 workflow 文件中是否有 STATE.md 更新说明
   - 标记：缺少 STATE.md 更新步骤的工作流

**输出格式**：

```
## 完整性检查报告

### ❌ 不通过项

| # | 检查维度 | 文件路径 | 问题描述 | 建议修复 |
|---|---------|---------|---------|---------|
| 1 | BLOCKING gate | workflows/xxx.md:45 | Gate 缺少用户选项 | 添加 yes/no 选项 |

### ⚠️ 警告项

| # | 检查维度 | 文件路径 | 问题描述 |
|---|---------|---------|---------|
| 1 | 降级方案 | workflows/xxx.md:78 | 使用了模糊描述「手动处理」 |

### ✅ 通过统计

- BLOCKING gate 完整性: {N}/{N}
- 降级方案完整性: {N}/{N}
- I/O 链完整率: {N}/{N}
- 文件结构完整率: {N}/{N}
- 规则一致性: {N}/{N}
- STATE.md 更新覆盖: {N}/{N}
```

#### 验证结果处理

两个 Agent 完成后，合并检查结果：

```
## 交叉验证汇总

### Agent A — 一致性检查
  ✅ 通过: {N} 项
  ⚠️ 警告: {N} 项
  ❌ 不通过: {N} 项

### Agent B — 完整性检查
  ✅ 通过: {N} 项
  ⚠️ 警告: {N} 项
  ❌ 不通过: {N} 项

### 综合判定
  - ❌ FAILED（有任一 ❌ 不通过项）→ 必须修复后进入下一步
  - ⚠️ WARNING（无 ❌，有 ⚠️ 警告）→ 建议修复
  - ✅ PASSED（无 ❌ 无 ⚠️）→ 直接进入下一步
```

**如果判定为 FAILED**：

1. 展示问题文件列表
2. 对每个 ❌ 项给出具体修复建议
3. 执行自动修复（如果问题可自动修复）：
   - 缺失 BLOCKING gate 内容 → 填充默认确认内容
   - 路径引用错误 → 修正为正确路径
   - 缺失文件结构 → 补充缺失节
4. **不可自动修复的问题**（如逻辑错误）：
   - 展示问题详情和修复指引
   - 引导用户手动修改后重新运行 `/mate-validate`
5. **✋ STOP and WAIT** — 所有 ❌ 项解决前不得继续

**如果判定为 WARNING 或 PASSED**：

1. 自动修复 ⚠️ 警告中可自动修复的项
2. 展示修复摘要
3. 展示问题清单供用户确认
4. 询问是否继续生成引用文件：

```
交叉验证完成。
  - 所有 ❌ 项已解决
  - ⚠️ 警告已处理（可手动优化的条目不阻塞）

是否继续生成参考文件和模板（Batch 4）？(yes/no)
```

**✋ STOP and WAIT** — 用户确认后继续。

### 第 7 步：Batch 4 — 生成参考文件（并行）

同时启动 2 个 Agent，生成 references/ 目录下的参考文件。

#### Agent 4.1：生成 references/methodology.md

**角色定义**：你是 mate-skill 的文件生成 Agent，负责生成方法论参考文件。

**上下文**：

```
## 项目上下文

项目名称: {SKILL_NAME}
命令前缀: {prefix}
项目描述: {SKILL_DESCRIPTION}

## 流程阶段

{阶段列表及 5 维度详情}

## 输出约束

1. 生成文件写入 exports/.staging-{version}/references/methodology.md
2. 方法论文件包含以下节：
   - 概述：本数字员工的设计方法论
   - 流程架构：从输入到输出的完整链路图（ASCII）
   - 阶段详情：每个阶段的 5 维度方法论解释
   - 质量控制：BLOCKING gate 和 I/O 校验的机制说明
   - 最佳实践：推荐使用方式
3. 用 ASCII 图表示流程链路
4. 所有内容使用中文
```

#### Agent 4.2：生成 references/quality-gates.md

**角色定义**：你是 mate-skill 的文件生成 Agent，负责生成质量门禁参考文件。

**上下文**：

```
## 项目上下文

项目名称: {SKILL_NAME}
命令前缀: {prefix}
项目描述: {SKILL_DESCRIPTION}

## 门禁定义（从 gates/*.md 提取）

{门禁列表}

## 流程阶段（从 flows/*.md 提取）

{阶段列表中的门禁点}

## 输出约束

1. 生成文件写入 exports/.staging-{version}/references/quality-gates.md
2. 质量门禁文件包含：
   - 概述：质量保障体系
   - 门禁清单：每个门禁的触发条件、确认内容、用户选项
   - 门禁路由图：不同选择走向的后续流程
   - 检查清单综合表：将分散的门禁点汇总为统一检查表
3. 所有内容使用中文
```

#### Batch 4 后处理

1. 验证文件生成
2. 展示完成摘要：

```
Batch 4 完成：
  ✅ references/methodology.md
  ✅ references/quality-gates.md
  📂 输出: exports/.staging-{version}/references/

是否继续生成模板文件（Batch 5）？(yes/no)
```

**✋ STOP and WAIT** — 用户确认后继续。

### 第 8 步：Batch 5 — 生成模板文件（并行）

根据项目需要生成以下模板文件：

| 模板文件 | 功能 | 生成条件 |
|----------|------|---------|
| templates/PROJECT.md | 项目元信息模板 | 始终生成 |
| templates/STATE.md | 状态追踪模板 | 始终生成 |
| templates/RULES.md | 规则注册表模板 | 始终生成 |
| templates/command-template.md | 命令文件生成模板 | 始终生成 |
| templates/workflow-template.md | 工作流文件生成模板 | 始终生成 |
| templates/SKILL-template.md | SKILL.md 生成模板 | 始终生成 |
| templates/CLAUDE-template.md | CLAUDE.md 生成模板 | 始终生成 |
| templates/AGENTS-template.md | AGENTS.md 生成模板 | 始终生成 |

每个 Agent 接收以下上下文：

**角色定义**：你是 mate-skill 的文件生成 Agent，负责生成模板文件 `templates/{name}.md.tmpl`。

**上下文**：

```
## 项目上下文

项目名称: {SKILL_NAME}
命令前缀: {prefix}
项目描述: {SKILL_DESCRIPTION}

## 输出约束

1. 模板文件使用 {{PLACEHOLDER}} 占位符格式
2. 占位符使用大写字母 + 下划线命名（如 {{SKILL_NAME}}）
3. 模板包含完整的文件结构节
4. 模板节中留有注释说明每部分的预期用途
5. 模板不得包含具体项目内容，只含结构和占位符
6. 生成文件写入 exports/.staging-{version}/templates/{name}.md.tmpl
7. 所有内容使用中文
```

#### Batch 5 后处理

1. 验证所有模板文件存在
2. 检查模板中的 {{PLACEHOLDER}} 是否合理
3. 展示完成摘要：

```
Batch 5 完成：
  ✅ 生成了 {N} 个模板文件
  📂 输出: exports/.staging-{version}/templates/
```

### 第 9 步：Batch 6 — 生成场景剧本（可选）

如果项目有明确的使用场景或 PROJECT.md 中标记了需求场景，生成 playbooks/ 目录下的场景剧本。

**生成条件**：PROJECT.md 中「场景」节不为空，或用户明确要求生成。

**每个场景剧本 Agent 接收的上下文**：

```
## 项目上下文

项目名称: {SKILL_NAME}
命令前缀: {prefix}
项目描述: {SKILL_DESCRIPTION}

## 场景描述

场景名称: {scene-name}
场景描述: {description}
涉及阶段: {涉及的 flow 阶段}
涉及命令: {涉及的命令列表}
预期用户: {target-user}

## 输出约束

1. 场景剧本包含：
   - 场景概述
   - 前置条件
   - 分步操作指南
   - 期望输出
   - 常见问题
2. 每个步骤引用具体的命令和 workflow
3. 生成文件写入 exports/.staging-{version}/playbooks/{scene-name}.md
4. 所有内容使用中文
```

**✋ STOP and WAIT（只在有 playbooks 时）** — 展示摘要后询问是否继续完成。

### 第 9.5 步：封装后逐步骤复测与发布

1. 对 `exports/.staging-{version}/` 运行 `.mate/tests/test-plan.md` 中的测试矩阵。
2. 命令入口必须从暂存 `SKILL.md` 和 `commands/` 路由，工作流逻辑必须从暂存 `workflows/` 执行。
3. 每个启用步骤至少重放一个实际用例；不得用静态对比、mock 或 Agent 自评替代。
4. 结果写入 `.mate/tests/package-replay-results.md`，包含执行方法、断言、证据路径和 SHA-256。
5. 覆盖率、执行率和通过率必须均为 100%，且无 `waiting_user / retrying / failed`。
6. 用户已确认本次构建或由上游 `--yes` 预授权后，才把暂存版本发布为正式 `exports/`。

任一条件不满足时：

> **STOP and WAIT — BLOCKING gate**
> 暂存 Skill 未通过封装后复测，禁止发布。

### 第 10 步：构建完成

展示生成完成报告：

```
## ✅ 构建完成！

### 文件清单

技能根目录: exports/

📄 核心文件（3 个）
├── SKILL.md — 中央路由（{行数} 行）
├── CLAUDE.md — 轻薄入口（{行数} 行）
└── AGENTS.md — 多 Agent 入口（{行数} 行）

📂 命令文件（{N} 个）
└── commands/{prefix}/
    ├── init.md — 项目初始化
    ├── build.md — 文件构建
    ├── validate.md — 交叉质检
    ├── export.md — 导出
    ├── install.md — 安装
    ├── add-flow.md — 添加流程阶段
    ├── add-skill.md — 添加外部 Skill
    ├── add-rule.md — 添加规则
    ├── doctor.md — 健康诊断
    └── ...（共 {N} 个）

📂 工作流文件（{N} 个）
└── workflows/
    ├── init-project.md
    ├── build-skill.md
    ├── validate-skill.md
    ├── export-skill.md
    ├── doctor.md
    ├── manage-flow.md
    ├── manage-skills.md
    ├── manage-rules.md
    └── ...（共 {N} 个）

📂 参考文件（2 个）
└── references/
    ├── methodology.md
    └── quality-gates.md

📂 模板文件（{N} 个）
└── templates/
    ├── SKILL-template.md
    ├── CLAUDE-template.md
    └── ...（共 {N} 个）

📂 场景剧本（{N} 个）
└── playbooks/
    └── ...（共 {N} 个）

### 核心统计

- 命令覆盖率: {N}/{N} — 所有命令路由均已实现
- 交叉验证: ✅ 通过（一致性 {N}/{N} + 完整性 {N}/{N}）
- 总文件数: {N} 个
- 模板占位符解析率: 100%（无残留 {{PLACEHOLDER}}）
- 外部 Skill 降级方案: {N} 条全部配置完成
- 步骤实测覆盖率: 100%
- 步骤实测通过率: 100%
- 封装后复测: 100% passed

### 下一步建议

1. `/mate-validate` — 运行一遍完整的交叉质检验证全部文件
2. `/mate-export` — 将生成的 Skill 导出到目标目录
3. `/mate-install` — 安装到 Claude Code 使用

### 版本记录

- 当前版本: v1.0
- 构建时间: {YYYY-MM-DD HH:MM}
- 构建来源: mate-skill /mate-build
```

### 最终更新 STATE.md

```
## STATE.md 更新内容

- 当前阶段: build-complete
- 最近操作: 第 6 轮 — Skill 文件构建完成
- 当前版本: v1.0
- 已完成的轮次: 6/6
- 第 6 轮状态: ✅ 完成
- 文件总数: {N}
- 交叉验证状态: {通过/警告}
- 下一步建议: /mate-validate 或 /mate-export
```

---

## 关键规则

- **每一批次完成必须展示摘要**，用户确认后才能进入下一批
- **Agent 调用失败必须重试**，最多重试 3 次，失败后记录到 STATE.md 错误清单
- **交叉验证是强制门禁**，❌ 不通过项必须全部解决才能继续到 Batch 4
- **步骤真实测试是发行门禁**，覆盖率、执行率、通过率和证据完整率必须全部为 100%
- **暂存版本必须完成封装后复测**，未通过时不得发布到正式 exports/
- **模板占位符必须全部解析**，不允许残留 {{PLACEHOLDER}} 到生成的 SKILL.md / CLAUDE.md / AGENTS.md 中
- **命令文件的实际文件名、YAML 头部 name、SKILL.md 路由表中的命令名**三者必须一致
- **工作流文件引用的命令和文件路径**必须准确对应实际生成的文件
- **生成过程中所有 agent 输出的中间文件**只写入 `exports/.staging-{version}/`，复测通过后再发布
- 每个命令文件必须包含 BLOCKING gate（即使不使用，也要在「关键规则」中解释原因）
- 降级方案不得只写「手动处理」，必须给出具体操作、输入、输出、保存位置、恢复命令和验证方式
- 每个 workflow 的 STATE.md 更新步骤不能遗漏
- 版本号从 v1.0 开始，批量构建递增到 v1.x
- 所有生成操作实时更新 STATE.md，发生错误则在当前待处理中记录
