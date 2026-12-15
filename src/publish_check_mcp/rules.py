"""发布前检查规则：小红书 / 抖音 / 快手（规则多为作者一手样本与平台公开入口规则）。"""
from __future__ import annotations

import re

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
        "ratio": "3:4（1080×1440）",
        "notes": [
            "图文推荐 8–10 张（封面 + 7–9 要点页）：样本里 8–10 图点赞中位 895，2–4 图只有 138",
            "标题 ≤12 字为佳（≤10 字中位 820，19–25 字 218）；平台上限 20 字",
            "正文 150–250 字；信息在图里，正文写 现象 → 判断 → 动作",
            "正文收尾：收藏引导 + 观点提问 + 转发引导；标签 5–6 个",
            "封面用真实照片压暗 + 超大标题，不用 AI 生成图 / 纯色底",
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
        "ratio": "竖屏 1080×1920",
        "notes": [
            "图文 ≤31 张；视频 ≤1 小时、≤12GB、最高 8K，推荐 1080p",
            "时长 15–60 秒；情感 / 音乐类 25–40 秒最稳（完播率权重高）",
            "结尾要有落点（一句话收束 + 0.8 秒淡出）",
            "20:00–21:00 是这类内容的活跃段",
        ],
    },
}

ALIASES = {
    "xhs": "xiaohongshu",
    "xiaohongshu": "xiaohongshu",
    "小红书": "xiaohongshu",
    "dy": "douyin",
    "douyin": "douyin",
    "抖音": "douyin",
    "ks": "kuaishou",
    "kuaishou": "kuaishou",
    "快手": "kuaishou",
}

EXTREME_WORDS = [
    "最佳", "最好", "最强", "最优", "最高级", "最先进", "最便宜", "最低价", "最便宜", "史上最",
    "第一", "No.1", "唯一", "独一无二", "首个", "首创", "顶级", "顶尖", "极致", "极品",
    "国家级", "世界级", "全球领先", "绝对", "100%", "百分百", "万能", "永久", "终身",
    "史无前例", "前所未有", "根治", "彻底", "必买", "秒杀", "稳赚", "保本", "包治", "药到病除",
]

DRIVE_WORDS = ["加微信", "加v", "加V", "私信领取", "扫码", "点击链接", "免费领取", "主页领取", "私信我"]

EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def normalize_platform(platform: str) -> str:
    key = (platform or "").strip().lower()
    return ALIASES.get(key, key)


def _cjk_len(text: str) -> int:
    text = re.sub(r"\s", "", text or "")
    return len(text)


