#!/usr/bin/env python3
"""Parse and validate mate-skill Excel specifications using only stdlib."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET


SCHEMA_VERSION = "mate-skill-excel/v1"
SIMPLE_SCHEMA_VERSION = "mate-skill-excel/simple-v1"
HEADER_ROW = 5
DATA_START_ROW = 6

SIMPLE_REQUIRED_SHEETS = [
    "00_填写说明",
    "01_基本信息",
    "02_业务步骤",
    "03_测试样例",
    "04_规则与偏好",
]

SIMPLE_REQUIRED_HEADERS = {
    "01_基本信息": [
        "field_key",
        "field_name",
        "value",
        "required",
        "guidance",
    ],
    "02_业务步骤": [
        "step_order",
        "step_name",
        "action",
        "input_description",
        "tool_preference",
        "output_description",
        "success_criteria",
        "failure_handling",
    ],
    "03_测试样例": [
        "step_order",
        "step_name",
        "sample_input",
        "expected_result",
        "input_provider",
        "high_impact",
        "notes",
    ],
    "04_规则与偏好": [
        "item_type",
        "content",
        "applies_to",
        "priority",
        "notes",
    ],
}

REQUIRED_SHEETS = [
    "00_填写说明",
    "01_项目",
    "02_工作流",
    "03_步骤",
    "04_输入",
    "05_逻辑与分支",
    "06_输出与IO",
    "07_工具与Skill",
    "08_工具调用",
    "08_工具参数",
    "09_降级与异常",
    "10_规则",
    "11_门禁",
    "12_产物清单",
    "13_指令契约",
    "14_命令",
    "15_测试用例",
    "16_全局配置",
    "17_待确认",
    "18_风险与决策",
    "99_字段映射",
    "枚举",
]

REQUIRED_HEADERS = {
    "01_项目": [
        "field_key",
        "field_name",
        "value",
        "value_type",
        "required",
        "description",
        "example",
    ],
    "02_工作流": [
        "workflow_id",
        "name",
        "overview",
        "command_ref",
        "preconditions",
        "trigger",
        "done_state",
        "frequency",
        "workflow_type",
        "core_sequence",
        "iteration_condition",
        "loop_exit_condition",
        "version",
        "enabled",
    ],
    "03_步骤": [
        "workflow_id",
        "stage_order",
        "stage_id",
        "stage_name",
        "stage_goal",
        "step_order",
        "step_id",
        "step_name",
        "actor",
        "stage_type",
        "condition",
        "action",
        "command_or_prompt",
        "entry_condition",
        "upstream_step_ids",
        "upstream_status_required",
        "success_criteria",
        "failure_criteria",
        "downstream_release_condition",
        "timeout_seconds",
        "max_retries",
        "backoff",
        "retry_before_action",
        "retry_exhausted_action",
        "quality_threshold",
        "blocking_gate_id",
        "status_record_path",
        "expected_duration",
        "enabled",
        "notes",
    ],
    "04_输入": [
        "step_id",
        "input_id",
        "input_name",
        "source_type",
        "source_stage_or_tool",
        "source_path",
        "field_or_parameter",
        "data_type",
        "format",
        "required",
        "default_value",
        "validation",
        "missing_behavior",
        "sensitive",
        "example",
        "source_traceability",
    ],
    "05_逻辑与分支": [
        "step_id",
        "logic_id",
        "logic_type",
        "logic_order",
        "condition",
        "operation",
        "path_true",
        "path_false",
        "decision_basis",
        "display_to_user",
        "user_options",
        "timeout_action",
        "conversion_logic",
        "notes",
    ],
    "06_输出与IO": [
        "io_id",
        "producer_step_id",
        "output_id",
        "output_name",
        "format",
        "data_type",
        "target_path",
        "consumer_step_id",
        "consumer_input_id",
        "downstream_usage",
        "match_status",
        "conversion_logic",
        "consistency_requirement",
        "required",
        "acceptance",
    ],
    "07_工具与Skill": [
        "tool_id",
        "name",
        "type",
        "boundary",
        "source_repo",
        "repo_path",
        "skill_md_path",
        "entry",
        "dependencies",
        "min_version",
        "current_skill_md_exists",
        "current_entry_exists",
        "current_deps_installed",
        "current_callable",
        "current_status",
        "detect_cmd",
        "detect_expected",
        "install_strategy",
        "install_cmd",
        "install_steps",
        "verify_cmd",
        "needs_config",
        "config_guide",
        "install_time",
        "auto_install",
        "install_confirmation",
        "security_impact",
        "default_timeout_seconds",
        "runtime_failure_strategy",
        "unavailable_fallback_id",
        "risk_summary",
        "enabled",
    ],
    "08_工具调用": [
        "call_id",
        "tool_id",
        "step_id",
        "scene",
        "step_order",
        "timing",
        "frequency",
        "mode",
        "condition",
        "call_command",
        "input_summary",
        "output_summary",
        "input_example",
        "output_example",
        "timeout_seconds",
        "enabled",
    ],
    "08_工具参数": [
        "tool_id",
        "direction",
        "param_name",
        "data_type",
        "required",
        "default_value",
        "description",
        "source_or_downstream",
        "example",
    ],
    "09_降级与异常": [
        "record_id",
        "scope_type",
        "scope_id",
        "category",
        "scenario",
        "detect_condition",
        "retryable",
        "max_retries",
        "backoff",
        "pre_retry_action",
        "handling_strategy",
        "recovery_method",
        "fallback_level",
        "fallback_action",
        "validation_method",
        "user_confirmation",
        "output_impact",
        "downstream_impact",
        "rollback_scope",
        "rollback_steps",
        "rollback_verify",
        "priority",
    ],
    "10_规则": [
        "rule_id",
        "name",
        "enabled",
        "source",
        "priority",
        "tags",
        "applicable_steps",
        "description",
        "trigger",
        "behavior",
        "example",
        "exceptions",
        "violation_action",
        "conflicts_with",
        "resolution",
    ],
    "11_门禁": [
        "gate_id",
        "step_id",
        "location",
        "check_dimension",
        "check_content",
        "check_method",
        "pass_standard",
        "threshold",
        "weight",
        "blocking",
        "user_options",
        "fail_action",
        "auto_fix",
        "max_fix_rounds",
        "confirmation_prompt",
        "timeout_action",
    ],
    "12_产物清单": [
        "artifact_id",
        "step_id",
        "name",
        "required",
        "path",
        "format",
        "acceptance",
        "missing_action",
        "consumer",
        "versioned",
        "retention",
        "sample",
    ],
    "13_指令契约": [
        "instruction_id",
        "step_id",
        "target",
        "allowed_action",
        "required_inputs",
        "execution_boundary",
        "expected_output",
        "output_path",
        "acceptance",
        "forbidden",
        "completion_ack",
        "security_notes",
    ],
    "14_命令": [
        "command_name",
        "cn_name",
        "description",
        "args",
        "workflow_id",
        "purpose",
        "position",
        "preconditions",
        "outputs",
        "blocking",
        "enabled",
    ],
    "15_测试用例": [
        "test_id",
        "step_id",
        "scenario",
        "test_type",
        "preconditions",
        "input_source",
        "input_data_or_request",
        "execution_method",
        "expected_output",
        "assertions",
        "evidence_required",
        "cleanup",
        "destructive",
        "approval_required",
        "timeout_seconds",
        "retry_limit",
        "enabled",
    ],
    "16_全局配置": [
        "config_key",
        "value",
        "value_type",
        "required",
        "scope",
        "description",
    ],
    "17_待确认": [
        "item_id",
        "priority",
        "question",
        "impact",
        "resolution_method",
        "status",
        "owner",
    ],
    "18_风险与决策": [
        "record_id",
        "record_type",
        "scope_type",
        "scope_id",
        "title",
        "probability",
        "impact",
        "mitigation",
        "decision_reason",
        "effective_date",
        "version",
        "owner",
        "source_ref",
        "change_type",
        "notes",
    ],
    "99_字段映射": [
        "mapping_id",
        "excel_sheet",
        "excel_fields",
        "target_file",
        "target_section",
        "coverage",
        "notes",
    ],
    "枚举": ["enum_name", "enum_value", "description"],
}

PROJECT_REQUIRED_KEYS = {
    "schema_version",
    "project_name",
    "skill_name",
    "skill_prefix",
    "target_users",
    "core_scenario",
    "description",
    "trigger",
    "done_state",
    "language",
    "target_hosts",
    "export_dir",
    "install_target",
    "test_environment",
    "test_data_policy",
    "sensitive_data_policy",
}

ROW_REQUIRED_FIELDS = {
    "02_工作流": [
        "workflow_id",
        "name",
        "overview",
        "trigger",
        "done_state",
        "core_sequence",
        "version",
        "enabled",
    ],
    "03_步骤": [
        "workflow_id",
        "stage_order",
        "stage_id",
        "stage_name",
        "step_order",
        "step_id",
        "step_name",
        "actor",
        "action",
        "entry_condition",
        "upstream_status_required",
        "success_criteria",
        "failure_criteria",
        "downstream_release_condition",
        "timeout_seconds",
        "max_retries",
        "retry_exhausted_action",
        "quality_threshold",
        "status_record_path",
        "enabled",
    ],
    "04_输入": [
        "step_id",
        "input_id",
        "input_name",
        "source_type",
        "data_type",
        "format",
        "required",
        "validation",
        "missing_behavior",
    ],
    "05_逻辑与分支": [
        "step_id",
        "logic_id",
        "logic_type",
        "logic_order",
        "operation",
    ],
    "06_输出与IO": [
        "io_id",
        "producer_step_id",
        "output_id",
        "output_name",
        "format",
        "target_path",
        "consumer_step_id",
        "downstream_usage",
        "match_status",
        "required",
        "acceptance",
    ],
    "07_工具与Skill": [
        "tool_id",
        "name",
        "type",
        "boundary",
        "detect_cmd",
        "detect_expected",
        "install_strategy",
        "verify_cmd",
        "security_impact",
        "runtime_failure_strategy",
        "unavailable_fallback_id",
        "enabled",
    ],
    "08_工具调用": [
        "call_id",
        "tool_id",
        "step_id",
        "scene",
        "step_order",
        "timing",
        "frequency",
        "mode",
        "condition",
        "call_command",
        "input_summary",
        "output_summary",
        "timeout_seconds",
        "enabled",
    ],
    "08_工具参数": [
        "tool_id",
        "direction",
        "param_name",
        "data_type",
        "required",
        "description",
    ],
    "09_降级与异常": [
        "record_id",
        "scope_type",
        "scope_id",
        "category",
        "scenario",
        "detect_condition",
        "handling_strategy",
        "recovery_method",
        "validation_method",
        "priority",
    ],
    "10_规则": [
        "rule_id",
        "name",
        "enabled",
        "source",
        "priority",
        "description",
        "trigger",
        "behavior",
        "violation_action",
    ],
    "11_门禁": [
        "gate_id",
        "step_id",
        "check_dimension",
        "check_content",
        "check_method",
        "pass_standard",
        "blocking",
        "fail_action",
    ],
    "12_产物清单": [
        "artifact_id",
        "step_id",
        "name",
        "required",
        "path",
        "format",
        "acceptance",
        "missing_action",
    ],
    "13_指令契约": [
        "instruction_id",
        "step_id",
        "target",
        "allowed_action",
        "required_inputs",
        "execution_boundary",
        "expected_output",
        "acceptance",
        "forbidden",
        "completion_ack",
    ],
    "14_命令": [
        "command_name",
        "description",
        "workflow_id",
        "purpose",
        "outputs",
        "enabled",
    ],
    "15_测试用例": [
        "test_id",
        "step_id",
        "scenario",
        "test_type",
        "input_source",
        "input_data_or_request",
        "execution_method",
        "expected_output",
        "assertions",
        "evidence_required",
        "cleanup",
        "destructive",
        "approval_required",
        "enabled",
    ],
    "16_全局配置": [
        "config_key",
        "value",
        "value_type",
        "required",
        "scope",
        "description",
    ],
    "18_风险与决策": [
        "record_id",
        "record_type",
        "scope_type",
        "scope_id",
        "title",
        "impact",
        "owner",
    ],
}

ID_FIELDS = {
    "02_工作流": "workflow_id",
    "03_步骤": "step_id",
    "04_输入": "input_id",
    "05_逻辑与分支": "logic_id",
    "06_输出与IO": "io_id",
    "07_工具与Skill": "tool_id",
    "08_工具调用": "call_id",
    "09_降级与异常": "record_id",
    "10_规则": "rule_id",
    "11_门禁": "gate_id",
    "12_产物清单": "artifact_id",
    "13_指令契约": "instruction_id",
    "14_命令": "command_name",
    "15_测试用例": "test_id",
    "17_待确认": "item_id",
    "18_风险与决策": "record_id",
    "99_字段映射": "mapping_id",
}

TRUE_VALUES = {"是", "yes", "true", "1", "enabled", "启用"}
FALSE_VALUES = {"否", "no", "false", "0", "disabled", "禁用"}
UNKNOWN_VALUES = {"待确认", "tbd", "todo", "unknown", "未知"}
MANUAL_ONLY_RE = re.compile(r"^\s*(手动处理|人工处理|manual)\s*$", re.IGNORECASE)
CELL_REF_RE = re.compile(r"^([A-Z]+)(\d+)$")

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL_NS = {
    "r": "http://schemas.openxmlformats.org/package/2006/relationships"
}
DOC_REL_NS = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
)


@dataclass
class Finding:
    severity: str
    code: str
    message: str
    sheet: str = ""
    row: int | None = None
    field: str = ""


def column_index(column_letters: str) -> int:
    result = 0
    for char in column_letters:
        result = result * 26 + (ord(char) - ord("A") + 1)
    return result


def column_letters(index: int) -> str:
    result = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        result = chr(ord("A") + remainder) + result
    return result


def normalized_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value).strip()


def is_blank(value: Any) -> bool:
    return normalized_text(value) == ""


def is_unknown(value: Any) -> bool:
    return normalized_text(value).lower() in UNKNOWN_VALUES


def is_enabled(value: Any) -> bool:
    text = normalized_text(value).lower()
    if not text:
        return True
    if text in FALSE_VALUES:
        return False
    return text in TRUE_VALUES or text not in FALSE_VALUES


def split_ids(value: Any) -> list[str]:
    text = normalized_text(value)
    if not text:
        return []
    return [
        item.strip()
        for item in re.split(r"[,，;；\n]+", text)
        if item.strip() and item.strip().upper() not in {"NONE", "N/A", "无"}
    ]


def parse_scalar(cell_type: str | None, raw: str | None, shared: list[str]) -> Any:
    if raw is None:
        return ""
    if cell_type == "s":
        try:
            return shared[int(raw)]
        except (ValueError, IndexError):
            return raw
    if cell_type == "b":
        return raw == "1"
    if cell_type in {"str", "inlineStr"}:
        return raw
    if cell_type in {"e", "d"}:
        return raw
    try:
        number = float(raw)
        return int(number) if number.is_integer() else number
    except ValueError:
        return raw


def read_shared_strings(archive: zipfile.ZipFile) -> list[str]:
    try:
        root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    strings: list[str] = []
    for item in root.findall("m:si", NS):
        parts = [node.text or "" for node in item.findall(".//m:t", NS)]
        strings.append("".join(parts))
    return strings


def workbook_sheet_paths(archive: zipfile.ZipFile) -> list[tuple[str, str]]:
    workbook_root = ET.fromstring(archive.read("xl/workbook.xml"))
    rels_root = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    relations = {
        rel.attrib["Id"]: rel.attrib["Target"]
        for rel in rels_root.findall("r:Relationship", REL_NS)
    }
    result: list[tuple[str, str]] = []
    for sheet in workbook_root.findall("m:sheets/m:sheet", NS):
        name = sheet.attrib["name"]
        rel_id = sheet.attrib[f"{{{DOC_REL_NS}}}id"]
        target = relations[rel_id]
        path = target.lstrip("/")
        if not path.startswith("xl/"):
            path = f"xl/{path}"
        result.append((name, path))
    return result


def read_sheet(
    archive: zipfile.ZipFile, path: str, shared: list[str]
) -> dict[int, dict[int, Any]]:
    root = ET.fromstring(archive.read(path))
    rows: dict[int, dict[int, Any]] = {}
    for row in root.findall(".//m:sheetData/m:row", NS):
        row_number = int(row.attrib["r"])
        row_values: dict[int, Any] = {}
        for cell in row.findall("m:c", NS):
            ref = cell.attrib["r"]
            match = CELL_REF_RE.match(ref)
            if not match:
                continue
            col = column_index(match.group(1))
            cell_type = cell.attrib.get("t")
            if cell_type == "inlineStr":
                parts = [
                    node.text or "" for node in cell.findall(".//m:is/m:t", NS)
                ]
                value: Any = "".join(parts)
            else:
                value_node = cell.find("m:v", NS)
                value = parse_scalar(
                    cell_type,
                    value_node.text if value_node is not None else None,
                    shared,
                )
            row_values[col] = value
        if row_values:
            rows[row_number] = row_values
    return rows


def parse_xlsx(path: Path) -> dict[str, Any]:
    with zipfile.ZipFile(path) as archive:
        shared = read_shared_strings(archive)
        raw_sheets: dict[str, dict[int, dict[int, Any]]] = {}
        for name, sheet_path in workbook_sheet_paths(archive):
            raw_sheets[name] = read_sheet(archive, sheet_path, shared)

    marker = normalized_text(
        raw_sheets.get("00_填写说明", {}).get(1, {}).get(1, "")
    )
    normalized_sheets: dict[str, Any] = {}
    all_cells: list[dict[str, Any]] = []
    for sheet_name, rows in raw_sheets.items():
        header_values = rows.get(HEADER_ROW, {})
        headers = {
            col: normalized_text(value)
            for col, value in header_values.items()
            if normalized_text(value)
        }
        data_rows: list[dict[str, Any]] = []
        for row_number in sorted(number for number in rows if number >= DATA_START_ROW):
            row_values = rows[row_number]
            data: dict[str, Any] = {}
            cell_map: dict[str, str] = {}
            for col, value in row_values.items():
                header = headers.get(col, f"__column_{column_letters(col)}")
                if not is_blank(value):
                    data[header] = value
                    cell_map[header] = f"{column_letters(col)}{row_number}"
            if data:
                data_rows.append(
                    {"_row": row_number, "_cells": cell_map, **data}
                )
        for row_number, row_values in rows.items():
            for col, value in row_values.items():
                if is_blank(value):
                    continue
                all_cells.append(
                    {
                        "sheet": sheet_name,
                        "row": row_number,
                        "column": column_letters(col),
                        "address": f"{column_letters(col)}{row_number}",
                        "header": headers.get(col, ""),
                        "value": value,
                    }
                )
        normalized_sheets[sheet_name] = {
            "headers": [headers[col] for col in sorted(headers)],
            "rows": data_rows,
        }

    result = {
        "schema": SCHEMA_VERSION,
        "source_schema": (
            SIMPLE_SCHEMA_VERSION
            if SIMPLE_SCHEMA_VERSION in marker
            else SCHEMA_VERSION
        ),
        "source_format": (
            "simple" if SIMPLE_SCHEMA_VERSION in marker else "advanced"
        ),
        "source": str(path.resolve()),
        "parsed_at": datetime.now(timezone.utc).isoformat(),
        "sheets": normalized_sheets,
        "cells": all_cells,
    }
    if result["source_format"] == "simple":
        result["source_sheets"] = normalized_sheets
        result["sheets"] = expand_simple_spec(normalized_sheets)
    return result


def rows_for(data: dict[str, Any], sheet: str) -> list[dict[str, Any]]:
    return data.get("sheets", {}).get(sheet, {}).get("rows", [])


def row_location(row: dict[str, Any], field: str = "") -> tuple[int | None, str]:
    return row.get("_row"), row.get("_cells", {}).get(field, "")


def add_finding(
    findings: list[Finding],
    severity: str,
    code: str,
    message: str,
    sheet: str = "",
    row: dict[str, Any] | None = None,
    field: str = "",
) -> None:
    row_number = row.get("_row") if row else None
    address = row.get("_cells", {}).get(field, "") if row and field else ""
    field_label = f"{field} ({address})" if address else field
    findings.append(
        Finding(severity, code, message, sheet, row_number, field_label)
    )


def duplicate_values(
    rows: list[dict[str, Any]], field: str
) -> set[str]:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for row in rows:
        value = normalized_text(row.get(field))
        if not value:
            continue
        if value in seen:
            duplicates.add(value)
        seen.add(value)
    return duplicates


def default_config_keys() -> set[str]:
    config_path = Path(__file__).resolve().parent.parent / "templates" / "config.json"
    if not config_path.exists():
        return set()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    keys: set[str] = set()

    def walk(value: Any, prefix: str = "") -> None:
        if isinstance(value, dict):
            for key, nested in value.items():
                walk(nested, f"{prefix}.{key}" if prefix else key)
        else:
            keys.add(prefix)

    walk(config)
    return keys


def default_config_values() -> dict[str, tuple[Any, str]]:
    config_path = Path(__file__).resolve().parent.parent / "templates" / "config.json"
    if not config_path.exists():
        return {}
    config = json.loads(config_path.read_text(encoding="utf-8"))
    values: dict[str, tuple[Any, str]] = {}

    def value_type(value: Any) -> str:
        if isinstance(value, bool):
            return "boolean"
        if isinstance(value, (int, float)):
            return "number"
        if isinstance(value, list):
            return "array"
        if isinstance(value, dict):
            return "object"
        if value is None:
            return "null"
        return "string"

    def walk(value: Any, prefix: str = "") -> None:
        if isinstance(value, dict):
            for key, nested in value.items():
                walk(nested, f"{prefix}.{key}" if prefix else key)
        else:
            values[prefix] = (value, value_type(value))

    walk(config)
    return values


def generated_row(row_number: int, **values: Any) -> dict[str, Any]:
    return {"_row": row_number, "_cells": {}, **values}


def simple_rows(
    source_sheets: dict[str, Any], sheet: str
) -> list[dict[str, Any]]:
    return source_sheets.get(sheet, {}).get("rows", [])


def simple_slug(value: Any) -> str:
    text = normalized_text(value).lower()
    slug = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return slug or "mate-assistant"


def serialize_config_value(value: Any) -> Any:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return ",".join(str(item) for item in value)
    if value is None:
        return ""
    return value


def expand_simple_spec(source_sheets: dict[str, Any]) -> dict[str, Any]:
    """Expand the five-sheet business workbook into the full v1 data model."""

    expanded = {
        sheet: {
            "headers": list(REQUIRED_HEADERS.get(sheet, [])),
            "rows": [],
        }
        for sheet in REQUIRED_SHEETS
    }

    basic_rows = simple_rows(source_sheets, "01_基本信息")
    basic = {
        normalized_text(row.get("field_key")): row.get("value")
        for row in basic_rows
        if normalized_text(row.get("field_key"))
    }
    project_name = normalized_text(basic.get("project_name"))
    skill_name = normalized_text(basic.get("skill_name")) or project_name
    target_users = normalized_text(basic.get("target_users"))
    core_scenario = normalized_text(basic.get("core_scenario"))
    trigger = normalized_text(basic.get("trigger"))
    done_state = normalized_text(basic.get("done_state"))
    final_output = normalized_text(basic.get("final_output"))
    constraints = normalized_text(basic.get("constraints"))
    skill_prefix = simple_slug(basic.get("skill_prefix") or project_name)
    target_hosts = (
        normalized_text(basic.get("target_hosts"))
        or "Claude Code,Codex,OpenCode"
    )

    project_values = {
        "schema_version": SCHEMA_VERSION,
        "project_name": project_name,
        "skill_name": skill_name,
        "skill_prefix": skill_prefix,
        "target_users": target_users,
        "core_scenario": core_scenario,
        "description": (
            f"{skill_name}：{core_scenario}" if skill_name or core_scenario else ""
        ),
        "trigger": trigger,
        "done_state": done_state,
        "language": "zh-CN",
        "target_hosts": target_hosts,
        "export_dir": "exports/",
        "install_target": target_hosts,
        "test_environment": ".mate/tests/workspace",
        "test_data_policy": "优先构造最小脱敏样例；无法安全构造时请求用户提供",
        "sensitive_data_policy": "Excel 不保存密钥或真实凭据；测试证据必须脱敏",
    }
    project_labels = {
        "schema_version": "Schema 版本",
        "project_name": "项目名称",
        "skill_name": "数字员工名称",
        "skill_prefix": "命令简称",
        "target_users": "主要使用者",
        "core_scenario": "要解决的问题",
        "description": "一句话描述",
        "trigger": "什么时候开始",
        "done_state": "什么时候算完成",
        "language": "默认语言",
        "target_hosts": "使用平台",
        "export_dir": "导出目录",
        "install_target": "安装目标",
        "test_environment": "测试环境",
        "test_data_policy": "测试资料策略",
        "sensitive_data_policy": "敏感资料策略",
    }
    for index, (key, value) in enumerate(project_values.items(), start=6):
        expanded["01_项目"]["rows"].append(
            generated_row(
                index,
                field_key=key,
                field_name=project_labels[key],
                value=value,
                value_type="string",
                required="是",
                description="由精简模板填写或 mate-skill 自动生成",
                example="",
            )
        )

    source_steps = [
        row
        for row in simple_rows(source_sheets, "02_业务步骤")
        if any(
            not is_blank(row.get(field))
            for field in (
                "step_name",
                "action",
                "input_description",
                "tool_preference",
                "output_description",
                "success_criteria",
                "failure_handling",
            )
        )
    ]

    def order_value(row: dict[str, Any], fallback: int) -> int:
        try:
            return int(float(normalized_text(row.get("step_order"))))
        except ValueError:
            return fallback

    source_steps = sorted(
        source_steps,
        key=lambda row: order_value(row, row.get("_row", 0)),
    )
    step_names = [
        normalized_text(row.get("step_name")) or f"步骤 {index}"
        for index, row in enumerate(source_steps, start=1)
    ]
    core_sequence = " → ".join(step_names)
    expanded["02_工作流"]["rows"].append(
        generated_row(
            6,
            workflow_id="workflow-1",
            name=f"{skill_name or '数字员工'}主流程",
            overview=core_scenario or "按用户填写的业务步骤完成工作",
            command_ref=skill_prefix,
            preconditions="已获得执行所需输入；无法构造的测试资料由用户补充",
            trigger=trigger,
            done_state=done_state,
            frequency="按需",
            workflow_type="顺序流程",
            core_sequence=core_sequence,
            iteration_condition="失败且仍有重试次数时重试当前步骤",
            loop_exit_condition="成功通过或重试耗尽进入阻断",
            version="1.0",
            enabled="是",
        )
    )

    tests_by_order: dict[int, dict[str, Any]] = {}
    tests_by_name: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(
        simple_rows(source_sheets, "03_测试样例"), start=1
    ):
        if not any(
            not is_blank(row.get(field))
            for field in (
                "step_name",
                "sample_input",
                "expected_result",
                "input_provider",
                "high_impact",
                "notes",
            )
        ):
            continue
        tests_by_order[order_value(row, index)] = row
        name = normalized_text(row.get("step_name"))
        if name:
            tests_by_name[name] = row

    tool_usage: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for index, source_step in enumerate(source_steps, start=1):
        step_id = f"step-{index:02d}"
        stage_id = f"stage-{index:02d}"
        step_name = normalized_text(source_step.get("step_name"))
        action = normalized_text(source_step.get("action"))
        input_description = (
            normalized_text(source_step.get("input_description"))
            or "用户的业务请求及完成本步骤所需资料"
        )
        tool_preference = normalized_text(source_step.get("tool_preference"))
        output_description = (
            normalized_text(source_step.get("output_description"))
            or f"{step_name}的处理结果"
        )
        success = (
            normalized_text(source_step.get("success_criteria"))
            or f"{output_description}已生成、内容非空且可被下一步使用"
        )
        failure = (
            normalized_text(source_step.get("failure_handling"))
            or "保留当前输入和已完成结果，说明失败原因并从当前步骤重试"
        )
        upstream = "START" if index == 1 else f"step-{index - 1:02d}"
        consumer = "END" if index == len(source_steps) else f"step-{index + 1:02d}"

        expanded["03_步骤"]["rows"].append(
            generated_row(
                index + 5,
                workflow_id="workflow-1",
                stage_order=index,
                stage_id=stage_id,
                stage_name=step_name,
                stage_goal=action,
                step_order=index,
                step_id=step_id,
                step_name=step_name,
                actor="Agent",
                stage_type="执行",
                condition="上游步骤已通过",
                action=action,
                command_or_prompt=action,
                entry_condition=(
                    "收到用户请求" if index == 1 else "上游步骤输出已通过验收"
                ),
                upstream_step_ids=upstream,
                upstream_status_required="passed",
                success_criteria=success,
                failure_criteria=f"未满足：{success}",
                downstream_release_condition="当前步骤状态为 passed 且必需产物验收通过",
                timeout_seconds=120,
                max_retries=2,
                backoff="立即重试一次，第二次前检查输入和工具状态",
                retry_before_action="保存错误证据并检查输入、工具和输出目录",
                retry_exhausted_action=failure,
                quality_threshold=90,
                blocking_gate_id=f"gate-{index:02d}",
                status_record_path=".mate/STATE.md",
                expected_duration="自动",
                enabled="是",
                notes="由精简 Excel 自动展开",
            )
        )
        expanded["04_输入"]["rows"].append(
            generated_row(
                index + 5,
                step_id=step_id,
                input_id=f"input-{index:02d}",
                input_name=input_description,
                source_type="用户" if index == 1 else "上游步骤",
                source_stage_or_tool=upstream,
                source_path=(
                    "用户会话"
                    if index == 1
                    else f".mate/runtime/step-{index - 1:02d}-output.md"
                ),
                field_or_parameter="业务输入",
                data_type="自动识别",
                format="按内容自动识别",
                required="是",
                default_value="",
                validation="可读取、内容非空且满足步骤描述",
                missing_behavior="列出缺失内容并请求用户补充，不继续下游步骤",
                sensitive="按内容识别",
                example="由测试样例自动关联",
                source_traceability="保留来源、脱敏指纹和接收时间",
            )
        )
        expanded["05_逻辑与分支"]["rows"].append(
            generated_row(
                index + 5,
                step_id=step_id,
                logic_id=f"logic-{index:02d}",
                logic_type="顺序",
                logic_order=1,
                condition="输入校验通过",
                operation=action,
                path_true="执行并验收输出",
                path_false="请求补充输入或按失败处理恢复",
                decision_basis=success,
                display_to_user="仅在需要补充输入、确认或发生失败时展示",
                user_options="补充输入,重试,停止",
                timeout_action="保存状态并等待用户",
                conversion_logic="根据下游需要转换为可读取的 Markdown/JSON/文件",
                notes="由自然语言执行描述自动生成",
            )
        )
        expanded["06_输出与IO"]["rows"].append(
            generated_row(
                index + 5,
                io_id=f"io-{index:02d}",
                producer_step_id=step_id,
                output_id=f"output-{index:02d}",
                output_name=output_description,
                format="自动选择可验证格式",
                data_type="业务产物",
                target_path=f".mate/runtime/{step_id}-output.md",
                consumer_step_id=consumer,
                consumer_input_id=(
                    "" if consumer == "END" else f"input-{index + 1:02d}"
                ),
                downstream_usage=(
                    final_output or done_state
                    if consumer == "END"
                    else f"作为 {consumer} 的输入"
                ),
                match_status="匹配",
                conversion_logic="必要时自动转换格式并保留原始文件",
                consistency_requirement="不丢失关键业务信息，来源可追溯",
                required="是",
                acceptance=success,
            )
        )
        expanded["09_降级与异常"]["rows"].append(
            generated_row(
                index + 5,
                record_id=f"exception-{index:02d}",
                scope_type="步骤",
                scope_id=step_id,
                category="执行失败",
                scenario=f"{step_name} 未能正常完成",
                detect_condition=f"超时、工具报错或未满足成功标准：{success}",
                retryable="是",
                max_retries=2,
                backoff="检查后重试",
                pre_retry_action="保存错误、输入和已完成产物",
                handling_strategy=failure,
                recovery_method="修复输入或工具后从当前步骤恢复",
                fallback_level="步骤级",
                fallback_action=failure,
                validation_method=f"重新执行并检查：{success}",
                user_confirmation="涉及外部副作用时需要",
                output_impact="本步骤输出不可用于下游",
                downstream_impact="阻断下游步骤",
                rollback_scope="当前步骤",
                rollback_steps="清理本次未通过的临时产物",
                rollback_verify="临时目录无未登记残留",
                priority="P0",
            )
        )
        expanded["11_门禁"]["rows"].append(
            generated_row(
                index + 5,
                gate_id=f"gate-{index:02d}",
                step_id=step_id,
                location="步骤完成后",
                check_dimension="业务结果与可用性",
                check_content=success,
                check_method="实际检查输出、断言和证据",
                pass_standard=success,
                threshold=90,
                weight=100,
                blocking="是",
                user_options="补充输入,修复后重试,停止",
                fail_action="保持当前步骤 failed/waiting_user，禁止下游启动",
                auto_fix="允许安全的格式修复",
                max_fix_rounds=2,
                confirmation_prompt="如需真实资料或高影响操作，向用户明确说明后等待确认",
                timeout_action="保存状态并等待用户",
            )
        )
        expanded["12_产物清单"]["rows"].append(
            generated_row(
                index + 5,
                artifact_id=f"artifact-{index:02d}",
                step_id=step_id,
                name=output_description,
                required="是",
                path=f".mate/runtime/{step_id}-output.md",
                format="自动选择并记录",
                acceptance=success,
                missing_action="阻断下游并创建修复任务",
                consumer=consumer,
                versioned="是",
                retention="随项目保留",
                sample="由实际测试产生",
            )
        )
        expanded["13_指令契约"]["rows"].append(
            generated_row(
                index + 5,
                instruction_id=f"instruction-{index:02d}",
                step_id=step_id,
                target="Agent/工具/用户",
                allowed_action=action,
                required_inputs=input_description,
                execution_boundary=(
                    constraints
                    or "仅执行当前步骤描述的动作；外部副作用需明确确认"
                ),
                expected_output=output_description,
                output_path=f".mate/runtime/{step_id}-output.md",
                acceptance=success,
                forbidden="跳过输入、产物或测试校验；伪造工具结果或用户授权",
                completion_ack="返回状态、产物路径、验收结果和证据路径",
                security_notes="最小权限；敏感值不写入日志或 Excel",
            )
        )

        test_source = (
            tests_by_order.get(index)
            or tests_by_name.get(step_name)
            or {}
        )
        sample_input = normalized_text(test_source.get("sample_input"))
        expected_result = (
            normalized_text(test_source.get("expected_result")) or success
        )
        provider = (
            normalized_text(test_source.get("input_provider")) or "自动生成"
        )
        high_impact = (
            normalized_text(test_source.get("high_impact")) or "否"
        )
        user_provided = provider.lower() in {
            "用户提供",
            "需要用户提供",
            "user",
            "user_provide",
        }
        expanded["15_测试用例"]["rows"].append(
            generated_row(
                index + 5,
                test_id=f"test-{index:02d}",
                step_id=step_id,
                scenario=(
                    normalized_text(test_source.get("scenario"))
                    or f"{step_name}正常流程"
                ),
                test_type="正常",
                preconditions="上游测试已通过；工具依赖已检查",
                input_source="用户提供" if user_provided else "Agent构造",
                input_data_or_request=(
                    sample_input
                    or (
                        f"请提供用于测试“{step_name}”的资料："
                        f"{input_description}；请使用脱敏测试数据"
                        if user_provided
                        else f"构造最小、有效、非敏感样例：{input_description}"
                    )
                ),
                execution_method=f"在隔离测试目录真实执行：{action}",
                expected_output=expected_result,
                assertions=f"实际输出满足：{expected_result}",
                evidence_required="执行日志、实际输出、断言结果、证据 SHA-256",
                cleanup="清理测试临时数据并记录结果；保留脱敏证据",
                destructive=high_impact,
                approval_required="是" if is_enabled(high_impact) else "否",
                timeout_seconds=120,
                retry_limit=2,
                enabled="是",
            )
        )

        if tool_preference and tool_preference.lower() not in {
            "无",
            "不需要",
            "自动",
            "自动选择",
            "none",
        }:
            for tool_name in split_ids(tool_preference):
                tool_usage.setdefault(tool_name, []).append(
                    (step_id, source_step)
                )

    for tool_index, (tool_name, usages) in enumerate(
        tool_usage.items(), start=1
    ):
        tool_id = f"tool-{tool_index:02d}"
        fallback_id = f"tool-fallback-{tool_index:02d}"
        expanded["07_工具与Skill"]["rows"].append(
            generated_row(
                tool_index + 5,
                tool_id=tool_id,
                name=tool_name,
                type="自动发现",
                boundary=f"仅用于用户步骤中登记的能力：{tool_name}",
                source_repo="由当前宿主自动发现",
                repo_path="",
                skill_md_path="",
                entry="由 mate-skill 自动识别",
                dependencies="由能力探测确定",
                min_version="满足当前调用能力",
                current_skill_md_exists="待检测",
                current_entry_exists="待检测",
                current_deps_installed="待检测",
                current_callable="待检测",
                current_status="待检测",
                detect_cmd=f"在当前宿主中搜索并探测“{tool_name}”",
                detect_expected="找到可调用能力并返回版本/能力边界",
                install_strategy="缺失时展示具体连接或安装方案并等待用户确认",
                install_cmd="由实际宿主和工具类型自动生成",
                install_steps="检测 → 展示方案 → 用户确认 → 安装/连接 → 验证",
                verify_cmd="执行一次最小、只读、可验证的真实能力调用",
                needs_config="自动判断",
                config_guide="需要账号、权限或配置时向用户逐项说明",
                install_time="自动估算",
                auto_install="否",
                install_confirmation="是",
                security_impact="使用最小权限；写入、发送、删除、付费操作单独确认",
                default_timeout_seconds=120,
                runtime_failure_strategy="保存输入和错误证据，执行登记的降级动作并从当前步骤恢复",
                unavailable_fallback_id=fallback_id,
                risk_summary="能力、账号或权限可能不可用",
                enabled="是",
            )
        )
        expanded["09_降级与异常"]["rows"].append(
            generated_row(
                100 + tool_index,
                record_id=fallback_id,
                scope_type="工具",
                scope_id=tool_id,
                category="工具不可用",
                scenario=f"{tool_name} 未安装、未连接或调用失败",
                detect_condition="能力探测或最小真实调用未通过",
                retryable="是",
                max_retries=1,
                backoff="完成连接或配置后重试",
                pre_retry_action="保存错误证据并检查权限",
                handling_strategy="暂停受影响步骤，保留输入并请求用户完成明确的连接/授权",
                recovery_method="连接或授权完成后重新探测并从受影响步骤恢复",
                fallback_level="工具级",
                fallback_action="将输入保存为标准中间文件，待工具恢复后自动继续原步骤",
                validation_method="执行最小真实调用并检查输出非空",
                user_confirmation="是",
                output_impact="工具恢复前不产生正式输出",
                downstream_impact="阻断依赖该工具的步骤",
                rollback_scope="工具调用产生的临时数据",
                rollback_steps="按工具能力清理临时数据",
                rollback_verify="确认无未登记外部副作用",
                priority="P0",
            )
        )
        for call_index, (step_id, source_step) in enumerate(usages, start=1):
            action = normalized_text(source_step.get("action"))
            call_id = f"call-{tool_index:02d}-{call_index:02d}"
            expanded["08_工具调用"]["rows"].append(
                generated_row(
                    len(expanded["08_工具调用"]["rows"]) + 6,
                    call_id=call_id,
                    tool_id=tool_id,
                    step_id=step_id,
                    scene=action,
                    step_order=call_index,
                    timing="执行步骤时",
                    frequency="每次",
                    mode="同步",
                    condition="步骤输入校验通过",
                    call_command=f"由 mate-skill 根据“{tool_name}”的真实能力自动生成调用",
                    input_summary=normalized_text(
                        source_step.get("input_description")
                    ),
                    output_summary=normalized_text(
                        source_step.get("output_description")
                    ),
                    input_example="由测试样例生成",
                    output_example="由实际工具测试产生",
                    timeout_seconds=120,
                    enabled="是",
                )
            )
        expanded["08_工具参数"]["rows"].extend(
            [
                generated_row(
                    len(expanded["08_工具参数"]["rows"]) + 6,
                    tool_id=tool_id,
                    direction="输入",
                    param_name="业务输入",
                    data_type="自动识别",
                    required="是",
                    default_value="",
                    description="来自对应业务步骤的输入",
                    source_or_downstream="对应 step_id",
                    example="由测试样例生成",
                ),
                generated_row(
                    len(expanded["08_工具参数"]["rows"]) + 6,
                    tool_id=tool_id,
                    direction="输出",
                    param_name="业务结果",
                    data_type="自动识别",
                    required="是",
                    default_value="",
                    description="工具实际返回并通过验收的结果",
                    source_or_downstream="返回对应业务步骤",
                    example="由实际工具测试产生",
                ),
            ]
        )

    preference_rows = [
        row
        for row in simple_rows(source_sheets, "04_规则与偏好")
        if not is_blank(row.get("content"))
    ]
    rule_index = 0
    risk_index = 0
    for row in preference_rows:
        item_type = normalized_text(row.get("item_type")) or "必须遵守"
        content = normalized_text(row.get("content"))
        applies_to = normalized_text(row.get("applies_to")) or "全部步骤"
        priority = normalized_text(row.get("priority")) or "P1"
        if item_type in {"风险", "风险提示"}:
            risk_index += 1
            expanded["18_风险与决策"]["rows"].append(
                generated_row(
                    risk_index + 5,
                    record_id=f"risk-{risk_index:02d}",
                    record_type="风险",
                    scope_type="项目",
                    scope_id="",
                    title=content,
                    probability="待测试确认",
                    impact=normalized_text(row.get("notes")) or content,
                    mitigation="在测试和发行前验证并记录证据",
                    decision_reason="",
                    effective_date="",
                    version="1.0",
                    owner="用户/Agent",
                    source_ref="04_规则与偏好",
                    change_type="",
                    notes=f"适用范围：{applies_to}；优先级：{priority}",
                )
            )
        else:
            rule_index += 1
            expanded["10_规则"]["rows"].append(
                generated_row(
                    rule_index + 5,
                    rule_id=f"rule-{rule_index:02d}",
                    name=f"{item_type}-{rule_index}",
                    enabled="是",
                    source="用户 Excel",
                    priority=priority,
                    tags=item_type,
                    applicable_steps=applies_to,
                    description=content,
                    trigger="执行适用步骤时",
                    behavior=content,
                    example=normalized_text(row.get("notes")),
                    exceptions="无；如需例外必须先确认",
                    violation_action="阻断当前步骤并创建修复任务",
                    conflicts_with="",
                    resolution="必须遵守项优先，其余冲突请求用户裁决",
                )
            )
    if not expanded["10_规则"]["rows"]:
        expanded["10_规则"]["rows"].append(
            generated_row(
                6,
                rule_id="rule-01",
                name="结果必须可验证",
                enabled="是",
                source="系统默认",
                priority="P0",
                tags="质量",
                applicable_steps="全部步骤",
                description="每个步骤必须真实执行并留下可复核证据",
                trigger="步骤完成时",
                behavior="检查输出、断言和证据后再放行",
                example="输出文件存在、内容非空、断言通过并记录哈希",
                exceptions="无",
                violation_action="阻断打包",
                conflicts_with="",
                resolution="本规则优先",
            )
        )

    expanded["14_命令"]["rows"].append(
        generated_row(
            6,
            command_name=skill_prefix,
            cn_name=skill_name or "启动数字员工",
            description=f"启动 {skill_name or '数字员工'}完成主流程",
            args="[业务输入]",
            workflow_id="workflow-1",
            purpose=core_scenario or "执行用户填写的业务流程",
            position="主入口",
            preconditions=trigger,
            outputs=final_output or done_state,
            blocking="否",
            enabled="是",
        )
    )

    for index, (key, (value, value_type)) in enumerate(
        sorted(default_config_values().items()), start=6
    ):
        expanded["16_全局配置"]["rows"].append(
            generated_row(
                index,
                config_key=key,
                value=serialize_config_value(value),
                value_type=value_type,
                required="是",
                scope="全局",
                description="系统默认值；精简模板无需填写",
            )
        )

    simple_mappings = [
        ("01_基本信息", "项目、用户、触发、完成状态", "PROJECT.md/config"),
        ("02_业务步骤", "步骤、输入、逻辑、输出、工具", "flows/skills/gates"),
        ("03_测试样例", "实际测试输入和预期结果", "tests"),
        ("04_规则与偏好", "规则、偏好和风险", "RULES.md/风险记录"),
    ]
    for index, (sheet, fields, target) in enumerate(simple_mappings, start=1):
        expanded["99_字段映射"]["rows"].append(
            generated_row(
                index + 5,
                mapping_id=f"simple-map-{index:02d}",
                excel_sheet=sheet,
                excel_fields=fields,
                target_file=target,
                target_section="由精简适配器展开为完整 v1 规格",
                coverage="100%",
                notes="原始非空单元格同时保留在 normalized JSON 的 cells/source_sheets",
            )
        )

    return expanded


def validate_simple_source(data: dict[str, Any]) -> list[Finding]:
    findings: list[Finding] = []
    source_sheets = data.get("source_sheets", {})
    names = set(source_sheets)
    for sheet in SIMPLE_REQUIRED_SHEETS:
        if sheet not in names:
            add_finding(
                findings,
                "error",
                "simple_missing_sheet",
                f"精简模板缺少工作表：{sheet}",
                sheet,
            )
    for sheet, required_headers in SIMPLE_REQUIRED_HEADERS.items():
        actual = set(source_sheets.get(sheet, {}).get("headers", []))
        for header in required_headers:
            if header not in actual:
                add_finding(
                    findings,
                    "error",
                    "simple_missing_header",
                    f"{sheet} 缺少字段：{header}",
                    sheet,
                )

    basic_rows = simple_rows(source_sheets, "01_基本信息")
    basic = {
        normalized_text(row.get("field_key")): row
        for row in basic_rows
        if normalized_text(row.get("field_key"))
    }
    for key in (
        "project_name",
        "skill_name",
        "target_users",
        "core_scenario",
        "trigger",
        "done_state",
    ):
        row = basic.get(key)
        if not row or is_blank(row.get("value")):
            add_finding(
                findings,
                "error",
                "simple_missing_basic_value",
                f"请填写基本信息：{key}",
                "01_基本信息",
                row,
                "value",
            )

    steps = [
        row
        for row in simple_rows(source_sheets, "02_业务步骤")
        if any(
            not is_blank(row.get(field))
            for field in (
                "step_name",
                "action",
                "input_description",
                "tool_preference",
                "output_description",
                "success_criteria",
                "failure_handling",
            )
        )
    ]
    if len(steps) < 2:
        add_finding(
            findings,
            "error",
            "simple_min_steps",
            "请至少填写两个业务步骤",
            "02_业务步骤",
        )
    for row in steps:
        for field in (
            "step_name",
            "action",
            "input_description",
            "output_description",
            "success_criteria",
        ):
            if is_blank(row.get(field)):
                add_finding(
                    findings,
                    "error",
                    "simple_missing_step_value",
                    f"业务步骤缺少：{field}",
                    "02_业务步骤",
                    row,
                    field,
                )
    return findings


def validate(data: dict[str, Any]) -> list[Finding]:
    findings: list[Finding] = (
        validate_simple_source(data)
        if data.get("source_format") == "simple"
        else []
    )
    sheet_names = set(data.get("sheets", {}))

    for sheet in REQUIRED_SHEETS:
        if sheet not in sheet_names:
            add_finding(
                findings, "error", "missing_sheet", f"缺少必需工作表：{sheet}"
            )

    marker = next(
        (
            cell["value"]
            for cell in data.get("cells", [])
            if cell["sheet"] == "00_填写说明" and cell["address"] == "A1"
        ),
        "",
    )
    accepted_marker = (
        SIMPLE_SCHEMA_VERSION
        if data.get("source_format") == "simple"
        else SCHEMA_VERSION
    )
    if accepted_marker not in normalized_text(marker):
        add_finding(
            findings,
            "error",
            "schema_version",
            f"00_填写说明!A1 必须声明 {accepted_marker}",
            "00_填写说明",
        )

    for sheet, required_headers in REQUIRED_HEADERS.items():
        actual = set(data.get("sheets", {}).get(sheet, {}).get("headers", []))
        for header in required_headers:
            if header not in actual:
                add_finding(
                    findings,
                    "error",
                    "missing_header",
                    f"{sheet} 第 {HEADER_ROW} 行缺少字段：{header}",
                    sheet,
                )

    project_rows = rows_for(data, "01_项目")
    project_by_key = {
        normalized_text(row.get("field_key")): row for row in project_rows
    }
    for key in PROJECT_REQUIRED_KEYS:
        row = project_by_key.get(key)
        if not row:
            add_finding(
                findings,
                "error",
                "missing_project_key",
                f"01_项目 缺少固定配置项：{key}",
                "01_项目",
            )
            continue
        value = row.get("value")
        if is_blank(value) or is_unknown(value):
            add_finding(
                findings,
                "error",
                "missing_project_value",
                f"项目必填配置 {key} 未填写或仍为待确认",
                "01_项目",
                row,
                "value",
            )
    schema_row = project_by_key.get("schema_version")
    if schema_row and normalized_text(schema_row.get("value")) != SCHEMA_VERSION:
        add_finding(
            findings,
            "error",
            "schema_project_mismatch",
            f"schema_version 必须为 {SCHEMA_VERSION}",
            "01_项目",
            schema_row,
            "value",
        )

    for sheet, required_fields in ROW_REQUIRED_FIELDS.items():
        for row in rows_for(data, sheet):
            for field in required_fields:
                value = row.get(field)
                if is_blank(value) or (
                    field not in {"description", "example"} and is_unknown(value)
                ):
                    add_finding(
                        findings,
                        "error",
                        "missing_required_value",
                        f"{sheet} 数据行的必填字段 {field} 未填写",
                        sheet,
                        row,
                        field,
                    )

    for sheet, id_field in ID_FIELDS.items():
        for duplicate in duplicate_values(rows_for(data, sheet), id_field):
            add_finding(
                findings,
                "error",
                "duplicate_id",
                f"{sheet}.{id_field} 重复：{duplicate}",
                sheet,
            )

    workflows = {
        normalized_text(row.get("workflow_id")): row
        for row in rows_for(data, "02_工作流")
        if is_enabled(row.get("enabled"))
    }
    step_rows = [
        row
        for row in rows_for(data, "03_步骤")
        if is_enabled(row.get("enabled"))
    ]
    steps = {
        normalized_text(row.get("step_id")): row
        for row in step_rows
        if normalized_text(row.get("step_id"))
    }
    stage_ids = {
        normalized_text(row.get("stage_id"))
        for row in step_rows
        if normalized_text(row.get("stage_id"))
    }
    if not workflows:
        add_finding(
            findings, "error", "no_workflow", "至少需要一个启用的工作流"
        )
    if len(stage_ids) < 2:
        add_finding(
            findings, "error", "min_stages", "至少需要两个不同的启用阶段"
        )
    if len(steps) < 2:
        add_finding(
            findings, "error", "min_steps", "至少需要两个启用步骤"
        )

    for row in step_rows:
        workflow_id = normalized_text(row.get("workflow_id"))
        if workflow_id not in workflows:
            add_finding(
                findings,
                "error",
                "invalid_workflow_ref",
                f"步骤引用不存在或未启用的 workflow_id：{workflow_id}",
                "03_步骤",
                row,
                "workflow_id",
            )
        for upstream in split_ids(row.get("upstream_step_ids")):
            if upstream not in steps and upstream.upper() not in {"START"}:
                add_finding(
                    findings,
                    "error",
                    "invalid_upstream_ref",
                    f"步骤引用不存在的上游步骤：{upstream}",
                    "03_步骤",
                    row,
                    "upstream_step_ids",
                )

    step_ref_sheets = {
        "04_输入": "step_id",
        "05_逻辑与分支": "step_id",
        "11_门禁": "step_id",
        "12_产物清单": "step_id",
        "13_指令契约": "step_id",
        "15_测试用例": "step_id",
    }
    for sheet, field in step_ref_sheets.items():
        for row in rows_for(data, sheet):
            ref = normalized_text(row.get(field))
            if ref and ref not in steps:
                add_finding(
                    findings,
                    "error",
                    "invalid_step_ref",
                    f"{sheet} 引用不存在或未启用的 step_id：{ref}",
                    sheet,
                    row,
                    field,
                )

    inputs = {
        normalized_text(row.get("input_id")): row
        for row in rows_for(data, "04_输入")
        if normalized_text(row.get("input_id"))
    }
    for row in rows_for(data, "06_输出与IO"):
        producer = normalized_text(row.get("producer_step_id"))
        consumer = normalized_text(row.get("consumer_step_id"))
        consumer_input = normalized_text(row.get("consumer_input_id"))
        if producer and producer not in steps:
            add_finding(
                findings,
                "error",
                "invalid_producer_ref",
                f"输出引用不存在的 producer_step_id：{producer}",
                "06_输出与IO",
                row,
                "producer_step_id",
            )
        if consumer and consumer.upper() != "END" and consumer not in steps:
            add_finding(
                findings,
                "error",
                "invalid_consumer_ref",
                f"输出引用不存在的 consumer_step_id：{consumer}",
                "06_输出与IO",
                row,
                "consumer_step_id",
            )
        if consumer_input:
            input_row = inputs.get(consumer_input)
            if not input_row:
                add_finding(
                    findings,
                    "error",
                    "invalid_consumer_input_ref",
                    f"输出引用不存在的 consumer_input_id：{consumer_input}",
                    "06_输出与IO",
                    row,
                    "consumer_input_id",
                )
            elif consumer and normalized_text(input_row.get("step_id")) != consumer:
                add_finding(
                    findings,
                    "error",
                    "consumer_input_mismatch",
                    f"{consumer_input} 不属于消费者步骤 {consumer}",
                    "06_输出与IO",
                    row,
                    "consumer_input_id",
                )
        match_status = normalized_text(row.get("match_status")).lower()
        if match_status in {"不匹配", "no", "false"} and is_blank(
            row.get("conversion_logic")
        ):
            add_finding(
                findings,
                "error",
                "missing_conversion",
                "I/O 标记不匹配时必须提供 conversion_logic",
                "06_输出与IO",
                row,
                "conversion_logic",
            )

    tool_rows = [
        row
        for row in rows_for(data, "07_工具与Skill")
        if is_enabled(row.get("enabled"))
    ]
    tools = {
        normalized_text(row.get("tool_id")): row
        for row in tool_rows
        if normalized_text(row.get("tool_id"))
    }
    exception_rows = rows_for(data, "09_降级与异常")
    exceptions = {
        normalized_text(row.get("record_id")): row
        for row in exception_rows
        if normalized_text(row.get("record_id"))
    }
    for row in tool_rows:
        fallback_id = normalized_text(row.get("unavailable_fallback_id"))
        if fallback_id not in exceptions:
            add_finding(
                findings,
                "error",
                "invalid_fallback_ref",
                f"工具降级 ID 不存在：{fallback_id}",
                "07_工具与Skill",
                row,
                "unavailable_fallback_id",
            )
        strategy = normalized_text(row.get("runtime_failure_strategy"))
        if MANUAL_ONLY_RE.match(strategy):
            add_finding(
                findings,
                "error",
                "manual_only_fallback",
                "运行失败策略不得只写“手动处理”",
                "07_工具与Skill",
                row,
                "runtime_failure_strategy",
            )
    call_rows = [
        row
        for row in rows_for(data, "08_工具调用")
        if is_enabled(row.get("enabled"))
    ]
    calls_by_tool: dict[str, list[dict[str, Any]]] = {}
    for row in call_rows:
        tool_id = normalized_text(row.get("tool_id"))
        step_id = normalized_text(row.get("step_id"))
        calls_by_tool.setdefault(tool_id, []).append(row)
        if tool_id not in tools:
            add_finding(
                findings,
                "error",
                "invalid_call_tool_ref",
                f"工具调用引用不存在或未启用的 tool_id：{tool_id}",
                "08_工具调用",
                row,
                "tool_id",
            )
        if step_id not in steps:
            add_finding(
                findings,
                "error",
                "invalid_call_step_ref",
                f"工具调用引用不存在或未启用的 step_id：{step_id}",
                "08_工具调用",
                row,
                "step_id",
            )
    for tool_id, tool_row in tools.items():
        if tool_id not in calls_by_tool:
            add_finding(
                findings,
                "error",
                "missing_tool_call",
                f"启用工具 {tool_id} 缺少 08_工具调用 配置",
                "07_工具与Skill",
                tool_row,
                "tool_id",
            )
    parameter_directions: dict[str, set[str]] = {}
    for row in rows_for(data, "08_工具参数"):
        tool_id = normalized_text(row.get("tool_id"))
        direction = normalized_text(row.get("direction")).lower()
        parameter_directions.setdefault(tool_id, set()).add(direction)
        if tool_id and tool_id not in tools:
            add_finding(
                findings,
                "error",
                "invalid_tool_ref",
                f"工具参数引用不存在或未启用的 tool_id：{tool_id}",
                "08_工具参数",
                row,
                "tool_id",
            )
    for tool_id, tool_row in tools.items():
        directions = parameter_directions.get(tool_id, set())
        if not directions.intersection({"输入", "input"}):
            add_finding(
                findings,
                "error",
                "missing_tool_input",
                f"启用工具 {tool_id} 缺少输入参数定义",
                "07_工具与Skill",
                tool_row,
                "tool_id",
            )
        if not directions.intersection({"输出", "output"}):
            add_finding(
                findings,
                "error",
                "missing_tool_output",
                f"启用工具 {tool_id} 缺少输出字段定义",
                "07_工具与Skill",
                tool_row,
                "tool_id",
            )
    for row in exception_rows:
        fallback_action = normalized_text(row.get("fallback_action"))
        if fallback_action and MANUAL_ONLY_RE.match(fallback_action):
            add_finding(
                findings,
                "error",
                "manual_only_fallback",
                "降级动作不得只写“手动处理”",
                "09_降级与异常",
                row,
                "fallback_action",
            )

    command_rows = [
        row
        for row in rows_for(data, "14_命令")
        if is_enabled(row.get("enabled"))
    ]
    for row in command_rows:
        workflow_id = normalized_text(row.get("workflow_id"))
        if workflow_id not in workflows:
            add_finding(
                findings,
                "error",
                "invalid_command_workflow",
                f"命令引用不存在或未启用的 workflow_id：{workflow_id}",
                "14_命令",
                row,
                "workflow_id",
            )

    scope_collections = {
        "step": steps,
        "步骤": steps,
        "tool": tools,
        "工具": tools,
        "workflow": workflows,
        "工作流": workflows,
    }
    for row in rows_for(data, "18_风险与决策"):
        scope_type = normalized_text(row.get("scope_type")).lower()
        scope_id = normalized_text(row.get("scope_id"))
        collection = scope_collections.get(scope_type)
        if collection is not None and scope_id not in collection:
            add_finding(
                findings,
                "error",
                "invalid_risk_scope_ref",
                f"风险/决策记录引用不存在的 {scope_type} ID：{scope_id}",
                "18_风险与决策",
                row,
                "scope_id",
            )

    per_step_requirements = {
        "04_输入": "input",
        "05_逻辑与分支": "logic",
        "06_输出与IO": "output",
        "09_降级与异常": "exception",
        "11_门禁": "gate",
        "12_产物清单": "artifact",
        "13_指令契约": "instruction",
        "15_测试用例": "test",
    }
    for sheet, label in per_step_requirements.items():
        if sheet == "06_输出与IO":
            covered = {
                normalized_text(row.get("producer_step_id"))
                for row in rows_for(data, sheet)
            }
        elif sheet == "09_降级与异常":
            covered = {
                normalized_text(row.get("scope_id"))
                for row in rows_for(data, sheet)
                if normalized_text(row.get("scope_type")).lower()
                in {"step", "步骤"}
            }
        else:
            covered = {
                normalized_text(row.get("step_id"))
                for row in rows_for(data, sheet)
                if sheet != "15_测试用例" or is_enabled(row.get("enabled"))
            }
        for step_id, step_row in steps.items():
            if step_id not in covered:
                add_finding(
                    findings,
                    "error",
                    f"missing_{label}_coverage",
                    f"启用步骤 {step_id} 缺少 {sheet} 配置",
                    "03_步骤",
                    step_row,
                    "step_id",
                )

    test_rows = [
        row
        for row in rows_for(data, "15_测试用例")
        if is_enabled(row.get("enabled"))
    ]
    for row in test_rows:
        input_source = normalized_text(row.get("input_source")).lower()
        if input_source in {"用户提供", "user_provide"} and is_blank(
            row.get("input_data_or_request")
        ):
            add_finding(
                findings,
                "error",
                "missing_user_input_request",
                "用户提供型测试必须写明需要的输入字段、格式和用途",
                "15_测试用例",
                row,
                "input_data_or_request",
            )
        destructive = normalized_text(row.get("destructive")).lower()
        approval = normalized_text(row.get("approval_required")).lower()
        if destructive in TRUE_VALUES and approval not in TRUE_VALUES:
            add_finding(
                findings,
                "error",
                "destructive_without_approval",
                "高影响测试必须设置 approval_required=是",
                "15_测试用例",
                row,
                "approval_required",
            )

    default_keys = default_config_keys()
    supplied_keys = {
        normalized_text(row.get("config_key"))
        for row in rows_for(data, "16_全局配置")
        if normalized_text(row.get("config_key"))
    }
    for key in sorted(default_keys - supplied_keys):
        add_finding(
            findings,
            "error",
            "missing_config_key",
            f"16_全局配置 缺少 config.json 键：{key}",
            "16_全局配置",
        )
    for key in sorted(supplied_keys - default_keys):
        add_finding(
            findings,
            "warning",
            "unknown_config_key",
            f"发现扩展配置键，将原样保留：{key}",
            "16_全局配置",
        )

    pending_p0 = [
        row
        for row in rows_for(data, "17_待确认")
        if normalized_text(row.get("priority")).upper() == "P0"
        and normalized_text(row.get("status")).lower()
        not in {"已解决", "resolved", "closed", "完成"}
    ]
    for row in pending_p0:
        add_finding(
            findings,
            "error",
            "pending_p0",
            "存在未解决的 P0 待确认项",
            "17_待确认",
            row,
            "item_id",
        )

    expected_sheets = set(REQUIRED_SHEETS)
    for unknown_sheet in sorted(sheet_names - expected_sheets):
        add_finding(
            findings,
            "warning",
            "unknown_sheet",
            f"发现扩展工作表，将保留全部非空单元格：{unknown_sheet}",
            unknown_sheet,
        )

    if not any(finding.severity == "error" for finding in findings):
        add_finding(
            findings,
            "pass",
            "schema_valid",
            "工作簿结构、必填字段、引用关系和逐步骤测试覆盖校验通过",
        )
    return findings


def report_markdown(data: dict[str, Any], findings: list[Finding]) -> str:
    counts = {
        severity: sum(1 for finding in findings if finding.severity == severity)
        for severity in ("error", "warning", "pass")
    }
    step_rows = [
        row
        for row in rows_for(data, "03_步骤")
        if is_enabled(row.get("enabled"))
    ]
    covered_steps = {
        normalized_text(row.get("step_id"))
        for row in rows_for(data, "15_测试用例")
        if is_enabled(row.get("enabled"))
    }
    step_ids = {
        normalized_text(row.get("step_id"))
        for row in step_rows
        if normalized_text(row.get("step_id"))
    }
    coverage = (len(step_ids & covered_steps) / len(step_ids)) if step_ids else 0
    overall = "FAILED" if counts["error"] else "PASSED"
    lines = [
        "# Excel 规格校验报告",
        "",
        f"- Schema: `{SCHEMA_VERSION}`",
        f"- 输入文件: `{data.get('source', '')}`",
        f"- 解析时间: `{data.get('parsed_at', '')}`",
        f"- 总体结果: **{overall}**",
        f"- Error: {counts['error']} / Warning: {counts['warning']} / Pass: {counts['pass']}",
        f"- 启用步骤: {len(step_ids)}",
        f"- 有测试定义的步骤: {len(step_ids & covered_steps)}",
        f"- 测试定义覆盖率: {coverage:.0%}",
        "",
        "## 发现项",
        "",
        "| 严重级别 | 代码 | 工作表 | 行 | 字段/单元格 | 说明 |",
        "|----------|------|--------|---:|-------------|------|",
    ]
    if findings:
        for finding in findings:
            message = finding.message.replace("|", "\\|").replace("\n", "<br>")
            field = finding.field.replace("|", "\\|")
            lines.append(
                f"| {finding.severity} | {finding.code} | {finding.sheet or '-'} | "
                f"{finding.row or '-'} | {field or '-'} | {message} |"
            )
    else:
        lines.append("| pass | no_findings | - | - | - | 无问题 |")
    lines.extend(
        [
            "",
            "## 发行门禁",
            "",
            "- 该报告只验证 Excel 结构、引用和测试定义。",
            "- 最终发行还要求每个启用步骤真实执行、证据完整且结果全部为 `passed`。",
            "- 只有静态检查、mock 或 Agent 自评不得计为实际测试通过。",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="解析并校验 mate-skill Excel 配置"
    )
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--json", dest="json_path", type=Path)
    parser.add_argument("--report", dest="report_path", type=Path)
    parser.add_argument(
        "--allow-errors",
        action="store_true",
        help="即使存在 error 也返回 0，仅用于模板检查",
    )
    args = parser.parse_args(argv)

    if not args.workbook.is_file():
        print(f"Excel 文件不存在：{args.workbook}", file=sys.stderr)
        return 2
    if args.workbook.suffix.lower() != ".xlsx":
        print("仅支持 .xlsx 文件", file=sys.stderr)
        return 2

    try:
        data = parse_xlsx(args.workbook)
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
        print(f"无法解析 Excel：{exc}", file=sys.stderr)
        return 2

    findings = validate(data)
    data["validation"] = {
        "findings": [asdict(finding) for finding in findings],
        "error_count": sum(
            1 for finding in findings if finding.severity == "error"
        ),
        "warning_count": sum(
            1 for finding in findings if finding.severity == "warning"
        ),
    }

    json_text = json.dumps(data, ensure_ascii=False, indent=2)
    report_text = report_markdown(data, findings)

    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(json_text + "\n", encoding="utf-8")
    else:
        print(json_text)
    if args.report_path:
        args.report_path.parent.mkdir(parents=True, exist_ok=True)
        args.report_path.write_text(report_text, encoding="utf-8")

    error_count = data["validation"]["error_count"]
    print(
        f"解析完成：{len(data['sheets'])} 个工作表，"
        f"{len(data['cells'])} 个非空单元格，"
        f"{error_count} 个 error，"
        f"{data['validation']['warning_count']} 个 warning"
    )
    return 0 if args.allow_errors or error_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
