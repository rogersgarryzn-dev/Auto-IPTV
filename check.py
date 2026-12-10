#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
m3u 源可用性检测
- 并发 HEAD/GET 探测，读 m3u8 头部判断是否真实直播流
- 输出可用源列表，供 build_iptv.py 筛选
用法: python3 check.py input.m3u [--out result.json] [-w 40] [-t 8]
"""
import argparse
import json
import re
import ssl
import sys
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def parse(path):
    out, cur = [], None
    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if line.startswith("#EXTINF"):
                name = line.rsplit(",", 1)[-1].strip() if "," in line else ""
                cur = {"name": name, "extinf": line}
            elif line and not line.startswith("#") and cur:
                cur["url"] = line
                out.append(cur)
                cur = None
    return out


def probe(item, timeout):
    url = item["url"]
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "*/*",
        "Referer": re.match(r"^https?://[^/]+", url).group(0) + "/",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            code = r.status
            body = r.read(2048)
        text = body.decode("utf-8", "ignore")
        ok = code == 200 and ("#EXTM3U" in text or "#EXT-X" in text or text.startswith("#"))
        # 判断是否为空列表/仅 header
        segs = text.count("#EXTINF") + text.count("#EXT-X-STREAM")
        return {"name": item["name"], "url": url, "extinf": item["extinf"],
                "ok": ok, "code": code, "segs": segs, "reason": "" if ok else "非m3u内容"}
    except urllib.error.HTTPError as e:
        return {"name": item["name"], "url": url, "extinf": item["extinf"],
                "ok": False, "code": e.code, "segs": 0, "reason": f"HTTP {e.code}"}
    except Exception as e:
        return {"name": item["name"], "url": url, "extinf": item["extinf"],
                "ok": False, "code": 0, "segs": 0, "reason": type(e).__name__}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--out", default="check_result.json")
    ap.add_argument("-w", "--workers", type=int, default=40)
    ap.add_argument("-t", "--timeout", type=float, default=8)
    a = ap.parse_args()

    items = parse(a.input)
    print(f"待检测 {len(items)} 条，并发 {a.workers}，超时 {a.timeout}s")
    results = []
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(probe, it, a.timeout) for it in items]
        for i, fu in enumerate(futs, 1):
            r = fu.result()
            results.append(r)
            flag = "OK " if r["ok"] else "ERR"
            print(f"  [{i:3d}/{len(items)}] {flag} {r['name'][:26]:28s} "
                  f"{r['code']:>4} {r['reason'][:24]:26s} {r['url'][:60]}")

    ok = [r for r in results if r["ok"]]
    print(f"\n可用 {len(ok)} / {len(results)}")
    json.dump(results, open(a.out, "w"), ensure_ascii=False, indent=1)

    # 生成可用源 m3u
    outp = a.out.replace(".json", ".m3u")
    with open(outp, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for r in ok:
            f.write(r["extinf"] + "\n" + r["url"] + "\n")
    print(f"可用源已写入 {outp}")


if __name__ == "__main__":
    main()