def scan_claims(text: str):
    """Return list of (word, start, context) hits for 极限词 / 引流词."""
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
        return f"不认识的平台：{platform!r}。可用：xiaohongshu（xhs）/ douyin / kuaishou。"
    cfg = PLATFORMS[p]
    tags = list(tags or [])
    title = (title or "").strip()
    body = (body or "").strip()
    fails, warns, passes = [], [], []

    # 标题
    n = _cjk_len(title)
    if n == 0:
        fails.append("标题为空。小红书要把标题写进正文第 1 行。")
    else:
        if cfg["title_hard"] and n > cfg["title_hard"]:
            fails.append(f"标题 {n} 字，超过{cfg['label']}上限 {cfg['title_hard']} 字 → 压到 ≤{cfg['title_recommend']} 字。")
        elif n > cfg["title_recommend"]:
            warns.append(f"标题 {n} 字，超过建议的 ≤{cfg['title_recommend']} 字 → 越短越好。")
        else:
            passes.append(f"标题 {n} 字，在建议范围内（≤{cfg['title_recommend']}）。")
        if EMOJI_RE.search(title):
            warns.append("标题里有 emoji：封面渲染常出现黑白符号 / 风格割裂，建议去掉。")
        if not re.search(r"\d", title):
            warns.append("标题里没有具体数字或结果，钩子偏弱（不是必须，但数字通常更抓人）。")
        if title.count("！") >= 2 or title.count("!") >= 2:
            warns.append("标题里有连续感叹号，显得用力过猛。")

    # 正文
    bn = _cjk_len(body)
    if bn == 0:
        warns.append("正文为空。")
    else:
        if cfg["body_recommend"]:
            lo, hi = cfg["body_recommend"]
            if bn < cfg["body_min"]:
                warns.append(f"正文 {bn} 字，短于可接受下限 {cfg['body_min']} 字（推荐 {lo}–{hi}）。")
            elif bn < lo:
                warns.append(f"正文 {bn} 字，略短于推荐区间 {lo}–{hi} 字。")
            elif bn > cfg["body_max"]:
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
        warns.append("没有提供标签。")

    # 图片
    if image_count is not None:
        if image_count > cfg["image_max"]:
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
            passes.append(f"图片 {image_count} 张（未超过上限 {cfg['image_max']}）。")

    # 时长（快手）
    if duration_seconds is not None:
        if p == "kuaishou":
            if duration_seconds > 3600:
                fails.append(f"时长 {duration_seconds:.0f} 秒，超过快手 1 小时上限。")
            elif duration_seconds < 15:
                warns.append(f"时长 {duration_seconds:.0f} 秒，短于建议的 15 秒。")
            elif 25 <= duration_seconds <= 40:
                passes.append(f"时长 {duration_seconds:.0f} 秒，落在情感/音乐类最稳的 25–40 秒。")
            else:
                warns.append(f"时长 {duration_seconds:.0f} 秒：建议 15–60 秒，情感/音乐类 25–40 秒最稳。")
        elif duration_seconds > 0:
            passes.append(f"时长 {duration_seconds:.0f} 秒（该平台未设推荐时长区间）。")

    # 合规词
    hits = scan_claims(f"{title}\n{body}")
    if hits:
        seen = set()
        shown = []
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
        lines.append("")
        lines.append("❌ FAIL")
        lines += [f"- {x}" for x in fails]
    if warns:
        lines.append("")
        lines.append("⚠️ WARN")
        lines += [f"- {x}" for x in warns]
    if passes:
        lines.append("")
        lines.append("✅ PASS")
        lines += [f"- {x}" for x in passes]
    lines.append("")
    lines.append("说明：字数按去空白后的字符数算；失败项是硬伤，警告项回上下文判断。")
    return "\n".join(lines)


def platform_limits(platform: str = "") -> str:
    keys = [normalize_platform(platform)] if platform else list(PLATFORMS)
    out = []
    for k in keys:
        if k not in PLATFORMS:
            out.append(f"不认识的平台：{platform!r}。可用：xiaohongshu（xhs）/ douyin / kuaishou。")
            continue
        c = PLATFORMS[k]
        out.append(f"[{c['label']} / {k}]")
        out.append(f"- 比例：{c['ratio']}")
        if c["title_hard"]:
            out.append(f"- 标题：建议 ≤{c['title_recommend']} 字，上限 {c['title_hard']} 字")
        else:
            out.append(f"- 标题：建议 ≤{c['title_recommend']} 字")
        if c["body_recommend"]:
            lo, hi = c["body_recommend"]
            out.append(f"- 正文：推荐 {lo}–{hi} 字（可接受 {c['body_min']}–{c['body_max']}）")
        if c["image_recommend"]:
            lo, hi = c["image_recommend"]
            out.append(f"- 图片：推荐 {lo}–{hi} 张，上限 {c['image_max']} 张")
        elif c["image_max"]:
            out.append(f"- 图片：上限 {c['image_max']} 张")
        tlo, thi = c["tags_recommend"]
        out.append(f"- 标签：建议 {tlo}–{thi} 个")
        for n in c["notes"]:
            out.append(f"  · {n}")
        out.append("")
    return "\n".join(out).strip()
