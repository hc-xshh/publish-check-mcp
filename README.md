# publish-check-mcp

六个平台（小红书 / 抖音 / 快手 / 公众号 / 知乎 / B站）的发布前检查 + 发布后复盘 MCP 服务（stdio）。写完一条内容，发之前让它过一遍：字数、张数、标签、平台上限、广告法极限词；发完之后把数据丢给它：中位数、分组对比、最好最差。

> 规则来自平台公开规则与入口规格 + 作者一手样本（非平台官方口径）；命中只是线索，回上下文判断。

## 工具

- `check_draft(platform, title, body="", tags=[], image_count=None, duration_seconds=None)` — 输出 **FAIL / WARN / PASS** 清单
- `platform_limits(platform="")` — 查各平台规格（标题字数、正文长度、图片上限、比例、标签数、时长、发布建议）
- `check_claims(text)` — 扫广告法极限词与站外引流词，返回命中词 + 上下文
- `summarize_performance(records)` — 发布后复盘：点赞中位 / 均值 / 收藏点赞比，按图片张数、标题字数、时长分组对比，最好最差 3 条；分组样本 <5 标注不下结论

`platform` 可写 `xiaohongshu` / `douyin` / `kuaishou` / `wechat` / `zhihu` / `bilibili`，也认中文：小红书 / 抖音 / 快手 / 公众号 / 知乎 / B站。

## 装法

本地（uv）：

```json
{
  "mcpServers": {
    "publish-check-mcp": {
      "command": "uvx",
      "args": ["publish-check-mcp"]
    }
  }
}
```

魔搭 MCP 广场托管（streamable HTTP，免费）：<https://modelscope.cn/mcp/servers/xiangshanhaha/publish-check-mcp>
接入地址：`https://mcp.api-inference.modelscope.net/507be7e8155e4b/mcp`

```json
{
  "mcpServers": {
    "publish-check-mcp": {
      "type": "streamable_http",
      "url": "https://mcp.api-inference.modelscope.net/507be7e8155e4b/mcp"
    }
  }
}
```

## 规则速览

| | 小红书 | 抖音 | 快手 | 公众号 | 知乎 | B站 |
|---|---|---|---|---|---|---|
| 标题 | ≤12 字为佳（上限 20） | 按搜索意图写 | 短句 + 情绪点 | ≤20 字、不用「｜」 | — | 与实际画质一致 |
| 正文 | 150–250 字 | — | — | 至少 1 张图；~2000 字要图 + 加粗 | 1500–2600 字 | — |
| 图片 | 推荐 8–10 张，上限 18 | 上限 35 张，单张 ≤50MB | 上限 31 张 | 表格要转图 | 对照表 / 结构图 | 封面 16:9 ≥1280×720 |
| 比例 | 3:4（1080×1440） | 3:4 / 4:3，宽高比 ≤1:2 | 竖屏 1080×1920 | 封面 2.35:1 | — | — |
| 标签 | 5–6 个 | 2–5 个 | 2–4 个 | — | — | 合集标题 ≤16 字符 |
| 视频 | — | — | ≤1 小时 / ≤12GB；15–60 秒 | — | — | ≤10 小时 / ≤8GB；推荐 3–5 分钟 |

## 扫出来长什么样

```
平台：小红书（xiaohongshu）
结论：有 1 处必须改

❌ FAIL
- 标题 22 字，超过小红书上限 20 字 → 压到 ≤12 字。

⚠️ WARN
- 正文 86 字，短于可接受下限 120 字（推荐 150–250）。
- 命中 1 个风险词：极限词「最好」 …最好用的省钱法…

✅ PASS
- 标签 6 个，在建议范围 5–6。
- 图片 8 张，落在推荐区间 8–10。
```

复盘输出：

```
样本 n=8（跳过 0 条缺点赞的）
点赞：中位 760｜均值 726｜最高 1500｜最低 130
收藏 / 点赞比：中位 0.60（n=8）

按图片张数：
  ≤4 张  n=2  点赞中位 170（n<5，不下结论）
  8–10 张  n=5  点赞中位 950

点赞最高 3 条：
  - 《这点我错了》1500 赞，9 图
```

## 不是什么

- 不是平台官方审核工具，不保证过审、不保证限流与否。
- 不代你发布，不碰登录态和浏览器。

## 开发

```bash
uv build
uv run publish-check-mcp
python3 tests/smoke.py
```

## License

MIT
