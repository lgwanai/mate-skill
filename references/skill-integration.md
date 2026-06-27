# 外部技能集成指南 — 伙伴技能工厂自身工具集成模式

## 一、概述

本文档描述 mate-skill（伙伴技能工厂）**自身**如何与 Claude Code 平台提供的工具和技能集成，以完成"引导对话→流程定义→文件生成→交叉质检"的完整工作流。这与第 3 轮对话中生成的目标数字员工的"外部技能集成"是两个不同的概念——本文档是关于 mate-skill 元技能自身的集成模式。

### 1.1 mate-skill 依赖的外部能力

| 能力 | 用途 | 被调用的轮次/阶段 | 依赖等级 |
|------|------|-------------------|----------|
| **Agent 工具** | 并行文件生成、交叉质检 | 第 6 轮 | 强烈依赖 |
| **Skill 工具** | 调用 zuoke-skill 等辅助技能 | 跨轮次 | 可选 |
| **Read/Write/Edit 工具** | 文件 I/O 操作 | 全生命周期 | 强烈依赖 |
| **Bash 工具** | 运行安装脚本、目录操作 | 安装/导出阶段 | 强烈依赖 |
| **文件系统** | 读取/写入 .mate/ 和 exports/ 目录 | 全生命周期 | 强烈依赖 |
| **斜杠命令系统** | 命令路由和加载机制 | 全生命周期 | 强烈依赖 |

### 1.1.1 企业级工具治理协议

任何外部工具、MCP、Skill、CLI、API 或平台能力被纳入数字员工 workflow 前，必须完成工具治理登记。登记内容必须落盘到 `.mate/skills/*.md`，并在 `/mate-check-deps`、`/mate-doctor` 和生成后的目标 Skill 中可被复用。

| 治理项 | 必填 | 说明 |
|--------|:---:|------|
| 能力名称 | 是 | Skill/工具/CLI/API 的稳定名称 |
| 用途边界 | 是 | 只说明它在本 workflow 中承担什么，不泛化 |
| 检测命令 | 是 | 可执行的存在性/版本检测方式 |
| 最低版本或能力 | 是 | 版本号、命令能力、接口权限或文件路径要求 |
| 自动安装能力 | 是 | 宿主是否支持自动安装；支持时的安装命令或插件请求方式 |
| 安装确认策略 | 是 | 自动安装前必须展示影响并等待用户确认 |
| 不可安装处理 | 是 | 无权限、无网络、平台不支持时的下一步 |
| 降级方案 | 是 | 必须可执行、可验证，不得写「手动处理」 |
| 运行时失败策略 | 是 | 超时、错误码、空输出、格式不匹配时如何重试/降级 |
| 安全影响 | 是 | 是否写文件、联网、发送消息、访问敏感数据 |

工具调用前的固定顺序：

```
1. 检查工具登记是否存在
2. 执行检测命令或平台能力探测
3. 若可用：检查版本/能力边界 → 调用
4. 若不可用且支持自动安装：展示安装计划 → STOP and WAIT → 用户确认后安装 → 再检测
5. 若不可用且不能安装：激活降级方案
6. 记录检测、安装、降级和调用结果到 STATE.md
```

自动安装不得静默执行。安装计划至少包含：

- 将安装什么能力
- 为什么当前节点需要它
- 安装命令或插件名称
- 可能影响：联网、写入路径、权限、耗时
- 安装失败后的降级路径

### 1.2 mate-skill 与目标数字员工的集成层级对比

```
┌──────────────────────────────────────────────────────────┐
│            mate-skill（元技能层）                         │
│  集成工具：Agent / Skill / Read/Write/Bash                │
│  用途：引导对话 → 流程定义 → 文件生成 → 交叉质检           │
└──────────────────────┬───────────────────────────────────┘
                       │ 生成
                       ▼
┌──────────────────────────────────────────────────────────┐
│            目标数字员工（被生成的 Skill 层）                │
│  集成外部技能：WebSearch / Read / Lark-IM / 数据库...     │
│  用途：执行定义好的业务流程                                  │
└──────────────────────────────────────────────────────────┘
```

---

## 二、Agent 工具集成（并行文件生成）

### 2.1 调用时机

Agent 工具在 `/mate-build` 命令执行时被调用，用于并行生成目标数字员工的全部文件。

