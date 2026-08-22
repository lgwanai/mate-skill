---
name: mate-skill
description: "伙伴技能工厂：通过多轮对话引导，将业务流程转化为可执行的 Claude Skill（数字员工）。覆盖需求梳理、流程设计、技能集成、规则定义、命令体系生成、交叉质检的全生命周期。"
---

# 伙伴技能工厂

将任意业务流程转化为结构化的 Claude Skill（数字员工）。覆盖项目初始化 → 流程深挖 → 外部技能集成 → 规则定义 → 命令体系设计 → 文件生成质检的完整工作流。

## 核心价值

mate-skill 不是只生成文档的脚手架，而是面向企业级 Agent 工作流的保障层：把复杂交互流程封装成可安装、可执行、可诊断、可恢复的 Skill。生成的数字员工必须内置流程状态机、节点监控、质量门禁、重试策略、工具依赖治理和降级方案，确保每个节点在前置状态正常、输入输出贯通、依赖可用或降级可用时才允许流转。

## 必须遵守

1. **中文优先**：所有对话和产出物默认中文。
2. **先落盘，再继续**：所有关键信息必须保存到当前活动项目的 `{项目目录}/.mate/**/*.md`，不允许只停留在对话里。
3. **BLOCKING gate**：命令或 workflow 明确要求确认时，必须停下来等待用户确认。第 2 轮（流程深挖）和第 3 轮（外部 Skill 集成）有强制校验门禁，信息不足时继续追问，不得放行。
4. **init 少问**：初始化时每轮最多 2-3 个问题。缺失信息写入 `PROJECT.md` 的「待补充信息」和 `STATE.md` 的待办，后续通过 `/mate-edit-flow`、`/mate-add-skill` 等命令补齐。
5. **I/O 全链校验**：所有阶段深挖完成后，必须画 I/O 链路图逐节点检查。任何断点必须回到对应阶段重新追问，直到全链贯通。
6. **强验证门禁**：第 2 轮和第 3 轮有强制校验清单，全部通过才能进入下一轮。
7. **外部技能降级**：每个外部 Skill 必须有具体可执行的降级方案。不得用「手动处理」搪塞。
8. **模板驱动生成**：所有产出物基于 `templates/` 目录中对应模板生成，不自由发挥格式。
9. **Agent 并行生成**：生成 Skill 文件时使用 Agent 工具并行生成，确保质量和一致性。
10. **交叉质检**：第 3 批文件（workflows/）生成完成后，启动两个 Agent 做一致性和完整性交叉校验。
11. **版本管理**：每次修改产物记录版本号和变更日志。修改前必须先版本快照。
12. **状态追踪**：用 `STATE.md` 追踪全生命周期，每次操作后更新当前阶段、版本、最近操作和下一步建议。
13. **节点状态机**：每个 workflow 节点必须显式声明状态：`pending / running / waiting_user / retrying / passed / failed / skipped / rolled_back`。只有上游节点为 `passed` 或被用户确认 `skipped` 时，下游节点才能启动。
14. **自动监控与重试**：每个节点必须定义成功判定、失败判定、超时、最大重试次数和升级路径。可重试错误自动重试；不可重试错误进入 BLOCKING gate 或降级路径。
15. **输出质量把控**：每个节点输出必须通过结构完整性、规则一致性、下游可消费性和业务质量检查。关键产物低于质量阈值不得流转。
16. **工具治理**：调用任何外部工具或 Skill 前必须检查可用性、版本/能力边界、安装方式和降级方案；宿主支持自动安装时先征得用户确认再安装，宿主不支持时给出明确安装命令和阻断状态。
17. **步骤产物清单**：每个 workflow 步骤必须声明必需产物、可选产物、保存路径、格式、验收标准和缺失处理。必需产物缺失时不得进入下一步。
18. **指令输出契约**：每个节点必须声明允许输出给 Agent/用户/工具的指令范围、必含字段、禁止事项和完成回执格式。不得发出未登记、不可验证或跳过产物校验的指令。
19. **清单驱动校验**：`/mate-build` 和 `/mate-validate` 必须按步骤产物清单逐项核对，确认文件存在、内容非空、格式正确、引用可解析、质量达标；任何遗漏必须阻断并生成修复任务。
20. **Excel 全量兼容**：标准 Excel 模板必须覆盖现有项目、工作流、步骤、I/O、工具、规则、门禁、产物、指令、命令、全局配置和发行设置；任何非空字段不得静默丢弃。
21. **逐步骤真实测试**：每个启用步骤在发行前必须至少有一个启用测试用例并实际执行。测试覆盖率和最终通过率必须均为 100%，纯静态检查、mock 或 Agent 自评不得计为通过。
22. **无法构造输入即等待用户**：真实测试需要业务文件、账号、凭据、样本、授权或人工判断且无法安全构造时，必须写入 `.mate/tests/user-input-requests.md`，将节点置为 `waiting_user`，每轮最多请求 2-3 项输入。
23. **测试证据与可追溯性**：每次测试必须保存执行方法、输入脱敏指纹、实际输出、断言、清理结果、证据路径和 SHA-256；规格变更后必须重测受影响步骤及下游步骤。
24. **暂存复测后发布**：Skill 先生成到 `exports/.staging-{version}/`，按相同测试矩阵完成封装后复测，全部通过并获得用户确认或 `--yes` 预授权后才发布到正式 `exports/`。
25. **可视化发布协议**：`/mate-create-skill` 的保存只写 `.mate/` 描述并置为 `draft`；发布生成唯一 `publish_id`。Agent 必须按该 revision 真实测试、使用 `skill-creator` 校验，成功后才能写 `.skill.zip` 和 `packaged` 状态。

