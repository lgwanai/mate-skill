# 查看项目状态工作流

## 概述

展示当前数字员工项目的全面状态视图，包括轮次进度、流程阶段、外部 Skill 集成、规则清单、待处理事项和文件状态索引。为用户提供项目的全局快照和下一步建议。

**流程图：**

```
/mate-status
    │
    ├── 检查 .digit-active 是否存在
    │   ├── 不存在 → 扫描所有项目让用户选择 → 展示
    │   └── 存在 → 读取活动项目路径
    │
    ├── 加载所有项目文件
    │   ├── PROJECT.md
    │   ├── STATE.md
    │   ├── RULES.md
    │   ├── flows/*.md
    │   └── skills/*.md
    │
    ├── 构建结构化状态视图
    │
    └── 展示完整状态 + 建议下一步
```

## 前置条件

- 至少有一个数字员工项目（自动选择活动项目，或让用户选择）
- 活动项目的 `.mate/` 目录存在且可读

## 执行步骤

### 步骤 1：确定当前活动项目

#### 步骤 1.1：检查 .digit-active

```bash
# 检查工作区根目录的 .digit-active 文件
ACTIVE_FILE="{工作区目录}/.digit-active"
if [ -f "$ACTIVE_FILE" ]; then
    ACTIVE_PROJECT=$(cat "$ACTIVE_FILE" | xargs)
    PROJECT_DIR="{工作区目录}/$ACTIVE_PROJECT"
else
    ACTIVE_PROJECT=""
    PROJECT_DIR=""
fi
```

#### 步骤 1.2：如果没有活动项目

扫描工作区中所有 `.mate/` 目录：

```bash
projects=()
while IFS= read -r dir; do
    projects+=("$(dirname "$dir")")
done < <(find "{工作区目录}" -maxdepth 2 -name ".digit" -type d 2>/dev/null)
```

- 无任何项目 → 终止，提示先运行 `/mate-init`
- 只有一个项目 → 自动设为活动项目
- 多个项目 → 展示项目列表让用户选择（参考 `workflows/select-project.md`）

### 步骤 2：加载所有项目文件

依次读取以下文件，构建状态视图所需数据：

#### 步骤 2.1：加载 PROJECT.md

```bash
# 从 PROJECT.md 提取关键信息
PROJECT_FILE="$PROJECT_DIR/.mate/PROJECT.md"
if [ -f "$PROJECT_FILE" ]; then
    SKILL_NAME=$(grep -E "数字员工名称" "$PROJECT_FILE" | head -1 | awk -F'|' '{print $3}' | xargs)
    SKILL_PREFIX=$(grep -E "命令前缀" "$PROJECT_FILE" | head -1 | awk -F'|' '{print $3}' | xargs | sed 's/[`/]//g')
    TARGET_USERS=$(grep -E "目标用户" "$PROJECT_FILE" | head -1 | awk -F'|' '{print $3}' | xargs)
    DESCRIPTION=$(grep -E "一句话描述" "$PROJECT_FILE" | head -1 | awk -F'|' '{print $3}' | xargs)
    VERSION=$(grep -E "当前版本" "$PROJECT_FILE" | head -1 | awk -F'|' '{print $3}' | xargs | sed 's/^v//')
    CREATED=$(grep -E "创建日期" "$PROJECT_FILE" | head -1 | awk -F'|' '{print $3}' | xargs)
fi
```

#### 步骤 2.2：加载 STATE.md

```bash
STATE_FILE="$PROJECT_DIR/.mate/STATE.md"
if [ -f "$STATE_FILE" ]; then
    CURRENT_PHASE=$(grep -E "当前阶段" "$STATE_FILE" | head -1 | awk -F'|' '{print $3}' | xargs)
    LAST_ACTION=$(grep -E "最近操作" "$STATE_FILE" | head -1 | awk -F'|' '{print $3}' | xargs)
    ROUNDS_COMPLETED=$(grep -E "累计轮次" "$STATE_FILE" | head -1 | awk -F'|' '{print $3}' | xargs)
