#!/usr/bin/env python3
"""把已发布且通过真实测试的 FlowGram 描述打包为可用 Skill zip。"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import uuid
import zipfile
from pathlib import Path
from typing import Any

from flowgram_protocol import (
    ProtocolError,
    atomic_write_json,
    atomic_write_text,
    load_payload,
    load_status,
    now_iso,
    render_state,
    sha256_file,
    update_status,
    validate_document,
)


class BuildBlocked(RuntimeError):
    """需要用户或 Agent 补齐输入/测试证据。"""


def text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def lines(value: Any) -> list[str]:
    return [item.strip() for item in text(value).splitlines() if item.strip()]


def yaml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def require_test_results(project_dir: Path, document: dict[str, Any], status: dict[str, Any]) -> dict[str, Any]:
    path = project_dir / ".mate" / "tests" / "results.json"
    if not path.is_file():
        raise BuildBlocked("缺少 .mate/tests/results.json；Agent 必须按 test-plan.md 实际执行全部启用节点测试")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BuildBlocked(f"测试结果 JSON 无法解析: {exc}") from exc
    if payload.get("publish_id") != status.get("publish_id"):
        raise BuildBlocked("测试结果 publish_id 与当前发布事件不一致，必须重测")
    if int(payload.get("revision", -1)) != int(status.get("revision", 0)):
        raise BuildBlocked("测试结果 revision 与当前发布修订不一致，必须重测")
    indexed = {str(item.get("node_id")): item for item in payload.get("results", []) if isinstance(item, dict)}
    errors: list[str] = []
    for node in document.get("nodes", []):
        if node.get("type") == "start" or node.get("data", {}).get("enabled", True) is False:
            continue
        node_id = str(node.get("id"))
        result = indexed.get(node_id)
        if not result:
            errors.append(f"节点 {node_id} 缺少测试结果")
            continue
        if result.get("executed") is not True or result.get("status") != "passed":
            errors.append(f"节点 {node_id} 未实际执行或未通过")
        evidence = result.get("evidence") if isinstance(result.get("evidence"), dict) else {}
        relative = text(evidence.get("path"))
        expected_hash = text(evidence.get("sha256"))
        if not relative or not expected_hash:
            errors.append(f"节点 {node_id} 缺少证据路径或 SHA-256")
            continue
        evidence_path = (project_dir / relative).resolve()
        try:
            evidence_path.relative_to(project_dir.resolve())
        except ValueError:
            errors.append(f"节点 {node_id} 的证据路径越出项目目录")
            continue
        if not evidence_path.is_file():
            errors.append(f"节点 {node_id} 的证据文件不存在: {relative}")
        elif sha256_file(evidence_path) != expected_hash:
            errors.append(f"节点 {node_id} 的证据 SHA-256 不匹配")
        if result.get("cleanup") not in {"passed", "not_required"}:
            errors.append(f"节点 {node_id} 未完成测试数据清理")
    if errors:
        raise BuildBlocked("；".join(errors))
    return payload


def render_skill(document: dict[str, Any]) -> str:
    start = next(node for node in document["nodes"] if node.get("type") == "start")
    data = start["data"]
    enabled = [node for node in document["nodes"] if node.get("type") != "start" and node.get("data", {}).get("enabled", True)]
    routes = "\n".join(
        f"- `{node['data']['slug']}`：{node['data']['title']}；执行前读取 [workflows/{node['data']['slug']}.md](workflows/{node['data']['slug']}.md)。"
        for node in enabled
    )
    rules = "\n".join(f"- {rule}" for rule in lines(data.get("globalRules")))
    return f"""---
name: {data['skillId']}
description: {yaml_string(data['description'])}
metadata:
  version: {yaml_string(str(data['version']))}
  generated_by: mate-skill-flowgram
---

# {data['skillName']}

{data['description']}

## 执行协议

1. 先读取 [references/workflow-map.md](references/workflow-map.md)，根据上游依赖选择可执行节点。
2. 执行节点前确认全部前置节点为 `passed`，或存在用户确认的 `skipped` 及影响记录。
3. 按节点文件核对输入、外部 Skill、产物清单、指令契约、成功判定和质量门禁。
4. 失败时仅按已登记重试与降级路径处理；达到上限后进入 `waiting_user` 或 `failed`。
5. 每次状态变化和产物路径都写入调用方项目的 `.mate/STATE.md`。

## 节点路由

{routes or '- 暂无启用节点。'}

## 全局规则

