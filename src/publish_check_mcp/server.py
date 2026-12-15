"""publish-check-mcp: 六平台（小红书 / 抖音 / 快手 / 公众号 / 知乎 / B站）发布前检查 + 发布后复盘（MCP stdio server）。"""
from __future__ import annotations

from typing import Optional

try:  # mcp 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server

from .rules import check_draft as _check_draft
from .rules import platform_limits as _platform_limits
from .rules import scan_claims, summarize_performance as _summarize

mcp = _Server("publish-check-mcp")


@mcp.tool()
def check_draft(platform: str, title: str, body: str = "", tags: Optional[list] = None,
                image_count: Optional[int] = None, duration_seconds: Optional[float] = None) -> str:
    """检查一条草稿能否发布（小红书 / 抖音 / 快手 / 公众号 / 知乎 / B站），返回 FAIL / WARN / PASS 清单。

    platform: xiaohongshu（或 xhs / 小红书）、douyin（或 抖音）、kuaishou（或 快手）、
              wechat（或 公众号）、zhihu（或 知乎）、bilibili（或 B站）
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
    """列出六个平台的规格：标题字数、正文长度、图片张数上限、比例、标签数、时长与发布建议。

    platform 留空返回全部；也可只传 xiaohongshu / douyin / kuaishou / wechat / zhihu / bilibili。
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


@mcp.tool()
def summarize_performance(records: list) -> str:
    """汇总已发布内容的数据：点赞中位数、收藏/点赞比、按图片张数 / 标题字数 / 时长的分组对比、最好最差 3 条。

    records: 列表，每条一个 dict，字段：
      likes 或 点赞（必填）；可选 favorites / 收藏、comments / 评论、
      image_count / 图片数、title / 标题、duration_seconds / 时长（秒）、date / 日期
    示例：[{"title":"3个数字","likes":820,"image_count":8},{"title":"懒人省钱","likes":138,"image_count":3}]
    分组样本 <5 会标注「不下结论」；总样本 <5 只报数字。对比是同账号内部横向对比，不构成因果。
    """
    try:
        return _summarize(records)
    except Exception as e:
        return f"汇总失败：{type(e).__name__}: {e}"


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