### 2.2 调用模式

```
/mate-build 执行时：
  1. 收集 .mate/ 目录中的全部定义（流程阶段、外部技能、规则、命令）
  2. 按依赖关系分批
  3. 每批启动多个 Agent 并行生成
  4. 收集每个 Agent 的生成结果
  5. 全部完成后触发交叉质检
```

### 2.3 Agent 调用参数

每次 Agent 调用传入的参数：

```javascript
{
  "description": "生成 {文件名}",
  "subagent_type": "claude",  // 使用通用 agent
  "run_in_background": false,  // 同步等待
  "prompt": `你是一个数字员工文件生成器。

【项目信息】
- 项目名称：{project_name}
- 命令前缀：/{prefix}
- 流程阶段列表：{stages}
- 外部技能列表：{skills}
- 核心规则：{rules}

【生成任务】
- 你要生成的文件：{file_path}
- 要使用的模板：{template_path}
- 文件依赖关系：{dependencies}

【质量要求】
- 所有引用必须与项目信息一致
- 命令入口点必须与 SKILL.md 的映射表一致
- 工作流引用必须与 workflows 目录中的文件名一致
- YAML frontmatter 必须包含：name, description

【输出格式】
- 只输出文件内容
- 首行必须是 YAML frontmatter`
}
```

### 2.4 分批策略和依赖管理

**第 1 批：入口文件（无依赖）**

```
Agent-A: SKILL.md      ─┐
Agent-B: CLAUDE.md      ├── 并行，无依赖
Agent-C: AGENTS.md      ┘
```

**第 2 批：项目管理命令（依赖 SKILL.md 的命令映射）**

```
Agent-D: commands/mate/init.md    ─┐
Agent-E: commands/mate/status.md   │
Agent-F: commands/mate/list.md     │── 并行，参考 SKILL.md
Agent-G: commands/mate/select.md   │
Agent-H: commands/mate/doctor.md   ┘
```

**第 3 批：流程编排命令（依赖 SKILL.md + 流程定义）**

```
Agent-I:  commands/mate/add-flow.md    ─┐
Agent-J:  commands/mate/del-flow.md     │
Agent-K:  commands/mate/edit-flow.md    │── 并行，参考流程定义
Agent-L:  commands/mate/insert-flow.md  │
Agent-M:  commands/mate/move-flow.md    │
Agent-N:  commands/mate/validate-flow.md┘
```

**第 4 批：技能和规则命令（依赖 SKILL.md + 技能/规则定义）**

```
Agent-O:  commands/mate/add-skill.md    ─┐
Agent-P:  commands/mate/del-skill.md     │── 并行
Agent-Q:  commands/mate/check-deps.md    │
Agent-R:  commands/mate/add-rule.md      │
Agent-S:  commands/mate/del-rule.md      ┘
Agent-T:  commands/mate/list-rules.md
Agent-U:  commands/mate/add-gate.md
```

**第 5 批：工作流和模板（依赖全部命令文件）**

```
Agent-V:  workflows/*.md   ─┐── 并行
Agent-W:  templates/*.md    ┘
```

**第 6 批：参考文件和场景剧本（无依赖）**

```
Agent-X:  references/*.md  ─┐── 并行
Agent-Y:  playbooks/*.md    ┘
```

### 2.5 Agent 结果收集

每个 Agent 返回的文件内容和元数据通过以下方式收集：

```
Agent 返回格式：
{
  "status": "success" | "failed" | "retry_needed",
  "file": "commands/mate/add-flow.md",
  "path": "/{project}/exports/commands/mate/add-flow.md",
  "lines": 45,
  "checksum": "sha256-...",
  "issues": []           // 生成过程中自检发现的问题
}
```

收集逻辑：

```
全部 Agent 完成后：
  统计 success 和 failed 数量
  如果有 failed：
    标记为"待重新生成"，记录失败原因
    允许用户单独重试失败文件（而不是全量重来）
  如果全部 success：
    进入交叉质检阶段
```

### 2.6 错误处理和重试

```
Agent 生成失败时的处理：

第 1 次重试：
  记录失败原因 + 重新发送相同 prompt

第 2 次重试：
  简化 prompt（先只生成文件内容，不做深度质检）

第 3 次失败：
  标记为"需人工处理"，继续其他文件的生成
  在最终报告中标注："add-flow.md 生成失败（3 次重试），需手动处理"
```

