# mate-skill

伙伴技能工厂：将复杂 Agent 交互流程封装为可安装、可执行、可诊断、可恢复的 Claude Skill。

mate-skill 的目标不是只生成一组文档，而是生成一个能严格管控业务流程的 Skill。生成后的数字员工会按工作流状态机执行，每个节点都必须满足上游状态正常、输入输出贯通、工具可用或降级可用、步骤产物齐全、输出质量达标后才允许流转。

## Features

- **Workflow control**: 用 `pending / running / waiting_user / retrying / passed / failed / skipped / rolled_back` 状态管控每个节点。
- **Artifact checklist**: 每一步必须声明必需产物、保存路径、格式、验收标准和缺失处理。
- **Instruction contract**: 每条发给用户、Agent 或工具的指令都必须声明对象、动作、输入、输出、禁止事项和完成回执。
- **Quality gates**: 第 2 轮流程深挖、第 3 轮外部 Skill 集成、第 6 轮文件生成有强制校验。
- **Dependency governance**: 外部工具或 Skill 调用前必须检测可用性，支持安装确认、提示安装和可执行降级。
- **Retry and recovery**: 节点失败时按策略重试、降级、回滚或进入 BLOCKING gate。
- **Template-driven output**: 产出文件基于 `templates/` 生成，保持结构一致。
- **Cross validation**: 通过双 Agent 交叉质检验证一致性、完整性、产物清单和指令契约。
- **Excel specification**: 提供覆盖现有全部配置的多工作流、多步骤 Excel 模板，填写后可直接导入。
- **Real step testing**: 每个启用步骤必须实际执行并留存证据；覆盖率和通过率均为 100% 才能发行。
- **Visual orchestration**: 基于 FlowGram 的本地画布编辑节点，保存为 `.mate/` 描述，发布后由当前 Agent 自动消费并生成 `.skill.zip`。

## How It Works

```mermaid
flowchart LR
    A["业务流程描述 / 标准 Excel / FlowGram 画布"] --> B["6 轮引导、全量导入或可视化编排"]
    B --> C["流程 / 规则 / 工具 / 门禁规格"]
    C --> T["逐步骤真实测试"]
    T --> D["生成暂存 Skill"]
    D --> R["封装后逐步骤复测"]
    R --> E["交叉质检并发布"]
    E --> F["可安装数字员工 Skill"]

    F --> G["状态机执行"]
    G --> H["产物清单校验"]
    H --> I["指令契约校验"]
    I --> J["质量门禁放行"]
```

生成的数字员工 Skill 通常包含：

- `SKILL.md`: 中央路由、必须遵守的规则、命令入口
- `commands/`: 每个业务操作对应的斜杠命令
- `workflows/`: 节点级执行步骤、产物清单、指令契约、门禁
- `templates/`: 标准化产出模板
- `references/`: 方法论、质量门禁、工具集成规范
- `playbooks/`: 常见场景剧本

## Workflow

mate-skill 通过 6 轮建模把业务流程转成可执行 Skill：

| Round | Purpose | Required Output |
|------:|---------|-----------------|
| 1 | 项目命名与定位 | 项目名称、命令前缀、场景边界 |
| 2 | 业务流程深挖 | 阶段列表、5 维阶段规格、I/O 全链校验 |
| 3 | 外部 Skill 集成 | 调用时机、I/O、检测命令、安装策略、降级方案 |
| 4 | 规则定义 | 通用规则、自定义规则、规则冲突检查 |
| 5 | 命令体系设计 | 命令路由、参数、管理命令 |
| 6 | 文件生成与质检 | `exports/` Skill 文件、交叉验证报告 |

第 2 轮和第 3 轮是强制校验门禁。信息不足时必须继续追问，不能放行。

## Core Guarantees

生成后的 Skill 必须遵守以下关键约束：

