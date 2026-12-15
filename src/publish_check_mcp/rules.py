"""发布前检查规则：小红书 / 抖音 / 快手 / 公众号 / 知乎 / B站。

规则来自平台公开规则与入口规格 + 作者一手样本，非平台官方口径；
硬上限是能确认的平台限制，推荐区间来自样本与常见实践。
"""
from __future__ import annotations

import re
import statistics

PLATFORMS = {
    "xiaohongshu": {
        "label": "小红书",
        "title_hard": 20,
        "title_recommend": 12,
        "body_min": 120,
        "body_max": 280,
        "body_recommend": (150, 250),
        "tags_recommend": (5, 6),
        "image_recommend": (8, 10),
        "image_max": 18,
        "duration_recommend": None,
        "duration_hard": None,
        "ratio": "3:4（1080×1440）",
        "notes": [
            "图文推荐 8–10 张（封面 + 7–9 要点页）：样本里 8–10 图点赞中位 895，2–4 图只有 138",
            "标题 ≤12 字为佳（≤10 字中位 820，19–25 字 218）；平台上限 20 字",
            "正文 150–250 字；信息在图里，正文写 现象 → 判断 → 动作",
            "正文收尾：收藏引导 + 观点提问 + 转发引导；标签 5–6 个",
            "封面用真实照片压暗 + 超大标题，不用 AI 生成图 / 纯色底；版式细则见 xhs-tuwen-layout 技能",
        ],
    },
    "douyin": {
        "label": "抖音",
        "title_hard": None,
        "title_recommend": 30,
        "body_min": None,
        "body_max": None,
        "body_recommend": None,
        "tags_recommend": (2, 5),
        "image_recommend": None,
        "image_max": 35,
        "duration_recommend": None,
        "duration_hard": None,
        "ratio": "推荐 3:4 或 4:3，单张宽高比不超过 1:2",
        "notes": [
            "图文 ≤35 张，单张 ≤50MB，支持 jpg/png/webp（不支持 gif）",
            "标题按搜索意图写；话题在描述末尾以 # 触发候选、按名字精确选",
            "定时发布：当前时间 +2 小时 ~ +14 天",
            "形态必须轮换（清单 / 单款深读 / 评测金句 / 数据反差），固定模板日更是违规画像",
            "AI 生成内容要做自主声明",
        ],
    },
    "kuaishou": {
        "label": "快手",
        "title_hard": None,
        "title_recommend": 30,
        "body_min": None,
        "body_max": None,
        "body_recommend": None,
        "tags_recommend": (2, 4),
        "image_recommend": None,
        "image_max": 31,
        "duration_recommend": (15, 60),
        "duration_hard": 3600,
        "ratio": "竖屏 1080×1920",
        "notes": [
            "图文 ≤31 张；视频 ≤1 小时、≤12GB、最高 8K，推荐 1080p",
            "时长 15–60 秒；情感 / 音乐类 25–40 秒最稳（完播率权重高）",
            "结尾要有落点（一句话收束 + 0.8 秒淡出）",
            "20:00–21:00 是这类内容的活跃段",
        ],
    },
    "wechat": {
        "label": "公众号",
        "title_hard": None,
        "title_recommend": 20,
        "body_min": None,
        "body_max": None,
        "body_recommend": None,
        "tags_recommend": None,
        "image_recommend": None,
        "image_max": None,
        "duration_recommend": None,
        "duration_hard": None,
        "ratio": "封面 2.35:1（900×383）；正文至少 1 张图",
        "notes": [
            "标题不用「｜」、不带系列名编号前缀；主张放最前面（列表只露前 20 来字）",
            "正文只认 ## / ### / **粗体** / - / > / ![]()；表格要转成图片；行内代码反引号不渲染，直接写文字",
            "有序列表写成 1、2、（编辑器转换会多出空项）",
            "约 2000 字要配 1–2 张信息图 + 10–20 处加粗（加粗不超过 1/5 段）",
            "封面发表后不能改（只能删文重发）→ 发前定好；正文不贴裸 URL，走「阅读原文」",
            "AI 声明填右侧栏「创作来源」，正文不要重复写",
            "发布前自检：读者视角（含「我」段落 ≤1/3）+ 去 AI 味",
        ],
    },
    "zhihu": {
        "label": "知乎",
        "title_hard": None,
        "title_recommend": None,
        "body_min": 1200,
        "body_max": 3200,
        "body_recommend": (1500, 2600),
        "tags_recommend": None,
        "image_recommend": None,
        "image_max": None,
        "duration_recommend": None,
        "duration_hard": None,
        "ratio": "配图：对照表 / 结构图 / 时间轴（不用 AI 生图、不用纯色底）",
        "notes": [
            "1500–2600 字；第一屏给结论和数字；配 2 段可复制代码或一张对照表",
            "正文不放可点外链、不放第三方平台入口（提名字可以，但只提最轻一档）",
            "结尾写 AI 辅助创作声明，发布时勾「包含 AI 辅助创作」",
            "不要 Markdown 反引号（知乎不渲染行内代码）→ 代码用行首缩进或空行分段",
            "选题：先读问题描述全文，记回答数 / 关注数 / 浏览数；挑竞争弱、浏览大的；同一问题不重复答",
            "不自动化发布：《知乎社区规范》禁止绕过正常流程的批量发布 / 机器生成内容",
        ],
    },
    "bilibili": {
        "label": "B站",
        "title_hard": None,
        "title_recommend": None,
        "body_min": None,
        "body_max": None,
        "body_recommend": None,
        "tags_recommend": None,
        "image_recommend": None,
        "image_max": None,
        "duration_recommend": (180, 300),
        "duration_hard": 36000,
        "ratio": "封面 16:9，≥1280×720",
        "notes": [
            "视频 ≤10 小时、单文件 ≤8GB；4K 只收 H.264/H.265；推荐 1080p60",
            "形态：3–5 分钟；第 1 秒给成品或承诺；画面切换 ≥3 次/分钟；「能拿走的东西」型收藏率最高",
            "封面只留 主标题 + 一句副题；合集标题 ≤16 字符、别用 emoji",
            "标题里写的清晰度必须和实际一致（1080p 别写 4K）；外文地名投稿前核音译",
            "签名 / 简介不放链接、二维码、邀请码、「扫码加入 / 付费加入」；只写「名字 + 一句解决什么」",
            "定时发布：提交后 +2 小时 ~ +15 天；网页端只能选 5 分钟的倍数；到点只发已过审的稿",
        ],
    },
}

