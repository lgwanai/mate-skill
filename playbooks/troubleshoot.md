# 故障排查指南

> **目标读者**：使用 mate-skill 过程中遇到问题的用户
> **更新日期**：2026-06-23

---

## 概览

| # | 问题 | 严重程度 | 快速诊断 |
|---|------|:-------:|---------|
| 1 | I/O 链校验失败 | 🔴 高 | `/mate-validate-flow` 输出断点位置 |
| 2 | 外部技能未检测到 | 🟡 中 | `/mate-check-deps` 输出不可用列表 |
| 3 | 生成文件不一致 | 🟡 中 | `/mate-validate` 输出差异报告 |
| 4 | 状态文件损坏 | 🔴 高 | `/mate-doctor` 输出 ERROR 列表 |
| 5 | 阶段编号混乱 | 🟡 中 | 查看 `.mate/flows/` 下文件头部编号 |
| 6 | 模板占位符未解析 | 🟡 中 | 生成文件中有 `{{...}}` 字样 |
| 7 | 命令名冲突 | 🟡 中 | 已存在同名命令文件 |

---

## 问题 1：I/O 链校验失败

### 症状

运行 `/mate-validate-flow` 时输出 `❌ I/O 链断裂`，具体指出某个断点位置：

```
❌ I/O 链断裂：阶段 2「直属上级审批」的输出字段
   `approvedAmount` 在阶段 3「财务复核」的输入中未定义
```

### 诊断

I/O 链断裂的根本原因通常是：

1. **字段命名不一致**：上阶段的输出字段名与下阶段的输入字段名不同（如上例 `approvedAmount` vs `approved_amount`）
2. **格式不兼容**：上阶段输出 JSON，下阶段预期 CSV
3. **阶段遗漏**：流程中缺少一个阶段，导致上阶段输出跳过了一个处理步骤直接到了不匹配的下阶段
4. **条件分支断裂**：条件分支中某条路径的 I/O 未定义

### 修复步骤

```bash
# 1. 查看完整 I/O 链路图（输出到控制台）
/mate-validate-flow

# 2. 找到断点位置后，编辑断裂的上游或下游阶段
/mate-edit-flow 阶段名
# 系统会引导你修改 5 个维度中的输入或输出定义

# 3. 如果是因为字段名不一致，保持一致即可
#    （推荐统一使用 camelCase，如 approvedAmount）

# 4. 重新运行校验
/mate-validate-flow

# 5. 如果断点是因为遗漏了中间的转换阶段：
/mate-insert-flow 数据转换 after:上游阶段名
# 在新阶段中定义格式转换逻辑
```

### 预防

- 每个阶段定义完成后立即检查 I/O 一致性（增量校验）
- 使用统一的字段命名规范（建议 camelCase）
- 条件分支的所有路径都要定义输出

---

## 问题 2：外部技能未检测到

### 症状

运行 `/mate-check-deps` 时输出：

```
❌ lark-im: NOT_FOUND
   检测命令: ls ~/.claude/commands/lark-im 2>/dev/null
```

或者在 `/mate-validate` 时外部技能相关功能不可用。

### 诊断

```bash
# 1. 手动验证技能是否存在
ls ~/.claude/commands/lark-im* 2>/dev/null

# 2. 检查在 Claude Code 中是否可用
# 在对话中输入 /lark-im 看是否有反应

# 3. 检查 mate-skill 中的集成记录
cat .mate/skills/lark-im.md
# 重点查看安装状态和策略
```

### 修复步骤

```bash
# 方案 A：检查安装路径是否配置正确
# 如果技能已安装但检测不到，更新检测命令或路径
/mate-edit-skill lark-im
# → 在安装检测步骤更新检测命令

# 方案 B：手动安装缺失的技能
# 根据 .mate/skills/lark-im.md 中的安装指引操作
# 通常：gh repo clone {owner}/{repo} {目标路径}
#        && bash {目标路径}/scripts/install.sh --claude

# 方案 C：确认不需要该技能，启用降级方案
/mate-add-skill lark-im --fallback
# 重新配置降级方案

# 方案 D：如果技能确实不可用且不需要，移除依赖
/mate-del-skill lark-im
```

### 预防

- 添加外部技能时优先选择"自动安装"策略
- 确保降级方案永远是**具体可执行的**
- 定期运行 `/mate-check-deps` 做健康检查

---

## 问题 3：Agent 生成产生不一致文件

### 症状

运行 `/mate-validate` 后交叉校验报告显示：

```
❌ 命令映射不一致
    - SKILL.md 中注册命令数: 7
    - commands/ 目录下文件数: 6
    缺失: /approval-archive 命令文件
```

或：

```
❌ 命名漂移
    - flows/ 阶段名: "直属上级审批"
    - commands/review.md 引用: "直接主管审批"
```