fi
```

#### 步骤 2.3：扫描流程阶段文件

```bash
FLOWS_DIR="$PROJECT_DIR/.mate/flows"
flow_files=()
if [ -d "$FLOWS_DIR" ]; then
    while IFS= read -r f; do
        flow_files+=("$f")
    done < <(find "$FLOWS_DIR" -name "*.md" -type f 2>/dev/null | sort)
fi
```

对每个 flow 文件，提取阶段名称和 I/O 摘要：

```bash
for f in "${flow_files[@]}"; do
    stage_name=$(basename "$f" .md)
    input_summary=$(grep -E "输入" "$f" | head -1 | sed 's/.*|//' | xargs)
    output_summary=$(grep -E "输出" "$f" | head -1 | sed 's/.*|//' | xargs)
    echo "阶段: $stage_name | 输入: $input_summary | 输出: $output_summary"
done
```

#### 步骤 2.4：扫描外部 Skill 文件

```bash
SKILLS_DIR="$PROJECT_DIR/.mate/skills"
skill_files=()
if [ -d "$SKILLS_DIR" ]; then
    while IFS= read -r f; do
        skill_files+=("$f")
    done < <(find "$SKILLS_DIR" -name "*.md" -type f 2>/dev/null | sort)
fi
```

#### 步骤 2.5：加载 RULES.md

```bash
RULES_FILE="$PROJECT_DIR/.mate/RULES.md"
if [ -f "$RULES_FILE" ]; then
    RULE_COUNT=$(grep -cE "规则 \d:" "$RULES_FILE" 2>/dev/null || echo 0)
    GENERIC_COUNT=$(grep -c "来源.*通用" "$RULES_FILE" 2>/dev/null || echo 0)
    CUSTOM_COUNT=$(grep -c "来源.*自定义" "$RULES_FILE" 2>/dev/null || echo 0)
fi
```

#### 步骤 2.6：扫描 exports/ 目录

```bash
EXPORTS_DIR="$PROJECT_DIR/exports"
has_exports=false
if [ -d "$EXPORTS_DIR" ]; then
    has_exports=true
    export_files=$(find "$EXPORTS_DIR" -name "*.md" -type f 2>/dev/null | wc -l)
