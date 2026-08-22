#!/usr/bin/env python3
"""FlowGram Studio 的文件协议、校验与描述文件渲染。"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


SCHEMA_VERSION = "1.0"
STATUS_STATES = {"draft", "published", "building", "waiting_user", "packaged", "failed"}
SKILL_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class ProtocolError(ValueError):
    """可返回给页面的协议错误。"""

    def __init__(self, errors: Iterable[str]):
        self.errors = list(errors)
        super().__init__("\n".join(self.errors))


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def default_node_data(category: str, index: int = 1) -> dict[str, Any]:
    labels = {"start": "开始", "stage": "新步骤", "condition": "判断情况", "tool": "使用工具", "gate": "检查结果"}
    data: dict[str, Any] = {
        "title": "开始" if category == "start" else f"{labels.get(category, category)} {index}",
        "slug": "start" if category == "start" else f"{category}-{index}",
        "category": category,
        "description": "" if category == "start" else "完成本步骤后，把结果交给下一步使用。",
        "enabled": True,
        "inputSource": "previous",
        "actionType": "extract" if category == "condition" else "custom" if category == "tool" else "create",
        "outputType": "decision" if category == "condition" else "structured",
        "reviewMode": "confirm" if category == "gate" else "auto",
        "errorStrategy": "retry_then_ask",
        "toolType": "browser",
        "inputs": "上游节点输出",
        "process": (
            "根据配置的业务条件判断应该进入哪个分支"
            if category == "condition"
            else ""
            if category == "tool"
            else "检查上一步结果是否符合业务要求"
            if category == "gate"
            else "根据输入和业务要求生成新的内容"
        ),
        "outputs": "明确的分支选择与判断依据" if category == "condition" else "字段完整的结构化结果",
        "gate": "展示检查结果并等待用户确认后再继续" if category == "gate" else "自动检查输出存在、内容完整且可供下一步使用",
        "exception": "失败后自动重试一次；仍失败则说明原因并向用户询问",
        "successCriteria": "必需输出存在、格式正确且通过质量门禁",
        "failureCriteria": "输入缺失、执行错误或输出未达到验收标准",
        "timeoutSeconds": 300,
        "maxRetries": 1,
        "requiredArtifacts": ".mate/artifacts/{node-id}.md | Markdown | 内容非空且引用可解析",
        "externalSkills": "",
        "instructionTarget": "Agent",
        "allowedActions": "读取已声明输入；执行节点处理；写入约定产物",
        "prohibitedActions": "跳过门禁；调用未登记工具；覆盖无关文件",
        "completionReceipt": "node_id, status, output_path, quality_result, next_action",
        "testScenario": "验证当前步骤在安全示例输入下可以正常完成",
        "testInput": "由 Agent 根据本步骤要求生成安全的最小示例",
        "testExecution": "由 Agent 按步骤描述实际执行一次并保存执行证据",
        "testExpected": "产生所选结果并通过本步骤的检查要求",
        "testCleanup": "删除测试临时文件；无临时数据则记录 not_required",
    }
    if category == "condition":
        data["branches"] = [
            {
                "id": f"if_{uuid.uuid4().hex[:6]}",
                "label": "符合要求",
                "operator": "ai",
                "value": "",
                "expression": "由 Agent 根据“符合要求”的业务含义判断",
            },
            {"id": "else", "label": "否则", "expression": "默认分支", "isElse": True},
        ]
    if category == "start":
        data.update(
            {
                "skillId": "my-digital-employee",
                "skillName": "我的数字员工",
                "commandPrefix": "my-skill",
                "version": "0.1.0",
                "description": "通过可视化工作流执行结构化业务流程。",
                "globalRules": "中文优先\n先校验输入再执行\n所有状态变化必须落盘",
            }
        )
    return data


def default_document() -> dict[str, Any]:
    return {
        "nodes": [
            {
                "id": "start_0",
                "type": "start",
                "meta": {"position": {"x": 120, "y": 220}},
                "data": default_node_data("start"),
            }
        ],
        "edges": [],
    }


def orchestration_dir(project_dir: Path) -> Path:
    return project_dir.resolve() / ".mate" / "orchestration"


def workflow_path(project_dir: Path) -> Path:
    return orchestration_dir(project_dir) / "workflow.json"


def status_path(project_dir: Path) -> Path:
    return orchestration_dir(project_dir) / "status.json"


def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def atomic_write_json(path: Path, value: Any) -> None:
    atomic_write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def load_status(project_dir: Path) -> dict[str, Any]:
    path = status_path(project_dir)
    if not path.exists():
        return {"state": "draft", "revision": 0, "updated_at": now_iso()}
    try:
        status = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"state": "failed", "revision": 0, "updated_at": now_iso(), "error": "status.json 无法解析"}
    if status.get("state") not in STATUS_STATES:
        status["state"] = "failed"
        status["error"] = "未知状态"
    status.setdefault("revision", 0)
    return status


def update_status(project_dir: Path, state: str, **fields: Any) -> dict[str, Any]:
    if state not in STATUS_STATES:
        raise ValueError(f"不支持的状态: {state}")
    current = load_status(project_dir)
    status = {**current, **fields, "state": state, "updated_at": now_iso()}
    atomic_write_json(status_path(project_dir), status)
    return status


def load_payload(project_dir: Path) -> dict[str, Any]:
    path = workflow_path(project_dir)
    if path.exists():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ProtocolError([f"workflow.json 无法解析: {exc}"]) from exc
        document = payload.get("document", payload)
    else:
        document = default_document()
    document = normalize_document(document)
    return {"schema_version": SCHEMA_VERSION, "document": document, "status": load_status(project_dir)}


def normalize_document(document: Any) -> dict[str, Any]:
    if not isinstance(document, dict):
        raise ProtocolError(["document 必须是对象"])
    nodes = document.get("nodes") if isinstance(document.get("nodes"), list) else []
    edges = document.get("edges") if isinstance(document.get("edges"), list) else []
    start_nodes = [node for node in nodes if isinstance(node, dict) and node.get("type") == "start"]
    if not start_nodes:
        nodes.insert(
            0,
            {"id": "start_0", "type": "start", "meta": {"position": {"x": 120, "y": 220}}, "data": default_node_data("start")},
        )
    elif start_nodes[0].get("id") != "start_0":
        old_id = start_nodes[0].get("id")
        start_nodes[0]["id"] = "start_0"
        for edge in edges:
            if edge.get("sourceNodeID") == old_id:
                edge["sourceNodeID"] = "start_0"
            if edge.get("targetNodeID") == old_id:
                edge["targetNodeID"] = "start_0"
    for node in nodes:
        if not isinstance(node, dict):
            continue
        data = node.get("data") if isinstance(node.get("data"), dict) else {}
        category = data.get("category") or node.get("type")
        if category in {"stage", "condition", "tool", "gate"} and node.get("type") != category:
            node["type"] = category
        if category in {"stage", "condition", "tool", "gate"}:
            defaults = default_node_data(category)
            # 这些字段由简化页面的业务选项自动生成，旧版描述缺失时也应自动补齐。
            generated_fields = {
                "inputSource", "actionType", "outputType", "reviewMode", "errorStrategy", "toolType",
                "inputs", "outputs", "exception", "successCriteria", "failureCriteria",
                "timeoutSeconds", "maxRetries", "requiredArtifacts", "instructionTarget", "allowedActions",
                "prohibitedActions", "completionReceipt",
            }
            for key in generated_fields:
                if key not in data or data.get(key) in (None, ""):
                    data[key] = defaults[key]
            if data.get("reviewMode") != "custom" and not _text(data.get("gate")):
                data["gate"] = defaults["gate"]
            test_fields = ("testScenario", "testInput", "testExecution", "testExpected", "testCleanup")
            # 旧版页面创建的节点会让五项测试字段全部为空，可安全迁移为 Agent 实测模板；
            # 若只清空其中一项，则视为用户明确删除，仍由发布校验拦截。
            if all(not _text(data.get(key)) for key in test_fields):
                for key in test_fields:
                    data[key] = defaults[key]
            else:
                for key in test_fields:
                    if key not in data:
                        data[key] = defaults[key]
            if not _text(data.get("slug")):
                data["slug"] = _safe_slug(str(node.get("id", "node")), "node")
            # 工具任务必须由用户写清楚，不能用空泛的系统文案代替。
            if category != "tool" and not _text(data.get("process")):
                data["process"] = defaults["process"]
            node["data"] = data
        if category == "condition" and not isinstance(data.get("branches"), list):
            data["branches"] = default_node_data("condition")["branches"]
            node["data"] = data
    return {**document, "nodes": nodes, "edges": edges}


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _lines(value: Any) -> list[str]:
    return [line.strip() for line in _text(value).splitlines() if line.strip()]


def _safe_slug(value: str, fallback: str) -> str:
    value = value.strip().lower().replace("_", "-")
    value = re.sub(r"[^a-z0-9-]+", "-", value).strip("-")
    return value or fallback


def validate_document(document: dict[str, Any], strict: bool = False) -> list[str]:
    errors: list[str] = []
    nodes = document.get("nodes", [])
    edges = document.get("edges", [])
    if not isinstance(nodes, list) or not isinstance(edges, list):
        return ["document.nodes 和 document.edges 必须是数组"]

    starts = [node for node in nodes if isinstance(node, dict) and node.get("type") == "start"]
    if len(starts) != 1:
        errors.append("必须且只能有一个开始节点")
        return errors
    start = starts[0]
    start_data = start.get("data") if isinstance(start.get("data"), dict) else {}
    for key, label in (("skillId", "Skill 标识"), ("skillName", "Skill 名称"), ("commandPrefix", "命令前缀"), ("version", "版本"), ("description", "用途描述")):
        if not _text(start_data.get(key)):
            errors.append(f"开始节点缺少{label}")
    if _text(start_data.get("skillId")) and not SKILL_ID_RE.fullmatch(_text(start_data.get("skillId"))):
        errors.append("Skill 标识只能包含小写字母、数字和连字符")
    if _text(start_data.get("commandPrefix")) and not SKILL_ID_RE.fullmatch(_text(start_data.get("commandPrefix"))):
        errors.append("命令前缀只能包含小写字母、数字和连字符")

    ids: set[str] = set()
    enabled_ids: set[str] = {str(start.get("id"))}
    slugs: set[str] = set()
    condition_branches: dict[str, set[str]] = {}
    enabled_non_start = 0
    required_fields = (
        ("title", "名称"), ("slug", "标识"), ("inputs", "输入"), ("process", "处理逻辑"),
        ("outputs", "输出"), ("gate", "门禁"), ("exception", "异常处理"),
        ("successCriteria", "成功判定"), ("failureCriteria", "失败判定"),
        ("requiredArtifacts", "必需产物"), ("instructionTarget", "指令对象"),
        ("allowedActions", "允许动作"), ("prohibitedActions", "禁止事项"),
        ("completionReceipt", "完成回执"),
    )
    test_fields = (("testScenario", "测试场景"), ("testInput", "测试输入"), ("testExecution", "实际执行方法"), ("testExpected", "预期结果"), ("testCleanup", "清理方式"))

    for node in nodes:
        if not isinstance(node, dict):
            errors.append("存在非对象节点")
            continue
        node_id = _text(node.get("id"))
        if not node_id:
            errors.append("存在缺少 id 的节点")
            continue
        if node_id in ids:
            errors.append(f"节点 id 重复: {node_id}")
        ids.add(node_id)
        if node.get("type") == "start":
            continue
        data = node.get("data") if isinstance(node.get("data"), dict) else {}
        if data.get("enabled", True) is False:
            continue
        enabled_non_start += 1
        enabled_ids.add(node_id)
        title = _text(data.get("title")) or node_id
        if strict:
            for key, label in required_fields:
                if not _text(data.get(key)):
                    errors.append(f"节点「{title}」缺少{label}")
        if strict:
            for key, label in test_fields:
                if not _text(data.get(key)):
                    errors.append(f"节点「{title}」缺少{label}，无法满足真实测试门禁")
        slug = _text(data.get("slug"))
        if slug and not SKILL_ID_RE.fullmatch(slug):
            errors.append(f"节点「{title}」标识只能包含小写字母、数字和连字符")
        if slug in slugs:
            errors.append(f"节点标识重复: {slug}")
        slugs.add(slug)
        artifacts = _lines(data.get("requiredArtifacts"))
        if artifacts and any(len(item.split("|")) < 3 for item in artifacts):
            errors.append(f"节点「{title}」必需产物格式应为：路径 | 格式 | 验收标准")
        dependencies = _lines(data.get("externalSkills"))
        if any(len(item.split("|")) < 4 for item in dependencies):
            errors.append(f"节点「{title}」外部 Skill 格式应为：名称 | 检测命令 | 调用方式 | 可执行降级方案")
        if any("手动处理" in item.split("|")[-1] for item in dependencies):
            errors.append(f"节点「{title}」的外部 Skill 降级方案不得仅写“手动处理”")
        if data.get("category") == "condition" or node.get("type") == "condition":
            branches = data.get("branches") if isinstance(data.get("branches"), list) else []
            branch_ids: set[str] = set()
            non_else_count = 0
            else_count = 0
            if strict and len(branches) < 2:
                errors.append(f"条件节点「{title}」至少需要一个条件分支和一个默认分支")
            for branch in branches:
                if not isinstance(branch, dict):
                    errors.append(f"条件节点「{title}」存在无效分支")
                    continue
                branch_id = _text(branch.get("id"))
                is_else = branch.get("isElse") is True or branch_id == "else"
                if not branch_id or branch_id in branch_ids:
                    errors.append(f"条件节点「{title}」存在空或重复的分支 ID")
                branch_ids.add(branch_id)
                if is_else:
                    else_count += 1
                else:
                    non_else_count += 1
                if strict and not _text(branch.get("label")):
                    errors.append(f"条件节点「{title}」存在未命名分支")
                if strict and not is_else and not _text(branch.get("expression")):
                    errors.append(f"条件节点「{title}」的分支「{_text(branch.get('label')) or branch_id}」缺少条件表达式")
                operator = _text(branch.get("operator"))
                if strict and not is_else and operator in {"contains", "equals", "greater", "less"} and not _text(branch.get("value")):
                    errors.append(f"条件节点「{title}」的分支「{_text(branch.get('label')) or branch_id}」请填写判断内容")
            if strict and (non_else_count < 1 or else_count != 1):
                errors.append(f"条件节点「{title}」必须包含至少一个条件分支且只能有一个默认分支")
            condition_branches[node_id] = branch_ids

    if strict and enabled_non_start == 0:
        errors.append("发布前至少需要一个已启用的业务节点")

    outgoing: dict[str, set[str]] = {node_id: set() for node_id in ids}
    incoming: dict[str, set[str]] = {node_id: set() for node_id in ids}
    for edge in edges:
        if not isinstance(edge, dict):
            errors.append("存在非对象连线")
            continue
        source, target = _text(edge.get("sourceNodeID")), _text(edge.get("targetNodeID"))
        if source not in ids or target not in ids:
            errors.append(f"连线引用不存在的节点: {source or '?'} -> {target or '?'}")
            continue
        if source == target:
            errors.append(f"节点不允许自连接: {source}")
        if source in condition_branches:
            port_id = _text(edge.get("sourcePortID"))
            if port_id not in condition_branches[source]:
                errors.append(f"条件节点 {source} 的连线缺少有效分支端口: {port_id or '未指定'}")
        outgoing[source].add(target)
        incoming[target].add(source)

    if strict:
        reachable = {str(start.get("id"))}
        queue = list(reachable)
        while queue:
            current = queue.pop(0)
            for target in outgoing.get(current, set()):
                if target in enabled_ids and target not in reachable:
                    reachable.add(target)
                    queue.append(target)
        unreachable = enabled_ids - reachable
        if unreachable:
            errors.append("存在无法从开始节点到达的已启用节点: " + ", ".join(sorted(unreachable)))
        for node_id in enabled_ids - {str(start.get("id"))}:
            if not incoming.get(node_id):
                errors.append(f"已启用节点缺少上游连线: {node_id}")
        for node_id, branch_ids in condition_branches.items():
            if node_id not in enabled_ids:
                continue
            connected = {
                _text(edge.get("sourcePortID"))
                for edge in edges
                if isinstance(edge, dict) and _text(edge.get("sourceNodeID")) == node_id
            }
            missing = branch_ids - connected
            if missing:
                errors.append(f"条件节点 {node_id} 存在未连接分支: {', '.join(sorted(missing))}")
        visiting: set[str] = set()
        visited: set[str] = set()

        def has_cycle(node_id: str) -> bool:
            if node_id in visiting:
                return True
            if node_id in visited:
                return False
            visiting.add(node_id)
            for target in outgoing.get(node_id, set()):
                if target in enabled_ids and has_cycle(target):
                    return True
            visiting.remove(node_id)
            visited.add(node_id)
            return False

        if any(has_cycle(node_id) for node_id in enabled_ids if node_id not in visited):
            errors.append("已启用节点存在循环依赖；当前可视化打包协议只接受有向无环流程")
    return errors


def _node_maps(document: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], dict[str, list[str]], dict[str, list[str]]]:
    nodes = {str(node["id"]): node for node in document.get("nodes", []) if isinstance(node, dict) and node.get("id")}
    upstream = {node_id: [] for node_id in nodes}
    downstream = {node_id: [] for node_id in nodes}
    for edge in document.get("edges", []):
        source, target = str(edge.get("sourceNodeID", "")), str(edge.get("targetNodeID", ""))
        if source in nodes and target in nodes:
            downstream[source].append(target)
            upstream[target].append(source)
    return nodes, upstream, downstream


def _markdown_list(value: Any, empty: str = "无") -> str:
    lines = _lines(value)
    return "\n".join(f"- {line}" for line in lines) if lines else f"- {empty}"


def _table_escape(value: Any) -> str:
    return _text(value).replace("|", "\\|").replace("\n", "<br>") or "—"


def render_project(document: dict[str, Any], revision: int, state: str) -> str:
    nodes, _, _ = _node_maps(document)
    start = next(node for node in nodes.values() if node.get("type") == "start")
    data = start["data"]
    rows = []
    for node in nodes.values():
        if node.get("type") == "start":
            continue
        item = node.get("data", {})
        rows.append(f"| {_table_escape(item.get('slug'))} | {_table_escape(item.get('title'))} | {_table_escape(item.get('category'))} | {'是' if item.get('enabled', True) else '否'} |")
    return f"""# {data.get('skillName')} — 可视化编排项目

