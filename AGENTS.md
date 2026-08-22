# AGENTS.md — mate-skill

This repository is **mate-skill**，伙伴技能工厂 (Digital Employee Factory)。一个元技能：通过引导式对话将任意业务流程转化为结构化的 Claude Skill（数字员工）。支持 Codex 和 OpenCode Agent。

## Authority

- 权威入口：`SKILL.md`
- 命令定义：`commands/mate/*.md`
- 工作流细节：`workflows/*.md`
- 模板：`templates/*.md`

不要在本文件中重复工作流逻辑。处理任何数字员工创建、流程编排、规则管理、构建导出请求时先读取 `SKILL.md`。

## Invocation Model

将 `/mate-<name>` 映射到 `commands/mate/<name>.md`：

1. 映射 `/mate-<name>` → `commands/mate/<name>.md`
2. 读取映射的命令文件
3. 读取命令引用的 workflow/template/reference 文件
4. 端到端执行，遵守所有 BLOCKING gate

如果宿主支持斜杠命令，用以下方式安装：

```bash
bash scripts/install.sh --codex --opencode --claude
```

## Core Commands

**项目管理**：
- `/mate-init [项目名]` — 初始化新数字员工项目
- `/mate-extract-history [项目名] [--from transcript.md]` — 从当前 Agent 对话历史萃取 `.mate/` 描述文件
- `/mate-select [项目名]` — 切换活动项目
- `/mate-list` — 列出所有项目
- `/mate-status` — 查看当前项目状态

**流程编排**：
- `/mate-add-flow [阶段名]` — 添加流程阶段
- `/mate-insert-flow [阶段名] [after|before:阶段名]` — 插入阶段
- `/mate-del-flow [阶段名]` — 删除阶段
- `/mate-edit-flow [阶段名]` — 编辑阶段细节
- `/mate-move-flow [阶段名] [after|before:阶段名]` — 调整阶段顺序
- `/mate-validate-flow` — 全链 I/O 校验

**外部技能集成**：
- `/mate-add-skill [skill名]` — 添加外部 Skill
- `/mate-del-skill [skill名]` — 移除外部 Skill
- `/mate-check-deps` — 检查依赖可用性

**规则与门禁**：
- `/mate-add-rule [规则描述]` — 添加执行规则
- `/mate-del-rule [规则编号]` — 删除规则
- `/mate-add-gate [阶段名]` — 配置质量门禁
- `/mate-list-rules` — 查看规则清单

**构建与导出**：
- `/mate-create-skill [项目名或路径] [--port 3210]` — 启动 FlowGram 可视化编排器，发布后联动 Agent 生成 Skill zip
- `/mate-build-from-excel [Excel路径] [--project 项目名] [--yes]` — 从标准 Excel 全量导入，逐步骤实测后打包
- `/mate-build-from-spec [流程描述文件路径] [--project 项目名]` — 从流程描述文件导入规格，校验后打包成 Skill
- `/mate-build` — 生成所有 Skill 文件
- `/mate-validate` — 交叉质检
- `/mate-export` — 导出 Skill
- `/mate-install` — 安装到 Claude Code

**诊断**：
- `/mate-doctor` — 项目健康诊断

## Non-Negotiables

- 中文输出默认
- 每轮对话最多 2-3 个问题
- BLOCKING gate 处显式停止并等待用户确认
- 过程文件锁定在 `{活动项目}/.mate/` 目录
- 生成的数字员工 Skill 文件导出到 `{活动项目}/exports/`
- 第 2 轮和第 3 轮有强制校验门禁，全部通过才能进入下一轮
- 每个外部 Skill 必须有具体可执行的降级方案（不得说「手动处理」）
- I/O 全链必须贯通，任何断点必须修复
- `/mate-init` 每轮最多 3 问，缺失信息记入 PROJECT.md 和 STATE.md
- `/mate-extract-history` 只能萃取并落盘描述文件，用户确认前不得打包
- `/mate-build-from-spec` 必须先校验可行性和外部依赖 Skill 正确性，用户确认后才能打包
- `/mate-build-from-excel` 必须保持所有非空字段、实现现有配置 100% 映射，并要求每个启用步骤实际测试通过
- `/mate-create-skill` 的保存与发布必须分离；Agent 只消费新的 `published` revision，并使用 `skill-creator` 校验后生成 zip
- 测试输入无法安全构造时必须进入 `waiting_user`，每轮最多请求 2-3 项具体输入
- 未达到步骤测试覆盖率 100%、通过率 100% 或缺少执行证据时不得发布到 `exports/`
- 所有用户回答、中间判断、决策记录必须落盘到 `.mate/**/*.md`
