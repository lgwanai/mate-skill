# Skill 导出工作流（export-skill）

## 概述

将伙伴技能工厂生成的完整 Skill 文件系统从 `exports/` 复制到用户指定的目标工作目录。导出的内容是一份可直接安装到 Claude Code 开箱即用的 Skill 目录，包含中央路由、命令体系、工作流、参考文件、模板和安装脚本。

**操作入口**：由 `/mate-export` 命令触发，通常在 `/mate-build` 和 `/mate-validate` 通过后执行。

**核心原则**：导出不是简单的文件复制，还需要在目标目录生成安装脚本、建立与当前项目的关联记录、并确保目标目录无冲突文件。

**STATE 追踪**：导出操作记录在 STATE.md 中，包括目标路径、文件数量、导出时间。

---

## 前置条件

- `exports/` 目录存在且非空
- 必须满足以下条件之一：
  - `.mate/STATE.md` 中的验证状态为 `passed` 或 `passed-with-warnings`
  - 用户明确确认「跳过验证检查，强制导出」
- 如果 STATE.md 中验证状态为 `failed`，必须提示：

```
⚠️ 当前项目的交叉验证未通过。
建议先运行 /mate-validate 修复所有不通过项后再导出。

是否跳过验证检查，强制导出？(yes/no)
```

**✋ STOP and WAIT** — 用户确认是否强制导出。

---

## 执行步骤

### 步骤 1：统计导出文件

1. 扫描 `exports/` 目录，统计所有文件：

```bash
# 统计文件总数
find exports/ -type f | wc -l

# 按目录分类统计
find exports/ -type f | sed 's|/[^/]*$|/|' | sort | uniq -c | sort -rn
```

2. 展示导出内容预览：

```
## 导出内容预览

### 文件统计
┌──────────────────────────┬────────────┐
│ 目录                     │ 文件数量   │
├──────────────────────────┼────────────┤
│ exports/（根目录）        │ 3 个       │
│ exports/commands/{prefix}/ │ {N} 个    │
│ exports/workflows/        │ {N} 个     │
│ exports/references/       │ 2 个       │
│ exports/templates/        │ {N} 个     │
│ exports/playbooks/        │ {N} 个     │
├──────────────────────────┼────────────┤
│ 总计                     │ {N} 个文件  │
└──────────────────────────┴────────────┘

### 当前项目信息
- 数字员工名称: {SKILL_NAME}
- 命令前缀: {prefix}
- 当前版本: v{version}
- 验证状态: {passed / passed-with-warnings / 未验证}
```

### 步骤 2：确认目标目录

```
## 选择导出目标目录

请输入导出目标路径（默认为 ~/workspace/{prefix}-skill）：

  - 直接回车 → 使用默认路径
  - 输入路径  → 自定义路径（如 ~/projects/my-approval-bot）
  - cache/    → 取消本次导出

目标目录注意事项：
  - 路径不存在的会自动创建
  - 如果目标目录已有文件，会展示冲突清单
  - 建议：选择一个干净的目录，或在已有 Skill 仓库的根目录
```

**等待用户输入目标路径**。

1. 如果用户输入 `cancel`，终止导出流程
2. 如果用户输入为空，使用默认路径 `~/workspace/{prefix}-skill`
3. 如果用户输入自定义路径，标准化路径（展开 `~`、解析相对路径）

### 步骤 3：检查目标目录冲突

1. 检查目标目录是否存在

```bash
# 检查目录是否存在
ls -d "{target_path}" 2>/dev/null && echo "EXISTS" || echo "NOT_EXISTS"

# 列出已有文件
find "{target_path}" -maxdepth 1 -type f 2>/dev/null | head -20
```

2. 如果目录不存在，询问是否创建：

```
目标目录不存在: {target_path}

是否创建？(yes/no)
```

**✋ STOP and WAIT** — 用户确认是否创建。

3. 如果目录已存在，检查冲突文件：