fi
```

### 步骤 3：构建结构化状态视图

组装完整的状态展示：

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🏭 {{项目中文名}} — 数字员工项目状态
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

一、项目基本信息
───────────────────────────────────────────────────

  项目标识符：    {{目录名}}
  命令前缀：      /{{前缀}}-
  目标用户：      {{用户描述}}
  核心场景：      {{场景描述}}
  当前版本：      v{{版本号}}
  创建日期：      {{日期}}
  最后更新：      {{日期}}

二、轮次进度
───────────────────────────────────────────────────

  累计轮次： {{完成轮次}} / 6

  [1] 命名定位    {{状态图标}}  {{日期}}
  [2] 流程梳理    {{状态图标}}  {{日期}}
  [3] 技能集成    {{状态图标}}  {{日期}}
  [4] 规则定义    {{状态图标}}  {{日期}}
  [5] 命令设计    {{状态图标}}  {{日期}}
  [6] 文件生成    {{状态图标}}  {{日期}}

  图例： ✅ 完成  🔄 进行中  ⬜ 待执行  ⚠️ 有缺口  ❌ 阻断

三、流程阶段
───────────────────────────────────────────────────

  共 {{流程阶段数}} 个阶段：

  ┌─────┬────────────┬──────────────────┬──────────────────┐
  │  #  │ 阶段名称    │ 输入来源         │ 输出去向         │
  ├─────┼────────────┼──────────────────┼──────────────────┤
  │  1  │ {{阶段名}}  │ {{输入}}        │ {{输出}}         │
  │  2  │ {{阶段名}}  │ {{输入}}        │ {{输出}}         │
  │ ... │            │                  │                  │
  └─────┴────────────┴──────────────────┴──────────────────┘

四、外部 Skill 集成
───────────────────────────────────────────────────

  共 {{外部 Skill 数}} 个外部 Skill：

  | Skill 名称 | 关联阶段 | 安装状态 | 降级方案 |
  |-----------|---------|:-------:|---------|
  | {{名称}}  | {{阶段}} | ✅/❌   | {{降级}} |

五、执行规则
───────────────────────────────────────────────────

  共 {{规则数}} 条规则（通用 {{通用数}} / 自定义 {{自定义数}}）

六、待处理事项
───────────────────────────────────────────────────

  P0（阻塞项）：
  - [ ] {{待办项}}
  - [ ] {{待办项}}

  P1（重要不紧急）：
  - [ ] {{待办项}}

  阻断项：
  - 🚫 {{阻断描述}} — {{缓解方案}}

七、文件状态索引
───────────────────────────────────────────────────

  | 文件 | 存在 | 版本 | 状态 |
  |------|:---:|:----:|:----:|
  | .mate/PROJECT.md | ✅ | v{{版}} | {{状}} |
  | .mate/STATE.md | ✅ | v{{版}} | {{状}} |
  | .mate/RULES.md | ✅ | v{{版}} | {{状}} |
  | .mate/flows/ | ✅ ({{N}}个) | — | {{状}} |
  | .mate/skills/ | ✅ ({{M}}个) | — | {{状}} |
  | exports/ | {{状态}} | — | {{状}} |

八、最近决策
───────────────────────────────────────────────────

  | 日期 | 决策 | 原因 |
  |------|------|------|
  | {{日期}} | {{决策内容}} | {{原因}} |

九、下一步建议
───────────────────────────────────────────────────

  {{根据当前阶段推荐命令}}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### 步骤 4：展示状态视图

将上述结构化的状态视图展示给用户。各部分按模块展示，用户可要求展开某个模块的详细信息。

### 步骤 5：状态视图的交互能力

展示完概览后，用户可以进一步：

```
是否需要查看某个模块的详细信息？
  【1】流程阶段详情（每个阶段的 I/O、门禁、异常）
  【2】外部 Skill 详情（调用时机、安装配置、降级方案）
  【3】规则详情（触发条件、执行行为、冲突处理）
  【4】待处理事项详情
  【5】版本变更日志
  【6】以上都不需要
```

根据用户选择，展示对应的详细视图。

### 步骤 6：状态图例定义

| 图标 | 含义 | 说明 |
|:----:|------|------|
| ✅ | 完成 | 该轮次或文件已完成所有要求 |
| 🔄 | 进行中 | 正在执行中 |
| ⬜ | 待执行 | 尚未开始 |
| ⚠️ | 有缺口 | 内容不完整，需要补充 |
| ❌ | 阻断 | 存在阻塞问题无法继续 |
| 🚫 | 阻断项 | STATE.md 中标记的阻塞项 |

文件状态：

| 状态 | 含义 |
|:----:|------|
| ✅ 正常 | 文件存在且内容有效 |
| ⚠️ 待补充 | 文件存在但有不完整项 |
| ❌ 缺失 | 预期文件不存在 |
| 🔄 进行中 | 文件正在编辑中 |

### 步骤 7：下一步建议的逻辑

根据 `CURRENT_PHASE` 推导建议：

```
round-1 → 继续 /mate-init 进入第 2 轮
round-2 → 继续 /mate-init 或 /mate-add-flow 添加流程阶段
round-3 → 继续 /mate-init 或 /mate-add-skill 集成外部 Skill
round-4 → 继续 /mate-init 或 /mate-add-rule 添加规则
round-5 → 继续 /mate-init 完成命令设计
build-ready → /mate-build 生成 Skill 文件
built → /mate-validate 交叉质检
validated → /mate-export 导出 Skill
exported → /mate-install 安装到 Claude Code
```

## 关键规则

- 始终展示当前活动项目的状态（除非指定了其他项目）
- 状态视图使用结构化格式，便于阅读
- 文件状态索引使用图例表示，一目了然
- 轮次进度使用图形化进度条或状态图例
- 展示后允许用户展开查看某个模块的详细信息
- 始终显示下一步建议命令
- 如果当前没有活动项目，自动扫描并让用户选择
- 中文输出，保持格式一致性