### 诊断

Agent 并行生成时的天然风险：

1. **命名漂移**：不同 Agent 对同一事物使用了不同名称
2. **引用断裂**：Agent A 生成的文件引用了 Agent B 尚未生成的命令
3. **规则遗漏**：生成某个文件的 Agent 没有读取全部 `.mate/` 中的规则

### 修复步骤

```bash
# 1. 运行完整质检，获取差异报告
/mate-validate

# 2. 查看差异报告定位具体问题
# 报告会列出所有不一致项及其位置

# 3. 根据问题类型选择修复方式：

# 类型 A：文件缺失 — 命令注册了但文件没生成
# 重新生成缺失文件
/mate-build --only commands/approval/archive.md

# 类型 B：命名不一致 — 名称在不同文件中不统一
# 编辑不一致的文件，将名称统一
/mate-edit-flow 阶段名
# 在阶段名处确认正确的名称

# 类型 C：引用断裂 — 一个文件引用了不存在的文件
# 编辑断裂的引用
# 手动编辑文件或使用 /mate-edit-command 修复

# 4. 重新运行质检
/mate-validate
```

### 预防

- 在 `/mate-build` 前确保 `.mate/` 中的所有定义都是最终的
- 生成前运行 `/mate-doctor` 做前置检查
- 非必要不修改 `.mate/flows/` 中的阶段名（发布后阶段名应稳定）

---

## 问题 4：状态文件（STATE.md）损坏

### 症状

运行任何 `/mate-*` 命令时输出：

```
❌ 无法读取 STATE.md — 文件格式异常
   错误：YAML frontmatter 缺少必填字段 `version`
```

或：

```
❌ 当前阶段状态异常
   phase: "round-99" — 超出有效范围 (round-1~6, build/validate/export)
```

### 诊断

```bash
# 运行诊断工具
/mate-doctor --fix
```

诊断输出示例：

```
═══════════════════════════════════════
  项目健康诊断报告
  项目：审批助手 (approval-bot)
═══════════════════════════════════════

  🔴 ERROR
  1. STATE.md: phase 字段值为 "round-99"，不在合法范围内
  2. STATE.md: updated_at 字段缺失

  🟡 WARN
  1. STATE.md 超过 7 天未更新
```

### 修复步骤

```bash
# 方案 A：自动修复（推荐）
/mate-doctor --fix
# 系统会展示修复清单并请求确认：
#   - 重置 phase 为合理值（基于 flows/ 和 skills/ 推断）
#   - 补充缺失的必填字段（使用当前时间）
#   - 备份原文件为 STATE.md.bak
# 确认后执行修复

# 方案 B：手动修复
# 备份
cp .mate/STATE.md .mate/STATE.md.bak

# 手动编辑 STATE.md
# 确保包含以下核心字段：
#   - created_at
#   - updated_at
#   - phase (合法值: round-1..6, build, validate, export)
#   - checklist

# 方案 C：如果损坏严重无法修复
# 从模板重新生成
cp ~/workspace/mate-skill/templates/STATE.md .mate/STATE.md
# 然后手动填入已知信息
```

### 预防

- 不要手动编辑 STATE.md（除非理解文件格式和字段要求）
- 定期运行 `/mate-doctor` 做预防性检查
- 将 STATE.md 纳入版本控制（git），方便回滚

---

## 问题 5：阶段编号混乱

### 症状

经过多次 `/mate-insert-flow`、`/mate-del-flow`、`/mate-move-flow` 操作后，阶段文件头部的编号前后不一致。

例如，删除阶段 2 后，阶段 3 和 4 的编号文件头仍然是原来的 #3 和 #4。

### 诊断

```bash
# 查看所有阶段文件的头部编号
head -5 .mate/flows/*.md

# 示例输出：
# ==> .mate/flows/提交申请.md <==
# # 阶段 1：提交申请
#
# ==> .mate/flows/直属上级审批.md <==
# # 阶段 2：直属上级审批
#
# ==> .mate/flows/部门负责人审批.md <==
# # 阶段 3（实际应该是 4）：部门负责人审批  ← 编号不对
```

### 修复步骤

```bash
# 方案 A：使用 /mate-validate-flow 重新编号
/mate-validate-flow
# 系统在 I/O 校验完成后会自动修复编号

# 方案 B：手动重新编号
# 按照当前顺序重新设置每个阶段文件的头部编号：
#   阶段 1：提交申请
#   阶段 2：直属上级审批
#   阶段 3：部门负责人审批

# 方案 C：重建流程列表
# 删除所有阶段文件，重新添加
# （不推荐，仅作为最后手段）
```

### 预防

- 删除阶段后立即检查后续阶段的编号是否更新
- 移动阶段后检查 I/O 兼容性
- 在每次编排操作后运行 `/mate-status` 检查阶段列表