| Area | Guarantee |
|------|-----------|
| 状态流转 | 下游节点只能在上游 `passed` 后启动；`skipped` 必须有用户确认和影响记录 |
| 产物完整性 | 每个步骤的必需产物必须存在、非空、格式正确、引用可解析 |
| 指令可控 | 不允许发出未登记、不可验证或跳过产物校验的指令 |
| 质量门禁 | 输出必须通过结构完整性、I/O 兼容性、规则一致性和业务质量检查 |
| 工具治理 | 外部依赖必须有检测、安装/提示安装、失败策略和降级方案 |
| 状态追踪 | 每次状态变化、重试、失败、回滚、工具检测和降级都写入 `STATE.md` |
| 实测发行 | 每个启用步骤至少一个实际执行用例，覆盖率、执行率和通过率均为 100% |

## Commands

### Project Management

| Command | Description |
|---------|-------------|
| `/mate-init [项目名]` | 初始化新数字员工项目，启动 6 轮引导 |
| `/mate-extract-history [项目名] [--from transcript.md]` | 从当前 Agent 对话历史萃取 `.mate/` 描述文件 |
| `/mate-select [项目名]` | 切换活动项目 |
| `/mate-list` | 列出所有项目 |
| `/mate-status` | 查看当前项目状态 |
| `/mate-doctor` | 执行健康诊断 |

### Flow Management

| Command | Description |
|---------|-------------|
| `/mate-add-flow [阶段名]` | 添加流程阶段 |
| `/mate-insert-flow [阶段名] [after\|before:阶段名]` | 插入流程阶段 |
| `/mate-edit-flow [阶段名]` | 编辑阶段输入、处理、输出、门禁、异常 |
| `/mate-del-flow [阶段名]` | 删除流程阶段 |
| `/mate-move-flow [阶段名] [after\|before:阶段名]` | 调整阶段顺序 |
| `/mate-validate-flow` | 执行 I/O 全链校验 |

### Skill and Rule Management

| Command | Description |
|---------|-------------|
| `/mate-add-skill [skill名]` | 添加外部 Skill 集成 |
| `/mate-del-skill [skill名]` | 移除外部 Skill 集成 |
| `/mate-check-deps` | 检查外部依赖可用性 |
| `/mate-add-rule [规则描述]` | 添加执行规则 |
| `/mate-del-rule [规则编号]` | 删除执行规则 |
| `/mate-add-gate [阶段名]` | 配置质量门禁 |
| `/mate-list-rules` | 查看规则清单 |

### Build and Release

| Command | Description |
|---------|-------------|
| `/mate-create-skill [项目名或路径] [--port 3210]` | 启动 FlowGram 本地编排器，发布后联动 Agent 生成 Skill zip |
| `/mate-build-from-excel [Excel路径] [--project 项目名] [--yes]` | 从标准 Excel 全量导入，逐步骤实测后打包 |
| `/mate-build-from-spec [流程描述文件路径] [--project 项目名]` | 从流程描述文件导入规格，校验后打包成 Skill |
| `/mate-build` | 生成完整 Skill 文件系统 |
| `/mate-validate` | 交叉质检生成文件 |
| `/mate-export` | 导出 Skill |
| `/mate-install` | 安装生成的 Skill |

## Installation

Clone this repository:

```bash
git clone <repo-url> ~/workspace/mate-skill
cd ~/workspace/mate-skill
```

Install slash commands for supported hosts:

```bash
bash scripts/install.sh --codex --opencode --claude
```

Install only for Claude Code:

```bash
bash scripts/install.sh --claude
```

## Quick Start

### Guided creation

Create a new digital employee project:

```bash
/mate-init "approval-bot"
```

Follow the guided rounds, then build and validate:

```bash
/mate-build
/mate-validate
/mate-install
```

### Extract from an existing Agent conversation

If the workflow has already been discussed in the current Agent thread, extract the conversation into mate-skill project files:

```bash
/mate-extract-history "approval-bot"
```

If the host cannot expose the full conversation history, provide an exported transcript:

```bash
/mate-extract-history "approval-bot" --from transcript.md
```

This command only creates or updates `.mate/` description files. It does not package the Skill until the user confirms the extracted specification.

### Build from a process description file

Use the template at [templates/FLOW-DESCRIPTION.md](templates/FLOW-DESCRIPTION.md), then run:

```bash
/mate-build-from-spec specs/approval-flow.md --project approval-bot
```

Before packaging, mate-skill validates:

