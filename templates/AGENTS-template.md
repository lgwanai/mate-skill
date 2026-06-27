# AGENTS.md — {{SKILL_NAME}}

本仓库是 **{{SKILL_NAME}}**，{{SKILL_DESCRIPTION}}。支持 Codex 和 OpenCode Agent。

## 权威入口

- 权威入口：`SKILL.md`
- 命令定义：`commands/{{SKILL_PREFIX}}/*.md`
- 工作流细节：`workflows/*.md`
- 模板：`templates/*.md.tmpl`

不要在本文件中重复工作流逻辑。处理任何数字员工创建、流程编排、规则管理、构建导出请求时先读取 `SKILL.md`。

## 调用模型

将 `/{{SKILL_PREFIX}}-<name>` 映射到 `commands/{{SKILL_PREFIX}}/<name>.md`：

```
Step 1: 映射 "/{{SKILL_PREFIX}}-<name>" → "commands/{{SKILL_PREFIX}}/<name>.md"
Step 2: 读取映射的命令文件
Step 3: 读取命令引用的 workflow / template / reference 文件
Step 4: 端到端执行，遵守所有 BLOCKING gate
```

如果宿主支持斜杠命令，用以下方式安装：

```bash
# 安装到所有支持的宿主
bash scripts/install.sh --codex --opencode --claude

# 安装到指定宿主
bash scripts/install.sh --claude          # 仅 Claude Code
bash scripts/install.sh --codex           # 仅 Codex
bash scripts/install.sh --opencode        # 仅 OpenCode
```

## 核心命令

### 项目管理

| 命令 | 说明 |
|------|------|
| `/{{SKILL_PREFIX}}-init [项目名]` | 初始化新数字员工项目 |
| `/{{SKILL_PREFIX}}-build` | 生成数字员工全部文件（6 批并行 Agent） |
| `/{{SKILL_PREFIX}}-validate` | 交叉质检（一致性和完整性） |
| `/{{SKILL_PREFIX}}-export [目标目录]` | 导出 Skill 到目标目录 |
| `/{{SKILL_PREFIX}}-install` | 安装到宿主环境 |
| `/{{SKILL_PREFIX}}-list` | 列出所有项目 |

### 流程编排

| 命令 | 说明 |
|------|------|
| `/{{SKILL_PREFIX}}-add-flow [阶段名]` | 添加流程阶段 |
| `/{{SKILL_PREFIX}}-insert-flow [阶段名] [after\|before:阶段名]` | 在指定位置插入阶段 |
| `/{{SKILL_PREFIX}}-del-flow [阶段名]` | 删除阶段 |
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
| `/{{SKILL_PREFIX}}-add-rule [规则描述]` | 添加执行规则 |
| `/{{SKILL_PREFIX}}-del-rule [编号]` | 删除规则 |
| `/{{SKILL_PREFIX}}-add-gate [阶段名]` | 为阶段配置质量门禁 |
| `/{{SKILL_PREFIX}}-list-rules` | 查看规则清单 |

### 诊断

| 命令 | 说明 |
|------|------|
| `/{{SKILL_PREFIX}}-status [项目名]` | 查看当前项目状态 |
| `/{{SKILL_PREFIX}}-doctor` | 项目健康诊断 |

## 不可妥协的原则

### 输出与行为

1. **中文输出** — 默认中文，面向中文用户
2. **先落盘** — 所有关键信息写入 `{{PROJECT_DIR}}/**/*.md`
3. **BLOCKING gate** — 显式停止并等待用户确认
4. **少问原则** — 每轮对话最多 2-3 个问题，缺失信息记入等待补充

### 流程控制

5. **文件锁定** — 过程文件锁定在 `{{PROJECT_DIR}}/` 目录
6. **导出隔离** — 生成的数字员工文件导出到交付目录
7. **强验证门禁** — 第 2 轮和第 3 轮强制校验，全部通过才能进入下一轮
8. **I/O 全链贯通** — 任何断点必须修复

### 技能集成

9. **降级方案** — 每个外部 Skill 必须有具体可执行的降级方案，不得说「手动处理」
10. **运行时检测** — 每个外部 Skill 调用前先检测可用性

### 状态管理

11. **状态追踪** — 每次操作后更新 STATE.md
12. **版本管理** — 记录版本号和变更日志

### 生成质检

13. **模板驱动** — 所有产出物基于模板，不自由发挥格式
14. **并行生成** — 独立文件用 Agent 并行生成
15. **交叉质检** — 两个 Agent 分别做一致性和完整性校验

## 项目目录结构

```
{{PROJECT_DIR}}/               # 活动项目根目录
├── .mate/                    # 过程文件（隐藏）
│   ├── PROJECT.md             # 项目概览
│   ├── STATE.md               # 项目状态
│   ├── RULES.md               # 规则注册表
│   ├── flows/                 # 流程阶段规格
│   │   └── *.md
│   ├── skills/                # 外部 Skill 集成记录
│   │   └── *.md
│   └── gates/                 # 质量门禁定义
│       └── *.md
└── exports/                   # 生成的数字员工文件（可见）
    ├── SKILL.md               # 中央路由
    ├── CLAUDE.md              # Claude Code 入口
    ├── AGENTS.md              # Agent 入口
    ├── README.md              # 项目说明
    ├── commands/              # 命令文件
    │   └── {{SKILL_PREFIX}}/
    ├── workflows/             # 工作流文件
    ├── references/            # 参考文件
    ├── templates/             # 模板文件
    ├── playbooks/             # 场景剧本
    ├── scripts/               # 工具脚本
    └── examples/              # 示例
```
