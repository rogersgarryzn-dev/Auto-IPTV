#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 dist/index.html —— IPTV 订阅导航首页"""
import os
import re
import json
import datetime

DIST = "dist"
EXT = os.path.join(DIST, "ext")
SITE = "rogersgarryzn-dev.github.io/Auto-IPTV"
JSD = "cdn.jsdelivr.net/gh/rogersgarryzn-dev/Auto-IPTV@main/dist"

MAIN_FILES = [
    # path, title, sub, note, cls, icon, 搜索别名
    ("iptv.m3u", "完整版", "央视 + 卫视 + 港澳台", "三级校验 · 全部实测可播", "primary", "tv",
     "全部 推荐 cctv 卫视 香港 澳门 台湾 tvb 凤凰 翡翠 明珠 cgtn"),
    ("cctv.m3u", "央视专项", "CCTV 1-17 / 4K / 8K", "CETV、CGTN 全套", "", "cctv",
     "cctv 央视 中央 综合 财经 综艺 体育 电影 军事 农业 少儿 cetv cgtn 4k 8k"),
    ("satellite.m3u", "卫视专项", "全国省级卫视", "34 个省级台", "", "sat",
     "卫视 省级 湖南 浙江 东方 江苏 北京 广东 深圳 安徽 山东 湖北 四川 天津"),
    ("hk_tw_mo.m3u", "港澳台", "TVB / 凤凰 / 台视", "港台电视、澳视", "", "hk",
     "香港 澳门 台湾 hk tw mo tvb 凤凰 翡翠 明珠 台视 中视 华视 民视 澳视 无线"),
    ("extended.m3u", "扩展版全量", "地方台 + 境外 + 音乐", "约 8 千条合并订阅", "warn", "ext",
     "扩展 全部 地方 境外 国际 音乐 城市 县市"),
]

CAT_META = {
    "core.m3u": ("精选频道", "央视 / 卫视 / 港澳台", "core"),
    "local.m3u": ("地方台", "市县级新闻综合", "local"),
    "intl.m3u": ("境外频道", "各国综合 / 新闻 / 电影", "intl"),
    "music.m3u": ("音乐频道", "音乐与 MV", "music"),
}

REGION_ICON = {
    "东亚": "EA", "东南亚": "SEA", "南亚": "SA", "中亚": "CA", "西亚": "WA",
    "欧洲": "EU", "北美": "NA", "中美洲加勒比": "CA-C", "南美": "LATAM",
    "大洋洲": "OC", "非洲": "AF", "未知地区": "N/A", "其他": "ETC",
}


def stat(path):
    if not os.path.exists(path):
        return 0, 0
    txt = open(path, encoding="utf-8").read()
    return len(re.findall(r"^#EXTINF", txt, re.M)), len(txt.encode())


