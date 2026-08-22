# FlowGram 可视化创建 Skill 工作流

## 目标

用本地 FlowGram 页面编辑业务编排，以文件状态协议连接当前 Agent，在发布后生成经过真实测试与 `skill-creator` 校验的 Skill zip。

## 第 1 步：解析项目与依赖预检

1. 将第一个参数解析为项目目录；未提供时使用 `unnamed-project`。
2. 确认目录位于用户指定的工作区，创建或复用 `{项目}/.mate/` 与 `{项目}/exports/`。
3. 检测 `node`、`npm`、Python 3 和 `apps/flowgram-skill-studio/package-lock.json`。
4. 检测 `apps/flowgram-skill-studio/node_modules/`：
   - 已存在：继续。
   - 不存在：展示将在该应用目录执行 `npm ci`。

> **BLOCKING gate** — 只有前端依赖缺失时才询问是否允许安装。用户确认后启动命令添加 `--install`；拒绝则给出可复制命令并将状态置为 `waiting_user`。

## 第 2 步：启动本地页面

以长运行会话启动：

```bash
python3 scripts/start_flowgram_studio.py \
  --project "{项目绝对路径}" \
  --port "{端口}" \
  [--install] [--no-open]
```

等待标准输出出现：

```json
{"event":"ready","url":"http://127.0.0.1:3210","project":"..."}
```

将 URL 告知用户。服务只允许 `127.0.0.1 / localhost / ::1`。

## 第 3 步：启动发布轮询

读取当前 `.mate/orchestration/status.json` 的 revision；不存在则用 0。另开长运行会话：

```bash
python3 scripts/watch_flowgram_publish.py \
  --project "{项目绝对路径}" \
  --after-revision "{当前 revision}" \
  --timeout 3600
```

轮询期间继续响应用户状态询问。收到 `published` 事件前不得自行构建。

## 第 4 步：页面编辑协议

- “保存描述”：调用 `PUT /api/workflow`，原子写入权威 JSON 和 `.mate/**/*.md`，状态为 `draft`。
- “发布并打包”：调用 `POST /api/publish`，先做强校验，通过后写入新的 `publish_id`、revision 和 `published`。
- 页面默认一个 `start_0` 开始节点，不能删除；发布前至少一个启用业务节点必须从开始节点可达。
- 页面不提供左侧节点工具箱；点击节点右侧“下一步”选择并创建后继节点，创建后自动连线。
- 属性面板只向用户展示业务语言的来源、动作、结果、检查和失败处理选择；技术字段由协议映射生成。只有自定义动作或检查要求才显示带参考模板的输入框。
- 条件节点的每个分支显示独立添加按钮和动态输出端口；用户通过“分支名称 + 判断方式 + 比较内容”配置，表达式、端口 ID 与后继节点关系必须无损保存。
- 详细 schema、状态机和 API 契约见 `references/visual-orchestration.md`。

## 第 5 步：Agent 消费发布事件并真实测试

收到发布事件后：

1. 读取以下权威输入，不根据聊天记忆猜测：
   - `.mate/orchestration/workflow.json`
   - `.mate/orchestration/status.json`
   - `.mate/PROJECT.md`
   - `.mate/flows/*.md`
   - `.mate/skills/*.md`
   - `.mate/tests/test-plan.md`
2. 对每个启用节点按 test-plan 的实际执行方法运行测试；静态检查、mock 和 Agent 自评不得计为通过。
3. 每项证据写入 `.mate/tests/evidence/`，计算 SHA-256，并生成 `.mate/tests/results.json`。
4. 测试需要业务文件、凭据、授权或人工判断且无法安全构造时：
   - 写 `.mate/tests/user-input-requests.md`；
   - 把 status 置为 `waiting_user`；
   - 每轮最多请求 2-3 项具体输入；
   - 获得输入后重测受影响节点及下游节点。
5. 仅当启用节点覆盖率、实际执行率和通过率均为 100%，每项证据路径与 SHA-256 有效且清理完成，才能进入下一步。

## 第 6 步：使用 skill-creator 生成并校验

1. 加载宿主可用的 `skill-creator/SKILL.md`，按其渐进披露、命名、资源范围和验证规范处理。
2. 确定 `skill-creator/scripts/quick_validate.py` 的绝对路径。
3. 运行机械生成与封装：

```bash
python3 scripts/package_flowgram_skill.py \
  --project "{项目绝对路径}" \
  --validator "{quick_validate.py 绝对路径}"
```

脚本会：

- 再次核验发布事件与真实测试证据；
- 生成短小的 `SKILL.md`，把节点细节放到 `workflows/` 和 `references/`；
- 生成 `agents/openai.yaml` 与命令路由；
- 调用 `skill-creator` validator；
- 发布解压目录和 `.skill.zip`；
- 回写 `packaged`、zip 路径与 SHA-256。

若 `quick_validate.py` 失败，状态必须为 `failed`，修复后重新发布新 revision，不得复用旧测试证据。

## 第 7 步：完成与清理

1. 读取 `.mate/orchestration/package-manifest.json`，向用户报告 zip 绝对路径、SHA-256、revision 和测试节点数。
2. 停止发布轮询会话和本地服务会话。
3. 不自动安装 Skill；用户明确要求时再调用 `/mate-install`。

## 状态流转

```text
保存:      任意可编辑状态 -> draft
发布:      draft -> published
Agent消费: published -> building
缺少输入: published/building -> waiting_user -> published（重新发布）
成功:      building -> packaged
失败:      building -> failed -> draft（修复并保存）
```
