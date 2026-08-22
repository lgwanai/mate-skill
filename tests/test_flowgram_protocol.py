import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from flowgram_protocol import (  # noqa: E402
    ProtocolError,
    default_document,
    load_payload,
    load_status,
    persist_workflow,
)
from flowgram_service import make_handler  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402
import threading  # noqa: E402


def valid_document():
    document = default_document()
    step = {
        "id": "stage_1",
        "type": "stage",
        "meta": {"position": {"x": 480, "y": 220}},
        "data": {
            "title": "生成报告",
            "slug": "generate-report",
            "category": "stage",
            "description": "根据输入生成结构化报告",
            "enabled": True,
            "inputs": "用户提供的文本 | UTF-8",
            "process": "读取输入并生成包含摘要和结论的 Markdown 报告。",
            "outputs": "report.md | Markdown",
            "gate": "报告包含摘要和结论",
            "exception": "失败后重试一次，仍失败则进入 waiting_user 并请求有效文本",
            "successCriteria": "report.md 存在且包含摘要和结论",
            "failureCriteria": "输入为空或报告字段缺失",
            "timeoutSeconds": 60,
            "maxRetries": 1,
            "requiredArtifacts": "artifacts/report.md | Markdown | 包含摘要和结论",
            "externalSkills": "",
            "instructionTarget": "Agent",
            "allowedActions": "读取输入；写入 artifacts/report.md",
            "prohibitedActions": "访问网络；覆盖其他文件",
            "completionReceipt": "node_id, status, output_path, quality_result",
            "testScenario": "使用固定短文本生成报告",
            "testInput": "tests/fixtures/report-input.txt",
            "testExecution": "运行节点指令并检查 artifacts/report.md",
            "testExpected": "报告包含摘要和结论",
            "testCleanup": "删除测试生成的 artifacts/report.md",
        },
    }
    document["nodes"].append(step)
    document["edges"].append({"sourceNodeID": "start_0", "targetNodeID": "stage_1"})
    return document


def valid_condition_document():
    document = valid_document()
    first = document["nodes"][1]
    first["id"] = "condition_1"
    first["type"] = "condition"
    first["data"].update(
        {
            "title": "判断金额",
            "slug": "check-amount",
            "category": "condition",
            "process": "按金额判断审批路径。",
            "branches": [
                {"id": "if_high", "label": "高金额", "expression": "amount > 1000"},
                {"id": "else", "label": "普通金额", "expression": "默认分支", "isElse": True},
            ],
        }
    )
    high = json.loads(json.dumps(first))
    high.update({"id": "stage_high", "type": "stage"})
    high["data"].update({"title": "高级审批", "slug": "high-approval", "category": "stage"})
    high["data"].pop("branches", None)
    normal = json.loads(json.dumps(high))
    normal["id"] = "stage_normal"
    normal["data"].update({"title": "普通审批", "slug": "normal-approval"})
    document["nodes"].extend([high, normal])
    document["edges"] = [
        {"sourceNodeID": "start_0", "targetNodeID": "condition_1"},
        {"sourceNodeID": "condition_1", "sourcePortID": "if_high", "targetNodeID": "stage_high"},
        {"sourceNodeID": "condition_1", "sourcePortID": "else", "targetNodeID": "stage_normal"},
    ]
    return document


