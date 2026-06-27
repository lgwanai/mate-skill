# 列出所有项目工作流

## 概述

扫描工作区中所有数字员工项目，以表格形式展示每个项目的名称、阶段、版本、最近更新时间和状态。同时标记当前活动项目，便于用户快速了解工作区全局情况。

**流程图：**

```
/mate-list
    │
    ├── 扫描工作区中所有 .mate/ 目录
    │
    ├── 无项目 → 提示先运行 /mate-init，终止
    │
    ├── 读取每个项目的 STATE.md 和 PROJECT.md
    │
    ├── 构建项目摘要表格
    │
    └── 展示表格 + 活动项目标记
```

## 前置条件

- 工作区目录已确定

## 执行步骤

### 步骤 1：扫描所有项目

搜索当前工作区目录下所有包含 `.mate/` 的子目录：

```bash
WORKSPACE="{工作区目录}"
projects=()
while IFS= read -r dir; do
    project_dir=$(dirname "$dir")
    projects+=("$project_dir")
done < <(find "$WORKSPACE" -maxdepth 2 -name ".digit" -type d 2>/dev/null | sort)

total=${#projects[@]}
```

扫描规则：
- 搜索深度：工作区目录的直接子目录（maxdepth 2）
- 排序：按目录名字母顺序
- 排除工作区根目录自身的 `.mate/`（如果存在）

**无项目处理：**

如果 `total == 0`，展示如下信息并终止：

```
📭 当前工作区没有找到任何数字员工项目。

工作区路径：{{工作区路径}}

请先运行 /mate-init 创建第一个数字员工项目。
```

### 步骤 2：读取每个项目的信息

对每个项目，读取 STATE.md 和 PROJECT.md 中的关键字段：

```bash
# 读取活动项目标记
ACTIVE_PROJECT=""
if [ -f "$WORKSPACE/.digit-active" ]; then
    ACTIVE_PROJECT=$(cat "$WORKSPACE/.digit-active" | xargs)
fi

# 逐项目读取信息
for project_dir in "${projects[@]}"; do
    dir_name=$(basename "$project_dir")
    is_active=false
    [ "$dir_name" = "$ACTIVE_PROJECT" ] && is_active=true
    
    # 读取 PROJECT.md
    project_file="$project_dir/.mate/PROJECT.md"
    if [ -f "$project_file" ]; then
        skill_name=$(grep -E "数字员工名称" "$project_file" | head -1 | awk -F'|' '{print $3}' | xargs)
        skill_prefix=$(grep -E "命令前缀" "$project_file" | head -1 | awk -F'|' '{print $3}' | xargs | sed 's/[`/]//g')
        version=$(grep -E "当前版本" "$project_file" | head -1 | awk -F'|' '{print $3}' | xargs)
    fi
    
    # 读取 STATE.md
    state_file="$project_dir/.mate/STATE.md"
    if [ -f "$state_file" ]; then
        current_phase=$(grep -E "当前阶段" "$state_file" | head -1 | awk -F'|' '{print $3}' | xargs)
        last_action=$(grep -E "最近操作" "$state_file" | head -1 | awk -F'|' '{print $3}' | xargs)
        last_updated=$(grep -E "最后更新" "$state_file" | head -1 | awk -F'|' '{print $3}' | xargs)
        rounds=$(grep -E "累计轮次" "$state_file" | head -1 | awk -F'|' '{print $3}' | xargs | sed 's/ \/ 6//' | xargs)
        schedule_status=$(grep -E "日程状态" "$state_file" | head -1 | awk -F'|' '{print $3}' | xargs)
    fi
    
    # 如果名称提取失败，回退到目录名
    [ -z "$skill_name" ] && skill_name="$dir_name"
    
    # 计算状态
    status=$(determine_project_status "$rounds" "$current_phase" "$schedule_status" "$project_dir")
    
    # 添加到项目列表
    echo "=== $dir_name ==="
    echo "name: $skill_name"
    echo "prefix: $skill_prefix"
    echo "phase: $current_phase"
    echo "version: $version"
    echo "last_action: $last_action"
    echo "updated: $last_updated"
    echo "rounds: $rounds"
    echo "status: $status"
    echo "active: $is_active"
