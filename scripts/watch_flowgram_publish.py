#!/usr/bin/env python3
"""等待页面发布事件，供当前 Agent 与本地页面联动。"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from flowgram_protocol import load_status


def main() -> int:
    parser = argparse.ArgumentParser(description="轮询 FlowGram 发布状态")
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--after-revision", type=int, default=0)
    parser.add_argument("--timeout", type=float, default=3600)
    parser.add_argument("--interval", type=float, default=0.5)
    args = parser.parse_args()
    deadline = time.monotonic() + args.timeout if args.timeout > 0 else None
    while deadline is None or time.monotonic() < deadline:
        status = load_status(args.project)
        if status.get("state") == "published" and int(status.get("revision", 0)) > args.after_revision:
            print(json.dumps({"event": "published", "status": status}, ensure_ascii=False), flush=True)
            return 0
        time.sleep(max(args.interval, 0.1))
    print(json.dumps({"event": "timeout", "after_revision": args.after_revision}, ensure_ascii=False), flush=True)
    return 3


if __name__ == "__main__":
    raise SystemExit(main())

