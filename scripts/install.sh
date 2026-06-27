#!/usr/bin/env bash
# ============================================================================
# mate-skill 安装脚本
#
# 将 /mate-* 斜杠命令暴露到 Claude Code、Codex、OpenCode 环境。
#
# 使用方式：
#   bash scripts/install.sh --claude                    # Claude Code 仅
#   bash scripts/install.sh --codex                     # Codex 仅
#   bash scripts/install.sh --opencode                  # OpenCode 仅
#   bash scripts/install.sh --all                       # 全部安装
#   bash scripts/install.sh --claude --codex --opencode  # 同上
#   bash scripts/install.sh --list                      # 列出可用命令
#   bash scripts/install.sh --help                      # 帮助信息
#
# 每个命令文件在目标命令目录中生成一个轻型文件，通过绝对路径引用
# 原始的 mate-skill 命令文件。这样既保证了命令可用，又保持了
# 命令定义的单源 truth（修改源文件即生效）。
#
# 依赖：
#   - 无外部依赖，仅使用 bash 内置命令和标准 POSIX 工具
#   - 目录操作：mkdir, ln, cp, rm
# ============================================================================

set -euo pipefail

# ---------------------------------------------------------------------------
# 全局配置
# ---------------------------------------------------------------------------

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
COMMANDS_SOURCE_DIR="$SKILL_ROOT/commands/mate"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

INSTALLED_COUNT=0
SKIPPED_COUNT=0
FAILED_COUNT=0
BACKUP_DIR=""

# ---------------------------------------------------------------------------
# 帮助信息
# ---------------------------------------------------------------------------

show_help() {
    cat <<EOF
${BOLD}mate-skill 安装脚本${NC}

将 /mate-* 斜杠命令暴露到 Claude Code、Codex、OpenCode 环境。

${BOLD}使用方式${NC}
  bash scripts/install.sh [选项...]

${BOLD}选项${NC}
  --claude      安装命令到 Claude Code (~/.claude/commands/)
  --codex       安装命令到 Codex (~/.codex/commands/)
  --opencode    安装命令到 OpenCode (~/.opencode/commands/)
  --all         安装到所有支持的平台
  --list        列出可用命令（不安装）
  --help        显示本帮助信息
  --uninstall   从指定平台卸载
  --version     显示版本信息

${BOLD}示例${NC}
  bash scripts/install.sh --claude                     # Claude Code 仅
  bash scripts/install.sh --codex --opencode            # Codex + OpenCode
  bash scripts/install.sh --all                         # 全部安装
  bash scripts/install.sh --claude --uninstall          # 从 Claude Code 卸载
  bash scripts/install.sh --list                        # 列出可用命令

${BOLD}安装目录${NC}
  Claude Code   → ~/.claude/commands/
  Codex         → ~/.codex/commands/
  OpenCode      → ~/.opencode/commands/

${BOLD}命令来源${NC}
  $COMMANDS_SOURCE_DIR
EOF
}

# ---------------------------------------------------------------------------
# 版本信息
# ---------------------------------------------------------------------------

show_version() {
    echo "mate-skill install.sh version 1.0.0"
    echo "Skill root: $SKILL_ROOT"
}

# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------

log_info() {
    echo -e "${BLUE}[INFO]${NC} $*"
}

log_ok() {
    echo -e "${GREEN}[OK]${NC} $*"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $*"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $*"
}

log_section() {
    echo ""
    echo -e "${CYAN}═══════════════════════════════════════${NC}"
    echo -e "${CYAN}  $*${NC}"
    echo -e "${CYAN}═══════════════════════════════════════${NC}"
    echo ""
}

# 生成用于 Claude Code 的命令文件内容
generate_claude_command() {
    local cmd_name="$1"
    local source_file="$2"
    cat <<CMDEOF
---
name: mate-${cmd_name}
source: "${source_file}"
---

See: ${source_file}
CMDEOF
}

# 生成用于 Codex 的命令文件内容
generate_codex_command() {
    local cmd_name="$1"
    local source_file="$2"
    cat <<CMDEOF
---
name: mate-${cmd_name}
description: "mate-skill 命令：${cmd_name}。原始定义在 ${source_file}"
source: "${source_file}"
---
CMDEOF
}

# 生成用于 OpenCode 的命令文件内容
generate_opencode_command() {
    local cmd_name="$1"
    local source_file="$2"
    cat <<CMDEOF
name: mate-${cmd_name}
source: ${source_file}
---
${source_file}
CMDEOF
}

