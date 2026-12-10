#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
深度检测：
1) 对上次失败的源重试（更长超时）
2) 对通过的源做二级校验：解析 master playlist -> 取子 playlist -> 拉首个分片头部
   确认流真的能出数据
"""
import json, re, ssl, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

import urllib.parse as up


def join_keep_query(base, rel):
    """相对路径拼接，但保留 base 的 query（很多源靠 query 鉴权）"""
    absu = up.urljoin(base, rel)
    if rel.startswith(("http://", "https://", "//")):
        return absu
    bq = up.urlparse(base).query
    if bq and not up.urlparse(absu).query:
        p = up.urlparse(absu)
        return up.urlunparse(p._replace(query=bq))
    return absu


def fetch(url, timeout=10, read=4096):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept": "*/*",
        "Referer": re.match(r"^https?://[^/]+", url).group(0) + "/",
    })
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.status, r.read(read), r.geturl()


def deep(url, timeout=10):
    """返回 (ok, reason)"""
    try:
        code, body, url = fetch(url, timeout)
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}"
    except Exception as e:
        return False, type(e).__name__
    if code != 200:
        return False, f"HTTP {code}"
    text = body.decode("utf-8", "ignore")
    if "#EXT" not in text:
        return False, "非m3u"

    # master playlist -> 选第一个 variant
    if "#EXT-X-STREAM-INF" in text:
        lines = [l.strip() for l in text.splitlines()]
        for i, l in enumerate(lines):
            if l.startswith("#EXT-X-STREAM-INF"):
                for nxt in lines[i + 1:]:
                    if nxt and not nxt.startswith("#"):
                        sub = join_keep_query(url, nxt)
                        try:
                            c2, b2, sub = fetch(sub, timeout)
                        except Exception as e:
                            return False, f"子playlist {type(e).__name__}"
                        t2 = b2.decode("utf-8", "ignore")
                        if c2 == 200 and "#EXT" in t2:
                            text, url = t2, sub
                        else:
                            return False, "子playlist失败"
                        break
                break

    # 找首个分片
    if "#EXTINF" not in text:
        return False, "无分片"
    seg = None
    for l in text.splitlines():
        l = l.strip()
        if l and not l.startswith("#"):
            seg = join_keep_query(url, l)
            break
    if not seg:
        return False, "无分片URL"
    try:
        c3, b3, _ = fetch(seg, timeout, 2048)
        if c3 == 200 and len(b3) > 0:
            return True, f"分片OK {len(b3)}B"
        return False, f"分片HTTP {c3}"
    except urllib.error.HTTPError as e:
        return False, f"分片HTTP {e.code}"
    except Exception as e:
        return False, f"分片{type(e).__name__}"


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--inp", default="check_all.json")
    ap.add_argument("--out", default="final_checked.json")
    ap.add_argument("-w", "--workers", type=int, default=30)
    ap.add_argument("-t", "--timeout", type=float, default=12)
    a = ap.parse_args()

    results = json.load(open(a.inp))
    retry = [r for r in results if not r["ok"]]
    good = [r for r in results if r["ok"]]

    print(f"重试失败源 {len(retry)} 条 ...")
    fixed = []
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [(r, ex.submit(deep, r["url"], a.timeout)) for r in retry]
        for i, (r, fu) in enumerate(futs, 1):
            ok, reason = fu.result()
            if ok:
                r = dict(r, ok=True, reason=reason)
                fixed.append(r)
                print(f"  [救回] {r['name']:20s} {r['url'][:60]}")
    print(f"重试救回 {len(fixed)} 条")

    print(f"\n深度校验 {len(good)} 条可用源 ...")
    final = []
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [(r, ex.submit(deep, r["url"], a.timeout)) for r in good]
        for i, (r, fu) in enumerate(futs, 1):
            ok, reason = fu.result()
            r2 = dict(r, deep_ok=ok, deep_reason=reason)
            if ok:
                final.append(r2)
            print(f"  [{i:3d}/{len(good)}] {'OK ' if ok else 'ERR'} {r['name'][:22]:24s} {reason}")

    final.extend(fixed)
    print(f"\n深度校验通过 {len(final)} 条")
    json.dump(final, open(a.out, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
