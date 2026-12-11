#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扩展版构建：在精选版之外，额外收录
  - 地方台（市/县级）
  - 境外 / 国际频道（按大区 + 国家拆分）
  - 音乐 / MV 频道
排除：宗教台、购物台、成人台、推广条目

输出：
  dist/extended.m3u            全量合并版
  dist/ext/{类别}.m3u          分类文件
  dist/ext/region/{大区}.m3u   境外按大区
  dist/ext/country/{国家}.m3u  境外按国家（仅 ≥ 阈值的国家）
"""
import os, re, json, argparse
from collections import defaultdict
import importlib.util

spec = importlib.util.spec_from_file_location("b", "build_iptv.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)

OUT = "dist"
EXT = os.path.join(OUT, "ext")
EPG = "https://epg.112114.xyz/pp.xml"

# ---------------- 过滤规则 ----------------
RELIG_KW = ["宗教", "佛教", "講經", "讲经", "诵经", "誦經", "基督", "福音",
            "清真", "古兰", "古蘭", "圣经", "聖經", "gospel", "religious", "church",
            "jesus", "bible", "quran", "islam", "hindu", "buddh", "sikh", "jain"]
SHOP_KW = ["购物", "購物", "shop", "teleshop", "电视购物", "推广", "推广台", "支持作者"]
ADULT_KW = ["成人", "18+", "porn", "adult", "性感", "情色", "禁播", "午夜"]
# 名字里带 adult 但实际不是成人台的（卡通频道 Adult Swim）
ADULT_WHITELIST = ["adult swim", "adult animation"]
LOCAL_KW = ["新闻综合", "综合频道", "都市", "生活", "民生", "影视", "公共频道",
            "经济", "法制", "科教", "少儿", "文艺", "文旅", "农村", "农业", "党建",
            "新闻频道", "娱乐", "体育", "交通", "房产", "美食"]
MUSIC_GROUP = ("音乐", "music", "mv")

JUNK_NAME = re.compile(
    r"^\d{4}年春晚$|^\d{4}-\d{2}-\d{2}|^\d+[\.、]|"
    r"^\d{2}:\d{2}:\d{2}$|^\s*$|^(JP|NU|TV)\d+$|^\w{1,2}$")
QUALITY_STRIP = re.compile(r"[（(【\[].*?[)）】\]]")

# ---------------- 国家 -> 大区 ----------------
REGION_MAP = {
    "东亚": {"cn", "hk", "tw", "mo", "jp", "kr", "kp", "mn"},
    "东南亚": {"sg", "my", "th", "vn", "id", "ph", "bn", "kh", "la", "mm"},
    "南亚": {"in", "pk", "bd", "lk", "np", "bt", "mv", "af"},
    "中亚": {"kz", "uz", "kg", "tj", "tm"},
    "西亚": {"ae", "sa", "qa", "kw", "bh", "om", "ye", "jo", "lb", "sy",
             "iq", "ir", "il", "ps", "tr", "cy", "ge", "am", "az"},
    "欧洲": {"uk", "ie", "fr", "de", "it", "es", "pt", "nl", "be", "lu", "ch",
             "at", "se", "no", "dk", "fi", "is", "pl", "cz", "sk", "hu", "ro",
             "bg", "gr", "hr", "si", "rs", "ba", "me", "mk", "al", "lt", "lv",
             "ee", "by", "ua", "md", "ru", "mt", "mc", "ad", "sm", "va", "xk"},
    "北美": {"us", "ca", "mx"},
    "中美洲加勒比": {"gt", "bz", "sv", "hn", "ni", "cr", "pa", "cu", "jm", "ht",
                     "do", "pr", "bs", "bb", "tt", "gd", "lc", "vc", "ag", "dm",
                     "kn", "aw", "cw", "sx", "bq", "gp", "mq", "vi", "vg", "ky", "bm"},
    "南美": {"br", "ar", "cl", "co", "pe", "ve", "ec", "bo", "py", "uy", "gy", "sr", "gf"},
    "大洋洲": {"au", "nz", "pg", "fj", "ws", "nc", "gu", "mp"},
    "非洲": {"za", "eg", "ng", "ke", "et", "gh", "tz", "ug", "dz", "ma", "tn", "ly",
             "sd", "sn", "ci", "cm", "ao", "mz", "zm", "zw", "bw", "na", "rw", "so",
             "ml", "bf", "bj", "tg", "gm", "gn", "sl", "lr", "cg", "cd", "ga", "gq",
             "td", "ne", "mr", "cv", "mg", "mu", "sc", "mw", "ls", "sz", "dj", "er", "bi"},
    "其他": {"eh", "va", "aq"},
}
CC2REGION = {}
for r, ccs in REGION_MAP.items():
    for cc in ccs:
        CC2REGION[cc] = r

# 大区 -> ASCII 文件名（URL 里带中文对部分播放器不友好）
REGION_SLUG = {
    "东亚": "east-asia", "东南亚": "southeast-asia", "南亚": "south-asia",
    "中亚": "central-asia", "西亚": "west-asia", "欧洲": "europe",
    "北美": "north-america", "中美洲加勒比": "central-america",
    "南美": "south-america", "大洋洲": "oceania", "非洲": "africa",
    "未知地区": "unknown", "其他": "other",
}

COUNTRY_CN = {
    "us": "美国", "uk": "英国", "in": "印度", "ru": "俄罗斯", "de": "德国",
    "it": "意大利", "fr": "法国", "es": "西班牙", "se": "瑞典", "br": "巴西",
    "tr": "土耳其", "pl": "波兰", "ro": "罗马尼亚", "mx": "墨西哥", "ar": "阿根廷",
    "cl": "智利", "co": "哥伦比亚", "pe": "秘鲁", "do": "多米尼加", "id": "印尼",
    "jp": "日本", "kr": "韩国", "th": "泰国", "vn": "越南", "ph": "菲律宾",
    "my": "马来西亚", "sg": "新加坡", "pk": "巴基斯坦", "bd": "孟加拉",
    "ir": "伊朗", "iq": "伊拉克", "sa": "沙特", "ae": "阿联酋", "il": "以色列",
    "eg": "埃及", "za": "南非", "ng": "尼日利亚", "ke": "肯尼亚",
    "nl": "荷兰", "be": "比利时", "ch": "瑞士", "at": "奥地利", "pt": "葡萄牙",
    "gr": "希腊", "cz": "捷克", "hu": "匈牙利", "bg": "保加利亚", "ua": "乌克兰",
    "ca": "加拿大", "au": "澳大利亚", "nz": "新西兰", "ie": "爱尔兰",
    "no": "挪威", "dk": "丹麦", "fi": "芬兰", "ve": "委内瑞拉", "ec": "厄瓜多尔",
    "cn": "中国", "hk": "香港", "tw": "台湾", "mo": "澳门",
}

# 中国大陆的方言/少数民族等
CITY_HINT = ["新闻综合", "综合频道", "电视台", "广播电视台"]


def has(text, kws):
    low = text.lower()
    return any(k.lower() in low for k in kws)


def is_cn_name(name):
    return bool(re.search(r"[\u4e00-\u9fa5]", name))


def cc_of(entry):
    """从 tvg-id 提取国家代码"""
    tid = entry.get("tvg_id") or ""
    m = re.match(r"^[A-Za-z0-9]+\.([a-z]{2})@", tid)
    if m:
        return m.group(1)
    m = re.match(r"^[A-Za-z0-9]+\.([a-z]{2})$", tid)
    if m:
        return m.group(1)
    return None


def categorize(entry):
    """返回 (类别, 分组名) 或 (None, None)"""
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
        return None, None

    if any(k in group.lower() for k in MUSIC_GROUP):
        return "music", "音乐频道"

    t = b.resolve(entry)
    if t:
        return "core", b.GROUP_OF.get(t, "其他")
    if re.match(r"^(CCTV|CGTN|CETV)", name, re.I):
        return "core", "央视频道"

    bare = QUALITY_STRIP.sub("", name)
    if is_cn_name(bare):
        if has(bare, LOCAL_KW) or "地方" in group:
            return "local", "地方台"

    return "intl", "境外频道"


def write_m3u(path, items, note):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write('#EXTM3U x-tvg-url="' + EPG + '"\n')
        if note:
            f.write("# " + note + "\n")
        for name, u, logo, opts, grp in items:
            lg = f' tvg-logo="{logo}"' if logo else ""
            nm = name.replace('"', "'")
            f.write(f'#EXTINF:-1{lg} group-title="{grp}",{nm}\n')
            for o in opts:
                f.write(o + "\n")
            f.write(u + "\n")
    return len(items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", default="", help="check.py 的 json，提供则只保留可用源")
    ap.add_argument("--min-country", type=int, default=15,
                    help="国家独立成文件的最小频道数")
    args, _ = ap.parse_known_args()

    files = {"iptv-org": "raw/iptvorg.m3u", "cs3306": "raw/cs3306.m3u",
             "peterhchina": "raw/peterhchina.m3u", "bestK": "raw/bestK.m3u"}
    entries = []
    for src, fn in files.items():
        if os.path.exists(fn):
            entries.extend(b.parse_m3u(fn, src))

    alive = None
    if args.check and os.path.exists(args.check):
        alive = {r["url"] for r in json.load(open(args.check)) if r.get("ok")}
        print(f"[扩展版] 启用检测过滤，可用 URL {len(alive)} 条")

    buckets = defaultdict(list)      # 类别 -> [item]
    intl_region = defaultdict(list)  # 大区 -> [item]
    intl_country = defaultdict(list)  # cc -> [item]
    stat = defaultdict(int)
    seen = set()
    dup = 0

    for e in entries:
        stat["输入"] += 1
        cat, grp = categorize(e)
        if not cat:
            stat[("丢弃", "宗教/购物")] += 1
            continue
        cc = cc_of(e)
        for u in e["urls"]:
            if b.bad_url(u):
                stat[("丢弃", "无效URL")] += 1
                continue
            if u in seen:
                dup += 1
                continue
            if alive is not None and u not in alive:
                stat[("丢弃", "检测失效")] += 1
                continue
            seen.add(u)
            name = e["name"].strip() or "未命名"
            if cat == "core":
                name = b.resolve(e) or name
            item = (name, u, e["logo"], e["opts"], grp)
            buckets[cat].append(item)
            stat[cat] += 1
            if cat == "intl":
                region = CC2REGION.get(cc, "其他") if cc else "未知地区"
                intl_region[region].append(item)
                if cc:
                    intl_country[cc].append(item)
            break

    os.makedirs(EXT, exist_ok=True)

    # ---- 1. 全量合并版 ----
    order = [("core", "精选频道"), ("local", "地方台"),
             ("intl", "境外频道"), ("music", "音乐频道")]
    all_items = []
    for cat, _ in order:
        all_items.extend(sorted(buckets.get(cat) or [], key=lambda x: x[0]))
    n = write_m3u(os.path.join(OUT, "extended.m3u"), all_items,
                  "扩展版全量合并" + ("，已过滤失效源" if alive else ""))

    # ---- 2. 按类别拆分 ----
    written = set()          # 本次真正写出的文件，用于清理历史残留
    ext_files = {}
    for cat, label in order:
        items = sorted(buckets.get(cat) or [], key=lambda x: x[0])
        if not items:
            continue
        fn = {"core": "core.m3u", "local": "local.m3u", "intl": "intl.m3u",
              "music": "music.m3u"}[cat]
        p = os.path.join(EXT, fn)
        ext_files[fn] = (label, write_m3u(p, items, f"扩展版 · {label}"))
        written.add(os.path.abspath(p))

    # ---- 3. 境外按大区 ----
    region_files = {}
    for region, items in sorted(intl_region.items(), key=lambda x: -len(x[1])):
        items = sorted(items, key=lambda x: x[0])
        slug = REGION_SLUG.get(region) or re.sub(r"[^\w]", "_", region)
        fn = f"region/{slug}.m3u"
        region_files[fn] = (region, write_m3u(os.path.join(EXT, fn), items,
                                             f"境外 · {region}"))
        written.add(os.path.abspath(os.path.join(EXT, fn)))
        # 兼容旧的中文文件名订阅（内容相同，避免老用户断链）
        legacy = re.sub(r"[^\w\u4e00-\u9fa5]", "_", region)
        if legacy != slug:
            p = os.path.join(EXT, f"region/{legacy}.m3u")
            write_m3u(p, items, f"境外 · {region}")
            written.add(os.path.abspath(p))

    # ---- 4. 境外按国家（只保留频道数达阈值的）----
    country_files = {}
    for cc, items in sorted(intl_country.items(), key=lambda x: -len(x[1])):
        if len(items) < args.min_country:
            continue
        items = sorted(items, key=lambda x: x[0])
        cn = COUNTRY_CN.get(cc, cc.upper())
        fn = f"country/{cc}.m3u"
        p = os.path.join(EXT, fn)
        country_files[fn] = (f"{cn}({cc})", write_m3u(p, items, f"境外 · {cn}"))
        written.add(os.path.abspath(p))

    # ---- 4.5 清理历史残留分片 ----
    # 阈值调整或源站变化会让某些国家/大区掉出本轮输出；旧文件不删会一直
    # 挂在 Pages 上（内容陈旧、混入已判死的源），所以在写完后统一清掉。
    stale = []
    for sub in ("country", "region"):
        d = os.path.join(EXT, sub)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.endswith(".m3u"):
                continue
            p = os.path.abspath(os.path.join(d, f))
            if p not in written:
                stale.append(os.path.relpath(p, EXT))
                os.remove(p)
        if not os.listdir(d):
            os.rmdir(d)

    # ---- 5. 分类索引 ----
    region_of_file = {fn: CC2REGION.get(cc, "其他")
                      for cc, items in intl_country.items()
                      if len(items) >= args.min_country
                      for fn in [f"country/{cc}.m3u"]}
    idx = {
        "generated": len(all_items),
        "categories": ext_files,
        "regions": region_files,
        "countries": country_files,
        # 国家代码 -> 中文名，供前端展示
        "country_names": {cc: COUNTRY_CN.get(cc, cc.upper())
                          for cc in intl_country if cc},
        "country_region": region_of_file,
    }
    json.dump(idx, open(os.path.join(EXT, "manifest.json"), "w"),
              ensure_ascii=False, indent=1)

    # ---- 输出报告 ----
    print(f"[扩展版] 输入 {stat['输入']} 条，跨源重复 {dup} 条")
    for k, v in stat.items():
        if isinstance(k, tuple):
            print(f"  丢弃 {k[1]:10s} {v}")
    print(f"\n[全量] extended.m3u  {n} 条")
    print(f"\n[按类别] {EXT}/")
    for fn, (label, cnt) in ext_files.items():
        print(f"  {fn:14s} {label:8s} {cnt:6d} 条")
    print(f"\n[境外按大区] {EXT}/region/  共 {len(region_files)} 个文件")
    for fn, (label, cnt) in region_files.items():
        print(f"  {fn:26s} {label:10s} {cnt:6d} 条")
    print(f"\n[境外按国家] {EXT}/country/  共 {len(country_files)} 个文件"
          f"（阈值 ≥{args.min_country} 条）")
    for fn, (label, cnt) in list(country_files.items())[:20]:
        print(f"  {fn:26s} {label:14s} {cnt:5d} 条")
    if len(country_files) > 20:
        print(f"  ... 另有 {len(country_files)-20} 个")
    if stale:
        print(f"\n[清理] 移除 {len(stale)} 个历史残留分片（本轮不再产出）：")
        for s in stale:
            print(f"  - {s}")
    print(f"\n总计输出 {1 + len(ext_files) + len(region_files) + len(country_files)} 个 m3u 文件")


if __name__ == "__main__":
    main()
