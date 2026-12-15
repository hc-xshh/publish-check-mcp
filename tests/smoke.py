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

    # 新平台（公众号）
    send({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
          "params": {"name": "check_draft", "arguments": {
              "platform": "公众号", "title": "我把一个自动重启脚本关了｜一次误杀复盘",
              "body": "短正文。"}}})
    t4 = recv(4)["result"]["content"][0]["text"]
    print(t4[:300])
    ok = ok and ("公众号" in t4) and ("｜" in t4)

    # 发布后复盘
    recs = [
        {"title": "3个数字看清它", "likes": 820, "image_count": 8, "favorites": 500},
        {"title": "这个习惯让我多省", "likes": 950, "image_count": 9, "favorites": 690},
        {"title": "我试了三个月", "likes": 1200, "image_count": 10, "favorites": 880},
        {"title": "懒人一次整理", "likes": 130, "image_count": 3, "favorites": 40},
        {"title": "别急着囤", "likes": 210, "image_count": 4, "favorites": 90},
        {"title": "一年后的真相", "likes": 700, "image_count": 8, "favorites": 430},
        {"title": "算笔账就明白", "likes": 300, "image_count": 5, "favorites": 110},
        {"title": "这点我错了", "likes": 1500, "image_count": 9, "favorites": 900},
    ]
    send({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
          "params": {"name": "summarize_performance", "arguments": {"records": recs}}})
    t5 = recv(5)["result"]["content"][0]["text"]
    print(t5[:900])
    ok = ok and ("中位" in t5) and ("按图片张数" in t5) and ("8–10 张" in t5)
    print("SMOKE_OK" if ok else "SMOKE_FAIL")
    p.terminate()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