> 由 FlowGram Studio 保存。协议版本: {SCHEMA_VERSION} | 修订: {revision} | 状态: `{state}`

## 基本信息

| 项目 | 内容 |
|------|------|
| Skill 标识 | `{data.get('skillId')}` |
| Skill 名称 | {data.get('skillName')} |
| 命令前缀 | `/{data.get('commandPrefix')}-*` |
| 版本 | {data.get('version')} |
| 用途描述 | {_table_escape(data.get('description'))} |

## 流程节点

| 标识 | 名称 | 类型 | 启用 |
|------|------|------|:---:|
{chr(10).join(rows) if rows else '| — | — | — | — |'}

## 信息来源

- 权威编排数据: `.mate/orchestration/workflow.json`
- 页面保存时间: {now_iso()}
- 所有字段均由可视化编排器落盘，打包时不得静默丢弃。
"""


def render_flow(
    node: dict[str, Any],
    upstream: list[str],
    downstream: list[str],
    branch_targets: dict[str, list[str]],
) -> str:
    data = node.get("data", {})
    node_id = node.get("id")
    artifacts = []
    for line in _lines(data.get("requiredArtifacts")):
        parts = [part.strip() for part in line.split("|", 2)]
        if len(parts) == 3:
            artifacts.append(f"| {parts[0]} | {parts[1]} | {parts[2]} |")
    dependencies = []
    for line in _lines(data.get("externalSkills")):
        parts = [part.strip() for part in line.split("|", 3)]
        if len(parts) == 4:
            dependencies.append(f"| {parts[0]} | `{parts[1]}` | {parts[2]} | {parts[3]} |")
    branch_rows = []
    for branch in data.get("branches", []):
        if not isinstance(branch, dict):
            continue
        branch_id = _text(branch.get("id"))
        branch_rows.append(
            f"| {_table_escape(branch.get('label'))} | `{branch_id}` | {_table_escape(branch.get('expression'))} | "
            f"{', '.join(branch_targets.get(branch_id, [])) or '未连接'} |"
        )
    branch_section = ""
    if branch_rows:
        branch_section = f"""
