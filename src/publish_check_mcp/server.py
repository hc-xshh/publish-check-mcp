"""publish-check-mcp: 小红书 / 抖音 / 快手 发布前检查（MCP stdio server）。"""
from __future__ import annotations

from typing import Optional

try:  # mcp 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server

from .rules import check_draft as _check_draft
from .rules import platform_limits as _platform_limits
from .rules import scan_claims

mcp = _Server("publish-check-mcp")


@mcp.tool()
def check_draft(platform: str, title: str, body: str = "", tags: Optional[list] = None,
                image_count: Optional[int] = None, duration_seconds: Optional[float] = None) -> str:
    """检查一条小红书 / 抖音 / 快手 草稿能否发布，返回 FAIL / WARN / PASS 清单。

    platform: xiaohongshu（或 xhs / 小红书）、douyin（或 抖音）、kuaishou（或 快手）
    title: 标题（小红书 = 正文第 1 行）
    body: 正文（不含标题行）
    tags: 标签列表，如 ["AI消费", "省钱"]
    image_count: 图片张数（可选）
    duration_seconds: 视频时长秒数（可选）
    """
    try:
        return _check_draft(platform, title, body, tags=tags, image_count=image_count,
                            duration_seconds=duration_seconds)
    except Exception as e:
        return f"检查失败：{type(e).__name__}: {e}"


@mcp.tool()
def platform_limits(platform: str = "") -> str:
    """列出平台的规格：标题字数、正文长度、图片张数上限、比例、标签数、发布建议。

    platform 留空返回三个平台的完整规格；也可只传 xiaohongshu / douyin / kuaishou。
    """
    return _platform_limits(platform)


@mcp.tool()
def check_claims(text: str) -> str:
    """扫描广告法极限词与站外引流词，返回命中词和上下文（命中只是线索，要回上下文判断）。"""
    hits = scan_claims(text)
    if not hits:
        return "未命中极限词 / 引流词。"
    lines = [f"命中 {len(hits)} 处（同一词多处只列首处）："]
    seen = set()
    for group, w, ctx in hits:
        if (group, w) in seen:
            continue
        seen.add((group, w))
        lines.append(f"- {group}「{w}」 …{ctx}…")
    lines.append("提示：词表覆盖常见广告法极限词与引流词，不等于平台完整词库；命中的词回上下文判断。")
    return "\n".join(lines)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