{rules or '- 遵守各节点工作流中的约束。'}
"""


def render_workflow(
    node: dict[str, Any],
    upstream: list[str],
    downstream: list[str],
    branch_targets: dict[str, list[str]],
) -> str:
    data = node["data"]
    artifacts = []
    for item in lines(data.get("requiredArtifacts")):
        parts = [part.strip() for part in item.split("|", 2)]
        if len(parts) == 3:
            artifacts.append(f"| {parts[0]} | {parts[1]} | {parts[2]} |")
    dependencies = []
    for item in lines(data.get("externalSkills")):
        parts = [part.strip() for part in item.split("|", 3)]
        if len(parts) == 4:
            dependencies.append(f"| {parts[0]} | `{parts[1]}` | {parts[2]} | {parts[3]} |")
    branch_rows = []
    for branch in data.get("branches", []):
        if not isinstance(branch, dict):
            continue
        branch_id = text(branch.get("id"))
        branch_rows.append(
            f"| {text(branch.get('label'))} | `{branch_id}` | {text(branch.get('expression'))} | "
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
    return f"""# {data['title']}

## 节点控制

- 节点 ID: `{node['id']}`
- 前置节点: {', '.join(upstream) or 'start_0'}
- 后续节点: {', '.join(downstream) or '无'}
- 成功判定: {data['successCriteria']}
- 失败判定: {data['failureCriteria']}
- 超时: {data.get('timeoutSeconds', 300)} 秒
- 最大重试: {data.get('maxRetries', 2)} 次

## 输入

{chr(10).join(f'- {item}' for item in lines(data['inputs']))}

## 处理逻辑

{data['process']}

## 输出

{chr(10).join(f'- {item}' for item in lines(data['outputs']))}
{branch_section}

## 质量门禁与异常

- 门禁: {data['gate']}
- 异常处理: {data['exception']}

## 必需产物

| 路径 | 格式 | 验收标准 |
|------|------|----------|
{chr(10).join(artifacts)}

## 外部 Skill

| 名称 | 检测命令 | 调用方式 | 可执行降级方案 |
|------|----------|----------|----------------|
{chr(10).join(dependencies) if dependencies else '| 无 | — | — | — |'}

## 指令输出契约

