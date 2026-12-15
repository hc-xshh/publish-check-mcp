#!/usr/bin/env python3
"""无依赖 stdio SMOKE 测试：initialize → tools/list → check_draft 调用。"""
import json
import subprocess
import sys
import threading
import queue

SAMPLE = "## 结论\n随着数字化的发展，最好用的工具就是它。"


def main() -> int:
    cmd = sys.argv[1:] or [sys.executable, "-m", "publish_check_mcp.server"]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    q: "queue.Queue[str]" = queue.Queue()

    def reader():
        for line in p.stdout:
            q.put(line)
        q.put("")

    threading.Thread(target=reader, daemon=True).start()

    def send(obj):
        p.stdin.write(json.dumps(obj, ensure_ascii=False) + "\n")
        p.stdin.flush()

    def recv(id_):
        while True:
            line = q.get(timeout=60)
            if not line:
                raise RuntimeError("server closed stdout; stderr=" + p.stderr.read())
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            if msg.get("id") == id_:
                return msg

    send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
          "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                     "clientInfo": {"name": "smoke", "version": "0.1"}}})
    init = recv(1)
    assert "result" in init, init
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    tools = recv(2)
    names = [t["name"] for t in tools["result"]["tools"]]
    print("tools:", names)

    send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
          "params": {"name": "check_draft", "arguments": {
              "platform": "xiaohongshu", "title": "这个最好用的省钱方法你一定要知道而且还特别简单好用", "body": "短正文。",
              "tags": ["省钱"], "image_count": 3}}})
    res = recv(3)
    text = res["result"]["content"][0]["text"]
    print(text[:800])
    ok = ("FAIL" in text) and ("最好" in text) and ("WARN" in text)
    print("SMOKE_OK" if ok else "SMOKE_FAIL")
    p.terminate()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