上述「需手动处理」只允许用于 mate-skill 自身的最终报告描述，不允许作为目标数字员工的降级方案。目标数字员工的降级方案必须写成具体动作，例如「将失败文件加入 `.mate/retry-queue.md`，下次 `/xxx-build --retry-failed` 只重试该文件」。

---

## 三、Skill 工具集成（辅助技能调用）

### 3.1 调用时机

Skill 工具在以下场景被调用：

| 场景 | 调用时机 | 调用的 Skill | 用途 |
|------|----------|--------------|------|
| 引导对话中 | 仅在需要时 | zuoke-skill（可选） | 当用户需求涉及课程设计时引用做课方法论 |
| 生成质检中 | 第 6 轮交叉验证 | 内部一致性 Agent | 让 Agent 检查生成文件的一致性 |
| 自检命令 | `/mate-doctor` | 内部诊断 Agent | 检查 mate-skill 项目自身健康状态 |

### 3.2 调用模式

```javascript
{
  "skill": "zuoke-skill",  // 技能名称
  "args": "我需要在做课方法论中查找..."  // 查询参数
}
```

### 3.3 调用原则

1. **不强制依赖**：Skill 调用是可选增强，不是强制依赖。如果 Skill 不可用，mate-skill 自身的能力不受影响
2. **结果降级**：Skill 调用失败时降级到 mate-skill 自身知识，不中断流程
3. **安装检测**：在调用前检查 Skill 是否可用，不可用则跳过

### 3.4 Skill 不可用的降级方案

```
场景：/mate-init 阶段想查 zuoke-skill 的做课方法论
  如果 zuoke-skill 可用：
    → 调用 zuoke-skill 获取做课方法论
    → 将方法论文档整合到对话中
  如果 zuoke-skill 不可用：
    → 降级：使用 mate-skill references/ 中的本地方法论文档
    → 不影响对话流程

降级成本：
  有 zuoke-skill：可获得更专业的做课方法论
  无 zuoke-skill：mate-skill 自身的方法论文档提供基础指引
```

### 3.5 Skill 自动安装和提示安装

当宿主环境提供插件/连接器安装能力时，目标数字员工可以引导安装缺失能力；当宿主不提供安装能力时，必须输出可执行安装命令和检测命令。

安装决策表：

| 条件 | 动作 |
|------|------|
| 已安装且版本满足 | 直接调用，记录检测 PASS |
| 已安装但版本不足 | 提示升级命令；若可自动升级则 STOP 等待确认 |
| 未安装且宿主支持自动安装 | 展示安装计划，STOP 等待确认，确认后安装 |
| 未安装且宿主不支持自动安装 | 输出安装命令，标记 `waiting_user_install` |
| 无安装权限或安装失败 | 激活已登记降级方案 |
| 用户拒绝安装 | 激活降级方案，并记录拒绝原因 |

安装检测记录模板：

```yaml
tool: "lark-doc"
required_by: "stage-4.publish"
detect_command: "lark-cli doc --version"
required_capability: "create_docx"
status: "installed | missing | version_mismatch | install_failed | declined"
install_supported: true
install_action: "request_plugin_install | shell_command | user_instruction | none"
user_confirmed: true
fallback_activated: false
checked_at: "YYYY-MM-DD HH:mm:ss"
```

---

## 四、文件 I/O 集成（读写模式）

### 4.1 核心文件操作

mate-skill 在运行过程中持续使用文件 I/O，遵循"先落盘再继续"的铁律。

| 操作 | 工具 | 用途 | 调用频次 |
|------|------|------|----------|
| **写入过程文件** | Write | 保存对话中收集的信息到 `.mate/` | 每轮对话后 |
| **读取定义文件** | Read | 加载流程/技能/规则定义 | 每次命令执行时 |
| **编辑已有文件** | Edit | 修改已落盘的流程阶段或规则 | 编辑命令执行时 |
| **写入生成文件** | Write | 将 Agent 生成的 Skill 文件写入 `exports/` | 第 6 轮批量 |
| **读取模板文件** | Read | 加载生成用的模板 | 生成阶段前 |
| **读取命令文件** | Read | 加载命令定义 | 每次斜杠命令触发 |

