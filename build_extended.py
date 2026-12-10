#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扩展版构建：在精选版之外，额外收录
  - 地方台（市/县级）
  - 境外 / 国际频道
  - 音乐 / MV 频道
  - 成人频道
排除：宗教台、购物台、推广条目
不做可用性检测（全量保留）
"""
import os, re, json
from collections import defaultdict
import importlib.util

spec = importlib.util.spec_from_file_location("b", "build_iptv.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)

OUT = "dist"
EPG = "https://epg.112114.xyz/pp.xml"

# ---- 排除规则（宗教 + 购物，其余全收）----
RELIG_KW = ["宗教", "佛教", "佛", "講經", "讲经", "诵经", "誦經", "基督", "福音",
            "清真", "古兰", "古蘭", "圣经", "聖經", "gospel", "religious", "church",
            "jesus", "bible", "quran", "islam", "hindu", "buddh", "sikh", "jain"]
SHOP_KW = ["购物", "購物", "shop", "teleshop", "电视购物", "推广", "推广台", "支持作者"]
ADULT_KW = ["成人", "18+", "porn", "adult", "性感", "情色", "禁播", "午夜"]
# 名字里带 adult 但实际不是成人台的（卡通频道 Adult Swim）
ADULT_WHITELIST = ["adult swim", "adult animation"]

# ---- 地方台识别 ----
LOCAL_KW = ["新闻综合", "综合频道", "都市", "生活", "民生", "影视", "公共频道",
            "经济", "法制", "科教", "少儿", "文艺", "文旅", "农村", "农业", "党建",
            "新闻频道", "娱乐", "体育", "交通", "房产", "美食"]

MUSIC_GROUP = ("音乐", "music", "mv")

# 明显是点播片段/垃圾条目
JUNK_NAME = re.compile(
    r"^\d{4}年春晚$|^\d{4}-\d{2}-\d{2}|^\d+[\.、]|"
    r"^\d{2}:\d{2}:\d{2}$|^\s*$|^(JP|NU|TV)\d+$|^\w{1,2}$")
QUALITY_STRIP = re.compile(r"[（(【\[].*?[)）】\]]")


def has(text, kws):
    low = text.lower()
    return any(k.lower() in low for k in kws)


def is_cn_name(name):
    return bool(re.search(r"[\u4e00-\u9fa5]", name))


def categorize(entry):
    """返回 (类别, 分组名) 或 (None, None) 表示丢弃"""
    name = entry["name"]
    group = entry["group"] or ""
    blob = f"{name} {group}"

    if JUNK_NAME.match(name.strip()):
        return None, None
    if has(blob, RELIG_KW):
        return None, None
    if has(blob, SHOP_KW):
        return None, None
    if b.has_kw(name, ["支持作者", "打赏", "扫码", "加群", "防失联"]):
        return None, None

    if has(blob, ADULT_KW) and not has(name, ADULT_WHITELIST):
        return "adult", "成人频道"

    if any(k in group.lower() for k in MUSIC_GROUP):
        return "music", "音乐频道"

    # 精选版已有的央视/卫视/港澳台
    t = b.resolve(entry)
    if t:
        return "core", b.GROUP_OF.get(t, "其他")
    # 央视系但没匹配上标准名（如 CCTV-5+ 体育赛事）
    if re.match(r"^(CCTV|CGTN|CETV)", name, re.I):
        return "core", "央视频道"

    # 地方台：中文名 + 地方台特征词（先去掉括号里的补充说明）
    bare = QUALITY_STRIP.sub("", name)
    if is_cn_name(bare):
        if has(bare, LOCAL_KW) or "地方" in group:
            return "local", "地方台"

    return "intl", "境外频道"


def main():
    files = {"iptv-org": "raw/iptvorg.m3u", "cs3306": "raw/cs3306.m3u",
             "peterhchina": "raw/peterhchina.m3u", "bestK": "raw/bestK.m3u"}
    entries = []
    for src, fn in files.items():
        if os.path.exists(fn):
            entries.extend(b.parse_m3u(fn, src))

    buckets = defaultdict(list)
    seen_url = set()
    stat = defaultdict(int)
    dup = 0

    for e in entries:
        stat["输入"] += 1
        cat, grp = categorize(e)
        if not cat:
            stat[("丢弃", "宗教/购物")] += 1
            continue
        for u in e["urls"]:
            if b.bad_url(u):
                stat[("丢弃", "无效URL")] += 1
                continue
            if u in seen_url:
                dup += 1
                continue
            seen_url.add(u)
            name = e["name"].strip() or "未命名"
            if cat == "core":
                name = b.resolve(e) or name
            buckets[cat].append((name, u, e["logo"], e["opts"], grp, e["src"]))
            stat[cat] += 1

    os.makedirs(OUT, exist_ok=True)

    # 可选：按检测结果过滤（CI 里会用到）
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", default="", help="check.py 产出的 json，提供则只保留可用源")
    args, _ = ap.parse_known_args()
    alive = None
    if args.check and os.path.exists(args.check):
        alive = {r["url"] for r in json.load(open(args.check)) if r.get("ok")}
        print(f"[扩展版] 启用检测过滤，可用 URL {len(alive)} 条")

    # 输出顺序：核心 -> 地方台 -> 境外 -> 音乐 -> 成人
    order = [("core", "精选频道"), ("local", "地方台"),
             ("intl", "境外频道"), ("music", "音乐频道"), ("adult", "成人频道")]

    path = os.path.join(OUT, "extended.m3u")
    with open(path, "w", encoding="utf-8") as f:
        f.write('#EXTM3U x-tvg-url="' + EPG + '"\n')
        note = "扩展版：含地方台 / 境外 / 音乐 / 成人"
        note += "，已过滤失效源" if alive else "，未做可用性检测"
        f.write("# " + note + "\n")
        total = 0
        for cat, label in order:
            items = buckets.get(cat) or []
            if alive is not None:
                items = [x for x in items if x[1] in alive]
            if not items:
                continue
            items.sort(key=lambda x: x[0])
            for name, u, logo, opts, grp, src in items:
                lg = f' tvg-logo="{logo}"' if logo else ""
                nm = name.replace('"', "'")
                f.write(f'#EXTINF:-1{lg} group-title="{grp}",{nm}\n')
                for o in opts:
                    f.write(o + "\n")
                f.write(u + "\n")
                total += 1

    print(f"[扩展版] 输入 {stat['输入']} 条")
    print(f"[扩展版] 去重 {dup} 条")
    for k, v in stat.items():
        if isinstance(k, tuple):
            print(f"  丢弃 {k[1]:10s} {v}")
    print()
    for cat, label in order:
        items = buckets.get(cat) or []
        if alive is not None:
            items = [x for x in items if x[1] in alive]
        print(f"  {label:8s} {len(items):6d} 条")
    print(f"\n输出 {path}  共 {total} 条")
    print(f"文件大小 {os.path.getsize(path)/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
