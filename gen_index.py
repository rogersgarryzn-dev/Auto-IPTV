#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 dist/index.html，列出所有订阅链接（含扩展版分类）"""
import os
import re
import json
import datetime

DIST = "dist"
EXT = os.path.join(DIST, "ext")
EPG_LABEL = "epg.112114.xyz"

MAIN_FILES = [
    ("iptv.m3u", "完整版", "央视 + 省级卫视 + 港澳台，三级校验全部可播", "primary"),
    ("cctv.m3u", "央视专项", "CCTV 1-17、CCTV-8K、付费频道、CETV、CGTN", ""),
    ("satellite.m3u", "卫视专项", "全部省级卫视", ""),
    ("hk_tw_mo.m3u", "港澳台专项", "TVB、凤凰、台视、港台电视等", ""),
    ("extended.m3u", "扩展版全量", "地方台 + 境外 + 音乐 + 成人，约 8 千条合并", "warn"),
]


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


def card(path, title, desc, cls="", base=""):
    ch, size = stat(os.path.join(DIST, path))
    if ch == 0:
        return ""
    href = f"./{path}" if not base else f"./{path}"
    return f"""
    <a class="card {cls}" href="{href}">
      <div class="card-head">
        <span class="name">{title}</span>
        <span class="tag">{ch:,}</span>
      </div>
      <div class="desc">{desc}</div>
      <div class="meta">{os.path.basename(path)} · {human(size)}</div>
    </a>"""