### 4.2 .mate/ 目录文件 I/O 模式

```
项目目录/
├── .mate/                     （隐藏，过程文件）
│   ├── PROJECT.md              ── 项目基础信息
│   ├── STATE.md                ── 状态追踪
│   ├── RULES.md                ── 规则定义
│   ├── flows/                  ── 流程阶段定义（每阶段一个文件）
│   │   ├── stage-1.md
│   │   ├── stage-2.md
│   │   └── ...
│   ├── skills/                 ── 外部技能集成记录
│   │   ├── skill-1.md
│   │   └── ...
│   ├── gates/                  ── 质量门禁记录
│   │   ├── round-2-check.md
│   │   ├── round-3-check.md
│   │   └── rollback-logs/
│   └── check-report.md         ── 交叉质检报告
```

**读取规则**：
- 每次斜杠命令执行时，先读取 `.mate/STATE.md` 获取当前状态
- 根据命令类型，读取对应的阶段/技能/规则定义文件
- 修改操作后立即写回文件

**写入规则**：
- 每次写入前先读取现有文件（不做覆盖，而是增量追加或精确替换）
- 写入后更新 `STATE.md` 的状态信息
- 写入操作使用 Edit 工具而非 Write，以保留文件其他部分

### 4.3 exports/ 目录文件 I/O 模式

```
项目目录/
├── exports/                    （可见，生成的 Skill）
│   ├── SKILL.md
│   ├── CLAUDE.md
│   ├── AGENTS.md
│   ├── commands/mate/
│   │   ├── init.md
│   │   ├── status.md
│   │   └── ...
│   ├── workflows/
│   │   ├── init.md
│   │   └── ...
│   ├── templates/
│   │   ├── stage.md
│   │   └── ...
│   ├── references/
│   │   ├── methodology.md
│   │   └── ...
│   └── playbooks/
```

**生成写入**：
- 全部使用 Write 工具一次性写入（因为 Agent 生成的是完整文件内容）
- 文件路径必须与 SKILL.md 中的引用路径一致
- 写入后验证文件是否存在（使用 Bash 检查）

**替换写入**：
- 重新生成时覆盖旧文件
- 覆盖前备份旧版本到 `.mate/backups/`

### 4.4 文件读写性能优化

| 问题 | 优化方式 |
|------|----------|
| 大量小文件读取 | 合并读取：在同一次 Agent 调用中读取所有需要的 .mate/ 文件 |
| 重复读取同一文件 | 缓存：在一个命令执行周期内缓存已读文件内容 |
| 写入冲突 | 序列化：确保同一时刻只有一个 Agent 在写入同一目录 |

### 4.5 跨目录引用管理

文件间存在大量交叉引用。管理引用关系的机制：

```
引用类型：
  1. 路径引用：exports/commands/mate/init.md 引用 workflows/init.md
  2. 内容引用：SKILL.md 引用 commands/*.md 中的命令定义
  3. 名称引用：命令文件引用流程阶段名

维护方式：
  1. 所有引用路径使用绝对路径或相对于项目根的路径
  2. 生成文件时，Agent 读取完整的上下文以确保引用正确
  3. 交叉质检时检查所有引用是否有效
```

---

## 五、STATE.md 状态管理（跨命令项目状态）

### 5.1 STATE.md 文件格式

STATE.md 是 mate-skill 的核心状态文件，在整个项目生命周期中被持续读取和更新。

```markdown
# 项目状态

## 当前阶段
- **阶段**：第 N 轮 - {阶段名称}
- **状态**：进行中 / 已完成 / 等待确认
- **进度**：3/6 轮完成

## 版本信息
- **当前版本**：v1.2
- **上次修改**：2026-06-23 10:30
- **修改次数**：15

## 最近操作
- **操作**：/mate-add-flow "数据验证"
- **时间**：2026-06-23 10:30
- **执行人**：{user}

## 当前待办
- [ ] 完成第 4 轮规则定义
- [ ] 检查 I/O 链是否贯通
- [ ] 生成命令体系

## 待补充信息
- [ ] 阶段 2 的数据格式细节（第 2 轮遗留）
- [ ] WebSearch 安装状态确认（第 3 轮遗留）

## 已知问题
- WARN: I/O 链阶段2→阶段3有潜在格式不匹配

## 下一步建议
- 继续第 4 轮：使用 /mate-add-rule 添加 1-2 条自定义规则

## 操作历史
| # | 时间 | 操作 | 版本 |
|---|------|------|------|
| 1 | ... | /mate-init | v1.0 |
| 2 | ... | /mate-add-flow 阶段1 | v1.1 |
| 3 | ... | /mate-add-flow 阶段2 | v1.2 |
```

