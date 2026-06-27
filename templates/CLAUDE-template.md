# CLAUDE.md — {{SKILL_NAME}}

本仓库是 **{{SKILL_NAME}}**，{{SKILL_DESCRIPTION}}

## 权限

- 所有工作必须先读取 `SKILL.md`。
- 斜杠命令定义在 `commands/{{SKILL_PREFIX}}/*.md`。
- 工作流细节在 `workflows/*.md`。
- 模板在 `templates/*.md.tmpl`。

本文件只是轻薄入口。所有工作流逻辑在 `SKILL.md`、`commands/` 和 `workflows/` 中。

## Claude Code 安装

将 `/{{SKILL_PREFIX}}-*` 斜杠命令暴露到 Claude Code：

```bash
# 方式 1：使用安装脚本（推荐）
bash scripts/install.sh --claude

# 方式 2：手动创建命令链接
ln -sf "$(pwd)/commands/{{SKILL_PREFIX}}" ~/.claude/commands/{{SKILL_PREFIX}}
```

安装脚本会在 `~/.claude/commands/` 下生成指向本仓库的命令文件。

## 命令路由

当用户调用 `/{{SKILL_PREFIX}}-<name>` 时：

### 路由结构

```
用户输入 "/{{SKILL_PREFIX}}-<name>"
    │
    ├──→ Step 1: 加载 SKILL.md（总章程 + 规则体系）
    │
    ├──→ Step 2: 加载 commands/{{SKILL_PREFIX}}/<name>.md（命令定义）
    │       ├── 存在 → 解析命令参数和步骤
    │       └── 不存在 → 提示 "命令不存在"
    │
    ├──→ Step 3: 加载对应的 workflow 文件
    │       ├── 命令引用 workflows/ → 加载对应流程细节
    │       └── 无非 workflow → 按命令文件直接执行
    │
    ├──→ Step 4: 加载 references/ 参考文件
    │       ├── 需要方法论 → references/methodology.md
    │       ├── 需要门禁检查 → references/quality-gates.md
    │       └── 需要技能集成 → references/skill-integration.md
    │
    └──→ Step 5: 执行
            ├── 按 workflow 逐步执行
            ├── 遇到 BLOCKING gate → STOP 等待用户确认
            ├── 生成/更新文件到 {{PROJECT_DIR}}/
            └── 更新 STATE.md 状态
```

### 命令查找规则

1. 精确匹配: `commands/{{SKILL_PREFIX}}/<name>.md`
2. 别名映射: 如果在 `commands/{{SKILL_PREFIX}}/` 下找到别名定义，按别名解析
3. 模糊提示: 未找到时列出最相近的命令名

## 核心命令摘要

### 项目管理

| 命令 | 说明 |
|------|------|
| `/{{SKILL_PREFIX}}-init [项目名]` | 初始化新数字员工项目（启动 6 轮引导对话） |
| `/{{SKILL_PREFIX}}-build` | 生成所有 Skill 文件（6 批并行 Agent） |
| `/{{SKILL_PREFIX}}-validate` | 交叉质检（一致性和完整性） |
| `/{{SKILL_PREFIX}}-export` | 导出 Skill 到目标目录 |
| `/{{SKILL_PREFIX}}-install` | 安装到 Claude Code |

### 流程编排

| 命令 | 说明 |
|------|------|
| `/{{SKILL_PREFIX}}-add-flow [阶段名]` | 添加流程阶段 |
| `/{{SKILL_PREFIX}}-insert-flow [阶段名] [after\|before:阶段名]` | 在指定位置插入阶段 |
| `/{{SKILL_PREFIX}}-del-flow [阶段名]` | 删除一个流程阶段 |
| `/{{SKILL_PREFIX}}-edit-flow [阶段名]` | 编辑阶段细节（输入/处理/输出/门禁/异常） |
| `/{{SKILL_PREFIX}}-move-flow [阶段名] [after\|before:阶段名]` | 调整阶段顺序 |
| `/{{SKILL_PREFIX}}-validate-flow` | 全链 I/O 校验 |

### 外部技能集成

| 命令 | 说明 |
|------|------|
| `/{{SKILL_PREFIX}}-add-skill [skill名]` | 添加外部 Skill 集成 |
| `/{{SKILL_PREFIX}}-del-skill [skill名]` | 移除外部 Skill 集成 |
| `/{{SKILL_PREFIX}}-check-deps` | 检查所有外部依赖可用性 |

### 规则与门禁

| 命令 | 说明 |
|------|------|
| `/{{SKILL_PREFIX}}-add-rule [规则描述]` | 添加核心执行规则 |
| `/{{SKILL_PREFIX}}-del-rule [编号]` | 删除规则 |
| `/{{SKILL_PREFIX}}-add-gate [阶段名]` | 为阶段配置质量门禁 |
| `/{{SKILL_PREFIX}}-list-rules` | 查看当前规则清单 |

### 诊断

| 命令 | 说明 |
|------|------|
| `/{{SKILL_PREFIX}}-status [项目名]` | 查看当前项目状态 |
| `/{{SKILL_PREFIX}}-doctor` | 诊断项目健康状态 |

## 必要行为

- 默认中文输出
- 每轮对话最多 2-3 个问题
- BLOCKING gate 处必须显式等待用户确认
- 过程文件锁定在 `{{PROJECT_DIR}}/` 下
- 生成的最终文件位于交付目录
- 所有外部 Skill 集成必须有具体可执行的降级方案
- `/{{SKILL_PREFIX}}-init` 每轮最多问 3 个问题，能推断的不追问
- 所有关键信息必须落盘到 `{{PROJECT_DIR}}/**/*.md`，不只在对话里
- 每次操作后更新 `STATE.md`，记录版本号和变更日志
- 第 2 轮和第 3 轮有强制校验门禁，不通过不进入下一轮
- 流程阶段全部深挖后必须做 I/O 全链校验
- 文件生成阶段使用 Agent 并行生成，确保质量
- 生成完成后启动两个 Agent 做交叉校验

## 关键参考文件

- 方法论: `references/methodology.md`
- 提问策略: `references/questioning.md`
- 质量门禁: `references/quality-gates.md`
- 外部技能集成: `references/skill-integration.md`
- 流程模式库: `references/flow-patterns.md`
- 模板: `templates/*.md.tmpl`
- 场景剧本: `playbooks/*.md`

## 文件结构速览

```
{{SKILL_PREFIX}}-skill/
├── SKILL.md                    # 总章程（加载优先级最高）
├── CLAUDE.md                   # 本文件 — Claude Code 入口
├── AGENTS.md                   # 多 Agent 支持入口
├── README.md                   # 项目说明
├── commands/{{SKILL_PREFIX}}/   # 斜杠命令定义
│   ├── init.md                 #   项目初始化（6 轮引导）
│   ├── build.md                #   文件生成
│   ├── validate.md             #   交叉质检
│   ├── export.md               #   导出
│   ├── install.md              #   安装
│   └── ...                     #   其他命令
├── workflows/                  # 对应工作流细节
├── references/                 # 方法论、质量门禁等
├── templates/                  # 生成模板
├── playbooks/                  # 场景剧本
├── scripts/                    # 安装脚本
└── examples/                   # 示例输出
```
