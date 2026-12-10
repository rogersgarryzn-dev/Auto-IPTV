#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 dist/index.html，列出所有订阅链接，方便直接复制到播放器"""
import os
import re
import datetime

DIST = "dist"
FILES = [
    ("iptv.m3u", "完整版", "央视 + 省级卫视 + 港澳台，全部实测可播", "primary"),
    ("cctv.m3u", "央视专项", "CCTV 1-17、CCTV-8K、付费频道、CETV、CGTN", ""),
    ("satellite.m3u", "卫视专项", "全部省级卫视", ""),
    ("hk_tw_mo.m3u", "港澳台专项", "TVB、凤凰、台视、港台电视等", ""),
    ("extended.m3u", "扩展版", "地方台 + 境外 + 音乐 + 成人，已过滤失效源", "warn"),
]


def stat(path):
    if not os.path.exists(path):
        return 0, 0
    txt = open(path, encoding="utf-8").read()
    n = len(re.findall(r"^#EXTINF", txt, re.M))
    return n, len(txt.encode())


def human(n):
    for unit in ("B", "KB", "MB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"


def main():
    now = datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=8)
    rows = []
    total_ch = 0
    for fn, title, desc, cls in FILES:
        p = os.path.join(DIST, fn)
        ch, size = stat(p)
        total_ch += ch
        rows.append(f"""
    <a class="card {cls}" href="./{fn}">
      <div class="card-head">
        <span class="name">{title}</span>
        <span class="tag">{ch:,} 频道</span>
      </div>
      <div class="desc">{desc}</div>
      <div class="meta">{fn} · {human(size)}</div>
    </a>""")

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>IPTV 直播源 · 自动更新</title>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
    background:#0b0e14;color:#c9d1d9;line-height:1.6;padding:40px 20px;min-height:100vh;
  }}
  .wrap{{max-width:760px;margin:0 auto}}
  h1{{font-size:26px;font-weight:650;color:#e6edf3;letter-spacing:-.02em}}
  .sub{{color:#7d8590;font-size:14px;margin-top:8px}}
  .stats{{display:flex;gap:28px;margin:26px 0 30px;padding:18px 22px;background:#11161f;
    border:1px solid #21262d;border-radius:10px}}
  .stat b{{display:block;font-size:22px;color:#58a6ff;font-weight:650}}
  .stat span{{font-size:12px;color:#7d8590}}
  .card{{display:block;text-decoration:none;background:#11161f;border:1px solid #21262d;
    border-radius:10px;padding:16px 18px;margin-bottom:10px;transition:.15s ease}}
  .card:hover{{border-color:#3d444d;background:#161b24;transform:translateY(-1px)}}
  .card.primary{{border-left:3px solid #3fb950}}
  .card.warn{{border-left:3px solid #d29922}}
  .card-head{{display:flex;justify-content:space-between;align-items:center;gap:12px}}
  .name{{color:#e6edf3;font-weight:600;font-size:15px}}
  .tag{{font-size:11px;color:#8b949e;background:#21262d;padding:2px 8px;border-radius:20px;
    white-space:nowrap;font-variant-numeric:tabular-nums}}
  .desc{{color:#8b949e;font-size:13px;margin-top:6px}}
  .meta{{color:#484f58;font-size:11px;margin-top:8px;font-family:ui-monospace,SFMono-Regular,monospace}}
  .note{{margin-top:26px;padding:16px 18px;background:#11161f;border:1px solid #21262d;
    border-radius:10px;font-size:13px;color:#8b949e}}
  .note b{{color:#c9d1d9}}
  .note code{{background:#21262d;padding:2px 6px;border-radius:4px;font-size:12px;color:#79c0ff}}
  .note ul{{margin:8px 0 0 18px}}
  .note li{{margin:4px 0}}
  footer{{margin-top:28px;text-align:center;font-size:11px;color:#484f58}}
</style>
</head>
<body>
<div class="wrap">
  <h1>IPTV 直播源</h1>
  <div class="sub">每日自动采集、深度校验、去重后发布</div>

  <div class="stats">
    <div class="stat"><b>{total_ch:,}</b><span>频道总数</span></div>
    <div class="stat"><b>5</b><span>订阅文件</span></div>
    <div class="stat"><b>{now:%m-%d %H:%M}</b><span>更新时间 (UTC+8)</span></div>
  </div>

  {''.join(rows)}

  <div class="note">
    <b>使用方法</b>
    <ul>
      <li>点击上方任意卡片下载，或在播放器中添加为「网络串流」</li>
      <li>订阅地址：<code>https://你的用户名.github.io/仓库名/iptv.m3u</code></li>
      <li>国内访问慢的话，把域名换成 <code>cdn.jsdelivr.net/gh/用户名/仓库名@main/dist/</code></li>
    </ul>
  </div>

  <div class="note">
    <b>说明</b>
    <ul>
      <li>精选版经过「HTTP 探测 + 子列表 + 首分片」三级验证，只保留实测能播的源</li>
      <li>扩展版包含约 1.1 万条源，虽已过滤失效链接，但冷门频道稳定性仍较低</li>
      <li>直播源随时可能失效，建议定期回来取最新版本</li>
    </ul>
  </div>

  <footer>仅供学习研究 · 版权归各频道所有 · 请勿用于商业用途</footer>
</div>
</body>
</html>
"""
    with open(os.path.join(DIST, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  -> dist/index.html  {len(html)} 字节，{total_ch:,} 频道")


if __name__ == "__main__":
    main()
