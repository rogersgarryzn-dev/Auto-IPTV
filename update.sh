#!/usr/bin/env bash
# 一键更新：下载 -> 合并去重 -> 检测 -> 深度校验 -> 生成 -> 扩展版检测 -> 首页
# 与 .github/workflows/update.yml 的步骤保持一致；本地跑完即可直接 commit dist/
set -euo pipefail
cd "$(dirname "$0")"

PY=${PYTHON:-python3}
SKIP_EXT=${SKIP_EXTENDED:-0}

echo "==> 1/7 下载源"
mkdir -p raw
curl -sS -L -o raw/iptvorg.m3u      "https://iptv-org.github.io/iptv/index.m3u" &
curl -sS -L -o raw/cs3306.m3u       "https://raw.githubusercontent.com/cs3306/IPTV-Sources/main/data/output/iptv_collection.m3u" &
curl -sS -L -o raw/peterhchina.m3u  "https://peterhchina.github.io/iptv/CCTV-V4.m3u" &
curl -sS -L -o raw/bestK.m3u        "https://raw.githubusercontent.com/bestK/iptv/main/iptv.m3u" &
wait
ls -lh raw/

echo "==> 2/7 合并 / 去重 / 广告过滤"
$PY build_iptv.py

echo "==> 3/7 精选版 HTTP 探测"
$PY check.py output/all_sources.m3u --out check_all.json -w 40 -t 8 | tail -3

echo "==> 4/7 精选版深度校验 + 生成精选版"
$PY deepcheck.py --inp check_all.json --out final_checked.json -w 30 -t 12 | tail -3
$PY finalize.py

if [ "$SKIP_EXT" = "1" ]; then
  echo "==> 5/7 扩展版构建 + 检测（已跳过）"
  echo "==> 6/7 扩展版失效过滤（已跳过）"
else
  echo "==> 5/7 扩展版构建"
  $PY build_extended.py

  echo "==> 6/7 扩展版 HTTP 探测 + 失效过滤"
  if $PY check.py dist/extended.m3u --out ext_check.json -w 80 -t 5 >/dev/null; then
    $PY build_extended.py --check ext_check.json
  else
    echo "!! 扩展版探测失败，保留未过滤结果（与 CI 行为一致）" >&2
  fi
fi

mkdir -p dist
cp output/iptv.m3u output/cctv.m3u output/satellite.m3u output/hk_tw_mo.m3u dist/

echo "==> 7/7 生成 Pages 首页"
$PY gen_index.py

echo
echo "完成 -> dist/"
for f in dist/*.m3u; do
  printf '  %-24s %5d 频道\n' "$f" "$(grep -c '#EXTINF' "$f")"
done