done
```

#### 项目状态计算规则

```bash
function determine_project_status() {
    local rounds=$1
    local phase=$2
    local schedule=$3
    local project_dir=$4
    
    # 基于已完成轮次和当前阶段判断
    case "$phase" in
        round-*)
            # 进行中
            echo "进行中"
            ;;
        build-ready|built)
            echo "待构建"
            ;;
        validated)
            echo "待导出"
            ;;
        exported)
            echo "待安装"
            ;;
        installed)
            echo "已完成"
            ;;
        *)
            # 检查 exports 是否有文件
            if [ -d "$project_dir/exports" ] && [ "$(ls -A "$project_dir/exports" 2>/dev/null)" ]; then
                echo "已生成"
            else
                echo "初始"
            fi
            ;;
    esac
}
```

### 步骤 3：构建项目展示表格

组装结构化表格：

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📂 数字员工项目清单 — {{工作区路径}}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

共 {{N}} 个项目：

┌─────┬────────────────┬────────────┬────────┬──────────────────┬──────────┐
│  #  │ 项目名称       │ 命令前缀   │ 阶段   │ 最近更新         │ 状态     │
├─────┼────────────────┼────────────┼────────┼──────────────────┼──────────┤
│  1  │ {{项目中文名}} │ /{{前缀}}- │ {{阶段}}│ {{日期}}         │ {{状态}} │
│     │ {{目录名}}     │            │ v{{版}}│ {{最近操作}}     │ {{图标}} │
├─────┼────────────────┼────────────┼────────┼──────────────────┼──────────┤
│  2  │ {{项目中文名}} │ /{{前缀}}- │ {{阶段}}│ {{日期}}         │ {{状态}} │
│  👈 │ {{目录名}}     │            │ v{{版}}│ {{最近操作}}     │ {{图标}} │
├─────┼────────────────┼────────────┼────────┼──────────────────┼──────────┤
│  ...│                │            │        │                  │          │
└─────┴────────────────┴────────────┴────────┴──────────────────┴──────────┘

图例：  👈 = 当前活动项目
状态：  ✅ 正常  🔄 进行中  ⚠️ 待补充  ❌ 异常
```

#### 表格展示规则

1. **排序**：按项目目录名字母顺序排序
2. **活动标记**：当前活动项目行左侧显示「👈」
3. **高亮**：活动项目行可以用分隔线强调或加粗标记
4. **版本**：显示在阶段列下方（小字）
5. **最近操作**：显示在最近更新列下方（小字）
6. **状态图标**：放置在状态列的最右侧

#### 状态图例映射

| 状态 | 图标 | 条件 |
|------|:----:|------|
| 进行中 | 🔄 | phase=round-*，尚有轮次未完成 |
| 初始 | ⬜ | 刚创建，尚无实质内容 |
| 待构建 | ⚡ | 第 5 轮完成，等待 /mate-build |
| 已生成 | 📦 | exports/ 目录已有文件 |
| 已完成 | ✅ | 全部 6 轮完成且已安装 |
| 异常 | ❌ | 关键文件缺失或损坏 |

### 步骤 4：补充展示信息

#### 步骤 4.1：统计摘要

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 统计摘要
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  项目总数：       {{N}} 个
  进行中的项目：   {{进行中数}} 个
  已完成的项目：   {{已完成数}} 个
  异常的项目：     {{异常数}} 个
  当前活动项目：   {{活动项目名}}
```

#### 步骤 4.2：快捷操作提示

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚡ 快捷操作
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  /mate-select [项目名]   — 切换到指定项目
  /mate-init [项目名]     — 创建新项目
  /mate-status            — 查看当前活动项目的详细信息
```

### 步骤 5：文件读取异常处理

当某个项目的关键文件无法读取时：

```
⚠️ 项目「{{目录名}}」读取异常：
  - .mate/PROJECT.md: {{存在/缺失/解析错误}}
  - .mate/STATE.md: {{存在/缺失/解析错误}}
  
  该项目的显示信息可能不完整。
  建议运行 /mate-doctor 诊断修复。
```

不影响其他项目的正常展示。

## 关键规则

- 扫描范围为当前工作区目录的直接子目录（maxdepth 2）
- 无项目时友好提示，引导创建第一个项目
- 活动项目用「👈」标记，一目了然
- 项目名称优先从 PROJECT.md 提取，提取失败回退到目录名
- 每个项目显示两行信息（名称+目录、版本+最近操作）
- 状态基于轮次完成情况和当前阶段综合计算
- 表格按字母顺序排序，便于查找
- 单个项目读取失败不影响整体展示
- 中文输出