## 条件分支

| 分支 | 端口 ID | 条件表达式 | 后继节点 |
|------|---------|------------|----------|
{chr(10).join(branch_rows)}
"""
    return f"""# {data.get('title')} — 流程节点

> 节点 ID: `{node_id}` | 标识: `{data.get('slug')}` | 类型: `{data.get('category')}` | 启用: `{str(data.get('enabled', True)).lower()}`

## 依赖关系

- 前置节点: {', '.join(upstream) or 'start_0'}
- 后续节点: {', '.join(downstream) or '无'}
- 只有全部前置节点为 `passed` 或经用户确认 `skipped` 后才能执行。

## 输入

{_markdown_list(data.get('inputs'))}

## 处理逻辑

{_text(data.get('process')) or '待配置'}

## 输出

{_markdown_list(data.get('outputs'))}
{branch_section}

## 门禁与异常

- 门禁: {_text(data.get('gate')) or '待配置'}
- 异常处理: {_text(data.get('exception')) or '待配置'}

## 节点状态机

- 状态: `pending / running / waiting_user / retrying / passed / failed / skipped / rolled_back`
- 成功判定: {_text(data.get('successCriteria')) or '待配置'}
- 失败判定: {_text(data.get('failureCriteria')) or '待配置'}
- 超时: {data.get('timeoutSeconds', 300)} 秒
- 最大重试: {data.get('maxRetries', 2)} 次