- workflow feasibility
- I/O chain continuity
- external Skill correctness
- required artifact checklist
- instruction output contract
- quality gates and blocking risks

Packaging starts only after the user confirms the feasibility report and build plan.

### Build from Excel

打开 [Excel 配置模板](templates/mate-skill-config-template.xlsx)，按工作表填写项目、多个工作流和步骤、输入、执行逻辑、工具、输出、异常、规则、门禁、产物、指令、命令、全局配置和测试用例，然后运行：

```bash
/mate-build-from-excel specs/approval-bot.xlsx --project approval-bot
```

如希望在全部测试通过后自动确认最终发布，可显式使用：

```bash
/mate-build-from-excel specs/approval-bot.xlsx --project approval-bot --yes
```

`--yes` 不跳过依赖探测、用户输入、安全确认或测试门禁。mate-skill 会无损解析 Excel、逐步骤实际测试、保存证据、生成暂存 Skill，并在封装后复测覆盖率和通过率均达到 100% 后发布到 `exports/`。

字段和兼容性说明见 [Excel 配置规范](templates/MATE-SKILL-EXCEL-SCHEMA.md)。

### Visual creation with FlowGram

```bash
/mate-create-skill approval-bot
```

命令会启动只监听本机回环地址的可视化页面。默认的开始节点配置 Skill 基本信息；点击节点右侧 `+` 创建流程、条件、工具或质量门禁后继节点，无需左侧 toolbox。条件节点支持多个带独立表达式、输出端口和后继节点的分支。

- “保存描述”原子写入 `approval-bot/.mate/`，状态为 `draft`，不会打包。
- “发布并打包”写入唯一 `publish_id`；当前 Agent 轮询到事件后执行真实测试，使用 `skill-creator` 生成并校验 Skill。
- 成功产出 `approval-bot/exports/{skill-id}-{version}-r{revision}.skill.zip`；是否安装不影响 zip 产出。

页面与 Agent 的文件协议见 [可视化编排协议](references/visual-orchestration.md)。[FlowGram](https://github.com/bytedance/flowgram.ai) 是画布框架，mate-skill 通过固定版本的 `@flowgram.ai/free-layout-editor` 在其上实现项目字段、状态事件、测试门禁和 Skill 打包桥接。

For a concrete example, see [examples/simple-approval/README.md](examples/simple-approval/README.md) and [playbooks/create-approval-flow.md](playbooks/create-approval-flow.md).

## Repository Structure

```text
mate-skill/
├── SKILL.md                  # Authoritative entry point
├── AGENTS.md                 # Agent entry point
├── CLAUDE.md                 # Claude Code entry point
├── commands/mate/           # Slash command definitions
├── workflows/                # Command workflow details
├── references/               # Methodology and validation specs
├── apps/flowgram-skill-studio/ # FlowGram local visual editor
├── templates/                # Generation templates
│   ├── FLOW-DESCRIPTION.md   # Markdown import template
│   ├── mate-skill-config-template.xlsx
│   └── MATE-SKILL-EXCEL-SCHEMA.md
├── playbooks/                # Scenario playbooks
├── examples/                 # Example projects
└── scripts/                  # Installation scripts
```

Generated projects use this structure:

```text
{project}/
├── .mate/                   # Internal process files
│   ├── PROJECT.md
│   ├── STATE.md
│   ├── RULES.md
│   ├── flows/
│   ├── skills/
│   ├── gates/
│   ├── orchestration/
│   │   ├── workflow.json
│   │   ├── status.json
│   │   └── package-manifest.json
│   └── tests/
│       ├── test-plan.md
│       ├── test-results.md
│       ├── package-replay-results.md
│       └── evidence/
└── exports/                  # Generated Skill files and release archives
    ├── {skill-id}-{version}-r{revision}/
    └── {skill-id}-{version}-r{revision}.skill.zip
```

## Validation Model

`/mate-validate` performs two complementary checks:

| Validator | Focus |
|-----------|-------|
| Agent A | 命令映射、路径引用、前缀一致性、模板占位符、规则引用 |
| Agent B | BLOCKING gate、降级方案、I/O 链、步骤产物清单、指令输出契约、STATE 更新 |

A generated Skill is not considered complete until all blocking validation items pass.
