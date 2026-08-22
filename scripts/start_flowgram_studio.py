#!/usr/bin/env python3
"""检查前端依赖并启动 FlowGram 本地服务。"""

from __future__ import annotations

import argparse
import signal
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    app_dir = root / "apps" / "flowgram-skill-studio"
    parser = argparse.ArgumentParser(description="启动 mate-skill 可视化编排器")
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3210)
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--install", action="store_true", help="依赖缺失时执行 npm ci")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()

    if not shutil.which("node") or not shutil.which("npm"):
        print("缺少 Node.js/npm，无法启动 FlowGram Studio。", file=sys.stderr)
        return 2
    node_modules = app_dir / "node_modules"
    if not node_modules.is_dir():
        if not args.install:
            print("前端依赖尚未安装。确认后重试并添加 --install（将执行 npm ci）。", file=sys.stderr)
            return 3
        command = ["npm", "ci"] if (app_dir / "package-lock.json").is_file() else ["npm", "install"]
        subprocess.run(command, cwd=app_dir, check=True)
    if args.rebuild or not (app_dir / "dist" / "index.html").is_file():
        subprocess.run(["npm", "run", "build"], cwd=app_dir, check=True)
    command = [
        sys.executable,
        str(root / "scripts" / "flowgram_service.py"),
        "--project",
        str(args.project.resolve()),
        "--host",
        args.host,
        "--port",
        str(args.port),
    ]
    if args.no_open:
        command.append("--no-open")
    process = subprocess.Popen(command)
    try:
        return process.wait()
    except KeyboardInterrupt:
        process.send_signal(signal.SIGINT)
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=5)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
