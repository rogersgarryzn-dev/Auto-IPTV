#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IPTV 源合并工具 v2
- 以 tvg-id 为主要识别依据（比频道名可靠），名称正则兜底
- URL 去重、失效源过滤、广告过滤
- 输出：iptv.m3u（精选）/ cctv / satellite / hk_tw_mo / local / all_sources
"""
import os
import re
import json
from collections import defaultdict

RAW_DIR = "raw"
OUT_DIR = "output"
EPG = "https://epg.112114.xyz/pp.xml"

# ============ 1. tvg-id -> 标准频道名 ============
CCTV_NUM = {
    "1": "CCTV-1 综合", "2": "CCTV-2 财经", "3": "CCTV-3 综艺",
    "4": "CCTV-4 中文国际", "5": "CCTV-5 体育", "5Plus": "CCTV-5+ 体育赛事",
    "6": "CCTV-6 电影", "7": "CCTV-7 国防军事", "8": "CCTV-8 电视剧",
    "9": "CCTV-9 纪录", "10": "CCTV-10 科教", "11": "CCTV-11 戏曲",
    "12": "CCTV-12 社会与法", "13": "CCTV-13 新闻", "14": "CCTV-14 少儿",
    "15": "CCTV-15 音乐", "16": "CCTV-16 奥林匹克", "17": "CCTV-17 农业农村",
}
CCTV_EXTRA = {
    "CCTV4K": "CCTV-4K 超高清", "CCTV8K": "CCTV-8K 超高清",
    "CCTVBilliards": "CCTV-央视台球", "CCTVGolfTennis": "CCTV-高尔夫网球",
    "CCTVNostalgiaTheater": "CCTV-怀旧剧场", "CCTVTheFirstTheater": "CCTV-第一剧场",
    "CCTVStormTheater": "CCTV-风云剧场", "CCTVStormMusic": "CCTV-风云音乐",
    "CCTVStormFootball": "CCTV-风云足球", "CCTVWeaponTechnology": "CCTV-兵器科技",
    "CCTVWomensFashion": "CCTV-女性时尚", "CCTVWorldGeography": "CCTV-世界地理",
    "CCTVHealth": "CCTV-卫生健康", "CCTVCultureofQuality": "CCTV-精品文化",
}
CGTN_ID = {
    "CGTN": "CGTN", "CGTNArabic": "CGTN 阿语", "CGTNDocumentary": "CGTN 纪录",
    "CGTNFrench": "CGTN 法语", "CGTNRussian": "CGTN 俄语",
    "CGTNSpanish": "CGTN 西语", "CGTNGlobalBiz": "CGTN 财经",
}
CETV_ID = {"CETV1": "CETV-1 教育", "CETV2": "CETV-2 教育", "CETV3": "CETV-3 教育"}

SAT_ID = {
    "AnhuiTV": "安徽卫视", "BeijingSatelliteTV": "北京卫视",
    "FujianStraitsTV": "东南卫视", "FujianTV": "福建东南卫视",
    "GuangdongSatelliteTV": "广东卫视", "GuangzhouTV": "广州综合",
    "GuizhouTV": "贵州卫视", "HebeiTV": "河北卫视",
    "HeilongjiangTV": "黑龙江卫视", "HunanTV": "湖南卫视",
    "JiangsuSatelliteTV": "江苏卫视", "JiangxiTV": "江西卫视",
    "LiaoningTV": "辽宁卫视", "NeiMonggolTV": "内蒙古卫视",
    "NingxiaSatelliteChannel": "宁夏卫视", "QinghaiTV": "青海卫视",
    "ShandongSatelliteTV": "山东卫视", "ShandongTV": "山东卫视",
    "ShenzhenSatelliteTV": "深圳卫视", "SichuanSatelliteTV": "四川卫视",
    "TianjinTV": "天津卫视", "YanbianSatelliteTV": "延边卫视",
    "YunnanSatelliteTV": "云南卫视", "ZhejiangSatelliteTV": "浙江卫视",
    "BingtuanSatelliteTV": "兵团卫视", "TonghuaTV": "通化综合",
}

HKMOTW_ID = {
    "Jade": "TVB 翡翠台", "Pearl": "TVB 明珠台", "TVBSNews": "TVBS 新闻",
    "TVBSAsia": "TVBS 亚洲", "PhoenixChineseChannel": "凤凰卫视中文台",
    "PhoenixInfoNewsChannel": "凤凰卫视资讯台", "ViuTV": "ViuTV",
    "HOYTV": "HOY TV", "HOYInfotainment": "HOY 资讯",
    "RTHKTV31": "港台电视31", "RTHKTV32": "港台电视32", "RTHKTV33": "港台电视33",
    "RTHKTV34": "港台电视34", "RTHKTV35": "港台电视35",
    "EBCNews": "东森新闻", "EBCFinancialNews": "东森财经新闻",
    "SETNews": "三立新闻", "FTV": "民视", "FTVTaiwan": "民视",
    "FTVOne": "民视第一台", "CTiVariety": "中天综合", "CTS": "华视",
    "TTV": "台视", "TTVNews": "台视新闻", "PTS3": "公视3",
    "TDMOuMun": "澳视澳门", "TDMInformation": "澳门资讯",
    "TDMMacauSatellite": "澳门卫视", "LotusTV.mo": "莲花卫视",
    "CelestialMovies": "天映频道", "KIX": "KIX", "Thrill": "Thrill",
    "GoldenJade": "黄金翡翠台", "MeiAhMovieChannel": "美亚电影",
    "NewsWorld": "Now 新闻世界", "AsianDrama": "亚洲剧集",
}

# 名称兜底（归一化 key -> 标准名）
NAME_MAP = {}
for k, v in {**CCTV_EXTRA, **CGTN_ID, **CETV_ID, **SAT_ID, **HKMOTW_ID}.items():
    NAME_MAP[k.lower()] = v
NAME_MAP.update({
    "翡翠台": "TVB 翡翠台", "明珠台": "TVB 明珠台", "无线新闻": "TVB 无线新闻",
    "凤凰中文": "凤凰卫视中文台", "凤凰资讯": "凤凰卫视资讯台",
    "凤凰香港": "凤凰卫视香港台", "tvbplus": "TVB Plus",
    "无线财经": "TVB 无线财经", "民视新闻": "民视新闻", "中天": "中天新闻",
    "东森综合": "东森综合", "东森财经": "东森财经新闻", "公视": "公视",
    "中视": "中视", "台视": "台视", "华视": "华视", "澳视澳门": "澳视澳门",
    "莲花卫视": "莲花卫视", "澳亚卫视": "澳亚卫视", "澳门卫视": "澳门卫视",
    "东方卫视": "东方卫视", "上海卫视": "东方卫视", "湖南卫视": "湖南卫视",
    "浙江卫视": "浙江卫视", "江苏卫视": "江苏卫视", "北京卫视": "北京卫视",
    "广东卫视": "广东卫视", "深圳卫视": "深圳卫视", "安徽卫视": "安徽卫视",
    "山东卫视": "山东卫视", "河南卫视": "河南卫视", "湖北卫视": "湖北卫视",
    "四川卫视": "四川卫视", "重庆卫视": "重庆卫视", "天津卫视": "天津卫视",
    "陕西卫视": "陕西卫视", "山西卫视": "山西卫视", "河北卫视": "河北卫视",
    "辽宁卫视": "辽宁卫视", "吉林卫视": "吉林卫视", "黑龙江卫视": "黑龙江卫视",
    "江西卫视": "江西卫视", "福建卫视": "东南卫视", "东南卫视": "东南卫视",
    "广西卫视": "广西卫视", "云南卫视": "云南卫视", "贵州卫视": "贵州卫视",
    "甘肃卫视": "甘肃卫视", "青海卫视": "青海卫视", "宁夏卫视": "宁夏卫视",
    "新疆卫视": "新疆卫视", "西藏卫视": "西藏卫视", "内蒙古卫视": "内蒙古卫视",
    "海南卫视": "海南卫视", "厦门卫视": "厦门卫视", "三沙卫视": "三沙卫视",
    "延边卫视": "延边卫视", "兵团卫视": "兵团卫视", "农林卫视": "农林卫视",
    "安多卫视": "安多卫视", "康巴卫视": "康巴卫视", "星空卫视": "星空卫视",
    "大湾区卫视": "大湾区卫视", "南方卫视": "大湾区卫视",
    "cgtn": "CGTN", "cgtn英语": "CGTN", "cgtn纪录": "CGTN 纪录",
    "cgtn记录": "CGTN 纪录", "cgtn法语": "CGTN 法语", "cgtn西语": "CGTN 西语",
    "cgtn俄语": "CGTN 俄语", "cgtn阿语": "CGTN 阿语",
    # 港澳台常见别名
    "tvb翡翠台": "TVB 翡翠台", "翡翠台": "TVB 翡翠台", "华丽翡翠台": "TVB 翡翠台",
    "翡翠台北美版": "TVB 翡翠台", "tvb明珠台": "TVB 明珠台", "明珠台": "TVB 明珠台",
    "tvb无线新闻": "TVB 无线新闻", "无线新闻": "TVB 无线新闻",
    "tvbnews": "TVB 无线新闻", "tvb无线星河": "TVB 无线星河",
    "tvb娱乐新闻台": "TVB 娱乐新闻", "凤凰中文": "凤凰卫视中文台",
    "凤凰中文高清": "凤凰卫视中文台", "凤凰卫视台": "凤凰卫视中文台",
    "凤凰资讯": "凤凰卫视资讯台", "凤凰资讯高清": "凤凰卫视资讯台",
    "凤凰香港": "凤凰卫视香港台", "凤凰香港高清": "凤凰卫视香港台",
    "凤凰电影": "凤凰卫视电影台",
    "tvbs亚洲": "TVBS 亚洲", "tvbsasia": "TVBS 亚洲", "tvbs新闻台": "TVBS 新闻",
    "tvbs新闻": "TVBS 新闻", "tvbsnews": "TVBS 新闻",
    "东森财经新闻": "东森财经新闻", "东森新闻": "东森新闻",
    "三立台湾": "三立台湾台", "三立戏剧": "三立戏剧", "三立新闻": "三立新闻",
    "中天新闻台": "中天新闻", "中天新闻": "中天新闻", "中视新闻": "中视新闻",
    "民视新闻": "民视新闻", "民视新闻hd": "民视新闻", "台视新闻": "台视新闻",
    "华视": "华视", "华视hd": "华视", "台视": "台视", "中视": "中视",
    "澳视澳门": "澳视澳门", "澳视卫星": "澳视卫星", "澳门体育": "澳门体育",
    "澳门综艺": "澳门综艺", "澳门卫视": "澳门卫视", "莲花卫视": "莲花卫视",
    "港台电视31": "港台电视31", "港台电视32": "港台电视32",
    "rthk31": "港台电视31", "rthk32": "港台电视32", "rthktv31": "港台电视31",
    "rthktv32": "港台电视32", "viutv": "ViuTV",
})

GROUP_OF = {}
for n in CCTV_NUM.values():
    GROUP_OF[n] = "央视频道"
for n in CCTV_EXTRA.values():
    GROUP_OF[n] = "央视频道"
for n in CGTN_ID.values():
    GROUP_OF[n] = "央视频道"
for n in CETV_ID.values():
    GROUP_OF[n] = "央视频道"
for n in SAT_ID.values():
    GROUP_OF[n] = "卫视频道"
for n in HKMOTW_ID.values():
    GROUP_OF[n] = "港澳台"
for k, v in NAME_MAP.items():
    if v.endswith("卫视") and v not in ("澳门卫视", "莲花卫视"):
        GROUP_OF[v] = "卫视频道"
GROUP_OF["澳门卫视"] = "港澳台"
GROUP_OF["莲花卫视"] = "港澳台"

# ============ 2. 广告 / 垃圾过滤 ============
BLACKLIST_KW = [
    "购物", "廣告", "广告", "推广", "推廣", "支持作者", "赞助", "贊助", "打赏",
    "宗教", "佛教", "講經", "讲经", "诵经", "誦經", "基督", "福音", "清真", "佛堂",
    "成人", "性感", "18+", "彩票", "博彩", "赌场", "賭場", "真人娱乐",
    "测试", "測試", "扫码", "掃碼", "加群", "微信", "客服", "网址", "網址", "防失联",
    "shop", "adult", "religious", "gospel", "porn", "casino", "teaser",
]
AD_URL_KW = ["mda-", "vd2.bdstatic", "/ad/", "/ads/", "promo", "guanggao", "tuiguang"]


def has_kw(text, kws):
    low = text.lower()
    return any(k.lower() in low for k in kws)


def bad_url(url):
    u = url.lower().strip()
    if not re.match(r"^https?://", u):
        return True
    if not re.search(r"\.(m3u8|m3u|flv|ts|mp4|php|txt)(\?|$|/)", u):
        return True
    if has_kw(u, AD_URL_KW):
        return True
    if len(u) < 15:
        return True
    return False


# ============ 3. 名称归一化 ============
QUALITY_RE = re.compile(r"[\(（][^\)）]*[\)）]|\[[^\]]*\]")
SPACE_RE = re.compile(r"[\s\u00a0]+")
JUNK_RE = re.compile(r"[-_·•、|/※#+]+")
# 尾部清晰度标记
QUAL_TOKENS = ["1080p", "1080i", "720p", "576p", "480p", "540p", "2160p",
               "4k", "8k", "fhd", "uhd", "hd", "sd", "hq", "高清", "超清", "标清", "標清", "蓝光", "藍光"]


def clean(name):
    n = QUALITY_RE.sub("", name)
    n = SPACE_RE.sub("", n)
    return n.strip()


def key_of(name):
    n = clean(name).lower()
    n = JUNK_RE.sub("", n)
    # 反复剥离尾部清晰度标记
    changed = True
    while changed:
        changed = False
        for t in QUAL_TOKENS:
            if n.endswith(t) and len(n) > len(t) + 1:
                n = n[: -len(t)]
                changed = True
    return n


def resolve(entry):
    """返回标准频道名，失败返回 None"""
    tid = entry["tvg_id"]
    m = re.match(r"^([A-Za-z0-9]+)\.(cn|hk|tw|mo)@", tid or "")
    base = m.group(1) if m else (tid.split(".")[0] if tid else "")

    # CCTV-N（id 可能是 CCTV4Asia / CCTV5Plus 等）
    m2 = re.match(r"^CCTV(\d{1,2})(Plus|Asia|America|Europe|HD|SD)?$", base)
    if m2:
        num, suf = m2.group(1), m2.group(2)
        if suf == "Plus" and num == "5":
            return CCTV_NUM["5Plus"]
        if num in CCTV_NUM:
            return CCTV_NUM[num]
    if base in CCTV_EXTRA:
        return CCTV_EXTRA[base]
    if base in CGTN_ID:
        return CGTN_ID[base]
    if base in CETV_ID:
        return CETV_ID[base]
    if base in SAT_ID:
        return SAT_ID[base]
    if base in HKMOTW_ID:
        return HKMOTW_ID[base]

    k = key_of(entry["name"])
    # CCTV5+ 特判
    if re.fullmatch(r"cctv5\+?|cctv5p|赛事", k) or "cctv5+" in k:
        return CCTV_NUM["5Plus"]
    # CCTV-N 后面可能跟中文台标：CCTV-5 体育 / CCTV-1综合
    mm = re.fullmatch(r"cctv(\d{1,2})(综合|财经|综艺|中文国际|体育|电影|国防军事|电视剧|纪录|科教|戏曲|社会与法|新闻|少儿|音乐|奥林匹克|农业农村|赛事|高清|超清|hd|uhd)?", k)
    if mm:
        num = mm.group(1)
        if num in CCTV_NUM:
            return CCTV_NUM[num]
        if num == "4":
            return CCTV_NUM["4"]
    if k in ("cctv4k", "cctv4k高清", "cctv4k超清"):
        return CCTV_EXTRA["CCTV4K"]
    if k in NAME_MAP:
        return NAME_MAP[k]
    if k.endswith("卫视"):
        return NAME_MAP.get(k, clean(entry["name"]).replace("衛視", "卫视"))
    return None


def url_cctv_num(url):
    """从 URL 提取明确的 CCTV 编号，无法判断返回 None"""
    m = re.search(r"cctv[-_]?(5)\+", url, re.I)
    if m:
        return "5+"
    m = re.search(r"cctv[-_]?(\d{1,2})(?:hd|sd|fhd|uhd|p)?\.(?:m3u8|flv|ts|mp4|php)", url, re.I)
    if m:
        return m.group(1)
    m = re.search(r"[?&]id=cctv(\d{1,2})(?![0-9+])", url, re.I)
    if m:
        return m.group(1)
    return None


# ============ 4. 评分 ============
def score(name, url):
    s = 0
    u = url.lower()
    if u.startswith("https://"):
        s += 30
    if re.search(r"(1080|2160|4k|超清|高清|hd)", name.lower()):
        s += 12
    if re.search(r"(576|480|360|540p|\bsd\b)", name.lower()):
        s -= 8
    for good in ("cgtn.com", "myalicdn", "cntv", "migu", "kankanlive",
                 "cctv", "cnc.cn", "bestv", "wasu", "gditv", "cibntv"):
        if good in u:
            s += 10
    host = u.split("/")[2] if len(u.split("/")) > 2 else ""
    if re.match(r"^[\d.]+$", host.split(":")[0]):
        s -= 10
    if re.search(r"auth_key|expire=|token=|sign=", u):
        s -= 15
    if "geo-blocked" in name.lower() or "not 24/7" in name.lower():
        s -= 6
    return s


# ============ 5. 解析 m3u ============
def parse_m3u(path, src):
    entries, cur, opts = [], None, []
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith("#EXTINF"):
                name = line.rsplit(",", 1)[-1].strip() if "," in line else ""
                g = re.search(r'group-title="([^"]*)"', line)
                lg = re.search(r'tvg-logo="([^"]*)"', line)
                ti = re.search(r'tvg-id="([^"]*)"', line)
                tn = re.search(r'tvg-name="([^"]*)"', line)
                cur = {"name": name, "tvg_name": tn.group(1) if tn else "",
                       "group": g.group(1) if g else "",
                       "logo": lg.group(1) if lg else "",
                       "tvg_id": ti.group(1) if ti else "", "urls": [], "opts": [], "src": src}
            elif line.startswith("#EXTBURL:"):
                if cur:
                    cur["urls"].append(line.split(":", 1)[1].strip())
            elif line.startswith(("#EXTVLCOPT", "#KODIPROP")):
                opts.append(line)
            elif line.startswith("#"):
                continue
            elif cur:
                cur["urls"].append(line)
                cur["opts"].extend(opts)
                opts = []
                entries.append(cur)
                cur = None
    return entries


def main():
    files = {"iptv-org": "iptvorg.m3u", "cs3306": "cs3306.m3u",
             "peterhchina": "peterhchina.m3u", "bestK": "bestK.m3u"}

    entries = []
    for src, fn in files.items():
        p = os.path.join(RAW_DIR, fn)
        if os.path.exists(p):
            es = parse_m3u(p, src)
            print(f"[解析] {src:12s} {len(es):6d} 条")
            entries.extend(es)

    # 归并
    chans = defaultdict(dict)      # 频道名 -> url -> (entry, score)
    stat = defaultdict(int)
    stat["总条目"] = len(entries)
    for e in entries:
        target = resolve(e)
        if not target:
            stat["非目标/未识别"] += 1
            continue
        if has_kw(e["name"], BLACKLIST_KW) or has_kw(e["tvg_name"], BLACKLIST_KW):
            stat["广告/购物"] += 1
            continue
        grp = GROUP_OF.get(target, "")
        # 地方台（cs3306 的"地方频道"），默认也不要
        if not grp:
            stat["非央卫港澳台"] += 1
            continue
        for u in e["urls"]:
            if bad_url(u):
                stat["无效URL"] += 1
                continue
            # 源站元数据错误交叉校验：URL 里的 CCTV 编号与频道不符则丢弃
            if target.startswith("CCTV-"):
                m = re.match(r"CCTV-(5\+|\d+)", target)
                want = m.group(1) if m else None
                got = url_cctv_num(u)
                if want and got and got != want:
                    stat["编号不符"] += 1
                    continue
            sc = score(e["name"] + " " + e["tvg_name"], u)
            old = chans[target].get(u)
            if old is None or sc > old[1]:
                chans[target][u] = (e, sc)

    print(f"\n[归并] 频道 {len(chans)} 个，源 {sum(len(v) for v in chans.values())} 条")

    os.makedirs(OUT_DIR, exist_ok=True)
    order = {"央视频道": 0, "卫视频道": 1, "港澳台": 2}

    def sort_cctv(name):
        m = re.search(r"CCTV-(\d+)", name)
        return (0, int(m.group(1)), name) if m else (1, 99, name)

    def emit(path, items, note=""):
        with open(path, "w", encoding="utf-8") as f:
            f.write(f'#EXTM3U x-tvg-url="{EPG}"\n')
            if note:
                f.write(f"# {note}\n")
            for name, url, logo, opts, grp in items:
                lg = f' tvg-logo="{logo}"' if logo else ""
                did = f' tvg-id="{name}"'
                f.write(f'#EXTINF:-1{did}{lg} group-title="{grp}",{name}\n')
                for o in opts:
                    f.write(o + "\n")
                f.write(url + "\n")
        print(f"  -> {path:34s} {len(items):3d} 条")

    def build(chans_map, per_channel):
        out = []
        for name, urls in chans_map.items():
            grp = GROUP_OF[name]
            ranked = sorted(urls.items(), key=lambda x: -x[1][1])
            if per_channel:
                ranked = ranked[:per_channel]
            for u, (e, sc) in ranked:
                out.append((name, u, e["logo"], e["opts"], grp))
        out.sort(key=lambda x: (order.get(x[4], 9),
                               sort_cctv(x[0]) if x[4] == "央视频道" else (1, 99, x[0])))
        return out

    best = build(chans, 1)
    emit(os.path.join(OUT_DIR, "iptv.m3u"), best, "每频道精选最佳源")
    emit(os.path.join(OUT_DIR, "cctv.m3u"), [x for x in best if x[4] == "央视频道"])
    emit(os.path.join(OUT_DIR, "satellite.m3u"), [x for x in best if x[4] == "卫视频道"])
    emit(os.path.join(OUT_DIR, "hk_tw_mo.m3u"), [x for x in best if x[4] == "港澳台"])
    emit(os.path.join(OUT_DIR, "all_sources.m3u"), build(chans, None), "同频道多线路备份")

    print("\n[统计]")
    for k, v in sorted(stat.items(), key=lambda x: -x[1]):
        print(f"  {k:14s} {v}")

    print("\n[频道明细]")
    for name in sorted(chans, key=lambda n: (order.get(GROUP_OF[n], 9),
                                             sort_cctv(n) if GROUP_OF[n] == "央视频道" else (1, 99, n))):
        print(f"  {GROUP_OF[name]:5s} {name:18s} {len(chans[name])} 源")

    json.dump({k: list(v.keys()) for k, v in chans.items()},
              open(os.path.join(OUT_DIR, "sources.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
