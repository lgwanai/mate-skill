---
name: mate-export
description: "将生成的数字员工 Skill 导出到目标目录，准备分发或安装"
argument-hint: "[目标目录] [--force]"
---

# /mate-export — 导出数字员工 Skill

## 概述

将经过 `/mate-build` 生成和 `/mate-validate` 校验通过的完整 Skill 文件体系导出到指定目录。导出的 Skill 可直接作为独立项目使用，或通过 `/mate-install` 安装到 Claude Code。

## 工作流

### 第 1 步：导出前检查

1. 验证 `exports/` 目录存在且有内容
2. 读取 `.mate/STATE.md`，确认构建状态为「成功」且校验状态为「通过」
3. 如果构建未完成或校验未通过，显示警告并要求确认是否继续导出：

```
⚠️ 导出前检查未通过：
- 构建状态: {状态}
- 校验状态: {状态}

导出未通过校验的 Skill 可能导致运行时错误。
是否强制导出？(yes/no)
```

4. ✋ **STOP and WAIT** — 用户确认后才能继续

### 第 2 步：确认导出目标

1. 如果命令参数提供了目标目录，直接使用
2. 如果未提供，引导用户输入或使用默认值：`~/workspace/{项目名}-skill`
3. 标准化目标路径（展开 ~、解析相对路径）
4. 检查目标目录是否已存在：
   - 如果存在且非空，展示已有内容摘要
   - 询问：覆盖 / 合并 / 选择新目录 / 取消
5. ✋ **STOP and WAIT** — 确认目标目录

### 第 3 步：复制文件

1. 清点 `exports/` 中的所有文件：
   - 统计：目录数、文件数、总大小
   - 展示导出文件清单
2. 按以下结构复制到目标目录：

```
{目标目录}/
├── SKILL.md
├── CLAUDE.md
├── AGENTS.md
├── README.md
├── commands/
│   └── {prefix}/
│       └── *.md
├── workflows/
│   └── *.md
├── references/
│   └── *.md
├── templates/
│   └── *.md
├── playbooks/
│   └── *.md
└── scripts/
    └── install.sh
```

3. 如果目标目录已有内容：
   - `--force` 模式：直接覆盖同名文件
   - 非 force 模式：逐文件检查，展示冲突列表，让用户逐文件决定

### 第 4 步：生成安装脚本

在目标目录的 `scripts/` 下生成安装脚本（如果不存在），使其可自包含：

```bash
#!/bin/bash
# 数字员工 Skill 安装脚本
# 由 mate-skill 自动生成
# 项目: {项目名} | 版本: {版本号} | 导出时间: {时间戳}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
PREFIX="{命令前缀}"

echo "=== {项目名} Skill 安装 ==="

# 检测 Claude Code
if [ -d "$HOME/.claude/commands" ]; then
  echo "[✓] 检测到 Claude Code"
  for cmd in "$SKILL_DIR/commands/$PREFIX"/*.md; do
    name=$(basename "$cmd" .md)
    target="$HOME/.claude/commands/$PREFIX-$name.md"
    # 创建引用文件
    echo "# $PREFIX-$name" > "$target"
    echo "" >> "$target"
    echo "请参考: $SKILL_DIR/commands/$PREFIX/$name.md" >> "$target"
    echo "  [✓] $PREFIX-$name"
  done
else
  echo "[✗] 未检测到 Claude Code 命令目录"
fi

echo "=== 安装完成 ==="
```

### 第 5 步：生成 README（如果没有）

如果目标目录没有 README.md，基于 PROJECT.md 和 STATE.md 生成一份轻量 README：

```markdown
# {项目中文名}

{核心场景描述}

## 快速开始

1. 安装: `bash scripts/install.sh`
2. 初始化: `/{prefix}-init [项目名]`
3. 查看状态: `/{prefix}-status`

## 命令列表

| 命令 | 用途 |
|------|------|
...
```

### 第 6 步：导出完成展示

```
✅ 导出完成

📁 目标目录: {目标路径}
📊 统计:
   - 目录数: {N}
   - 文件数: {N}
   - 总大小: {size}

🚀 后续操作：
   1. cd {目标路径}
   2. bash scripts/install.sh --claude
   3. 测试: /{prefix}-status
```

### 第 7 步：更新 STATE.md

在 `.mate/STATE.md` 中记录导出操作：

```markdown
## 导出记录
- 导出时间: {ISO 时间戳}
- 目标目录: {目标路径}
- 文件数: {N}
- 状态: 成功
```

## 产出物

- `{目标目录}/` — 完整的 Skill 文件体系（可独立使用）
- `{目标目录}/scripts/install.sh` — 安装脚本（自动生成）
- `{目标目录}/README.md` — 项目说明（如果需要）
- `.mate/STATE.md` — 更新导出记录

## 关键规则

- 导出前必须验证构建和校验状态，未通过时给出明确警告
- BLOCKING gate：目标目录冲突时必须显式等待用户确认
- 导出的 Skill 必须自包含（包含 install.sh）
- `--force` 模式跳过冲突确认，直接覆盖
- 如果目标目录不存在，自动创建（含父目录）
- 导出后 STATE.md 必须记录导出时间和目标路径
- 导出的文件保持与 exports/ 相同的目录结构
- 如果 exports/ 为空或不存在，提示先执行 `/mate-build`