## 步骤产物清单

| 路径 | 格式 | 验收标准 |
|------|------|----------|
{chr(10).join(artifacts) if artifacts else '| — | — | 未配置 |'}

## 外部 Skill

| 名称 | 检测命令 | 调用方式 | 可执行降级方案 |
|------|----------|----------|----------------|
{chr(10).join(dependencies) if dependencies else '| 无 | — | — | — |'}

## 指令输出契约

| 项目 | 内容 |
|------|------|
| 指令对象 | {_table_escape(data.get('instructionTarget'))} |
| 允许动作 | {_table_escape(data.get('allowedActions'))} |
| 禁止事项 | {_table_escape(data.get('prohibitedActions'))} |
| 完成回执 | {_table_escape(data.get('completionReceipt'))} |

## 发行前真实测试

| 项目 | 内容 |
|------|------|
| 测试场景 | {_table_escape(data.get('testScenario'))} |
| 测试输入 | {_table_escape(data.get('testInput'))} |
| 实际执行方法 | {_table_escape(data.get('testExecution'))} |
| 预期结果 | {_table_escape(data.get('testExpected'))} |
| 清理方式 | {_table_escape(data.get('testCleanup'))} |
"""


def render_rules(document: dict[str, Any]) -> str:
    start = next(node for node in document["nodes"] if node.get("type") == "start")
    rules = _lines(start.get("data", {}).get("globalRules"))
    body = "\n".join(f"{index}. {rule}" for index, rule in enumerate(rules, 1)) or "1. 暂无自定义规则"
    return f"""# 执行规则

