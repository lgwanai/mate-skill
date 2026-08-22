# CLAUDE.md — mate-skill

This repository is **mate-skill**，伙伴技能工厂 — 一个创建业务流程驱动型 Claude Skill（数字员工）的元技能（Skill Factory）。

## Authority

- 所有 digit 工作必须先读取 `SKILL.md`。
- 斜杠命令定义在 `commands/mate/*.md`。
- 工作流细节在 `workflows/*.md`。
- 模板在 `templates/*.md`。

本文件只是轻薄入口。所有工作流逻辑在 `SKILL.md`、`commands/` 和 `workflows/` 中。

## Claude Code 安装

将 `/mate-*` 斜杠命令暴露到 Claude Code：

```bash
bash scripts/install.sh --claude
```

安装脚本会在 `~/.claude/commands/` 下生成指向本仓库的命令文件。

## 命令路由

当用户调用 `/mate-<name>` 时：

1. 加载 `SKILL.md`
2. 加载 `commands/mate/<name>.md`
3. 加载对应的 workflow 文件
4. 执行 workflow，遵守所有 BLOCKING gate

## 必要行为

- 默认中文输出
- 每轮对话最多 2-3 个问题
- BLOCKING gate 处必须显式等待用户确认
- 过程文件锁定在 `{活动项目}/.mate/` 下
- 生成的数字员工 Skill 文件导出到 `{活动项目}/exports/`
- 第 2、3 轮有强制校验门禁，不通过不进入下一轮
- 所有外部 Skill 集成必须有具体可执行的降级方案
- `/mate-init` 每轮最多问 3 个问题，能推断的不追问
- `/mate-extract-history` 从当前对话历史萃取 `.mate/` 描述文件，用户确认前不得打包
- `/mate-build-from-spec` 从流程描述文件导入规格，必须先校验可行性和外部依赖 Skill 正确性
- `/mate-build-from-excel` 从标准 Excel 全量导入配置，逐步骤真实测试并在全部通过后打包
- `/mate-create-skill` 启动 FlowGram 本地编排器；保存只写描述，发布后按 status 事件真实测试并使用 `skill-creator` 生成 zip
- 每个启用步骤必须达到测试覆盖率和通过率 100%；无法构造输入时进入 `waiting_user` 请求用户配合
- 测试证据必须落盘；未通过封装后复测的暂存 Skill 不得发布到 `exports/`
- 所有关键信息必须落盘到 `.mate/**/*.md`，不只在对话里