```
## 目标目录冲突检查

目标目录: {target_path}

该目录已有以下文件/子目录：

📄 已有文件清单：
  - {文件名}（冲突）
  - {文件名}（无冲突）
...

🔄 冲突处理选项：
  1. 覆盖全部 — 用 exports/ 内容替换目标目录的全部内容
  2. 跳过冲突 — 保留目标目录中的同名文件，只导出不冲突的文件
  3. 手动选择 — 逐文件选择保留/覆盖
  4. 取消导出 — 终止

请选择处理方式：1 / 2 / 3 / 4
```

**✋ STOP and WAIT** — 用户选择处理方式。

4. 如果选择「覆盖全部」，在覆盖前备份现有文件：

```bash
# 创建备份目录
mkdir -p "{target_path}/.export-backup-{YYYYMMDD-HHMMSS}"
find "{target_path}" -maxdepth 1 -type f -exec cp {} "{target_path}/.export-backup-{YYYYMMDD-HHMMSS}/" \;
```

### 步骤 4：执行复制

根据冲突处理策略执行文件复制：

```bash
# 创建目标目录结构
mkdir -p "{target_path}/commands/{prefix}"
mkdir -p "{target_path}/workflows"
mkdir -p "{target_path}/references"
mkdir -p "{target_path}/templates"
mkdir -p "{target_path}/playbooks"
mkdir -p "{target_path}/scripts"

# 复制根文件
cp exports/SKILL.md "{target_path}/SKILL.md"
cp exports/CLAUDE.md "{target_path}/CLAUDE.md"
cp exports/AGENTS.md "{target_path}/AGENTS.md"

# 复制命令文件
cp exports/commands/{prefix}/*.md "{target_path}/commands/{prefix}/"

# 复制工作流文件
cp exports/workflows/*.md "{target_path}/workflows/"

# 复制参考文件
cp exports/references/*.md "{target_path}/references/"

# 复制模板文件
cp exports/templates/*.md "{target_path}/templates/" 2>/dev/null
cp exports/templates/*.tmpl "{target_path}/templates/" 2>/dev/null

# 复制场景剧本
cp exports/playbooks/*.md "{target_path}/playbooks/" 2>/dev/null

# 复制安装脚本（从 mate-skill 源复制）
cp ~/workspace/mate-skill/scripts/install.sh "{target_path}/scripts/install.sh" 2>/dev/null
```

**块级覆盖策略**：

对于选择「跳过冲突」的情况，使用以下策略：

```bash
# 对每个文件，先检查目标是否存在
if [ ! -f "{target_path}/{relative_path}" ]; then
    cp "exports/{relative_path}" "{target_path}/{relative_path}"
    echo "✅ 已导出: {relative_path}"
else
    echo "⏭️ 已跳过: {relative_path}（目标已存在）"
fi
```

### 步骤 5：创建安装脚本

在目标目录生成安装脚本 `scripts/install.sh`（如果 mate-skill 源目录有模板则复制，否则自动生成）：

```
#!/bin/bash
# {prefix}-skill 安装脚本
# 由 mate-skill export 生成于 {YYYY-MM-DD HH:MM}

# 获取脚本所在目录
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PREFIX="{prefix}"
INSTALL_DIR="${HOME}/.claude/commands"

echo "安装 {prefix}-skill 到 Claude Code..."

# 创建命令链接目录
mkdir -p "${INSTALL_DIR}"

# 为每个命令创建符号链接
for cmd_file in "${SKILL_DIR}/commands/${PREFIX}"/*.md; do
    cmd_name=$(basename "$cmd_file")
    
    # 目标文件名: 去掉 {prefix}/ 前缀保持平铺
    link_name="${INSTALL_DIR}/${cmd_name}"
    
    # 创建符号链接
    ln -sf "$cmd_file" "$link_name"
    echo "  ✅ ${cmd_name} → ${link_name}"
done

echo ""
echo "✅ 安装完成！共安装 {N} 条命令。"
echo ""
echo "在 Claude Code 中可使用以下命令："
for cmd_file in "${SKILL_DIR}/commands/${PREFIX}"/*.md; do
    cmd_name=$(basename "$cmd_file" .md)
    echo "  /${cmd_name}"
done
```