ALIASES = {
    "xhs": "xiaohongshu", "xiaohongshu": "xiaohongshu", "小红书": "xiaohongshu",
    "dy": "douyin", "douyin": "douyin", "抖音": "douyin",
    "ks": "kuaishou", "kuaishou": "kuaishou", "快手": "kuaishou",
    "wx": "wechat", "wechat": "wechat", "wechat-mp": "wechat", "wechat_mp": "wechat",
    "公众号": "wechat", "微信公众号": "wechat", "微信": "wechat",
    "zhihu": "zhihu", "知乎": "zhihu",
    "bili": "bilibili", "bilibili": "bilibili", "b站": "bilibili", "B站": "bilibili", "哔哩哔哩": "bilibili",
}

EXTREME_WORDS = [
    "最佳", "最好", "最强", "最优", "最高级", "最先进", "最便宜", "最低价", "史上最",
    "第一", "No.1", "唯一", "独一无二", "首个", "首创", "顶级", "顶尖", "极致", "极品",
    "国家级", "世界级", "全球领先", "绝对", "100%", "百分百", "万能", "永久", "终身",
    "史无前例", "前所未有", "根治", "彻底", "必买", "秒杀", "稳赚", "保本", "包治", "药到病除",
]

DRIVE_WORDS = ["加微信", "加v", "加V", "私信领取", "扫码", "点击链接", "免费领取", "主页领取", "私信我"]

EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def normalize_platform(platform: str) -> str:
    key = (platform or "").strip()
    return ALIASES.get(key) or ALIASES.get(key.lower(), key.lower())


def _len(text: str) -> int:
    return len(re.sub(r"\s", "", text or ""))


def scan_claims(text: str):
    """Return list of (group, word, context) hits for 极限词 / 引流词."""
    hits = []
    if not text:
        return hits
    for group, words in (("极限词", EXTREME_WORDS), ("引流词", DRIVE_WORDS)):
        for w in words:
            for m in re.finditer(re.escape(w), text):
                i = m.start()
                ctx = text[max(0, i - 16): i + len(w) + 16].replace("\n", " ")
                hits.append((group, w, ctx))
    return hits