> 来源: FlowGram Studio 开始节点 | 最后更新: {now_iso()}

{body}

## 固定约束

- 节点必须按状态机流转，下游只能消费已通过门禁的上游输出。
- 外部 Skill 不可用时执行已登记的具体降级方案。
- 必需产物缺失、测试无证据或质量门禁未通过时不得打包。
"""


def render_state(document: dict[str, Any], revision: int, state: str, publish_id: str | None = None) -> str:
    nodes, upstream, _ = _node_maps(document)
    rows = []
    for node_id, node in nodes.items():
        data = node.get("data", {})
        rows.append(f"| `{node_id}` | {_table_escape(data.get('title'))} | {', '.join(upstream[node_id]) or '—'} | {'pending' if node.get('type') != 'start' else 'passed'} |")
    return f"""# 可视化编排状态

> created_at: {now_iso()}  
> updated_at: {now_iso()}  
> phase: visual-orchestration  
> version: {next(node for node in nodes.values() if node.get('type') == 'start').get('data', {}).get('version', '0.1.0')}  
> revision: {revision}  
> publish_state: {state}  
> publish_id: {publish_id or '—'}

## 节点状态

| 节点 ID | 名称 | 前置节点 | 状态 |
|---------|------|----------|------|
{chr(10).join(rows)}