---

## 问题 6：模板占位符未解析

### 症状

生成的 Skill 文件中出现了 `{{SKILL_NAME}}`、`{{SKILL_PREFIX}}` 等占位符原始文本，而不是被替换为实际值。

```
# 错误文件示例（SKILL.md）
---
name: {{SKILL_PREFIX}}-skill
description: "{{SKILL_DESCRIPTION}}"
---
```

### 诊断

占位符未解析的常见原因：

1. **Agent 生成了模板原始副本**：生成 Agent 没有正确读取 `.mate/` 中的替换值
2. **Agent Prompt 中缺少替换值**：Agent 启动时没有传入足够的项目信息
3. **嵌套模板未预渲染**：A 模板引用了 B 模板，需要先解析 B 模板的占位符
4. **手动复制了模板文件**：直接复制了 `templates/*.tmpl` 而不是生成文件

### 修复步骤

```bash
# 1. 确认 .mate/PROJECT.md 中确实定义了替换值
cat .mate/PROJECT.md | grep -E "(SKILL_NAME|SKILL_PREFIX|SKILL_DESCRIPTION)"

# 2. 如果缺失，补充这些值
/mate-edit-flow 项目信息  # 或使用 /mate-init 重新补充

# 3. 重新生成受影响文件
/mate-build --only SKILL.md commands/

# 4. 验证修复
grep -rn '{{' exports/ --include="*.md"
# 如果没有输出，说明全部占位符已解析

# 5. 如果仍有未解析的占位符：
#    手动替换或重新生成
sed -i '' 's/{{SKILL_PREFIX}}/approval/g' exports/SKILL.md
```

### 预防

- 生成文件后立即检查是否有残余占位符
- 自定义模板时避免使用 `{{...}}` 之外的模板语法标记
- 为自定义占位符加注释，提示 Agent 需要什么值

---

## 问题 7：命令名冲突

### 症状

添加新命令时系统提示：

```
❌ 命令名冲突：/approval-status 已在 commands/approval/status.md 中定义
    当前命令: status
    冲突命令: status（来源于自动推导阶段"查看状态"）
```

或：

```
❌ 命令文件名冲突：commands/approval/list.md 已存在
    命令前缀 approval- 已被占用
```

### 诊断

```bash
# 列出所有已注册的命令
ls -la commands/approval/
```

### 修复步骤

```bash
# 方案 A：重命名新命令
# 在添加时使用不同的名字
/mate-add-command approval-progress --alias "查看状态"
# 或
/mate-add-command approval-track  # 使用同义词

# 方案 B：如果现有命令不再需要，先删除
/mate-del-command approval-status
# 然后重新添加

# 方案 C：合并为同一个命令的别名
# 编辑 commands/approval/status.md
# 在 YAML frontmatter 中添加：
#   aliases: [status, progress, track]
```

### 预防

- 添加命令前先查看已有命令列表：`/mate-list-commands`
- 使用 `_list` 后缀而不是 `_list`（容易与系统命令混淆）
- 团队协作时，命名前先沟通确认

---

## 附录 A：快速故障索引

| 症状 | 疑似问题 | 首选诊断命令 |
|------|---------|-------------|
| 命令无响应 | 状态文件损坏 | `/mate-doctor` |
| I/O 校验失败 | 字段不一致 | `/mate-validate-flow` |
| 外部技能报错 | 未安装或路径不对 | `/mate-check-deps` |
| 生成文件有 `{{...}}` | 占位符未解析 | `grep -rn '{{' exports/` |
| 质检报缺失文件 | 生成批次不完整 | 重新 `/mate-build` |
| 阶段顺序不对 | 编号未同步 | `/mate-validate-flow` |
| 命令无法调用 | 安装未完成 | 检查 `~/.claude/commands/` |
| 对话中信息丢失 | 未落盘 | 手动写入 `.mate/*.md` |

## 附录 B：修复命令速查

| 修复需求 | 命令 |
|---------|------|
| 编辑流程阶段 | `/mate-edit-flow 阶段名` |
| 添加外部技能 | `/mate-add-skill skill名` |
| 添加规则 | `/mate-add-rule 规则描述` |
| 插入流程阶段 | `/mate-insert-flow 阶段名 after:目标阶段` |
| 全链 I/O 校验 | `/mate-validate-flow` |
| 项目健康诊断 | `/mate-doctor [--fix]` |
| 重新生成文件 | `/mate-build [--only 文件名]` |
| 交叉质检 | `/mate-validate` |
| 导出 | `/mate-export` |

---

*本指南由 mate-skill 提供。场景剧本请参考 `playbooks/create-simple-bot.md` 和 `playbooks/create-approval-flow.md`。*