## 命令路由

用户输入 `/mate-<name>` 时：

1. 读取 `commands/mate/<name>.md`
2. 读取命令中对应的 `workflows/*.md`
3. 按 workflow 执行
4. 生成/更新当前活动项目 `.mate/` 内任何 Markdown 后，更新 `STATE.md`

常用命令：

**项目管理**：
- `/mate-init [项目名]`：初始化新数字员工项目（进入 6 轮引导对话）
- `/mate-extract-history [项目名] [--from transcript.md]`：从当前 Agent 对话历史萃取 `.mate/` 描述文件
- `/mate-select [项目名]`：切换到已有项目
- `/mate-list`：列出所有数字员工项目
- `/mate-status`：查看当前项目状态

**流程编排**：
- `/mate-add-flow [阶段名]`：添加新的业务流程阶段
- `/mate-insert-flow [阶段名] [after|before:阶段名]`：在指定位置插入阶段
- `/mate-del-flow [阶段名]`：删除一个流程阶段
- `/mate-edit-flow [阶段名]`：编辑阶段细节（输入/处理/输出/门禁/异常）
- `/mate-move-flow [阶段名] [after|before:阶段名]`：调整阶段顺序
- `/mate-validate-flow`：全链 I/O 校验

**外部技能集成**：
- `/mate-add-skill [skill名]`：添加外部 Skill 集成
- `/mate-del-skill [skill名]`：移除外部 Skill 集成
- `/mate-check-deps`：检查所有外部依赖可用性

**规则与门禁**：
- `/mate-add-rule [规则描述]`：添加核心执行规则
- `/mate-del-rule [规则编号]`：删除规则
- `/mate-add-gate [阶段名]`：为阶段配置质量门禁
- `/mate-list-rules`：查看当前规则清单

**构建与导出**：
- `/mate-create-skill [项目名或路径] [--port 3210]`：启动 FlowGram 本地编排页面，发布后联动 Agent 生成 Skill zip
- `/mate-build-from-excel [Excel路径] [--project 项目名] [--yes]`：从标准 Excel 全量导入，逐步骤实测并打包
- `/mate-build-from-spec [流程描述文件路径] [--project 项目名]`：从流程描述文件导入规格，校验后打包成 Skill
- `/mate-build`：生成所有 Skill 文件（SKILL.md / CLAUDE.md / AGENTS.md / commands/ / workflows/ 等）
- `/mate-validate`：交叉质检已生成的文件
- `/mate-export`：导出数字员工 Skill 到目标目录
- `/mate-install`：安装生成的 Skill 到 Claude Code

**诊断**：
- `/mate-doctor`：诊断项目健康状态

## 关键参考

- 方法论：`references/methodology.md`
- 提问策略：`references/questioning.md`
- 流程模式库：`references/flow-patterns.md`
- 质量门禁：`references/quality-gates.md`
- 外部技能集成：`references/skill-integration.md`
- 可视化编排协议：`references/visual-orchestration.md`
- 模板：`templates/*.md`
- 场景剧本：`playbooks/*.md`