## checklist

- [{'x' if state in {'published', 'building', 'packaged'} else ' '}] 描述文件已发布
- [{'x' if state == 'packaged' else ' '}] Skill 已通过校验并生成 zip
"""


def render_test_plan(document: dict[str, Any]) -> str:
    rows = []
    for node in document.get("nodes", []):
        if node.get("type") == "start" or node.get("data", {}).get("enabled", True) is False:
            continue
        data = node.get("data", {})
        rows.append(
            f"| `{node.get('id')}` | {_table_escape(data.get('testScenario'))} | {_table_escape(data.get('testInput'))} | "
            f"{_table_escape(data.get('testExecution'))} | {_table_escape(data.get('testExpected'))} | {_table_escape(data.get('testCleanup'))} |"
        )
    return f"""# 可视化编排真实测试计划

> 发布后由 Agent 实际执行。纯静态检查、mock 或 Agent 自评不得计为通过。

| 节点 ID | 场景 | 输入 | 实际执行方法 | 预期结果 | 清理 |
|---------|------|------|--------------|----------|------|
{chr(10).join(rows) if rows else '| — | — | — | — | — | — |'}

结果同时写入 `.mate/tests/results.json`，每个节点必须包含 `executed: true`、`status: passed`、证据路径和证据 SHA-256。
"""


def write_description_files(project_dir: Path, document: dict[str, Any], revision: int, state: str, publish_id: str | None = None) -> list[str]:
    mate = project_dir.resolve() / ".mate"
    nodes, upstream, downstream = _node_maps(document)
    branch_targets: dict[str, dict[str, list[str]]] = {node_id: {} for node_id in nodes}
    for edge in document.get("edges", []):
        if not isinstance(edge, dict):
            continue
        source = _text(edge.get("sourceNodeID"))
        port = _text(edge.get("sourcePortID"))
        target = _text(edge.get("targetNodeID"))
        if source in branch_targets and port:
            branch_targets[source].setdefault(port, []).append(target)
    outputs: dict[Path, str] = {
        mate / "PROJECT.md": render_project(document, revision, state),
        mate / "STATE.md": render_state(document, revision, state, publish_id),
        mate / "RULES.md": render_rules(document),
        mate / "tests" / "test-plan.md": render_test_plan(document),
    }
    for node_id, node in nodes.items():
        if node.get("type") == "start":
            continue
        slug = _safe_slug(_text(node.get("data", {}).get("slug")), _safe_slug(node_id, "node"))
        outputs[mate / "flows" / f"{slug}.md"] = render_flow(
            node, upstream[node_id], downstream[node_id], branch_targets[node_id]
        )
        if _text(node.get("data", {}).get("gate")):
            outputs[mate / "gates" / f"{slug}.md"] = f"# {node.get('data', {}).get('title')} — 质量门禁\n\n{_text(node.get('data', {}).get('gate'))}\n"

    dependency_records: dict[str, tuple[str, str, str, str, str]] = {}
    for node in nodes.values():
        for line in _lines(node.get("data", {}).get("externalSkills")):
            parts = [part.strip() for part in line.split("|", 3)]
            if len(parts) == 4:
                dependency_records.setdefault(parts[0], (*parts, _text(node.get("data", {}).get("title"))))
    for index, (name, record) in enumerate(dependency_records.items(), 1):
        dep_name, detect, invocation, fallback, node_title = record
        slug = _safe_slug(dep_name, f"dependency-{index}")
        outputs[mate / "skills" / f"{slug}.md"] = f"""# {dep_name} — 外部 Skill 集成

