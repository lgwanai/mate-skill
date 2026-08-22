#!/usr/bin/env python3
"""为 FlowGram Studio 提供静态页面与本地文件 API。"""

from __future__ import annotations

import argparse
import json
import mimetypes
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from flowgram_protocol import ProtocolError, load_payload, load_status, persist_workflow


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False) + "\n").encode("utf-8")


def make_handler(project_dir: Path, dist_dir: Path):
    class Handler(BaseHTTPRequestHandler):
        server_version = "mate-flowgram/0.1"

        def _send_json(self, value: object, status: int = 200) -> None:
            body = json_bytes(value)
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> dict:
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError as exc:
                raise ProtocolError(["Content-Length 无效"]) from exc
            if length <= 0 or length > 10 * 1024 * 1024:
                raise ProtocolError(["请求体为空或超过 10MB"])
            try:
                value = json.loads(self.rfile.read(length))
            except json.JSONDecodeError as exc:
                raise ProtocolError([f"JSON 无法解析: {exc}"]) from exc
            if not isinstance(value, dict):
                raise ProtocolError(["请求体必须是 JSON 对象"])
            return value

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path == "/api/workflow":
                try:
                    self._send_json(load_payload(project_dir))
                except ProtocolError as exc:
                    self._send_json({"ok": False, "errors": exc.errors}, HTTPStatus.UNPROCESSABLE_ENTITY)
                return
            if path == "/api/status":
                self._send_json({"ok": True, "status": load_status(project_dir)})
                return
            self._serve_static(path)

        def do_PUT(self) -> None:  # noqa: N802
            if urlparse(self.path).path != "/api/workflow":
                self._send_json({"ok": False, "error": "Not found"}, HTTPStatus.NOT_FOUND)
                return
            self._persist(False)

        def do_POST(self) -> None:  # noqa: N802
            if urlparse(self.path).path != "/api/publish":
                self._send_json({"ok": False, "error": "Not found"}, HTTPStatus.NOT_FOUND)
                return
            self._persist(True)

        def _persist(self, publish: bool) -> None:
            try:
                status, files = persist_workflow(project_dir, self._read_json(), publish=publish)
            except ProtocolError as exc:
                self._send_json({"ok": False, "errors": exc.errors}, HTTPStatus.UNPROCESSABLE_ENTITY)
                return
            except OSError as exc:
                self._send_json({"ok": False, "errors": [f"写入失败: {exc}"]}, HTTPStatus.INTERNAL_SERVER_ERROR)
                return
            self._send_json({"ok": True, "status": status, "files": files})

        def _serve_static(self, request_path: str) -> None:
            relative = unquote(request_path).lstrip("/") or "index.html"
            candidate = (dist_dir / relative).resolve()
            try:
                candidate.relative_to(dist_dir.resolve())
            except ValueError:
                self.send_error(HTTPStatus.FORBIDDEN)
                return
            if not candidate.is_file():
                candidate = dist_dir / "index.html"
            if not candidate.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "前端未构建，请先运行 npm run build")
                return
            body = candidate.read_bytes()
            content_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type + ("; charset=utf-8" if content_type.startswith("text/") else ""))
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache" if candidate.name == "index.html" else "public, max-age=3600")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, fmt: str, *args: object) -> None:
            sys.stderr.write("[mate-flowgram] " + fmt % args + "\n")

    return Handler


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="启动 mate-skill FlowGram 本地编排器")
    parser.add_argument("--project", required=True, type=Path, help="数字员工项目目录")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3210)
    parser.add_argument("--dist", type=Path, default=root / "apps" / "flowgram-skill-studio" / "dist")
    parser.add_argument("--no-open", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.host not in {"127.0.0.1", "localhost", "::1"}:
        print("为避免未授权访问，本服务只允许监听本机回环地址。", file=sys.stderr)
        return 2
    dist_dir = args.dist.resolve()
    if not (dist_dir / "index.html").is_file():
        print(f"前端构建不存在: {dist_dir / 'index.html'}", file=sys.stderr)
        return 2
    server = ThreadingHTTPServer((args.host, args.port), make_handler(args.project.resolve(), dist_dir))
    url = f"http://{args.host}:{server.server_port}"
    print(json.dumps({"event": "ready", "url": url, "project": str(args.project.resolve())}, ensure_ascii=False), flush=True)
    if not args.no_open:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

