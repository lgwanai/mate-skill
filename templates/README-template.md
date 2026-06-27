# {{SKILL_NAME}}

{{SKILL_DESCRIPTION}}

---

## 一、核心概念

```mermaid
flowchart TB
    SKILL["🤖 {{SKILL_NAME}}<br/>{{SKILL_PREFIX}}-skill"]
    SKILL --> FLOW["📋 业务流程驱动"]
    SKILL --> RULES["📏 规则体系"]
    SKILL --> CMDS["⌨️ 命令路由"]
    SKILL --> REFS["📚 参考文档"]

    CMDS --> ROUTE["/{{SKILL_PREFIX}}-&lt;name&gt;<br/>→ SKILL.md<br/>→ commands/<br/>→ workflows/"]

    style SKILL fill:#4A90D9,color:#fff
    style FLOW fill:#7B68EE,color:#fff
    style RULES fill:#2E86AB,color:#fff
    style CMDS fill:#E8A317,color:#fff
    style REFS fill:#4CAF50,color:#fff
```

## 二、命令路由机制

```mermaid
flowchart LR
    A["👤 用户输入<br/>/{{SKILL_PREFIX}}-&lt;name&gt;"]
    B["📄 加载 SKILL.md<br/>（总章程 + 规则）"]
    C["📄 加载 commands/{{SKILL_PREFIX}}/&lt;name&gt;.md<br/>（命令定义）"]
    D["📄 加载 workflows/&lt;name&gt;.md<br/>（工作流细节）"]
    E["▶️ 按 workflow 逐步执行"]
    F{"检查 BLOCKING gate"}
    G["✋ 暂停，等待用户确认"]
    H["✅ 继续执行"]
    I["💾 产物写入<br/>{{PROJECT_DIR}}/**/*.md"]
    J["📝 更新 STATE.md"]

    A --> B --> C --> D --> E --> F
    F -->|"需要确认"| G --> H --> I
    F -->|"无需确认"| I
    I --> J

    style F fill:#E8A317,color:#000
    style G fill:#CC0000,color:#fff
```

## 三、生命周期

```mermaid
flowchart TB
    subgraph PHASE1["🔵 第一阶段：需求梳理"]
        P1A["第 1 轮：命名与定位<br/>中文名 + 前缀 + 场景"]
        P1B["第 2 轮：业务流程深挖<br/>逐阶段 5 维度追问"]
        P1C["第 3 轮：外部 Skill 集成<br/>逐 Skill 检测 + 降级"]
    end

    subgraph PHASE2["🔷 第二阶段：规则与命令"]
        P2A["第 4 轮：规则定义<br/>通用规则 + 自定义规则"]
        P2B["第 5 轮：命令体系设计<br/>自动推导 + 人工审核"]
    end

    subgraph PHASE3["🟠 第三阶段：生成与导出"]
        P3A["第 6 轮：文件生成<br/>6 批并行 Agent"]
        P3B["交叉质检<br/>一致性 + 完整性"]
        P3C["导出 / 安装"]
    end

    PHASE1 --> PHASE2 --> PHASE3
```

### 阶段一览

| 阶段 | 核心活动 | 关键命令 |
|------|---------|---------|
| 第 1 轮 | 项目命名与定位 | `init` |
| 第 2 轮 | 业务流程梳理 | `validate-flow` |
| 第 3 轮 | 外部 Skill 集成 | `add-skill` `check-deps` |
| 第 4 轮 | 核心规则定义 | `add-rule` `add-gate` |
| 第 5 轮 | 命令体系设计 | `build` |
| 第 6 轮 | 文件生成质检 | `validate` `export` `install` |

## 四、项目文件结构

```
{{SKILL_PREFIX}}-skill/
├── SKILL.md                  # 总章程（命令路由 + 规则）
├── CLAUDE.md                 # Claude Code 轻薄入口
├── AGENTS.md                 # 多 Agent 支持入口
├── README.md                 # 本文件
├── commands/{{SKILL_PREFIX}}/ # 斜杠命令定义
│   ├── init.md               #   项目初始化
│   ├── build.md              #   文件生成
│   ├── validate.md           #   交叉质检
│   ├── export.md             #   导出
│   ├── install.md            #   安装
│   ├── add-flow.md           #   添加流程阶段
│   ├── edit-flow.md          #   编辑阶段
│   ├── del-flow.md           #   删除阶段
│   ├── add-skill.md          #   添加外部技能
│   ├── del-skill.md          #   移除外部技能
│   ├── check-deps.md         #   检查依赖
│   ├── add-rule.md           #   添加规则
│   ├── del-rule.md           #   删除规则
│   ├── add-gate.md           #   配置门禁
│   ├── list-rules.md         #   查看规则
│   ├── status.md             #   查看状态
│   └── doctor.md             #   健康诊断
├── workflows/                # 对应工作流细节
├── references/               # 方法论、质量门禁等
│   ├── methodology.md
│   ├── questioning.md
│   ├── quality-gates.md
│   └── skill-integration.md
├── templates/                # 生成模板
├── playbooks/                # 场景剧本
├── scripts/                  # 安装/工具脚本
└── examples/                 # 示例输出
```

## 五、12 条执行规则

| # | 规则 | 说明 |
|---|------|------|
| 1 | **中文优先** | 默认中文输出 |
| 2 | **先落盘，再继续** | 所有关键信息写入 `{{PROJECT_DIR}}/**/*.md` |
| 3 | **BLOCKING gate** | 关键决策点暂停等待确认 |
| 4 | **init 少问** | 每轮最多 2-3 个问题 |
| 5 | **I/O 全链校验** | 阶段输入输出必须对得上 |
| 6 | **强验证门禁** | 强制校验全部通过才放行 |
| 7 | **外部技能降级** | 每个外部 Skill 必须有降级方案 |
| 8 | **模板驱动生成** | 所有产出物基于模板生成 |
| 9 | **Agent 并行生成** | 独立文件用 Agent 并行生成 |
| 10 | **交叉质检** | 启动两个 Agent 交叉校验 |
| 11 | **版本管理** | 每次修改记录版本号和变更日志 |
| 12 | **状态追踪** | 用 STATE.md 追踪全生命周期 |

## 六、安装

```bash
# 克隆到本地
git clone <repo-url> ~/workspace/{{SKILL_PREFIX}}-skill

# 将 /{{SKILL_PREFIX}}-* 命令暴露到 Claude Code
bash ~/workspace/{{SKILL_PREFIX}}-skill/scripts/install.sh --claude
```

## 七、快速开始

```bash
# 1. 初始化项目
/{{SKILL_PREFIX}}-init "项目名称"

# 2. 按照引导回答轮次问题
# 3. 执行构建
/{{SKILL_PREFIX}}-build
/{{SKILL_PREFIX}}-validate

# 4. 安装使用
/{{SKILL_PREFIX}}-install
```
