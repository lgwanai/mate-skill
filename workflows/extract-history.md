# 对话历史萃取工作流

## 概述

将当前 Agent 对话历史转化为 mate-skill 可用的结构化描述文件。该工作流用于用户已经通过自然语言讨论了一个数字员工或业务流程，但尚未按 `/mate-init` 的 6 轮格式落盘的场景。

**调用命令**：`/mate-extract-history [项目名] [--from transcript.md]`

**核心原则**：先萃取、再校验、再确认。未确认前不得打包 Skill。

## 前置条件

- 当前工作区可写。
- 存在当前 Agent 可见的对话历史，或用户提供 transcript 文件。
- 如果提供 `[项目名]`，使用该项目名初始化目录；否则从对话中推断，推断不出则使用 `conversation-derived-skill` 并标记待确认。

## 执行步骤

### 步骤 1：获取对话历史

优先使用当前 Agent 上下文中可见的完整对话历史。若宿主只暴露部分上下文，必须说明可见范围，并要求用户提供完整 transcript 文件。

支持输入：

- 当前上下文中的对话历史
- `--from transcript.md`
- 用户粘贴的 Markdown / TXT 对话记录

如果无法取得足够上下文：

> **STOP and WAIT — BLOCKING gate**
> 当前宿主未提供完整对话历史。请提供 transcript 文件路径，或粘贴需要萃取的对话内容。

### 步骤 2：建立萃取维度

按以下维度扫描对话：

| 维度 | 需要提取的内容 | 来源标记 |
|------|----------------|----------|
| 项目定位 | 名称、目标用户、核心场景、边界 | explicit / inferred / missing |
| 流程阶段 | 阶段名称、顺序、触发条件、结束状态 | explicit / inferred / missing |
| I/O 链 | 每阶段输入、输出、格式、下游消费者 | explicit / inferred / missing |
| 节点控制 | 状态、成功判定、失败判定、重试、回滚 | explicit / inferred / missing |
| 产物清单 | 每步必需产物、路径、格式、验收标准 | explicit / inferred / missing |
| 指令契约 | 对用户/Agent/工具的允许指令和完成回执 | explicit / inferred / missing |
| 外部依赖 | Skill/工具名称、调用时机、检测命令、降级方案 | explicit / inferred / missing |
| 规则门禁 | BLOCKING gate、质量门禁、业务规则 | explicit / inferred / missing |
| 待确认项 | 信息缺口、冲突、风险、假设 | missing / conflict |

### 步骤 3：写入对话萃取分析

生成 `.mate/intake/conversation-analysis.md`：

```markdown
# 对话历史萃取分析

## 信息来源
- 来源类型: 当前 Agent 对话 / transcript 文件
- 可见范围: {说明}
- 萃取时间: {timestamp}

## 明确需求
{用户明确表达的目标}

## 推断需求
| 推断项 | 推断依据 | 置信度 | 是否需确认 |
|--------|----------|:------:|:----------:|

## 冲突与缺口
| 优先级 | 问题 | 影响 | 建议补充方式 |
|--------|------|------|--------------|

## 可落盘规格摘要
{PROJECT / flows / skills / rules / gates 摘要}
```

### 步骤 4：生成 `.mate/` 规格文件

按模板写入：

- `.mate/PROJECT.md`
- `.mate/STATE.md`
- `.mate/flows/{nn}-{stage}.md`
- `.mate/skills/{skill}.md`
- `.mate/RULES.md`
- `.mate/gates/{gate}.md`

每个字段必须带来源标记：

```markdown
> 来源: explicit | inferred | missing
> 依据: {对话摘录或推断理由}
```

### 步骤 5：执行萃取后校验

必须检查：

| 检查项 | 放行标准 |
|--------|----------|
| 项目基本信息 | 名称、前缀、定位至少可推断 |
| 流程阶段 | 至少 2 个阶段，且有触发和结束状态 |
| I/O 链 | 相邻阶段输出可被下游消费 |
| 产物清单 | 每个阶段至少 1 个必需产物 |
| 指令契约 | 每个阶段至少 1 条允许指令 |
| 外部依赖 | 每个依赖有检测命令、安装策略、降级方案 |
| 质量门禁 | 至少 1 个 BLOCKING gate 或明确说明不需要 |

### 步骤 6：用户确认

展示：

- 萃取出的项目定位
- 流程阶段列表
- 外部依赖列表
- P0 阻断项
- P1 待补充项
- 是否具备打包条件

> **STOP and WAIT — BLOCKING gate**
> 请确认萃取结果是否可作为数字员工规格。用户可选择：
> - 确认：进入 `/mate-build`
> - 修改：指出要调整的阶段、依赖或规则
> - 暂停：只保留 `.mate/` 描述文件，不打包

## 关键规则

- 不得编造用户未表达且无法合理推断的信息。
- 推断项必须标注置信度和确认需求。
- P0 阻断项存在时不得打包。
- 所有萃取结论必须落盘。
- 用户确认前不得执行 `/mate-build`。
