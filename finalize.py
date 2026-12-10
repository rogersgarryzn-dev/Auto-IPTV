#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 final_checked.json（深度校验通过）生成最终 m3u"""
import json, os, re
from collections import defaultdict

OUT = "output"
EPG = "https://epg.112114.xyz/pp.xml"

checked = json.load(open("final_checked.json"))
allm = open(os.path.join(OUT, "all_sources.m3u"), encoding="utf-8").read()

meta, cur = {}, None
for line in allm.splitlines():
    if line.startswith("#EXTINF"):
        name = line.rsplit(",", 1)[-1].strip()
        g = re.search(r'group-title="([^"]*)"', line)
        lg = re.search(r'tvg-logo="([^"]*)"', line)
        meta[name] = {"group": g.group(1) if g else "", "logo": lg.group(1) if lg else ""}

by_ch = defaultdict(list)
seen = set()
for r in checked:
    if r["url"] in seen:
        continue
    seen.add(r["url"])
    by_ch[r["name"]].append(r["url"])

order = {"央视频道": 0, "卫视频道": 1, "港澳台": 2}


def sortkey(name):
    g = meta.get(name, {}).get("group", "")
    if g == "央视频道":
        m = re.search(r"CCTV-(\d+)", name)
        return (0, int(m.group(1)) if m else 50, name)
    return (order.get(g, 9), 0, name)


def emit(path, names, note):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'#EXTM3U x-tvg-url="{EPG}"\n# {note}\n')
        for n in names:
            m = meta.get(n, {})
            lg = f' tvg-logo="{m["logo"]}"' if m.get("logo") else ""
            f.write(f'#EXTINF:-1 tvg-id="{n}"{lg} group-title="{m.get("group","")}",{n}\n')
            for u in by_ch[n]:
                f.write(u + "\n")
    tot = sum(len(by_ch[n]) for n in names)
    print(f"  -> {path:34s} {len(names):3d} 频道 / {tot:3d} 源")


names = sorted(by_ch, key=sortkey)
emit(os.path.join(OUT, "iptv.m3u"), names, "实测可用源 · 同频道多线路")
emit(os.path.join(OUT, "cctv.m3u"), [n for n in names if meta.get(n, {}).get("group") == "央视频道"], "CCTV / CGTN / CETV")
emit(os.path.join(OUT, "satellite.m3u"), [n for n in names if meta.get(n, {}).get("group") == "卫视频道"], "省级卫视")
emit(os.path.join(OUT, "hk_tw_mo.m3u"), [n for n in names if meta.get(n, {}).get("group") == "港澳台"], "港澳台")

print(f"\n频道总数 {len(names)}，源总数 {sum(len(v) for v in by_ch.values())}")
for g in ("央视频道", "卫视频道", "港澳台"):
    ns = [n for n in names if meta.get(n, {}).get("group") == g]
    print(f"\n[{g}] {len(ns)} 个：{'、'.join(ns)}")