def check_draft(platform: str, title: str, body: str = "", tags=None,
                image_count=None, duration_seconds=None) -> str:
    p = normalize_platform(platform)
    if p not in PLATFORMS:
        return (f"不认识的平台：{platform!r}。可用：xiaohongshu / douyin / kuaishou / "
                "wechat / zhihu / bilibili（也认 小红书 / 抖音 / 快手 / 公众号 / 知乎 / B站）。")
    cfg = PLATFORMS[p]
    tags = list(tags or [])
    title = (title or "").strip()
    body = (body or "").strip()
    fails, warns, passes = [], [], []

    # 标题
    n = _len(title)
    if n == 0:
        if p in ("xiaohongshu", "douyin", "wechat", "bilibili"):
            fails.append("标题为空。")
        else:
            warns.append("没有提供标题。")
    else:
        if cfg["title_hard"] and n > cfg["title_hard"]:
            fails.append(f"标题 {n} 字，超过{cfg['label']}上限 {cfg['title_hard']} 字 → 压到 ≤{cfg['title_recommend']} 字。")
        elif cfg["title_recommend"] and n > cfg["title_recommend"]:
            warns.append(f"标题 {n} 字，超过建议的 ≤{cfg['title_recommend']} 字 → 越短越好。")
        elif cfg["title_recommend"]:
            passes.append(f"标题 {n} 字，在建议范围内（≤{cfg['title_recommend']}）。")
        else:
            passes.append(f"标题 {n} 字（该平台未设推荐字数）。")
        if p == "xiaohongshu" and EMOJI_RE.search(title):
            warns.append("标题里有 emoji：封面渲染常出现黑白符号 / 风格割裂，建议去掉。")
        if not re.search(r"\d", title):
            warns.append("标题里没有具体数字或结果，钩子偏弱（不是必须，但数字通常更抓人）。")
        if title.count("！") >= 2 or title.count("!") >= 2:
            warns.append("标题里有连续感叹号，显得用力过猛。")
        if p == "wechat" and ("｜" in title or "|" in title):
            warns.append("公众号标题不用「｜」（列表里也容易断行）。")

    # 正文
    bn = _len(body)
    if bn == 0:
        warns.append("正文为空。")
    else:
        if cfg["body_recommend"]:
            lo, hi = cfg["body_recommend"]
            if cfg["body_min"] and bn < cfg["body_min"]:
                warns.append(f"正文 {bn} 字，短于可接受下限 {cfg['body_min']} 字（推荐 {lo}–{hi}）。")
            elif bn < lo:
                warns.append(f"正文 {bn} 字，略短于推荐区间 {lo}–{hi} 字。")
            elif cfg["body_max"] and bn > cfg["body_max"]:
                warns.append(f"正文 {bn} 字，超过可接受上限 {cfg['body_max']} 字（推荐 {lo}–{hi}）。")
            elif bn > hi:
                warns.append(f"正文 {bn} 字，略长于推荐区间 {lo}–{hi} 字。")
            else:
                passes.append(f"正文 {bn} 字，落在推荐区间 {lo}–{hi}。")
        else:
            passes.append(f"正文 {bn} 字（该平台无推荐字数区间）。")
        if p == "xiaohongshu" and not any(k in body for k in ("收藏", "点个赞", "评论区", "转发")):
            warns.append("小红书正文没看到收尾动作（收藏引导 / 观点提问 / 转发引导）。")

    # 标签
    if tags:
        if cfg["tags_recommend"]:
            lo, hi = cfg["tags_recommend"]
            if len(tags) < lo:
                warns.append(f"标签 {len(tags)} 个，少于建议的 {lo}–{hi} 个。")
            elif len(tags) > hi:
                warns.append(f"标签 {len(tags)} 个，多于建议的 {lo}–{hi} 个（只留相关的）。")
            else:
                passes.append(f"标签 {len(tags)} 个，在建议范围 {lo}–{hi}。")
        else:
            passes.append(f"标签 {len(tags)} 个（该平台未设标签数建议）。")
    elif cfg["tags_recommend"]:
        warns.append("没有提供标签。")

    # 图片
    if image_count is not None:
        if cfg["image_max"] and image_count > cfg["image_max"]:
            fails.append(f"图片 {image_count} 张，超过{cfg['label']}上限 {cfg['image_max']} 张。")
        elif cfg["image_recommend"]:
            lo, hi = cfg["image_recommend"]
            if image_count < lo:
                warns.append(f"图片 {image_count} 张，少于推荐的 {lo}–{hi} 张（样本里 2–4 图表现最差）。")
            elif image_count > hi:
                warns.append(f"图片 {image_count} 张，多于推荐的 {lo}–{hi} 张，确认每页只讲一件事。")
            else:
                passes.append(f"图片 {image_count} 张，落在推荐区间 {lo}–{hi}。")
        else:
            passes.append(f"图片 {image_count} 张（该平台未设张数建议）。")

    # 时长
    if duration_seconds is not None and duration_seconds > 0:
        dh = cfg["duration_hard"]
        dr = cfg["duration_recommend"]
        if dh and duration_seconds > dh:
            fails.append(f"时长 {duration_seconds:.0f} 秒，超过{cfg['label']}上限 {dh:.0f} 秒。")
        elif dr:
            lo, hi = dr
            if lo <= duration_seconds <= hi:
                passes.append(f"时长 {duration_seconds:.0f} 秒，落在推荐区间 {lo}–{hi} 秒。")
            else:
                warns.append(f"时长 {duration_seconds:.0f} 秒，建议 {lo}–{hi} 秒。")
        else:
            passes.append(f"时长 {duration_seconds:.0f} 秒（该平台未设推荐时长区间）。")

    # 合规词
    hits = scan_claims(f"{title}\n{body}")
    if hits:
        seen, shown = set(), []
        for group, w, ctx in hits:
            if (group, w) in seen:
                continue
            seen.add((group, w))
            shown.append(f"{group}「{w}」 …{ctx}…")
        warns.append(f"命中 {len(shown)} 个风险词（回上下文判断，未必都违规）：" + "；".join(shown[:8]))

    lines = [f"平台：{cfg['label']}（{p}）"]
    ok = len(fails) == 0
    lines.append("结论：" + ("可发（无硬伤）" if ok else f"有 {len(fails)} 处必须改"))
    if fails:
        lines += ["", "❌ FAIL"] + [f"- {x}" for x in fails]
    if warns:
        lines += ["", "⚠️ WARN"] + [f"- {x}" for x in warns]
    if passes:
        lines += ["", "✅ PASS"] + [f"- {x}" for x in passes]
    lines += ["", "说明：字数按去空白后的字符数算；失败项是硬伤，警告项回上下文判断。"]
    return "\n".join(lines)