class FlowgramProtocolTests(unittest.TestCase):
    def test_default_payload_has_non_deletable_start_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            payload = load_payload(Path(tmp))
            self.assertEqual(payload["status"]["state"], "draft")
            self.assertEqual(payload["document"]["nodes"][0]["id"], "start_0")

    def test_save_allows_incomplete_draft_and_writes_descriptions(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            document = default_document()
            document["nodes"].append(
                {
                    "id": "stage_draft",
                    "type": "stage",
                    "meta": {"position": {"x": 400, "y": 200}},
                    "data": {"title": "未完成节点", "slug": "draft-node", "enabled": True},
                }
            )
            status, files = persist_workflow(project, {"document": document}, publish=False)
            self.assertEqual(status["state"], "draft")
            self.assertIn(".mate/PROJECT.md", files)
            self.assertTrue((project / ".mate" / "flows" / "draft-node.md").is_file())

    def test_publish_rejects_unreachable_or_untested_node(self):
        with tempfile.TemporaryDirectory() as tmp:
            document = valid_document()
            document["edges"] = []
            document["nodes"][1]["data"]["testExecution"] = ""
            with self.assertRaises(ProtocolError) as raised:
                persist_workflow(Path(tmp), {"document": document}, publish=True)
            message = str(raised.exception)
            self.assertIn("实际执行方法", message)
            self.assertIn("无法从开始节点到达", message)

    def test_publish_rejects_cycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            document = valid_document()
            second = json.loads(json.dumps(document["nodes"][1]))
            second["id"] = "stage_2"
            second["data"]["title"] = "复核报告"
            second["data"]["slug"] = "review-report"
            document["nodes"].append(second)
            document["edges"].extend(
                [
                    {"sourceNodeID": "stage_1", "targetNodeID": "stage_2"},
                    {"sourceNodeID": "stage_2", "targetNodeID": "stage_1"},
                ]
            )
            with self.assertRaises(ProtocolError) as raised:
                persist_workflow(Path(tmp), {"document": document}, publish=True)
            self.assertIn("循环依赖", str(raised.exception))

    def test_publish_creates_event_bound_to_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            persist_workflow(project, {"document": valid_document()}, publish=False)
            status, _ = persist_workflow(project, {"document": valid_document()}, publish=True)
            self.assertEqual(status["state"], "published")
            self.assertEqual(status["revision"], 2)
            self.assertTrue(status["publish_id"])
            self.assertEqual(load_status(project)["publish_id"], status["publish_id"])

    def test_condition_requires_and_persists_each_connected_branch(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            document = valid_condition_document()
            status, _ = persist_workflow(project, {"document": document}, publish=True)
            self.assertEqual(status["state"], "published")
            flow = (project / ".mate" / "flows" / "check-amount.md").read_text(encoding="utf-8")
            self.assertIn("amount > 1000", flow)
            self.assertIn("stage_high", flow)
            self.assertIn("stage_normal", flow)
            document["edges"].pop()
            with self.assertRaises(ProtocolError) as raised:
                persist_workflow(project, {"document": document}, publish=True)
            self.assertIn("未连接分支", str(raised.exception))

    def test_choice_based_condition_requires_comparison_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            document = valid_condition_document()
            branch = document["nodes"][1]["data"]["branches"][0]
            branch.update({"operator": "greater", "value": "", "expression": "输入数值大于 待填写内容"})
            with self.assertRaises(ProtocolError) as raised:
                persist_workflow(Path(tmp), {"document": document}, publish=True)
            self.assertIn("请填写判断内容", str(raised.exception))


class FlowgramServiceTests(unittest.TestCase):
    def test_http_save_publish_and_status(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as dist_tmp:
            project, dist = Path(tmp), Path(dist_tmp)
            (dist / "index.html").write_text("<html>studio</html>", encoding="utf-8")
            server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(project, dist))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{server.server_port}"
            try:
                with urllib.request.urlopen(base + "/api/workflow") as response:
                    self.assertEqual(json.load(response)["document"]["nodes"][0]["id"], "start_0")
                body = json.dumps({"document": valid_document()}).encode()
                request = urllib.request.Request(base + "/api/publish", data=body, method="POST", headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(request) as response:
                    result = json.load(response)
                self.assertEqual(result["status"]["state"], "published")
                with urllib.request.urlopen(base + "/api/status") as response:
                    self.assertEqual(json.load(response)["status"]["publish_id"], result["status"]["publish_id"])
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=2)


class FlowgramPackageTests(unittest.TestCase):
    def test_packager_creates_valid_skill_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            status, _ = persist_workflow(project, {"document": valid_document()}, publish=True)
            evidence = project / ".mate" / "tests" / "evidence" / "stage_1.json"
            evidence.parent.mkdir(parents=True, exist_ok=True)
            evidence.write_text(json.dumps({"result": "passed", "assertions": ["包含摘要", "包含结论"]}), encoding="utf-8")
            digest = hashlib.sha256(evidence.read_bytes()).hexdigest()
            results = {
                "schema_version": "1.0",
                "publish_id": status["publish_id"],
                "revision": status["revision"],
                "results": [
                    {
                        "node_id": "stage_1",
                        "executed": True,
                        "status": "passed",
                        "assertions": ["包含摘要", "包含结论"],
                        "evidence": {"path": ".mate/tests/evidence/stage_1.json", "sha256": digest},
                        "cleanup": "passed",
                    }
                ],
            }
            (project / ".mate" / "tests" / "results.json").write_text(json.dumps(results), encoding="utf-8")
            validator = Path.home() / ".codex" / "skills" / ".system" / "skill-creator" / "scripts" / "quick_validate.py"
            self.assertTrue(validator.is_file(), f"validator missing: {validator}")
            completed = subprocess.run(
                [sys.executable, str(SCRIPTS / "package_flowgram_skill.py"), "--project", str(project), "--validator", str(validator)],
                text=True,
                capture_output=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            final_status = load_status(project)
            self.assertEqual(final_status["state"], "packaged")
            zip_path = project / final_status["zip_path"]
            self.assertTrue(zip_path.is_file())
            self.assertEqual(hashlib.sha256(zip_path.read_bytes()).hexdigest(), final_status["zip_sha256"])


if __name__ == "__main__":
    unittest.main()
