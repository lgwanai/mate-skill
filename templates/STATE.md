# {{PROJECT_DIR}} — 数字员工创建项目状态

> **最后更新**: {{DATE}} | **会话**: {{SESSION_ID}} | **活动项目**: `{{PROJECT_DIR}}`

## 当前状态

| 项目 | 内容 |
|------|------|
| 当前阶段 | {{CURRENT_PHASE}} |
| 当前版本 | v{{VERSION}} |
| 最近操作 | {{LAST_ACTION}} |
| 上次会话 | {{LAST_SESSION_DATE}} |
| 日程状态 | {{SCHEDULE_STATUS}} |
| 累计轮次 | {{ROUNDS_COMPLETED}} / 6 |
| 阻断项数 | {{BLOCKER_COUNT}} |

### 状态进度条

```
第 1 轮 [{{BAR_R1}}] 第 2 轮 [{{BAR_R2}}] 第 3 轮 [{{BAR_R3}}]
第 4 轮 [{{BAR_R4}}] 第 5 轮 [{{BAR_R5}}] 第 6 轮 [{{BAR_R6}}]
整体进度: {{OVERALL_PROGRESS}}%
```

## 轮次进度

| # | 轮次 | 状态 | 完成日期 | 关键产出 | 门禁通过 |
|---|------|:---:|:-------:|---------|:-------:|
| 1 | 项目命名与定位 | {{R1_STATUS}} | {{R1_DATE}} | PROJECT.md / STATE.md | — |
| 2 | 业务流程深挖 | {{R2_STATUS}} | {{R2_DATE}} | `flows/*.md` — 全链 I/O | {{R2_GATE}} |
| 3 | 外部 Skill 集成 | {{R3_STATUS}} | {{R3_DATE}} | `skills/*.md` — 降级方案 | {{R3_GATE}} |
| 4 | 核心规则定义 | {{R4_STATUS}} | {{R4_DATE}} | RULES.md | — |
| 5 | 命令体系设计 | {{R5_STATUS}} | {{R5_DATE}} | commands/ 目录定义 | — |
| 6 | 文件生成与质检 | {{R6_STATUS}} | {{R6_DATE}} | exports/ 全部文件 | {{R6_GATE}} |

**状态图例**: ⬜ 待执行 | 🔄 进行中 | ✅ 完成 | ⚠️ 有缺口 | ❌ 阻断

### 当前活跃轮次详情

- **轮次**: {{ACTIVE_ROUND}}
- **目标**: {{ACTIVE_GOAL}}
- **进行中的操作**: {{ACTIVE_ACTION}}
- **已完成子步骤**: {{ACTIVE_DONE_COUNT}} / {{ACTIVE_TOTAL_COUNT}}
- **剩余待完成**:
  - [ ] {{ACTIVE_TODO_1}}
  - [ ] {{ACTIVE_TODO_2}}

## 节点执行监控

| 节点 ID | 节点名称 | 前置节点 | 状态 | 开始时间 | 结束时间 | 质量分 | 重试次数 | 下一步 |
|---------|----------|----------|------|----------|----------|:------:|:--------:|--------|
| {{NODE_ID_1}} | {{NODE_NAME_1}} | {{NODE_UPSTREAM_1}} | {{NODE_STATUS_1}} | {{NODE_STARTED_1}} | {{NODE_ENDED_1}} | {{NODE_QUALITY_1}} | {{NODE_RETRY_1}} | {{NODE_NEXT_1}} |
| {{NODE_ID_2}} | {{NODE_NAME_2}} | {{NODE_UPSTREAM_2}} | {{NODE_STATUS_2}} | {{NODE_STARTED_2}} | {{NODE_ENDED_2}} | {{NODE_QUALITY_2}} | {{NODE_RETRY_2}} | {{NODE_NEXT_2}} |

### 当前阻断节点

| 节点 ID | 阻断原因 | 所需动作 | 责任方 | 是否 BLOCKING |
|---------|----------|----------|--------|:-------------:|
| {{BLOCKED_NODE_1}} | {{BLOCKED_REASON_1}} | {{BLOCKED_ACTION_1}} | {{BLOCKED_OWNER_1}} | {{BLOCKED_IS_BLOCKING_1}} |
| {{BLOCKED_NODE_2}} | {{BLOCKED_REASON_2}} | {{BLOCKED_ACTION_2}} | {{BLOCKED_OWNER_2}} | {{BLOCKED_IS_BLOCKING_2}} |