def platform_limits(platform: str = "") -> str:
    keys = [normalize_platform(platform)] if platform else list(PLATFORMS)
    out = []
    for k in keys:
        if k not in PLATFORMS:
            out.append(f"不认识的平台：{platform!r}。可用：xiaohongshu / douyin / kuaishou / "
                       "wechat / zhihu / bilibili。")
            continue
        c = PLATFORMS[k]
        out.append(f"[{c['label']} / {k}]")
        if c["ratio"]:
            out.append(f"- 比例 / 规格：{c['ratio']}")
        if c["title_hard"]:
            out.append(f"- 标题：建议 ≤{c['title_recommend']} 字，上限 {c['title_hard']} 字")
        elif c["title_recommend"]:
            out.append(f"- 标题：建议 ≤{c['title_recommend']} 字")
        if c["body_recommend"]:
            lo, hi = c["body_recommend"]
            out.append(f"- 正文：推荐 {lo}–{hi} 字")
        if c["image_recommend"]:
            lo, hi = c["image_recommend"]
            out.append(f"- 图片：推荐 {lo}–{hi} 张，上限 {c['image_max']} 张")
        elif c["image_max"]:
            out.append(f"- 图片：上限 {c['image_max']} 张")
        if c["tags_recommend"]:
            tlo, thi = c["tags_recommend"]
            out.append(f"- 标签：建议 {tlo}–{thi} 个")
        if c["duration_recommend"]:
            dlo, dhi = c["duration_recommend"]
            out.append(f"- 时长：推荐 {dlo}–{dhi} 秒")
        for n in c["notes"]:
            out.append(f"  · {n}")
        out.append("")
    return "\n".join(out).strip()


# ---------------------------------------------------------------------------
# 发布后复盘：把每条内容的点赞 / 收藏 / 图片数 / 时长汇总成中位数与分组对比
# ---------------------------------------------------------------------------

def _pick(row: dict, *names):
    for n in names:
        if n in row and row[n] is not None:
            return row[n]
    return None


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _median(rows, key):
    vals = [r[key] for r in rows if r.get(key) is not None]
    return statistics.median(vals) if vals else None


def _fmt(x):
    if x is None:
        return "—"
    return f"{x:.0f}" if float(x).is_integer() else f"{x:.1f}"