### 5.2 状态更新时机

每次操作后必须在以下时机更新 STATE.md：

| 操作 | 更新时机 | 更新的字段 |
|------|----------|-----------|
| `/mate-init` | 每轮对话完成后 | 阶段、进度、版本、待办 |
| `/mate-add-flow` | 阶段添加完成后 | 流水阶段数、版本、最近操作 |
| `/mate-edit-flow` | 编辑完成后 | 版本、最近操作 |
| `/mate-build` | 每批生成完成后 | 状态、进度、版本 |
| `/mate-validate` | 交叉质检完成后 | 状态、已知问题、版本 |
| 用户退出 CLI | 对话结束时 | 状态、下一步建议 |

### 5.3 状态转换图

```
                         第 1 轮
                            │
                            ▼
                     ┌──────────────┐
                     │  命名定位完成  │
                     └──────┬───────┘
                            │ 门禁通过
                            ▼
                     ┌──────────────┐
                     │  流程深挖完成  │
                     └──────┬───────┘
                            │ 门禁通过
                            ▼
                     ┌──────────────┐
                     │  技能集成完成  │
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │  规则定义完成  │
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │  命令设计完成  │
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │  文件生成完成  │
                     └──────┬───────┘
                            │
                            ▼
                     ┌──────────────┐
                     │  交叉质检完成  │
                     └──────────────┘

回退路径：
  任何轮次 → 检测到问题 → 标记回退 → 回到目标轮次
                                     → 修复问题
                                     → 更新 STATE.md 版本号
                                     → 继续前进
```

### 5.4 断点续传支持

当用户中断对话（关闭 CLI）后重新开始，mate-skill 通过读取 STATE.md 恢复状态：

```
恢复流程：
  用户输入 /mate-status（或自动检测 .mate/ 目录存在）
  读取 .mate/STATE.md
  判断当前阶段：
    如果 STATE.md 中存在"下一步建议"：
      输出："上次进度：第 N 轮（X/Y 完成）。建议下一步：{建议}"
      提供 2 个选项：
        A. 继续上次进度
        B. 查看当前项目状态详情
    如果 STATE.md 中没有下一步建议（异常中断）：
      输出："检测到未完成的项目，但状态文件可能不完整。建议执行 /mate-doctor 诊断"
```

---

## 六、一致性检测和校验（文件级）

### 6.1 生成后的即时校验

每个 Agent 生成文件后，主进程做即时校验：

```javascript
// 伪代码：文件生成后的即时校验
function verifyGeneratedFile(filePath) {
  // 1. 文件存在性检查
  if (!fileExists(filePath)) {
    return { status: "FAIL", reason: "文件未生成" };
  }
  
  // 2. 文件内容非空检查
  const content = readFile(filePath);
  if (content.trim() === "") {
    return { status: "FAIL", reason: "文件内容为空" };
  }
  
  // 3. YAML frontmatter 检查
  if (!content.startsWith("---")) {
    return { status: "FAIL", reason: "缺少 YAML frontmatter" };
  }
  
  // 4. frontmatter 完整性检查
  const frontmatterMatch = content.match(/^---\n([\s\S]*?)\n---/);
  if (!frontmatterMatch || !frontmatterMatch[1].includes("name:")) {
    return { status: "WARN", reason: "frontmatter 缺少 name 字段" };
  }
  
  return { status: "PASS" };
}
```

### 6.2 交叉质检的两次调用

交叉质检使用两个独立的 Agent 调用，分别在各自的上下文环境中工作：

**Agent A（一致性检查）的 Prompt 结构：**

```
你是一个数字员工文件一致性检查员。

【检查目标】
{digit_project_path}/exports/ 目录下的全部生成文件

【检查维度】
1. 命名一致性：SKILL.md 中的阶段名 = command 文件中的阶段名 = workflow 文件中的阶段名
2. 命令映射一致性：SKILL.md 的命令列表 = commands/ 目录的文件列表
3. 工作流引用：commands/ 中引用的 workflow 在 workflows/ 中都存在
4. 规则传递：RULES.md 中的规则在 SKILL.md 的"必须遵守"中完整呈现

【输出格式】
A: 一致性检查报告（PASS / FAIL + 差异明细）
```

