#!/usr/bin/env bash
# 一键更新：下载 -> 合并去重 -> 检测 -> 深度校验 -> 生成
set -euo pipefail
cd "$(dirname "$0")"

echo "==> 1/4 下载源"
mkdir -p raw
curl -sS -L -o raw/iptvorg.m3u      "https://iptv-org.github.io/iptv/index.m3u" &
curl -sS -L -o raw/cs3306.m3u       "https://raw.githubusercontent.com/cs3306/IPTV-Sources/main/data/output/iptv_collection.m3u" &
curl -sS -L -o raw/peterhchina.m3u  "https://peterhchina.github.io/iptv/CCTV-V4.m3u" &
curl -sS -L -o raw/bestK.m3u        "https://raw.githubusercontent.com/bestK/iptv/main/iptv.m3u" &
wait
ls -lh raw/

echo "==> 2/4 合并 / 去重 / 广告过滤"
python3 build_iptv.py

echo "==> 3/4 可用性检测"
python3 check.py output/all_sources.m3u --out check_all.json -w 40 -t 8 | tail -3
python3 deepcheck.py | tail -3

echo "==> 4/5 生成精选版"
python3 finalize.py

echo "==> 5/5 生成扩展版（地方台/境外/音乐/成人，不检测）"
python3 build_extended.py

mkdir -p dist
cp output/iptv.m3u output/cctv.m3u output/satellite.m3u output/hk_tw_mo.m3u dist/
echo
echo "完成 -> dist/"
for f in dist/*.m3u; do
  printf '  %-24s %5d 频道\n' "$f" "$(grep -c '#EXTINF' "$f")"
done