### 重试记录

| 时间 | 节点 ID | 失败原因 | 重试次数 | 本次调整 | 结果 |
|------|---------|----------|:--------:|----------|------|
| {{RETRY_TIME_1}} | {{RETRY_NODE_1}} | {{RETRY_REASON_1}} | {{RETRY_COUNT_1}} | {{RETRY_CHANGE_1}} | {{RETRY_RESULT_1}} |
| {{RETRY_TIME_2}} | {{RETRY_NODE_2}} | {{RETRY_REASON_2}} | {{RETRY_COUNT_2}} | {{RETRY_CHANGE_2}} | {{RETRY_RESULT_2}} |

### 工具依赖状态

| 工具/Skill | 调用节点 | 检测状态 | 安装策略 | 用户确认 | 降级状态 | 最后检查 |
|------------|----------|----------|----------|----------|----------|----------|
| {{TOOL_NAME_1}} | {{TOOL_NODE_1}} | {{TOOL_STATUS_1}} | {{TOOL_INSTALL_STRATEGY_1}} | {{TOOL_USER_CONFIRM_1}} | {{TOOL_FALLBACK_STATUS_1}} | {{TOOL_CHECKED_1}} |
| {{TOOL_NAME_2}} | {{TOOL_NODE_2}} | {{TOOL_STATUS_2}} | {{TOOL_INSTALL_STRATEGY_2}} | {{TOOL_USER_CONFIRM_2}} | {{TOOL_FALLBACK_STATUS_2}} | {{TOOL_CHECKED_2}} |

## 最近决策摘要

| 日期 | 决策 | 原因 |
|------|------|------|
| {{DECISION_DATE_1}} | {{DECISION_1}} | {{REASON_1}} |
| {{DECISION_DATE_2}} | {{DECISION_2}} | {{REASON_2}} |
| {{DECISION_DATE_3}} | {{DECISION_3}} | {{REASON_3}} |

## 待处理

### P0（阻塞项 — 不解决无法继续）

- [ ] {{TODO_P0_1}} — {{TODO_P0_1_NOTE}}
- [ ] {{TODO_P0_2}} — {{TODO_P0_2_NOTE}}

### P1（重要不紧急）

- [ ] {{TODO_P1_1}} — {{TODO_P1_1_NOTE}}
- [ ] {{TODO_P1_2}} — {{TODO_P1_2_NOTE}}
- [ ] {{TODO_P1_3}} — {{TODO_P1_3_NOTE}}

### 阻断项

- 🚫 {{BLOCKER_1}}: {{BLOCKER_DESC}} — 缓解措施: {{BLOCKER_MITIGATION}}
- 🚫 {{BLOCKER_2}}: {{BLOCKER_DESC_2}} — 缓解措施: {{BLOCKER_MITIGATION_2}}

### 关注点

- ⚠️ {{CONCERN_1}}: {{CONCERN_DESC}} — 建议: {{CONCERN_SUGGESTION}}
- ⚠️ {{CONCERN_2}}: {{CONCERN_DESC_2}} — 建议: {{CONCERN_SUGGESTION_2}}

## 文件状态索引