| 项目 | 内容 |
|------|------|
| 对象 | {data['instructionTarget']} |
| 允许动作 | {data['allowedActions'].replace(chr(10), '<br>')} |
| 禁止事项 | {data['prohibitedActions'].replace(chr(10), '<br>')} |
| 完成回执 | {data['completionReceipt'].replace(chr(10), '<br>')} |
"""


def build_skill_tree(stage_root: Path, document: dict[str, Any]) -> Path:
    start = next(node for node in document["nodes"] if node.get("type") == "start")
    data = start["data"]
    skill_root = stage_root / data["skillId"]
    skill_root.mkdir(parents=True, exist_ok=False)
    atomic_write_text(skill_root / "SKILL.md", render_skill(document))
    atomic_write_text(
        skill_root / "agents" / "openai.yaml",
        f"interface:\n  display_name: {yaml_string(data['skillName'])}\n  short_description: {yaml_string(data['description'][:100])}\n  default_prompt: {yaml_string('请按工作流执行 ' + data['skillName'])}\n",
    )
    nodes = {str(node["id"]): node for node in document["nodes"]}
    upstream = {node_id: [] for node_id in nodes}
    downstream = {node_id: [] for node_id in nodes}
    branch_targets: dict[str, dict[str, list[str]]] = {node_id: {} for node_id in nodes}
    for edge in document.get("edges", []):
        source, target = str(edge.get("sourceNodeID")), str(edge.get("targetNodeID"))
        if source in nodes and target in nodes:
            upstream[target].append(source)
            downstream[source].append(target)
            port = text(edge.get("sourcePortID"))
            if port:
                branch_targets[source].setdefault(port, []).append(target)
    map_rows = []
    for node_id, node in nodes.items():
        if node.get("type") == "start" or node.get("data", {}).get("enabled", True) is False:
            continue
        item = node["data"]
        slug = item["slug"]
        atomic_write_text(
            skill_root / "workflows" / f"{slug}.md",
            render_workflow(node, upstream[node_id], downstream[node_id], branch_targets[node_id]),
        )
        command_name = f"{data['commandPrefix']}-{slug}"
        atomic_write_text(
            skill_root / "commands" / data["commandPrefix"] / f"{slug}.md",
            f"---\nname: {command_name}\ndescription: {yaml_string(item['description'] or item['title'])}\nargument-hint: \"\"\n---\n\n# /{command_name}\n\n读取 `workflows/{slug}.md` 并端到端执行；不得跳过前置状态、产物或质量门禁。\n",
        )
        map_rows.append(f"| `{node_id}` | {item['title']} | {', '.join(upstream[node_id]) or 'start_0'} | `workflows/{slug}.md` |")
    atomic_write_text(
        skill_root / "references" / "workflow-map.md",
        "# 工作流依赖图\n\n| 节点 ID | 名称 | 前置节点 | 规格 |\n|---------|------|----------|------|\n" + "\n".join(map_rows) + "\n",
    )
    return skill_root


def find_validator(explicit: Path | None) -> Path:
    candidates = []
    if explicit:
        candidates.append(explicit)
    configured = os.environ.get("MATE_SKILL_CREATOR_VALIDATOR")
    if configured:
        candidates.append(Path(configured))
    candidates.extend(
        [
            Path.home() / ".codex" / "skills" / ".system" / "skill-creator" / "scripts" / "quick_validate.py",
            Path.home() / ".agents" / "skills" / "skill-creator" / "scripts" / "quick_validate.py",
        ]
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    raise BuildBlocked("找不到 skill-creator/scripts/quick_validate.py；请由 Agent 传入 --validator 路径")


def validate_skill(skill_root: Path, validator: Path) -> str:
    result = subprocess.run([sys.executable, str(validator), str(skill_root)], text=True, capture_output=True, timeout=60, check=False)
    output = (result.stdout + result.stderr).strip()
    if result.returncode != 0:
        raise RuntimeError(f"skill-creator 校验失败: {output}")
    return output


def create_zip(skill_root: Path, zip_path: Path) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(skill_root.rglob("*")):
            if path.is_file():
                archive.write(path, Path(skill_root.name) / path.relative_to(skill_root))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="从 FlowGram 发布事件生成 Skill zip")
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--validator", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    project_dir = args.project.resolve()
    try:
        payload = load_payload(project_dir)
        document, status = payload["document"], payload["status"]
        errors = validate_document(document, strict=True)
        if errors:
            raise ProtocolError(errors)
        if status.get("state") != "published" or not status.get("publish_id"):
            raise BuildBlocked("当前状态不是 published；必须先在页面点击发布")
        test_results = require_test_results(project_dir, document, status)
        validator = find_validator(args.validator)
        build_id = str(uuid.uuid4())
        update_status(project_dir, "building", build_id=build_id, build_started_at=now_iso())
        start = next(node for node in document["nodes"] if node.get("type") == "start")
        data = start["data"]
        exports = project_dir / "exports"
        stage_root = exports / f".staging-{data['version']}-{status['publish_id'][:8]}"
        if stage_root.exists():
            raise RuntimeError(f"暂存目录已存在，为避免覆盖已停止: {stage_root}")
        skill_root = build_skill_tree(stage_root, document)
        validation_output = validate_skill(skill_root, validator)
        release_name = f"{data['skillId']}-{data['version']}-r{status['revision']}"
        release_dir = exports / release_name
        zip_path = exports / f"{release_name}.skill.zip"
        if release_dir.exists() or zip_path.exists():
            raise RuntimeError(f"发行目标已存在，为避免覆盖已停止: {release_name}")
        shutil.copytree(skill_root, release_dir)
        create_zip(release_dir, zip_path)
        zip_hash = sha256_file(zip_path)
        manifest = {
            "schema_version": "1.0",
            "skill_id": data["skillId"],
            "skill_version": data["version"],
            "revision": status["revision"],
            "publish_id": status["publish_id"],
            "built_at": now_iso(),
            "skill_creator_validator": str(validator),
            "validation_output": validation_output,
            "test_results": str((project_dir / ".mate" / "tests" / "results.json").relative_to(project_dir)),
            "zip_path": str(zip_path.relative_to(project_dir)),
            "zip_sha256": zip_hash,
        }
        atomic_write_json(project_dir / ".mate" / "orchestration" / "package-manifest.json", manifest)
        final_status = update_status(
            project_dir,
            "packaged",
            build_id=build_id,
            packaged_at=now_iso(),
            release_dir=str(release_dir.relative_to(project_dir)),
            zip_path=str(zip_path.relative_to(project_dir)),
            zip_sha256=zip_hash,
            validation="passed",
            tested_nodes=len(test_results.get("results", [])),
        )
        atomic_write_text(
            project_dir / ".mate" / "STATE.md",
            render_state(document, int(final_status["revision"]), "packaged", final_status.get("publish_id"))
            + f"\n## 打包结果\n\n- Skill 目录: `{final_status['release_dir']}`\n- Zip: `{final_status['zip_path']}`\n- SHA-256: `{zip_hash}`\n",
        )
        print(json.dumps({"event": "packaged", "status": final_status, "manifest": manifest}, ensure_ascii=False), flush=True)
        return 0
    except BuildBlocked as exc:
        status = update_status(project_dir, "waiting_user", error=str(exc))
        print(json.dumps({"event": "waiting_user", "status": status, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 4
    except (ProtocolError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        message = "；".join(exc.errors) if isinstance(exc, ProtocolError) else str(exc)
        status = update_status(project_dir, "failed", error=message)
        print(json.dumps({"event": "failed", "status": status, "error": message}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
