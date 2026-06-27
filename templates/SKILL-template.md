---
name: {{SKILL_PREFIX}}-skill
description: "{{SKILL_DESCRIPTION}}"
---

# {{SKILL_NAME}}

{{SKILL_DESCRIPTION}}

## 必须遵守

{{RULES_1}}
{{RULES_2}}
{{RULES_3}}
{{RULES_4}}
{{RULES_5}}
{{RULES_6}}
{{RULES_7}}
{{RULES_8}}
{{RULES_9}}
{{RULES_10}}
{{RULES_11}}
{{RULES_12}}
{{RULES_13}}
{{RULES_14}}
{{RULES_15}}
{{RULES_16}}
{{RULES_17}}
{{RULES_18}}
{{RULES_19}}

## 工作流保障

生成的数字员工必须按节点状态机执行 workflow：

1. 每个节点声明 `pending / running / waiting_user / retrying / passed / failed / skipped / rolled_back` 状态。
2. 下游节点启动前，上游节点必须为 `passed`；`skipped` 只能在用户确认并记录影响后放行。
3. 每个节点必须定义输入契约、输出契约、成功判定、失败判定、超时策略、重试策略和质量阈值。
4. 每次状态变化、重试、失败、回滚、工具检测、安装和降级都必须写入 `STATE.md`。
5. 输出质量低于阈值时不得自动流转，必须重试、修复、降级或进入 BLOCKING gate。
6. 调用外部工具前必须检测是否存在；支持自动安装时先展示安装计划并等待用户确认，不支持时输出明确安装命令和降级路径。
7. 每个步骤必须有产物清单，列出必需产物、可选产物、路径、格式、验收标准和缺失处理。
8. 每个节点必须有指令输出契约，约束对用户、Agent 和工具发出的指令内容，禁止未登记指令和不可验证指令。
9. 每次执行完成前必须按产物清单逐项校验；任何必需产物缺失、为空、格式错误或质量未达标，都必须阻断。

## 命令路由

用户输入 `/{{SKILL_PREFIX}}-<name>` 时：

1. 读取 `commands/{{SKILL_PREFIX}}/<name>.md`。
2. 读取命令中对应的 `workflows/*.md`。
3. 按 workflow 执行。
4. 生成/更新当前活动项目 `{{PROJECT_DIR}}/` 内任何 Markdown 后，更新 `STATE.md`。
5. 每个 workflow 节点状态变化后，更新 `STATE.md` 的节点执行监控区。

### 路由逻辑

```
用户输入 "/{{SKILL_PREFIX}}-<name>"
    │
    ├──→ 匹配 commands/{{SKILL_PREFIX}}/<name>.md？
    │       ├── 是 → 读取命令定义
    │       │         ├── 命令引用 workflow？→ 加载对应 workflow 文件
    │       │         ├── 需要参考文件？    → 加载 references/*.md
    │       │         └── 需要模板？        → 加载 templates/*.md
    │       │
    │       └── 否 → 提示 "命令不存在，可用 /{{SKILL_PREFIX}}-list 查看所有命令"
    │
    └──→ 执行命令
            ├── 执行 workflow 步骤
            ├── BLOCKING gate → STOP 等待用户确认
            └── 生成产物 → 写入 {{PROJECT_DIR}}/ → 更新 STATE.md
```

### 命令列表

**核心命令**：

- `/{{SKILL_PREFIX}}-init [项目名]` — 初始化数字员工项目（启动 6 轮引导对话）
- `/{{SKILL_PREFIX}}-build` — 生成所有 Skill 文件
- `/{{SKILL_PREFIX}}-validate` — 交叉质检
- `/{{SKILL_PREFIX}}-export` — 导出 Skill
- `/{{SKILL_PREFIX}}-install` — 安装到 Claude Code

**流程编排**：

- `/{{SKILL_PREFIX}}-add-flow [阶段名]` — 添加流程阶段
- `/{{SKILL_PREFIX}}-insert-flow [阶段名] [after|before:阶段名]` — 插入阶段
- `/{{SKILL_PREFIX}}-del-flow [阶段名]` — 删除阶段
- `/{{SKILL_PREFIX}}-edit-flow [阶段名]` — 编辑阶段细节
- `/{{SKILL_PREFIX}}-move-flow [阶段名] [after|before:阶段名]` — 调整阶段顺序
- `/{{SKILL_PREFIX}}-validate-flow` — 全链 I/O 校验

**外部技能集成**：

- `/{{SKILL_PREFIX}}-add-skill [skill名]` — 添加外部 Skill 集成
- `/{{SKILL_PREFIX}}-del-skill [skill名]` — 移除外部 Skill 集成
- `/{{SKILL_PREFIX}}-check-deps` — 检查外部依赖可用性

**规则与门禁**：

- `/{{SKILL_PREFIX}}-add-rule [描述]` — 添加执行规则
- `/{{SKILL_PREFIX}}-del-rule [编号]` — 删除规则
- `/{{SKILL_PREFIX}}-add-gate [阶段名]` — 配置质量门禁
- `/{{SKILL_PREFIX}}-list-rules` — 查看规则清单

**诊断**：

- `/{{SKILL_PREFIX}}-status` — 查看当前项目状态
- `/{{SKILL_PREFIX}}-doctor` — 健康诊断

### 命令执行协议

每条命令文件（`commands/{{SKILL_PREFIX}}/<name>.md`）遵循以下结构：

```yaml
---
name: {{SKILL_PREFIX}}-<name>
description: "<命令描述>"
argument-hint: "[参数说明]"
---

# /{{SKILL_PREFIX}}-<name> — 中文命令名

## 概述
（在整个流程中的位置和作用）

## 工作流
1. ...（编号步骤）
2. ...
   - **BLOCKING gate**: （明确需要用户确认的点）

## 产出物
- （输出文件列表）

## 关键规则
- （约束和注意事项）
```

## 关键参考

- 方法论：`references/methodology.md`
- 提问策略：`references/questioning.md`
- 质量门禁：`references/quality-gates.md`
- 外部技能集成：`references/skill-integration.md`
- 模板：`templates/*.md.tmpl`
- 场景剧本：`playbooks/*.md`