# ---------------------------------------------------------------------------
# 备份已有文件
# ---------------------------------------------------------------------------

backup_if_exists() {
    local target_dir="$1"
    local target_file="$2"
    local backup_subdir="$3"

    if [ -f "$target_dir/$target_file" ]; then
        local backup_dir="$target_dir/.backup.$backup_subdir"
        mkdir -p "$backup_dir"
        cp "$target_dir/$target_file" "$backup_dir/${target_file}.$(date +%Y%m%d%H%M%S).bak"
        echo "$backup_dir"
    fi
}

# ---------------------------------------------------------------------------
# 列出可用命令
# ---------------------------------------------------------------------------

list_commands() {
    local cmd_dir="$COMMANDS_SOURCE_DIR"

    if [ ! -d "$cmd_dir" ]; then
        log_error "命令目录不存在: $cmd_dir"
        exit 1
    fi

    echo -e "${BOLD}mate-skill 可用命令:${NC}"
    echo ""

    local count=0
    for cmd_file in "$cmd_dir"/*.md; do
        if [ -f "$cmd_file" ]; then
            local basename
            basename=$(basename "$cmd_file" .md)
            local description=""
            if command -v head &>/dev/null && command -v grep &>/dev/null; then
                description=$(head -20 "$cmd_file" | grep "^description:" | sed 's/^description: "//;s/"$//' 2>/dev/null || true)
            fi
            printf "  ${GREEN}/mate-%-18s${NC} %s\n" "$basename" "$description"
            count=$((count + 1))
        fi
    done

    echo ""
    echo -e "${BOLD}总计:${NC} $count 条命令"
}

# ---------------------------------------------------------------------------
# 安装命令到目标目录
# ---------------------------------------------------------------------------

install_commands() {
    local target_dir="$1"
    local platform_name="$2"
    local generate_func="$3"

    log_section "安装到 ${platform_name}"

    # 检查命令源目录
    if [ ! -d "$COMMANDS_SOURCE_DIR" ]; then
        log_error "命令源目录不存在: $COMMANDS_SOURCE_DIR"
        log_error "请确认 mate-skill 仓库结构完整。"
        return 1
    fi

    # 创建目标目录
    mkdir -p "$target_dir"
    if [ ! -d "$target_dir" ]; then
        log_error "无法创建目标目录: $target_dir"
        return 1
    fi

    log_info "源目录: $COMMANDS_SOURCE_DIR"
    log_info "目标目录: $target_dir"

    # 备份标记
    local platform_backup_tag
    platform_backup_tag=$(echo "$platform_name" | tr '[:upper:]' '[:lower:]' | tr -c '[:alnum:]' '_')

    local platform_installed=0
    local platform_skipped=0
    local platform_failed=0

    # 遍历所有命令文件
    for cmd_file in "$COMMANDS_SOURCE_DIR"/*.md; do
        # 跳过目录和非 md 文件
        [ -f "$cmd_file" ] || continue

        local cmd_basename
        cmd_basename=$(basename "$cmd_file" .md)

        local target_file="$target_dir/mate-${cmd_basename}.md"
        local source_file="$cmd_file"

        # 如果目标已存在，备份
        if [ -f "$target_file" ]; then
            local existing_content
            existing_content=$(cat "$target_file" 2>/dev/null || true)
            # 检查是否已指向同一源文件（幂等性检查）
            if echo "$existing_content" | grep -q "source:.*${source_file}" 2>/dev/null; then
                # 已安装且指向同一源，跳过
                log_info "跳过 ${cmd_basename}（已安装且源一致）"
                platform_skipped=$((platform_skipped + 1))
                continue
            fi

            # 备份旧文件
            local bk_dir
            bk_dir=$(backup_if_exists "$target_dir" "digit-${cmd_basename}.md" "$platform_backup_tag")
            if [ -n "$bk_dir" ]; then
                BACKUP_DIR="$bk_dir"
                log_warn "已有文件已备份到: $bk_dir"
            fi
        fi

        # 生成命令文件内容
        local file_content
        file_content=$($generate_func "$cmd_basename" "$source_file")

        if ! echo "$file_content" > "$target_file" 2>/dev/null; then
            log_error "写入失败: $target_file"
            platform_failed=$((platform_failed + 1))
            continue
        fi

        # 设置文件权限
        chmod 644 "$target_file" 2>/dev/null || true

        log_ok "安装: /mate-${cmd_basename} → ${target_file}"
        platform_installed=$((platform_installed + 1))
    done

    # 更新全局计数器
    INSTALLED_COUNT=$((INSTALLED_COUNT + platform_installed))
    SKIPPED_COUNT=$((SKIPPED_COUNT + platform_skipped))
    FAILED_COUNT=$((FAILED_COUNT + platform_failed))

    # 打印摘要
    echo ""
    if [ "$platform_installed" -gt 0 ] || [ "$platform_skipped" -gt 0 ]; then
        log_ok "${platform_name} 安装完成：新增 ${platform_installed} 条，已存在 ${platform_skipped} 条"
    fi
    if [ "$platform_failed" -gt 0 ]; then
        log_error "${platform_name} 失败 ${platform_failed} 条"
    fi
}

# ---------------------------------------------------------------------------
# 卸载命令
# ---------------------------------------------------------------------------

uninstall_commands() {
    local target_dir="$1"
    local platform_name="$2"

    log_section "从 ${platform_name} 卸载"

    if [ ! -d "$target_dir" ]; then
        log_warn "目标目录不存在: $target_dir，无需卸载"
        return 0
    fi

    local count=0
    local fail_count=0

    for cmd_file in "$COMMANDS_SOURCE_DIR"/*.md; do
        [ -f "$cmd_file" ] || continue

        local cmd_basename
        cmd_basename=$(basename "$cmd_file" .md)
        local target_file="$target_dir/mate-${cmd_basename}.md"

        if [ -f "$target_file" ]; then
            # 只删除由本脚本创建的文件（校验 source 引用）
            local content
            content=$(cat "$target_file" 2>/dev/null || true)
            if echo "$content" | grep -q "source:.*${cmd_file}" 2>/dev/null; then
                if rm "$target_file" 2>/dev/null; then
                    log_ok "已卸载: /mate-${cmd_basename}"
                    count=$((count + 1))
                else
                    log_error "无法删除: $target_file"
                    fail_count=$((fail_count + 1))
                fi
            else
                log_info "跳过 ${cmd_basename}（不是由本脚本安装，或源文件路径不匹配）"
            fi
        fi
    done

    # 清理空的 .backup 目录
    local backup_dir="$target_dir/.backup"
    if [ -d "$backup_dir" ]; then
        local backup_files
        backup_files=$(find "$backup_dir" -type f 2>/dev/null | wc -l | tr -d ' ')
        if [ "$backup_files" -eq 0 ]; then
            rmdir "$backup_dir" 2>/dev/null || true
        fi
    fi

    echo ""
    if [ "$count" -gt 0 ]; then
        log_ok "${platform_name} 卸载完成，共移除 ${count} 条命令"
    fi
    if [ "$fail_count" -gt 0 ]; then
        log_error "卸载失败 ${fail_count} 条"
    fi
}

# ---------------------------------------------------------------------------
# 主要安装流程
# ---------------------------------------------------------------------------

main() {
    local install_claude=false
    local install_codex=false
    local install_opencode=false
    local do_list=false
    local do_uninstall=false
    local has_action=false

    # 如果没有参数，默认安装所有平台
    if [ $# -eq 0 ]; then
        install_claude=true
        install_codex=true
        install_opencode=true
        has_action=true
    fi

    # 解析参数
    while [ $# -gt 0 ]; do
        case "$1" in
            --claude)
                install_claude=true
                has_action=true
                shift
                ;;
            --codex)
                install_codex=true
                has_action=true
                shift
                ;;
            --opencode)
                install_opencode=true
                has_action=true
                shift
                ;;
            --all)
                install_claude=true
                install_codex=true
                install_opencode=true
                has_action=true
                shift
                ;;
            --list)
                do_list=true
                has_action=true
                shift
                ;;
            --uninstall)
                do_uninstall=true
                shift
                ;;
            --help)
                show_help
                exit 0
                ;;
            --version)
                show_version
                exit 0
                ;;
            *)
                log_error "未知选项: $1"
                echo "使用 --help 查看帮助信息。"
                exit 1
                ;;
        esac
    done

    # 如果没有指定任何操作，显示帮助
    if [ "$has_action" = false ]; then
        show_help
        exit 0
    fi

    # --list 模式
    if [ "$do_list" = true ]; then
        list_commands
        exit 0
    fi

    # 验证根目录
    if [ ! -d "$SKILL_ROOT" ]; then
        log_error "无法确定 mate-skill 根目录"
        log_error "请确认运行脚本时位于 mate-skill 仓库中。"
        exit 1
    fi

    if [ ! -d "$COMMANDS_SOURCE_DIR" ]; then
        log_error "命令目录不存在: $COMMANDS_SOURCE_DIR"
        log_error "预期的仓库结构："
        log_error "  mate-skill/"
        log_error "    commands/mate/*.md"
        log_error "    scripts/install.sh"
        exit 1
    fi

    log_info "mate-skill 根目录: $SKILL_ROOT"
    log_info "命令源目录: $COMMANDS_SOURCE_DIR"

    # 列出可用命令
    local cmd_count
    cmd_count=$(find "$COMMANDS_SOURCE_DIR" -name "*.md" -type f 2>/dev/null | wc -l | tr -d ' ')
    log_info "发现 ${cmd_count} 条命令待安装"

    echo ""
    echo -e "${BOLD}═══════════════════════════════════════${NC}"
    echo -e "${BOLD}  mate-skill 安装程序${NC}"
    echo -e "${BOLD}═══════════════════════════════════════${NC}"
    echo ""

    # 卸载模式
    if [ "$do_uninstall" = true ]; then
        if [ "$install_claude" = true ]; then
            uninstall_commands "$HOME/.claude/commands" "Claude Code"
        fi
        if [ "$install_codex" = true ]; then
            uninstall_commands "$HOME/.codex/commands" "Codex"
        fi
        if [ "$install_opencode" = true ]; then
            uninstall_commands "$HOME/.opencode/commands" "OpenCode"
        fi
        exit 0
    fi

    # 安装模式
    if [ "$install_claude" = true ]; then
        install_commands \
            "$HOME/.claude/commands" \
            "Claude Code" \
            generate_claude_command
    fi

    if [ "$install_codex" = true ]; then
        install_commands \
            "$HOME/.codex/commands" \
            "Codex" \
            generate_codex_command
    fi

    if [ "$install_opencode" = true ]; then
        install_commands \
            "$HOME/.opencode/commands" \
            "OpenCode" \
            generate_opencode_command
    fi

    # 最终摘要
    echo ""
    echo -e "${BOLD}═══════════════════════════════════════${NC}"
    echo -e "${BOLD}  安装摘要${NC}"
    echo -e "${BOLD}═══════════════════════════════════════${NC}"
    echo ""

    if [ "$INSTALLED_COUNT" -gt 0 ]; then
        log_ok "新增安装: ${INSTALLED_COUNT} 条命令"
    fi
    if [ "$SKIPPED_COUNT" -gt 0 ]; then
        log_info "已存在跳过: ${SKIPPED_COUNT} 条命令"
    fi
    if [ "$FAILED_COUNT" -gt 0 ]; then
        log_error "安装失败: ${FAILED_COUNT} 条命令"
    fi
    if [ -n "$BACKUP_DIR" ]; then
        log_info "备份位置: ${BACKUP_DIR}"
        log_info "如需恢复，请从备份目录复制文件回原位置。"
    fi

    echo ""
    if [ "$FAILED_COUNT" -eq 0 ]; then
        log_ok "安装完成！现在可以使用 /mate-* 命令。"
    else
        log_warn "安装部分完成，${FAILED_COUNT} 条失败。请检查日志。"
    fi

    # 验证安装
    local verify_ok=0
    if [ "$install_claude" = true ] && [ -d "$HOME/.claude/commands" ]; then
        local claude_installed
        claude_installed=$(find "$HOME/.claude/commands" -name "mate-*.md" -type f 2>/dev/null | wc -l | tr -d ' ')
        verify_ok=$((verify_ok + 1))
        log_info "验证: Claude Code 已安装 ${claude_installed} 条 mate 命令"
    fi
    if [ "$install_codex" = true ] && [ -d "$HOME/.codex/commands" ]; then
        local codex_installed
        codex_installed=$(find "$HOME/.codex/commands" -name "mate-*.md" -type f 2>/dev/null | wc -l | tr -d ' ')
        verify_ok=$((verify_ok + 1))
        log_info "验证: Codex 已安装 ${codex_installed} 条 mate 命令"
    fi
    if [ "$install_opencode" = true ] && [ -d "$HOME/.opencode/commands" ]; then
        local opencode_installed
        opencode_installed=$(find "$HOME/.opencode/commands" -name "mate-*.md" -type f 2>/dev/null | wc -l | tr -d ' ')
        verify_ok=$((verify_ok + 1))
        log_info "验证: OpenCode 已安装 ${opencode_installed} 条 mate 命令"
    fi

    if [ "$verify_ok" -gt 0 ]; then
        echo ""
        log_ok "现在尝试在对话中输入 /mate-init 来创建一个数字员工！"
    fi
}

# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------

main "$@"