| 项目 | 内容 |
|------|------|
| 调用节点 | {node_title} |
| 检测命令 | `{detect}` |
| 调用方式 | {invocation} |
| 可执行降级方案 | {fallback} |
"""

    for path, content in outputs.items():
        atomic_write_text(path, content)
    return [str(path.relative_to(project_dir.resolve())) for path in sorted(outputs)]


def persist_workflow(project_dir: Path, payload: dict[str, Any], publish: bool = False) -> tuple[dict[str, Any], list[str]]:
    project_dir = project_dir.resolve()
    project_dir.mkdir(parents=True, exist_ok=True)
    document = normalize_document(payload.get("document", payload))
    errors = validate_document(document, strict=publish)
    if errors:
        raise ProtocolError(errors)
    current = load_status(project_dir)
    revision = int(current.get("revision", 0)) + 1
    state = "published" if publish else "draft"
    publish_id = str(uuid.uuid4()) if publish else None
    canonical = {"schema_version": SCHEMA_VERSION, "document": document}
    atomic_write_json(workflow_path(project_dir), canonical)
    files = write_description_files(project_dir, document, revision, state, publish_id)
    fields: dict[str, Any] = {
        "revision": revision,
        "description_files": files,
        "error": None,
        "build_id": None,
        "zip_path": None,
        "zip_sha256": None,
        "release_dir": None,
        "validation": None,
    }
    if publish_id:
        fields.update({"publish_id": publish_id, "published_at": now_iso()})
    else:
        fields.update({"publish_id": None, "published_at": None})
    status = update_status(project_dir, state, **fields)
    # STATE.md 要反映最终 status.json 的同一 revision/publish_id。
    atomic_write_text(project_dir / ".mate" / "STATE.md", render_state(document, revision, state, publish_id))
    return status, files


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()