使脚本可执行：

```bash
chmod +x "{target_path}/scripts/install.sh"
```

### 步骤 6：导出后验证

1. 验证目标目录文件数量：

```bash
# 检查导出完整性
echo "目标文件数: $(find {target_path} -name "*.md" -type f | wc -l)"
echo "源文件数: $(find exports/ -name "*.md" -type f | wc -l)"
```

2. 如果文件数不一致，展示差异：

```
⚠️ 文件数不一致：源目录有 {N} 个 .md 文件，目标目录有 {M} 个

可能原因：
  - 存在被跳过的冲突文件
  - 部分文件复制失败

建议手动对比：
  diff -r exports/ {target_path}/ --exclude='.export-backup-*'
```

### 步骤 7：更新 STATE.md

记录导出操作：

```
## STATE.md 更新内容

- 最近操作：Skill 导出
- 导出目标: {target_path}
- 导出文件数: {N}
- 导出时间: {YYYY-MM-DD HH:MM}
- 冲突处理: {覆盖全部 / 跳过冲突 / 手动选择}
- 当前版本: v{version}（导出时版本）
- 安装脚本: {target_path}/scripts/install.sh
```

### 步骤 8：完成展示

```
## ✅ 导出完成！

### 导出摘要
┌──────────────────────┬──────────────────────────────┐
│ 项目                  │ 内容                         │
├──────────────────────┼──────────────────────────────┤
│ 数字员工名称          │ {SKILL_NAME}                 │
│ 源路径                │ {project}/exports/           │
│ 目标路径              │ {target_path}                │
│ 导出版本              │ v{version}                   │
│ 导出文件数            │ {N} 个                       │
│ 冲突处理              │ {覆盖全部/跳过冲突/手动选择}  │
│ 备份目录（如有覆盖）  │ .export-backup-{timestamp}/  │
└──────────────────────┴──────────────────────────────┘

### 安装指令

📦 方式一：使用安装脚本
```bash
bash {target_path}/scripts/install.sh --claude
```

📦 方式二：手动添加 Claude Project
将 {target_path} 目录添加为 Claude Code 的 Skill 项目，
或直接在 Claude Code 中设置：
```bash
ln -sf {target_path}/commands/{prefix}/*.md ~/.claude/commands/
```

### 注意事項
- 安装后需要重新启动 Claude Code 会话以加载新命令
- 如要更新已安装的 Skill，运行 /mate-export 重新导出后重新执行安装脚本
- 安装脚本不会覆盖你自定义修改的命令文件

### 后续操作建议
1. /mate-install — 执行安装（自动运行 install.sh）
2. cd {target_path} 并开始使用 {prefix}-* 命令
3. 如需更新 Skill，回到当前项目修改规格后重新 /mate-build → /mate-export
```

---

## 关键规则

- **导出前必须检查验证状态**，未验证或验证失败时必须提示用户确认
- **目标目录冲突处理必须先展示冲突清单**，用户选择策略后再执行
- **覆盖文件前必须先备份**到 `.export-backup-{timestamp}` 目录
- **安装脚本必须在导出时自动创建**，不是让用户手动编写
- **文件复制使用 cp 而非 mv**，保留源目录完整，支持多次导出到不同目标
- **导出不改变源文件**，exports/ 目录始终保留完整的生成文件
- **每次导出记录到 STATE.md**，保留多次导出的历史记录
- **目标路径建议为一个新的 Git 仓库**，方便后续版本管理和发布
- 安装脚本应该与 Skill 版本一致，在每次导出时重新生成
- 执行复制时排除 `exports/.git/`、`exports/node_modules/` 等无关目录
- 如果复制过程中发生错误，已复制的文件回滚删除，保持目标目录干净
