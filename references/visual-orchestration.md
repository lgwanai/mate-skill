# FlowGram 可视化编排协议

## 权威文件

`{项目}/.mate/orchestration/workflow.json` 是页面字段和画布关系的无损权威数据：

```json
{
  "schema_version": "1.0",
  "document": {
    "nodes": [{"id": "start_0", "type": "start", "meta": {"position": {"x": 120, "y": 220}}, "data": {}}],
    "edges": [{"sourceNodeID": "start_0", "targetNodeID": "stage_1"}]
  }
}
```

Markdown 描述文件用于 Agent 渐进读取；如 Markdown 与 JSON 冲突，以同一 revision 的 `workflow.json` 为准。

## 开始节点

必须且只能有一个 `start_0`，不可删除，字段包括：

- `skillId`：小写字母、数字、连字符。
- `skillName`：界面名称。
- `commandPrefix`：命令前缀，不含 `/`。
- `version`：发行版本。
- `description`：Skill 的用途与适用请求。
- `globalRules`：每行一条全局规则。

## 业务节点

每个启用节点必须保存：

- 标识：`title`、`slug`、`category`、`enabled`、`description`。
- 五维流程：`inputs`、`process`、`outputs`、`gate`、`exception`。
- 状态保障：`successCriteria`、`failureCriteria`、`timeoutSeconds`、`maxRetries`。
- 产物：`requiredArtifacts`，每行 `路径 | 格式 | 验收标准`。
- 外部 Skill：`externalSkills`，每行 `名称 | 检测命令 | 调用方式 | 可执行降级方案`。
- 指令契约：`instructionTarget`、`allowedActions`、`prohibitedActions`、`completionReceipt`。
- 真实测试：`testScenario`、`testInput`、`testExecution`、`testExpected`、`testCleanup`。

页面不直接要求非技术用户填写上述技术字段。常用配置只展示业务选择：

- `inputSource`：内容来源。
- `actionType`：总结、提取、生成、转换、通知、保存或其他任务。
- `outputType`：文字、清单、文件、判断结果或通知消息。
- `reviewMode`：自动检查、用户确认、必填检查或自定义要求。
- `errorStrategy`：重试后询问、直接询问、跳过或停止。
- 工具节点额外使用 `toolType` 选择网页、文件、消息、表格、已有 Skill 或其他工具。

服务端根据这些选项同步生成五维流程、状态保障、产物、指令契约和真实测试模板。选择“其他”或“自定义”时，页面才显示带参考模板的文字输入；用户填写的具体要求必须写回对应的 `process` 或 `gate`，不得只保存在展示字段中。

条件节点额外包含 `branches`：

```json
[
  {"id": "if_high", "label": "高金额", "operator": "greater", "value": "1000", "expression": "输入数值大于 1000"},
  {"id": "else", "label": "否则", "expression": "默认分支", "isElse": true}
]
```

每个分支 ID 对应 FlowGram 的动态 `sourcePortID`。发布时要求至少一个条件分支和且仅一个默认分支；非默认分支必须有表达式，每个分支必须连接后继节点。

## 画布创建交互

- 不设置独立 toolbox，避免节点来源与当前上下文分离。
- 普通节点右侧只有一个“下一步”按钮，点击后选择后继节点类型并自动连线。
- 条件节点每个分支各有一个紧凑的添加按钮，新节点使用该分支的动态端口连线。
- 节点类型创建后固定；属性面板只配置业务信息，避免类型切换造成端口和数据不一致。

## API

| 方法 | 路径 | 行为 |
|------|------|------|
| GET | `/api/workflow` | 读取权威 JSON 与 status；首次返回默认开始节点 |
| PUT | `/api/workflow` | 宽校验后保存描述，状态变为 `draft` |
| POST | `/api/publish` | 强校验、生成 publish_id，状态变为 `published` |
| GET | `/api/status` | 供页面或诊断查看当前状态 |

写操作使用同目录临时文件、`fsync` 和原子替换，避免 Agent 读到半写入内容。

## status.json

状态值：`draft / published / building / waiting_user / packaged / failed`。

关键字段：

- `revision`：每次保存或发布递增。
- `publish_id`：每次发布新建，绑定测试结果与 zip。
- `state`、`updated_at`。
- `zip_path`、`zip_sha256`：仅 packaged 存在。
- `error`：waiting_user/failed 的具体原因。

## results.json

Agent 的真实测试结果必须采用：

```json
{
  "schema_version": "1.0",
  "publish_id": "与 status.json 相同",
  "revision": 3,
  "results": [
    {
      "node_id": "stage_1",
      "executed": true,
      "status": "passed",
      "assertions": ["实际输出满足预期"],
      "evidence": {
        "path": ".mate/tests/evidence/stage_1.json",
        "sha256": "64 位十六进制"
      },
      "cleanup": "passed"
    }
  ]
}
```

打包脚本会核对 publish_id、revision、所有启用节点、实际执行标记、通过状态、证据文件 SHA-256 和清理结果。任一不满足即进入 `waiting_user`，不会写正式 zip。