def summarize_performance(records) -> str:
    """汇总发布后数据并输出中位数 / 分组对比。

    records: 列表，每条一个 dict。
      必填（至少一个）：likes 或 点赞
      可选：favorites / 收藏，comments / 评论，image_count / 图片数，
            title / 标题，duration_seconds / 时长（秒），date / 日期
    """
    if isinstance(records, dict):
        records = records.get("records") or records.get("items") or []
    if not records:
        return ("没有记录。传一个列表，每条带 likes（点赞），可选 favorites / image_count / "
                "title / duration_seconds / date。")

    rows = []
    skipped = 0
    for r in records:
        if not isinstance(r, dict):
            skipped += 1
            continue
        likes = _num(_pick(r, "likes", "点赞", "likes_count"))
        if likes is None:
            skipped += 1
            continue
        rows.append({
            "likes": likes,
            "favorites": _num(_pick(r, "favorites", "收藏", "favs", "favorites_count")),
            "comments": _num(_pick(r, "comments", "评论", "comments_count")),
            "image_count": _num(_pick(r, "image_count", "图片数", "images")),
            "title": str(_pick(r, "title", "标题") or ""),
            "duration": _num(_pick(r, "duration_seconds", "时长", "时长秒", "duration")),
            "date": str(_pick(r, "date", "日期") or ""),
        })
    if not rows:
        return "没有可用的记录：每条至少要有一个能转成数字的 likes（点赞）。"

    lines = []
    n = len(rows)
    likes_vals = [r["likes"] for r in rows]
    lines.append(f"样本 n={n}（跳过 {skipped} 条缺点赞的）")
    lines.append(f"点赞：中位 {_fmt(statistics.median(likes_vals))}｜均值 "
                 f"{_fmt(statistics.mean(likes_vals))}｜最高 {_fmt(max(likes_vals))}｜"
                 f"最低 {_fmt(min(likes_vals))}")

    fav_rows = [r for r in rows if r["favorites"] is not None]
    if fav_rows:
        ratios = [r["favorites"] / r["likes"] for r in fav_rows if r["likes"] > 0]
        if ratios:
            lines.append(f"收藏 / 点赞比：中位 {statistics.median(ratios):.2f}（n={len(ratios)}）")

    if n < 5:
        lines.append("")
        lines.append("⚠️ 总样本 <5：只报数字，不做分组对比结论。")
    else:
        imgs = [r for r in rows if r["image_count"] is not None]
        if imgs:
            buckets = [("≤4 张", 0, 4), ("5–7 张", 5, 7), ("8–10 张", 8, 10), (">10 张", 11, 10 ** 6)]
            lines.append("")
            lines.append("按图片张数：")
            for label, lo, hi in buckets:
                b = [r for r in imgs if lo <= r["image_count"] <= hi]
                if not b:
                    continue
                note = "（n<5，不下结论）" if len(b) < 5 else ""
                lines.append(f"  {label}  n={len(b)}  点赞中位 {_fmt(_median(b, 'likes'))}{note}")

        titled = [r for r in rows if r["title"]]
        if len(titled) >= 5:
            buckets = [("≤10 字", 0, 10), ("11–15 字", 11, 15), ("16–20 字", 16, 20), (">20 字", 21, 10 ** 6)]
            lines.append("")
            lines.append("按标题字数：")
            for label, lo, hi in buckets:
                b = [r for r in titled if lo <= _len(r["title"]) <= hi]
                if not b:
                    continue
                note = "（n<5，不下结论）" if len(b) < 5 else ""
                lines.append(f"  {label}  n={len(b)}  点赞中位 {_fmt(_median(b, 'likes'))}{note}")

        durs = [r for r in rows if r["duration"] is not None]
        if durs:
            buckets = [("<15 秒", 0, 14), ("15–24 秒", 15, 24), ("25–40 秒", 25, 40),
                       ("41–60 秒", 41, 60), (">60 秒", 61, 10 ** 6)]
            lines.append("")
            lines.append("按时长：")
            for label, lo, hi in buckets:
                b = [r for r in durs if lo <= r["duration"] <= hi]
                if not b:
                    continue
                note = "（n<5，不下结论）" if len(b) < 5 else ""
                lines.append(f"  {label}  n={len(b)}  点赞中位 {_fmt(_median(b, 'likes'))}{note}")

    ranked = sorted(rows, key=lambda r: r["likes"], reverse=True)

    def desc(r):
        bits = [f"{_fmt(r['likes'])} 赞"]
        if r["image_count"] is not None:
            bits.append(f"{_fmt(r['image_count'])} 图")
        if r["duration"] is not None:
            bits.append(f"{_fmt(r['duration'])} 秒")
        t = f"《{r['title']}》" if r["title"] else ""
        return f"{t}{'，'.join(bits)}"

    lines.append("")
    lines.append("点赞最高 3 条：")
    lines += [f"  - {desc(r)}" for r in ranked[:3]]
    if n > 3:
        lines.append("点赞最低 3 条：")
        lines += [f"  - {desc(r)}" for r in ranked[-3:][::-1]]

    lines.append("")
    lines.append("注意：这是同一账号内部的横向对比，不构成因果；分组样本 <5 只看方向别下结论。")
    return "\n".join(lines)
