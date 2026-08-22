import importlib.util
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PARSER_PATH = ROOT / "scripts" / "parse_excel_spec.py"
SPEC = importlib.util.spec_from_file_location("parse_excel_spec", PARSER_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class ExcelSpecParserTests(unittest.TestCase):
    def test_column_roundtrip(self):
        for index in (1, 26, 27, 52, 53, 702):
            letters = MODULE.column_letters(index)
            self.assertEqual(MODULE.column_index(letters), index)

    def test_split_ids_accepts_chinese_delimiters(self):
        self.assertEqual(
            MODULE.split_ids("step-1，step-2\nstep-3"),
            ["step-1", "step-2", "step-3"],
        )

    def test_default_config_keys_cover_current_config(self):
        keys = MODULE.default_config_keys()
        self.assertIn("version", keys)
        self.assertIn("round_configuration.round_2.validation_gate", keys)
        self.assertIn("agent_generation.batch_3.parallelism", keys)
        self.assertIn("export_settings.include_scripts", keys)

    def test_template_can_be_parsed(self):
        workbook = ROOT / "templates" / "mate-skill-config-template.xlsx"
        if not workbook.exists():
            self.skipTest("Excel template has not been generated yet")
        data = MODULE.parse_xlsx(workbook)
        self.assertEqual(data["schema"], MODULE.SCHEMA_VERSION)
        self.assertTrue(set(MODULE.REQUIRED_SHEETS).issubset(data["sheets"]))
        findings = MODULE.validate(data)
        structural_codes = {
            "missing_sheet",
            "missing_header",
            "missing_config_key",
            "schema_version",
        }
        self.assertFalse(
            structural_codes.intersection(
                finding.code for finding in findings
            )
        )
        self.assertTrue(
            any(finding.code == "missing_project_value" for finding in findings)
        )

    def test_manual_only_fallback_is_rejected(self):
        self.assertIsNotNone(MODULE.MANUAL_ONLY_RE.match("手动处理"))
        self.assertIsNone(
            MODULE.MANUAL_ONLY_RE.match(
                "生成补充表单并验证后从失败节点恢复"
            )
        )


if __name__ == "__main__":
    unittest.main()