**Agent B（完整性检查）的 Prompt 结构：**

```
你是一个数字员工文件完整性检查员。

【检查目标】
{digit_project_path}/.mate/ 目录中的定义文件
{digit_project_path}/exports/ 目录中的生成文件

【检查维度】
1. 文件是否完整：根据 .mate/ 中的定义，检查所有预期的文件是否都已生成
2. 引用是否完整：所有文件中引用的路径、名称是否存在
3. 模板覆盖：templates/ 中的模板是否都被至少一个生成文件引用
4. 结构完整性：exports/ 的目录结构与标准 Skill 文件结构一致

【输出格式】
B: 完整性检查报告（PASS / FAIL + 缺失明细）
```

### 6.3 结果合并和修复决策

```
合并 Agent A 和 Agent B 的检查结果：

表 A - 一致性：
  ┌────────────────────┬────────┬──────────────┐
  │ 检查点              │ 结果   │ 差异明细      │
  ├────────────────────┼────────┼──────────────┤
  │ 命名一致            │ ✓ PASS │ ―             │
  │ 命令映射            │ ✗ FAIL │ SKILL.md 有   │
  │                    │        │ add-flow 但   │
  │                    │        │ commands/ 缺少 │
  │ 工作流引用          │ ✓ PASS │ ―             │
  │ 规则传递            │ ✓ PASS │ ―             │
  └────────────────────┴────────┴──────────────┘

表 B - 完整性：
  ┌────────────────────┬────────┬──────────────┐
  │ 检查点              │ 结果   │ 缺失明细      │
  ├────────────────────┼────────┼──────────────┤
  │ 文件完整            │ ✗ FAIL │ commands/mate/ │
  │                    │        │ add-flow.md   │
  │                    │        │ 缺失           │
  │ 引用完整            │ ✓ PASS │ ―             │
  │ 模板覆盖            │ ✓ PASS │ ―             │
  │ 结构完整            │ ✓ PASS │ ―             │
  └────────────────────┴────────┴──────────────┘

合并决策：
  问题：commands/mate/add-flow.md 缺失
  严重程度：CRITICAL
  修复动作：启动单文件 Agent 重新生成 add-flow.md
  修复验证：重新生成后 + 重新校验命令映射一致性
```

---

## 七、斜杠命令集成（路由机制）

### 7.1 命令路由生命周期

mate-skill 的斜杠命令是用户与系统交互的主要入口。路由机制如下：

```
用户输入 /mate-<command> [args]
    │
    ▼
1. 加载 SKILL.md（总章程）
    │
    ▼
2. 映射命令到 commands/mate/<command>.md
    │
    ▼
3. 读取命令定义文件
    │
    ├─ 如果命令定义了 workflow：→ 读取 workflows/<workflow>.md
    ├─ 如果命令定义了 template：→ 读取 templates/<template>.md
    └─ 如果命令引用了 .mate/：→ 读取相关过程文件
    │
    ▼
4. 执行命令逻辑
    │
    ├─ 执行 workflow 中的步骤
    ├─ 调用外部工具（Agent / Read / Write / Bash）
    └─ 在 BLOCKING gate 处暂停等待用户确认
    │
    ▼
5. 更新 STATE.md
```

### 7.2 命令文件结构

每个命令文件遵循统一结构：

```markdown
---
name: "init"
description: "初始化新数字员工项目"
usage: "/mate-init [项目名]"
---

# /mate-init — 项目初始化

## 命令
/mate-init [项目名]

## 说明
启动伙伴技能工厂的 6 轮引导对话，从零创建数字员工项目。

## 工作流
加载 workflows/init.md

## 对应模板
- templates/project.md
- templates/stage.md
- templates/skill.md
```

### 7.3 命令路由的层级关系