def human(n):
    for unit in ("B", "KB", "MB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"


def main():
    now = datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=8)
    manifest = {}
    mf = os.path.join(EXT, "manifest.json")
    if os.path.exists(mf):
        manifest = json.load(open(mf, encoding="utf-8"))

    total_ch = stat(os.path.join(DIST, "iptv.m3u"))[0]
    n_ext = manifest.get("generated", 0)
    regions = manifest.get("regions") or {}
    countries = manifest.get("countries") or {}
    cnames = manifest.get("country_names") or {}
    cregion = manifest.get("country_region") or {}

    # ---------- 精选版卡片 ----------
    main_cards = []
    for path, title, sub, note, cls, icon, alias in MAIN_FILES:
        ch, size = stat(os.path.join(DIST, path))
        if ch == 0:
            continue
        main_cards.append(f"""
      <article class="card {cls}" data-search="{title} {sub} {path} {alias}">
        <div class="card-top">
          <span class="ico ico-{icon}">{icon[0].upper()}</span>
          <div class="card-title">
            <h3>{title}</h3>
            <p>{sub}</p>
          </div>
          <span class="badge">{ch:,}</span>
        </div>
        <div class="card-bot">
          <span class="fname">{path}</span>
          <span class="fsize">{human(size)}</span>
          <button class="btn-copy" data-copy="{path}" title="复制订阅地址">复制</button>
        </div>
        <p class="card-note">{note}</p>
      </article>""")

    # ---------- 分类卡片 ----------
    cat_cards = []
    for fn, (label, cnt) in (manifest.get("categories") or {}).items():
        title, desc, icon = CAT_META.get(fn, (label, "", "ext"))
        ch, size = stat(os.path.join(EXT, fn))
        if ch == 0:
            continue
        cat_cards.append(f"""
      <article class="cat" data-search="{title} {desc} {label}">
        <span class="ico ico-{icon}">{icon[0].upper()}</span>
        <div class="cat-body">
          <h3>{title}<span class="badge sm">{ch:,}</span></h3>
          <p>{desc}</p>
        </div>
        <button class="btn-copy" data-copy="ext/{fn}" title="复制订阅地址">复制</button>
      </article>""")

    # ---------- 大区卡片 ----------
    region_cards = []
    for fn, (label, cnt) in sorted(regions.items(), key=lambda x: -x[1][1]):
        ch, size = stat(os.path.join(EXT, fn))
        if ch == 0:
            continue
        tag = REGION_ICON.get(label, "--")
        region_cards.append(f"""
      <article class="region" data-search="{label} {tag}">
        <span class="r-tag">{tag}</span>
        <h3>{label}</h3>
        <div class="r-foot">
          <span class="badge sm">{ch:,}</span>
          <button class="btn-copy mini" data-copy="ext/{fn}" title="复制">复制</button>
        </div>
      </article>""")

    # ---------- 国家卡片（按大区分组） ----------
    by_region = {}
    for fn, (label, cnt) in countries.items():
        ch, size = stat(os.path.join(EXT, fn))
        if ch == 0:
            continue
        cc = fn.split("/")[-1].replace(".m3u", "")
        rg = cregion.get(fn, "其他")
        by_region.setdefault(rg, []).append((ch, cc, cnames.get(cc, cc.upper()), fn))

    region_order = [r for r in REGION_ICON if r in by_region] + \
        [r for r in by_region if r not in REGION_ICON]
    country_groups = []
    for rg in region_order:
        items = sorted(by_region[rg], key=lambda x: -x[0])
        chips = "".join(
            f'<button class="chip" data-copy="ext/{fn}" '
            f'data-search="{n} {cc} {cc.upper()} {rg}" '
            f'title="{n} · {ch} 个频道">{n}<span>{ch}</span></button>'
            for ch, cc, n, fn in items)
        country_groups.append(f"""
      <div class="cgroup" data-group>
        <div class="cgroup-head">
          <span class="cgroup-name">{rg}</span>
          <span class="cgroup-count">{len(items)} 个国家 / {sum(x[0] for x in items):,} 频道</span>
        </div>
        <div class="chips">{chips}</div>
      </div>""")

    total_files = 1 + len(manifest.get("categories") or {}) + len(regions) + len(countries)

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark">
<title>IPTV 直播源 · 每日自动更新</title>
<meta name="description" content="央视、卫视、港澳台、境外频道，每日自动采集并校验的 IPTV 订阅源">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%234a9eff'/%3E%3Ctext x='16' y='22' font-size='14' font-family='sans-serif' font-weight='700' fill='%23fff' text-anchor='middle'%3ETV%3C/text%3E%3C/svg%3E">
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
:root{{
  --bg:#0a0d12; --bg2:#0f141b; --card:#141a23; --card2:#1a212c;
  --line:#232c38; --line2:#2d3745;
  --tx:#e3e9f0; --tx2:#a3b0c2; --tx3:#7b8a9e;
  --green:#3fb950; --blue:#4a9eff; --amber:#e0a536; --purple:#a371f7;
  --cyan:#39d0d8; --pink:#f77fb0;
}}
html{{scroll-behavior:smooth}}
body{{
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro SC","Segoe UI","PingFang SC",
    "Hiragino Sans GB","Microsoft YaHei",sans-serif;
  background:var(--bg); color:var(--tx); line-height:1.6;
  -webkit-font-smoothing:antialiased; padding-bottom:70px;
}}
.bg-glow{{position:fixed;inset:0;pointer-events:none;z-index:0;
  background:
    radial-gradient(680px 400px at 12% -8%, rgba(74,158,255,.10), transparent 70%),
    radial-gradient(600px 380px at 88% 4%, rgba(163,113,247,.08), transparent 70%);
}}
.wrap{{position:relative;z-index:1;max-width:960px;margin:0 auto;padding:0 18px}}

