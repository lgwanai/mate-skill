---
name: mate-create-skill
description: "启动 FlowGram 本地可视化编排器，保存描述文件并在发布后联动 Agent 生成 Skill zip"
argument-hint: "[项目名或项目路径] [--port 3210] [--no-open]"
---

# /mate-create-skill — 可视化创建并打包 Skill

## 概述

启动基于 FlowGram 的本地编排页面。页面默认包含不可删除的开始节点；点击任一节点右侧加号即可创建后继节点，不设置独立工具箱。条件节点支持多个独立条件分支，每个分支拥有自己的表达式、输出端口和创建后继节点入口。

点击“保存描述”只更新项目 `.mate/` 描述文件；点击“发布并打包”写入 `published` 状态。当前 Agent 通过轮询收到发布事件，执行真实测试，使用 `skill-creator` 规范生成并校验 Skill，最终输出 `.skill.zip`。

## 工作流

完整执行 `workflows/create-skill-visual.md`，并在实现或排查协议时读取 `references/visual-orchestration.md`。

## 关键产物

- `{项目}/.mate/orchestration/workflow.json` — 无损保存的 FlowGram 权威数据
- `{项目}/.mate/orchestration/status.json` — 页面与 Agent 通信状态
- `{项目}/.mate/PROJECT.md`、`flows/*.md`、`skills/*.md`、`gates/*.md`、`RULES.md` — 描述文件
- `{项目}/.mate/tests/test-plan.md`、`results.json`、`evidence/*` — 真实测试计划与证据
- `{项目}/exports/{skill-id}-{version}-r{revision}.skill.zip` — 最终 Skill zip

## 关键规则

- 本地服务只监听回环地址，不能暴露到局域网或公网。
- 前端依赖缺失时，展示 `npm ci` 计划并 BLOCKING 等待用户确认后才能添加 `--install`。
- 保存不得触发构建；只有发布事件可触发 Agent 消费。
- 发布前必须通过节点必填、I/O 连通、外部 Skill 降级和真实测试配置校验。
- 条件节点的每个分支必须有唯一端口；非默认分支必须填写表达式，所有分支必须连接后继节点。
- Agent 必须实际执行每个启用节点的测试并保存可验证证据；缺少业务输入时进入 `waiting_user`。
- 必须加载并遵守 `skill-creator`，运行其 `quick_validate.py` 后才能生成 zip。
- 安装生成的 Skill 是可选步骤，不得阻塞 zip 产出。