def main():
    now = datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=8)
    manifest = {}
    mf = os.path.join(EXT, "manifest.json")
    if os.path.exists(mf):
        manifest = json.load(open(mf, encoding="utf-8"))

    # 主文件
    main_rows = "".join(card(p, t, d, c) for p, t, d, c in MAIN_FILES)
    total_ch = stat(os.path.join(DIST, "iptv.m3u"))[0]

    # 扩展版分类
    cat_desc = {
        "core.m3u": "央视 + 卫视 + 港澳台",
        "local.m3u": "市县级地方台",
        "intl.m3u": "各国综合/新闻/电影/体育",
        "music.m3u": "音乐与 MV",
        "adult.m3u": "成人频道",
    }
    cat_rows = ""
    for fn, (label, cnt) in (manifest.get("categories") or {}).items():
        cat_rows += card(f"ext/{fn}", label, cat_desc.get(fn, ""), "sub")

    # 境外大区
    region_rows = ""
    for fn, (label, cnt) in (manifest.get("regions") or {}).items():
        region_rows += card(f"ext/{fn}", label, "", "tiny")

    # 境外国家
    country_rows = ""
    for fn, (label, cnt) in (manifest.get("countries") or {}).items():
        country_rows += card(f"ext/{fn}", label, "", "tiny")

    n_region = len(manifest.get("regions") or {})
    n_country = len(manifest.get("countries") or {})
    n_ext = manifest.get("generated", 0)

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>IPTV 直播源 · 自动更新</title>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
    background:#0b0e14;color:#c9d1d9;line-height:1.6;padding:36px 18px 60px;min-height:100vh}}
  .wrap{{max-width:880px;margin:0 auto}}
  h1{{font-size:25px;font-weight:650;color:#e6edf3;letter-spacing:-.02em}}
  .sub{{color:#7d8590;font-size:13px;margin-top:6px}}
  .stats{{display:flex;gap:26px;margin:22px 0 26px;padding:16px 20px;background:#11161f;
    border:1px solid #21262d;border-radius:10px;flex-wrap:wrap}}
  .stat b{{display:block;font-size:21px;color:#58a6ff;font-weight:650;font-variant-numeric:tabular-nums}}
  .stat span{{font-size:11px;color:#7d8590}}
  h2{{font-size:13px;font-weight:600;color:#8b949e;text-transform:uppercase;
    letter-spacing:.08em;margin:28px 0 10px;padding-bottom:7px;border-bottom:1px solid #21262d}}
  .card{{display:block;text-decoration:none;background:#11161f;border:1px solid #21262d;
    border-radius:9px;padding:13px 16px;margin-bottom:8px;transition:.15s ease}}
  .card:hover{{border-color:#3d444d;background:#161b24;transform:translateY(-1px)}}
  .card.primary{{border-left:3px solid #3fb950}}
  .card.warn{{border-left:3px solid #d29922}}
  .card.sub{{border-left:2px solid #1f6feb}}
  .card.tiny{{padding:9px 13px;margin-bottom:6px;display:inline-block;
    width:calc(50% - 4px);margin-right:6px;vertical-align:top}}
  .card-head{{display:flex;justify-content:space-between;align-items:baseline;gap:10px}}
  .name{{color:#e6edf3;font-weight:600;font-size:14px}}
  .tiny .name{{font-size:12.5px;font-weight:500}}
  .tag{{font-size:11px;color:#8b949e;background:#21262d;padding:1px 7px;border-radius:20px;
    white-space:nowrap;font-variant-numeric:tabular-nums;flex-shrink:0}}
  .desc{{color:#8b949e;font-size:12.5px;margin-top:4px}}
  .meta{{color:#3f4650;font-size:10.5px;margin-top:6px;
    font-family:ui-monospace,SFMono-Regular,Menlo,monospace}}
  .tiny .meta{{display:none}}
  .note{{margin-top:24px;padding:14px 16px;background:#11161f;border:1px solid #21262d;
    border-radius:9px;font-size:12.5px;color:#8b949e}}
  .note b{{color:#c9d1d9;font-size:13px}}
  .note code{{background:#21262d;padding:1px 5px;border-radius:4px;font-size:11.5px;color:#79c0ff}}
  .note ul{{margin:7px 0 0 17px}}
  .note li{{margin:3px 0}}
  footer{{margin-top:26px;text-align:center;font-size:10.5px;color:#3f4650}}
  @media(max-width:560px){{.card.tiny{{width:100%;margin-right:0}}}}
</style>
</head>
<body>
<div class="wrap">
  <h1>IPTV 直播源</h1>
  <div class="sub">每日自动采集 · 三级可用性校验 · 自动去重</div>

  <div class="stats">
    <div class="stat"><b>{total_ch:,}</b><span>精选频道</span></div>
    <div class="stat"><b>{n_ext:,}</b><span>扩展版总源</span></div>
    <div class="stat"><b>{n_region}</b><span>境外大区</span></div>
    <div class="stat"><b>{n_country}</b><span>境外国家</span></div>
    <div class="stat"><b>{now:%m-%d %H:%M}</b><span>更新 (UTC+8)</span></div>
  </div>

  <h2>精选版 · 全部实测可播</h2>
  {main_rows}

  <h2>扩展版 · 按类别</h2>
  {cat_rows}

  <h2>扩展版 · 境外按大区</h2>
  {region_rows}

  <h2>扩展版 · 境外按国家</h2>
  {country_rows}

  <div class="note">
    <b>订阅方式</b>
    <ul>
      <li>点击卡片下载，或在播放器里添加为「网络订阅」</li>
      <li>本站地址：<code>https://rogersgarryzn-dev.github.io/MY-IPTV/</code></li>
      <li>例如完整版：<code>.../MY-IPTV/iptv.m3u</code>，境外美国：<code>.../MY-IPTV/ext/country/us.m3u</code></li>
      <li>国内访问慢可换 jsDelivr：<code>cdn.jsdelivr.net/gh/rogersgarryzn-dev/MY-IPTV@main/dist/</code></li>
    </ul>
  </div>

  <div class="note">
    <b>说明</b>
    <ul>
      <li>精选版经过「HTTP 探测 → 子列表 → 首分片」三级验证，只保留实测能播的源</li>
      <li>扩展版按大区/国家拆分，方便只订阅感兴趣的地区，避免播放器卡顿</li>
      <li>「未知地区」是无法从源数据判断国家的频道，约 300 条</li>
      <li>直播源随时可能失效，建议定期回来取最新版</li>
    </ul>
  </div>

  <footer>仅供学习研究 · 版权归各频道所有 · 请勿用于商业用途</footer>
</div>
</body>
</html>
"""
    p = os.path.join(DIST, "index.html")
    with open(p, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  -> dist/index.html  {len(html):,} 字节")
    print(f"     精选 {total_ch} / 扩展 {n_ext} / 大区 {n_region} / 国家 {n_country}")


if __name__ == "__main__":
    main()