/* ---------- 顶栏 ---------- */
.hero{{padding:52px 0 30px}}
.brand{{display:flex;align-items:center;gap:11px}}
.logo{{width:34px;height:34px;border-radius:9px;flex-shrink:0;
  background:linear-gradient(135deg,var(--blue),var(--purple));
  display:grid;place-items:center;font-size:16px;font-weight:800;color:#fff;
  box-shadow:0 4px 14px rgba(74,158,255,.28)}}
h1{{font-size:clamp(23px,4.2vw,30px);font-weight:700;letter-spacing:-.025em;line-height:1.2}}
.hero p{{color:var(--tx2);font-size:13.5px;margin-top:13px;max-width:560px}}
.hero-badges{{display:flex;gap:7px;flex-wrap:wrap;margin-top:16px}}
.pill{{font-size:11.5px;color:var(--tx2);background:var(--card);
  border:1px solid var(--line);padding:3px 10px;border-radius:20px;
  display:inline-flex;align-items:center;gap:5px}}
.pill .dot{{width:5px;height:5px;border-radius:50%;background:var(--green);
  box-shadow:0 0 6px var(--green);animation:pulse 2.4s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.35}}}}

/* ---------- 首屏主操作 ---------- */
.cta{{display:flex;gap:9px;flex-wrap:wrap;margin-top:20px}}
.cta-main{{display:inline-flex;align-items:center;gap:8px;font-family:inherit;
  font-size:13.5px;font-weight:600;color:#06121f;cursor:pointer;
  background:linear-gradient(135deg,#6cb4ff,#4a9eff);border:0;
  padding:10px 18px;border-radius:9px;transition:.16s;
  box-shadow:0 4px 16px rgba(74,158,255,.26)}}
.cta-main:hover{{transform:translateY(-1px);box-shadow:0 7px 20px rgba(74,158,255,.36)}}
.cta-main.done{{background:linear-gradient(135deg,#5fd47a,#3fb950);color:#04240d}}
.cta-ghost{{display:inline-flex;align-items:center;gap:8px;font-family:inherit;
  font-size:13.5px;font-weight:500;color:var(--tx2);cursor:pointer;
  background:var(--card);border:1px solid var(--line2);
  padding:10px 18px;border-radius:9px;transition:.16s}}
.cta-ghost:hover{{color:var(--tx);border-color:var(--blue);
  background:rgba(74,158,255,.09)}}
.cta-ghost.done{{color:var(--green);border-color:var(--green);
  background:rgba(63,185,80,.11)}}

/* ---------- 数据条 ---------- */
.metrics{{display:grid;grid-template-columns:repeat(5,1fr);gap:1px;
  background:var(--line);border:1px solid var(--line);border-radius:12px;
  overflow:hidden;margin:26px 0 4px}}
.metric{{background:var(--bg2);padding:15px 12px;text-align:center}}
.metric b{{display:block;font-size:clamp(17px,3vw,21px);font-weight:700;
  font-variant-numeric:tabular-nums;letter-spacing:-.02em}}
.metric span{{font-size:10.5px;color:var(--tx3);display:block;margin-top:1px}}
.metric:nth-child(1) b{{color:var(--green)}}
.metric:nth-child(2) b{{color:var(--blue)}}
.metric:nth-child(3) b{{color:var(--purple)}}
.metric:nth-child(4) b{{color:var(--cyan)}}
.metric:nth-child(5) b{{color:var(--tx2);font-size:15px}}

/* ---------- 搜索 ---------- */
.toolbar{{position:sticky;top:0;z-index:20;padding:12px 0;margin:18px 0 4px;
  background:linear-gradient(180deg,var(--bg) 72%,transparent);backdrop-filter:blur(8px)}}
.search{{position:relative}}
.search input{{width:100%;padding:11px 14px 11px 40px;font-size:14px;
  background:var(--card);border:1px solid var(--line2);border-radius:10px;
  color:var(--tx);outline:none;transition:.15s;font-family:inherit}}
.search input:focus{{border-color:var(--blue);box-shadow:0 0 0 3px rgba(74,158,255,.12)}}
.search input::placeholder{{color:var(--tx3)}}
.search svg{{position:absolute;left:13px;top:50%;transform:translateY(-50%);
  width:16px;height:16px;stroke:var(--tx3);fill:none;stroke-width:2}}
#empty{{display:none;text-align:center;color:var(--tx3);font-size:13px;padding:40px 0}}

/* ---------- 区块 ---------- */
section{{margin-top:30px}}
.sec-head{{display:flex;align-items:baseline;gap:10px;margin-bottom:13px}}
.sec-head h2{{font-size:14.5px;font-weight:640;letter-spacing:-.01em}}
.sec-head .hint{{font-size:11.5px;color:var(--tx3)}}
.sec-head .line{{flex:1;height:1px;background:var(--line)}}

/* ---------- 精选卡片 ---------- */
.grid-main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(285px,1fr));gap:11px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;
  padding:15px 16px;transition:.16s ease;position:relative;overflow:hidden}}
.card::before{{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;
  background:var(--line2);transition:.16s}}
.card.primary::before{{background:var(--green)}}
.card.warn::before{{background:var(--amber)}}
.card:hover{{border-color:var(--line2);background:var(--card2);transform:translateY(-2px);
  box-shadow:0 8px 22px rgba(0,0,0,.28)}}
.card-top{{display:flex;align-items:center;gap:11px}}
.ico{{width:32px;height:32px;border-radius:8px;flex-shrink:0;display:grid;
  place-items:center;font-size:12px;font-weight:700;letter-spacing:-.03em}}
.ico-tv{{background:rgba(63,185,80,.14);color:var(--green)}}
.ico-cctv{{background:rgba(74,158,255,.14);color:var(--blue)}}
.ico-sat{{background:rgba(163,113,247,.14);color:var(--purple)}}
.ico-hk{{background:rgba(57,208,216,.14);color:var(--cyan)}}
.ico-ext{{background:rgba(224,165,54,.14);color:var(--amber)}}
.ico-core{{background:rgba(63,185,80,.14);color:var(--green)}}
.ico-local{{background:rgba(247,127,176,.14);color:var(--pink)}}
.ico-intl{{background:rgba(74,158,255,.14);color:var(--blue)}}
.ico-music{{background:rgba(163,113,247,.14);color:var(--purple)}}
.card-title{{flex:1;min-width:0}}
.card-title h3{{font-size:14.5px;font-weight:620;letter-spacing:-.01em}}
.card-title p{{font-size:11.5px;color:var(--tx3);margin-top:1px;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.badge{{font-size:11px;font-weight:600;color:var(--tx2);background:var(--card2);
  border:1px solid var(--line2);padding:2px 8px;border-radius:20px;
  font-variant-numeric:tabular-nums;flex-shrink:0}}
.badge.sm{{font-size:10px;padding:1px 6px;margin-left:6px}}
.card-bot{{display:flex;align-items:center;gap:8px;margin-top:12px;
  padding-top:11px;border-top:1px solid var(--line)}}
.fname{{font-size:11px;color:var(--tx3);font-family:ui-monospace,SFMono-Regular,Menlo,monospace;
  flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.fsize{{font-size:10.5px;color:var(--tx3)}}
.card-note{{font-size:11px;color:var(--tx3);margin-top:8px}}
.btn-copy{{font-size:11.5px;font-family:inherit;color:var(--tx2);background:var(--card2);
  border:1px solid var(--line2);padding:6px 12px;border-radius:7px;cursor:pointer;
  transition:.14s;white-space:nowrap;flex-shrink:0;
  display:inline-flex;align-items:center;justify-content:center}}
.btn-copy:hover{{color:var(--tx);border-color:var(--blue);background:rgba(74,158,255,.1)}}
.btn-copy.done{{color:var(--green);border-color:var(--green);
  background:rgba(63,185,80,.12)}}
.btn-copy.mini{{padding:5px 10px;font-size:11px}}

/* ---------- 分类 ---------- */
.grid-cat{{display:grid;grid-template-columns:repeat(auto-fill,minmax(215px,1fr));gap:9px}}
.cat{{display:flex;align-items:center;gap:11px;background:var(--card);
  border:1px solid var(--line);border-radius:10px;padding:12px 13px;transition:.16s}}
.cat:hover{{border-color:var(--line2);background:var(--card2)}}
.cat-body{{flex:1;min-width:0}}
.cat-body h3{{font-size:13.5px;font-weight:600;display:flex;align-items:center}}
.cat-body p{{font-size:11px;color:var(--tx3);margin-top:1px;
  white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}

/* ---------- 大区 ---------- */
.grid-region{{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:9px}}
.region{{background:var(--card);border:1px solid var(--line);border-radius:10px;
  padding:12px 13px;transition:.16s}}
.region:hover{{border-color:var(--line2);background:var(--card2)}}
.r-tag{{font-size:9.5px;font-weight:700;letter-spacing:.06em;color:var(--tx3);
  font-family:ui-monospace,SFMono-Regular,Menlo,monospace}}
.region h3{{font-size:13.5px;font-weight:600;margin-top:2px}}
.r-foot{{display:flex;align-items:center;justify-content:space-between;margin-top:9px}}

/* ---------- 国家 chips ---------- */
.cgroup{{margin-bottom:16px}}
.cgroup-head{{display:flex;align-items:baseline;gap:9px;margin-bottom:8px}}
.cgroup-name{{font-size:12px;font-weight:600;color:var(--tx2)}}
.cgroup-count{{font-size:10.5px;color:var(--tx3)}}
.chips{{display:flex;flex-wrap:wrap;gap:6px}}
.chip{{font-family:inherit;font-size:12px;color:var(--tx2);background:var(--card);
  border:1px solid var(--line);padding:5px 10px;border-radius:8px;cursor:pointer;
  transition:.14s;display:inline-flex;align-items:center;gap:6px}}
.chip span{{font-size:10px;color:var(--tx3);font-variant-numeric:tabular-nums}}
.chip:hover{{color:var(--tx);border-color:var(--blue);background:rgba(74,158,255,.09)}}
.chip:hover span{{color:var(--blue)}}
.chip.done{{color:var(--green);border-color:var(--green);background:rgba(63,185,80,.1)}}
.chip.done span{{color:var(--green)}}

/* ---------- 说明 ---------- */
.info{{margin-top:34px;padding:17px 19px;background:var(--bg2);
  border:1px solid var(--line);border-radius:12px;font-size:12.5px;color:var(--tx2)}}
.info h4{{font-size:12.5px;font-weight:640;color:var(--tx);margin-bottom:9px;
  display:flex;align-items:center;gap:7px}}
.info ul{{margin:0 0 0 16px}}
.info li{{margin:4px 0;line-height:1.65}}
.info code{{background:var(--card2);padding:1.5px 5px;border-radius:4px;
  font-size:11.5px;color:var(--blue);
  font-family:ui-monospace,SFMono-Regular,Menlo,monospace;word-break:break-all}}
.info .kv{{display:grid;grid-template-columns:auto 1fr;gap:5px 12px;
  margin-top:10px;font-size:11.5px}}
.info .kv dt{{color:var(--tx3)}}
footer{{margin-top:30px;padding-top:18px;border-top:1px solid var(--line);
  text-align:center;font-size:11px;color:var(--tx3);line-height:1.8}}

/* ---------- toast ---------- */
#toast{{position:fixed;left:50%;bottom:28px;transform:translate(-50%,18px);
  background:#1c2532;border:1px solid var(--line2);color:var(--tx);
  font-size:12.5px;padding:9px 18px;border-radius:9px;opacity:0;
  pointer-events:none;transition:.22s;z-index:100;
  box-shadow:0 10px 30px rgba(0,0,0,.45);max-width:92vw;
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
#toast.on{{opacity:1;transform:translate(-50%,0)}}

/* ---------- 响应式 ---------- */
@media(max-width:720px){{
  .hero{{padding:34px 0 22px}}
  .metrics{{grid-template-columns:repeat(3,1fr)}}
  .metric:nth-child(4){{grid-column:1/2}}
  .metric:nth-child(5){{grid-column:2/4}}
  .grid-main{{grid-template-columns:1fr}}
  .grid-cat{{grid-template-columns:1fr}}
  .grid-region{{grid-template-columns:repeat(2,1fr)}}
  .card-bot .fname{{font-size:10px}}
  /* 触控目标不小于 36px */
  .btn-copy{{padding:9px 13px;font-size:12px;min-height:36px;
    display:inline-flex;align-items:center}}
  .btn-copy.mini{{padding:7px 11px;min-height:32px}}
  .chip{{padding:9px 12px;min-height:38px;font-size:12.5px}}
  .cta{{gap:8px}}
  .cta-main,.cta-ghost{{flex:1;justify-content:center;min-height:44px;font-size:13px}}
  .search input{{padding:12px 14px 12px 40px;font-size:15px}}
}}
@media(max-width:400px){{
  .metrics{{grid-template-columns:repeat(2,1fr)}}
  .metric:nth-child(5){{grid-column:span 2}}
  .cta-main,.cta-ghost{{flex:1 1 100%}}
}}
</style>
</head>
<body>
<div class="bg-glow"></div>
<div class="wrap">

  <header class="hero">
    <div class="brand">
      <span class="logo">TV</span>
      <h1>IPTV 直播源</h1>
    </div>
    <p>每日自动采集多个公开源，经频道归一化、跨源去重与三级可用性校验后发布。
       精选版只保留实测可播放的源。</p>
    <div class="hero-badges">
      <span class="pill"><span class="dot"></span>每日 03:00 自动更新</span>
      <span class="pill">三级校验</span>
      <span class="pill">{total_files} 个订阅文件</span>
      <span class="pill">EPG 已配置</span>
    </div>
    <div class="cta">
      <button class="cta-main" data-copy="iptv.m3u">一键复制精选订阅</button>
      <button class="cta-ghost" data-copy="extended.m3u">复制扩展版全量</button>
    </div>
  </header>

  <div class="metrics">
    <div class="metric"><b>{total_ch:,}</b><span>精选频道</span></div>
    <div class="metric"><b>{n_ext:,}</b><span>扩展版源</span></div>
    <div class="metric"><b>{len(regions)}</b><span>境外大区</span></div>
    <div class="metric"><b>{len(countries)}</b><span>境外国家</span></div>
    <div class="metric"><b>{now:%m-%d %H:%M}</b><span>更新 UTC+8</span></div>
  </div>

  <div class="toolbar">
    <div class="search">
      <svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
      <input id="q" type="search" placeholder="搜索频道类型或国家，例如「央视」「美国」「香港」" autocomplete="off">
    </div>
  </div>

  <p id="empty">没有匹配的结果</p>

  <section data-sec>
    <div class="sec-head"><h2>精选版</h2>
      <span class="hint">全部实测可播</span><span class="line"></span></div>
    <div class="grid-main">{''.join(main_cards)}</div>
  </section>

  <section data-sec>
    <div class="sec-head"><h2>扩展版 · 分类</h2>
      <span class="hint">按内容类型</span><span class="line"></span></div>
    <div class="grid-cat">{''.join(cat_cards)}</div>
  </section>

  <section data-sec>
    <div class="sec-head"><h2>境外 · 按大区</h2>
      <span class="hint">{len(regions)} 个区域</span><span class="line"></span></div>
    <div class="grid-region">{''.join(region_cards)}</div>
  </section>

  <section data-sec>
    <div class="sec-head"><h2>境外 · 按国家</h2>
      <span class="hint">{len(countries)} 个国家，点击即复制</span><span class="line"></span></div>
    {''.join(country_groups)}
  </section>

  <div class="info">
    <h4>怎么用</h4>
    <ul>
      <li>点击任意卡片的「复制」，粘贴到播放器的「添加订阅 / 网络串流」</li>
      <li>手机 / 电视推荐 <b>TiviMate</b>、<b>OTT Navigator</b>；电脑推荐 <b>IINA</b>、<b>VLC</b>、<b>PotPlayer</b></li>
      <li>精选版适合日常使用；扩展版频道多，建议只订阅需要的分类或国家</li>
    </ul>
    <dl class="kv">
      <dt>推荐</dt><dd><code>https://{SITE}/iptv.m3u</code></dd>
      <dt>镜像</dt><dd><code>https://{JSD}/iptv.m3u</code></dd>
    </dl>
  </div>

  <div class="info">
    <h4>说明</h4>
    <ul>
      <li>精选版经「HTTP 探测 → 子列表解析 → 首分片拉取」三级验证，淘汰率约 40%</li>
      <li>扩展版按大区 / 国家拆分，避免一次导入上万个频道导致播放器卡顿</li>
      <li>「未知地区」是无法从源数据判断所属国家的频道，约 300 条</li>
      <li>镜像站有缓存延迟（边缘节点约 12 小时，浏览器最长 7 天），时效要求高时请用推荐地址</li>
      <li>直播源随时可能失效，建议定期回来取最新版</li>
    </ul>
  </div>

  <footer>
    仅供学习研究 · 版权归各频道所有 · 请勿用于商业用途<br>
    数据源：iptv-org · cs3306 · bestK · peterhchina
  </footer>
</div>

<div id="toast"></div>
<script>
(function(){{
  var SITE = "https://{SITE}/";
  var toast = document.getElementById('toast');
  var tmr;

  function showToast(msg){{
    toast.textContent = msg;
    toast.classList.add('on');
    clearTimeout(tmr);
    tmr = setTimeout(function(){{ toast.classList.remove('on'); }}, 2000);
  }}

  // 复制：优先 Clipboard API，失败回退 execCommand
  function copy(text, el){{
    function ok(){{
      showToast('已复制：' + text);
      if(el){{
        var isChip = el.classList.contains('chip');
        var isCta = el.classList.contains('cta-main') || el.classList.contains('cta-ghost');
        el.classList.add('done');
        var old = el.textContent;
        if(!isChip) el.textContent = isCta ? '已复制，粘贴到播放器' : '已复制';
        setTimeout(function(){{
          el.classList.remove('done');
          if(!isChip) el.textContent = old;
        }}, 1800);
      }}
    }}
    if(navigator.clipboard && window.isSecureContext){{
      navigator.clipboard.writeText(text).then(ok).catch(function(){{ fallback(); }});
    }} else {{ fallback(); }}

    function fallback(){{
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.style.cssText = 'position:fixed;left:-9999px';
      document.body.appendChild(ta);
      ta.select();
      try {{ document.execCommand('copy'); ok(); }}
      catch(e) {{ showToast('复制失败，请手动选择'); }}
      document.body.removeChild(ta);
    }}
  }}

  document.addEventListener('click', function(e){{
    var b = e.target.closest('[data-copy]');
    if(!b) return;
    e.preventDefault();
    copy(SITE + b.getAttribute('data-copy'), b);
  }});

  // 搜索过滤：所有带 data-search 的元素（卡片 / chip）都参与匹配
  var q = document.getElementById('q');
  var empty = document.getElementById('empty');
  function filter(){{
    var kw = q.value.trim().toLowerCase();
    var matched = 0;

    document.querySelectorAll('[data-search]').forEach(function(el){{
      var hit = !kw || el.getAttribute('data-search').toLowerCase().indexOf(kw) !== -1;
      el.style.display = hit ? '' : 'none';
      if(hit) matched++;
    }});

    // 国家分组：组内还有可见 chip 才保留
    document.querySelectorAll('[data-group]').forEach(function(g){{
      var vis = g.querySelectorAll('.chip:not([style*="display: none"])').length;
      g.style.display = vis ? '' : 'none';
    }});

    // 区块：内部还有可见内容才保留
    document.querySelectorAll('[data-sec]').forEach(function(s){{
      var vis = Array.prototype.some.call(
        s.querySelectorAll('[data-search]'),
        function(el){{ return el.style.display !== 'none'; }});
      s.style.display = vis ? '' : 'none';
    }});

    empty.style.display = matched ? 'none' : 'block';
  }}
  q.addEventListener('input', filter);
  q.addEventListener('keydown', function(e){{
    if(e.key === 'Escape'){{ q.value = ''; filter(); q.blur(); }}
  }});
}})();
</script>
</body>
</html>
"""
    p = os.path.join(DIST, "index.html")
    with open(p, "w", encoding="utf-8") as f:
        f.write(html)
    # 阻止 GitHub Pages 跑 Jekyll，避免下划线开头的文件被忽略
    open(os.path.join(DIST, ".nojekyll"), "w").close()
    print(f"  -> dist/index.html  {len(html):,} 字节")
    print(f"     精选 {total_ch} / 扩展 {n_ext} / 大区 {len(regions)}"
          f" / 国家 {len(countries)} / 共 {total_files} 个文件")


if __name__ == "__main__":
    main()