```
SKILL.md ── 顶层入口（总章程 + 12 条铁律 + 命令列表）
   │
   ├── commands/mate/     ── 命令级（每个命令的定义）
   │   ├── init.md
   │   ├── build.md
   │   ├── validate.md
   │   └── ...
   │
   ├── workflows/          ── 工作流级（逐步执行细节）
   │   ├── init.md
   │   ├── build.md
   │   ├── validate.md
   │   └── ...
   │
   ├── templates/          ── 模板级（生成文件格式）
   │   ├── stage.md
   │   ├── skill.md
   │   └── ...
   │
   └── .mate/             ── 数据级（项目过程数据）
       ├── PROJECT.md
       ├── STATE.md
       ├── flows/
       └── ...
```

---

## 八、Bash 工具集成（命令执行和安装）

### 8.1 安装脚本调用

```bash
# 运行安装脚本，将 /mate-* 命令注册到 Claude Code
bash {project}/scripts/install.sh --claude
```

安装脚本的功能：

```
install.sh 执行流程：
  1. 读取 SKILL.md 中的命令列表
  2. 在 ~/.claude/commands/ 为每个命令创建符号链接
  3. 链接目标：{project}/commands/mate/<name>.md
  4. 验证：检查链接是否创建成功
  5. 输出安装报告
```

### 8.2 项目导出命令

```bash
# 将生成的数字员工 Skill 导出到指定目录
digit-export --output ~/my-skill
```

导出流程：

```
1. 读取 .mate/STATE.md 确认项目完成状态
2. 读取 exports/ 目录列表
3. 复制 exports/ 内容到目标目录
4. 如果目标目录已有内容，备份旧内容
5. 验证文件数是否一致
6. 输出导出报告
```

---

## 九、降级方案汇总（mate-skill 自身）

作为"元技能"，mate-skill 自身也需要考虑各个工具不可用时的降级方案：

| 工具 | 不可用场景 | 降级方案 |
|------|-----------|----------|
| **Agent 工具** | 并行 Agent 调用失败 | 改用串行生成，每次生成一个文件 |
| **Skill 工具** | 辅助技能（zuoke-skill）不可用 | 使用本地 reference/ 中的方法论文档 |
| **Write 工具** | 文件写入失败 | 将内容输出到对话中，提示用户手动保存 |
| **Read 工具** | 文件读取失败 | 提示文件路径错误或项目状态异常 |
| **Edit 工具** | 文件编辑失败 | 记录编辑内容到对话，提示用户手动编辑 |
| **Bash 工具** | 命令执行被拒绝 | 提示用户手动执行，提供命令文本 |
| **斜杠命令系统** | 命令路由不可用 | 用户手动执行 workflow 中的步骤 |
| **文件系统** | 目录不存在或无权限 | 创建目录前检查权限，无权限时提示 |

### 9.1 最恶劣降级场景

当 Agent 工具完全不可用时（最常见场景）：

```
1. 第 6 轮 /mate-build 检测到 Agent 工具不可用
2. 降级为串行生成模式
3. 每个文件逐一生成（使用系统自身的文件写入能力）
4. 每生成 3-5 个文件后人工确认一次
5. 最终交叉质检由人工完成

降级成本：
  并行 5-10 分钟 → 串行 20-30 分钟
  质量：人工检查更可靠但更耗时
```

---

## 十、集成诊断命令（/mate-doctor）

`/mate-doctor` 命令用于诊断 mate-skill 自身的集成健康状态：

```markdown
# /mate-doctor 诊断清单

## 工具可用性
[ ] Agent 工具：可用 / 不可用
[ ] Read 工具：可用 / 不可用
[ ] Write 工具：可用 / 不可用
[ ] Edit 工具：可用 / 不可用
[ ] Bash 工具：可用 / 不可用
[ ] Skill 工具：可用 / 不可用

## 项目状态
[ ] 当前项目目录：{path}（可读写）
[ ] .mate/ 目录：存在 / 缺失 / 损坏
[ ] exports/ 目录：存在 / 缺失
[ ] 命令文件：完整 / 缺失（N 个缺失）
[ ] 模板文件：完整 / 缺失（N 个缺失）
[ ] STATE.md：有效 / 无效

## 集成诊断
[ ] 命令路由正常：命令文件可被正确加载
[ ] 文件引用完整：不存在断开的文件引用
[ ] 斜杠命令注册：是否已安装到 Claude Code

## 修复建议
基于诊断结果输出：
- 严重问题：建议立即修复
- 警告问题：建议排期修复
- 信息提示：无需处理
```