| 文件 | 路径 | 存在 | 版本 | 状态 | 最后更新 |
|------|------|:---:|:----:|:----:|:-------:|
| 项目概览 | `.mate/PROJECT.md` | {{FILE_PROJECT_EXISTS}} | v{{VER_PROJECT}} | {{FILE_PROJECT_STATUS}} | {{FILE_PROJECT_DATE}} |
| 状态追踪 | `.mate/STATE.md` | {{FILE_STATE_EXISTS}} | v{{VER_STATE}} | {{FILE_STATE_STATUS}} | {{FILE_STATE_DATE}} |
| 规则注册 | `.mate/RULES.md` | {{FILE_RULES_EXISTS}} | v{{VER_RULES}} | {{FILE_RULES_STATUS}} | {{FILE_RULES_DATE}} |
| 流程规格 | `.mate/flows/` | {{FILE_FLOWS_EXISTS}} | — | {{FILE_FLOWS_STATUS}} | {{FILE_FLOWS_DATE}} |
| 技能规格 | `.mate/skills/` | {{FILE_SKILLS_EXISTS}} | — | {{FILE_SKILLS_STATUS}} | {{FILE_SKILLS_DATE}} |
| 测试计划 | `.mate/tests/test-plan.md` | {{FILE_TEST_PLAN_EXISTS}} | v{{VER_TEST_PLAN}} | {{FILE_TEST_PLAN_STATUS}} | {{FILE_TEST_PLAN_DATE}} |
| 实测结果 | `.mate/tests/test-results.md` | {{FILE_TEST_RESULTS_EXISTS}} | v{{VER_TEST_RESULTS}} | {{FILE_TEST_RESULTS_STATUS}} | {{FILE_TEST_RESULTS_DATE}} |
| 封装后复测 | `.mate/tests/package-replay-results.md` | {{FILE_REPLAY_EXISTS}} | v{{VER_REPLAY}} | {{FILE_REPLAY_STATUS}} | {{FILE_REPLAY_DATE}} |
| 中央路由 | `exports/SKILL.md` | {{FILE_SKILLMD_EXISTS}} | v{{VER_SKILLMD}} | {{FILE_SKILLMD_STATUS}} | — |
| CLI 入口 | `exports/CLAUDE.md` | {{FILE_CLAUDE_EXISTS}} | v{{VER_CLAUDE}} | {{FILE_CLAUDE_STATUS}} | — |
| Agent 入口 | `exports/AGENTS.md` | {{FILE_AGENTS_EXISTS}} | v{{VER_AGENTS}} | {{FILE_AGENTS_STATUS}} | — |
| 项目 README | `exports/README.md` | {{FILE_README_EXISTS}} | v{{VER_README}} | {{FILE_README_STATUS}} | — |
| 命令目录 | `exports/commands/` | {{FILE_COMMANDS_EXISTS}} | — | {{FILE_COMMANDS_STATUS}} | — |
| 工作流目录 | `exports/workflows/` | {{FILE_WORKFLOWS_EXISTS}} | — | {{FILE_WORKFLOWS_STATUS}} | — |
| 参考目录 | `exports/references/` | {{FILE_REFS_EXISTS}} | — | {{FILE_REFS_STATUS}} | — |
| 模板目录 | `exports/templates/` | {{FILE_TPL_EXISTS}} | — | {{FILE_TPL_STATUS}} | — |

### 文件检查规则

- 每个轮次完成后，更新对应文件的状态
- 文件 `存在` = 该文件/目录已创建
- 文件 `状态` = 待生成 / 进行中 / 已完成 / 需修复
- 最终所有文件状态应为 `已完成`

## 下一步建议

根据当前阶段 {{CURRENT_PHASE}}，推荐以下操作：

1. **{{NEXT_STEP_1}}**
   - 执行命令：`{{NEXT_CMD_1}}`
   - 预期产出：{{NEXT_OUTPUT_1}}

2. **{{NEXT_STEP_2}}**
   - 执行命令：`{{NEXT_CMD_2}}`
   - 预期产出：{{NEXT_OUTPUT_2}}

3. **{{NEXT_STEP_3}}**
   - 执行命令：`{{NEXT_CMD_3}}`
   - 预期产出：{{NEXT_OUTPUT_3}}

## 版本变更日志

| 版本 | 日期 | 变更内容 | 操作人 |
|:----:|:----:|---------|:-----:|
| v0.1 | {{DATE}} | 项目初始化 — 创建 PROJECT.md 和 STATE.md | mate-skill init |
| v0.2 | {{DATE}} | 第 1 轮完成 — 确认名称和定位 | mate-skill |
| v0.3 | {{DATE}} | {{CHANGE_0_3}} | mate-skill |
| v0.4 | {{DATE}} | {{CHANGE_0_4}} | mate-skill |
| v0.5 | {{DATE}} | {{CHANGE_0_5}} | mate-skill |
| v1.0 | {{DATE}} | {{CHANGE_1_0}} | mate-skill |
| v{{VERSION}} | {{DATE}} | {{CHANGE_LOG}} | mate-skill |

---

*本文件由 mate-skill 自动生成，每次操作后更新。保持聚焦状态追踪，详细决策记录在 PROJECT.md 中。*
