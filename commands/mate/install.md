---
name: mate-install
description: "将生成的数字员工 Skill 文件安装到 Claude Code（或其他支持的宿主），使 /xxx-* 命令可用"
argument-hint: "[--claude|--codex|--opencode]"
---

# /mate-install — 安装数字员工到宿主

## 概述

将 `exports/` 目录中已生成的数字员工 Skill 文件安装到 Claude Code（默认）、Codex 或 OpenCode Agent 等宿主。安装后，这个数字员工的 `/xxx-*` 斜杠命令将在宿主的命令体系中可用。

## 工作流

### 第 1 步：前置检查（BLOCKING）

1. 检查 `.digit-active` 是否存在且指向有效项目
2. 如果未设置活动项目，提示运行 `/mate-select` 或 `/mate-init`
3. 检查当前项目是否已执行过 `/mate-build`：
   - 检查 `exports/` 目录是否存在且非空
   - 检查 `exports/` 下是否有 `SKILL.md`（构建完成标记）
   - 如果 exports/ 为空或缺少 SKILL.md，**STOP and WAIT**，提示先运行 `/mate-build`
4. 检查 `exports/` 下是否通过交叉质检：
   - 查找 `/mate-validate` 的成功记录（在 STATE.md 中记录）
   - 如果未经质检或质检失败，**STOP and WAIT**，提示先运行 `/mate-validate --fix`

### 第 2 步：解析安装目标

1. 如果未传参数，默认目标为 `--claude`
2. 支持的宿主：
   - `--claude`：Claude Code（生成文件到 `~/.claude/commands/`）
   - `--codex`：Codex 宿主
   - `--opencode`：OpenCode Agent 宿主
3. 支持同时安装到多个宿主：`/mate-install --claude --codex`

### 第 3 步：执行安装

1. 调用 `bash scripts/install.sh` 并传递对应的宿主参数：
   ```
   bash scripts/install.sh --claude
   bash scripts/install.sh --codex
   bash scripts/install.sh --opencode
   ```
2. 安装脚本将 `exports/commands/*.md` 复制到宿主的命令目录
3. 安装脚本将 `exports/SKILL.md`、`exports/CLAUDE.md` 等核心文件注册到宿主

### 第 4 步：验证安装结果

1. 对每个目标宿主，检查命令文件是否已正确安装：
   - 对于 Claude Code：检查 `~/.claude/commands/` 下是否有对应的命令文件
   - 检查文件内容是否与 `exports/commands/` 中的一致
2. 逐命令验证：
   ```
   ✅ approval-init.md       — 已安装
   ✅ approval-submit.md     — 已安装
   ✅ approval-review.md     — 已安装
   ✅ approval-status.md     — 已安装
   ❌ approval-validate.md   — 安装失败，符号链接断开
   ```

### 第 5 步：报告安装结果

1. 显示安装摘要：
   ```
   ═══════════════════════════════════════
    数字员工安装报告
    项目：审批助手 (approval-bot)
    目标宿主：Claude Code
    安装路径：~/.claude/commands/
   ═══════════════════════════════════════

   ✅ 命令（4/5 成功）
     approval-init       ✓
     approval-submit     ✓
     approval-review     ✓
     approval-status     ✓
     approval-validate   ✗ 符号链接断开

   ❌ 失败命令：approval-validate
     原因：exports/commands/approval-validate.md 路径不存在
     建议：重新运行 /mate-build 生成缺失文件

   ⚠️ 注意：安装后，请在宿主机中重新加载命令或重启会话以使新命令生效。
   ```
2. 更新 STATE.md，记录安装结果（成功/部分成功/失败）
3. 如果所有命令安装成功，提示用户数字员工已可用，可在宿主中使用 `/` 查看全部命令

### 第 6 步：卸载说明

如果用户需要卸载已安装的数字员工：
```
# 删除宿主的命令文件（以 Claude Code 为例）
rm -f ~/.claude/commands/approval-*.md
```

## 产出物

- 更新 `.mate/STATE.md` — 记录安装操作和结果
- 目标宿主的命令目录 — 安装后的命令文件

## 关键规则

- 仅当编译已通过（`/mate-build` 已完成）且质检已通过（`/mate-validate` 成功）时才能安装
- 安装前必须检查 `exports/` 目录的完整性，缺少核心文件时阻止安装
- 每个命令的安装结果必须单独报告（成功/失败及原因）
- 如果部分安装失败，不阻止已成功部分的生效
- 安装后更新 STATE.md 记录操作时间和结果
- 提示用户安装后可能需要重启宿主会话
- 中文输出
