# IPTV 直播源自动更新

多源合并 → 频道归一化 → 去重 → 广告过滤 → 三级可用性校验 → 生成 M3U 订阅文件，由 GitHub Actions 每日自动执行，GitHub Pages 托管发布。

## 订阅地址

部署完成后替换 `用户名` / `仓库名`：

| 文件 | 内容 | 频道数 |
|---|---|---|
| `iptv.m3u` | 央视 + 省级卫视 + 港澳台（深度校验） | ~88 |
| `cctv.m3u` | CCTV 1-17、CCTV-8K、付费频道、CETV、CGTN | ~39 |
| `satellite.m3u` | 全部省级卫视 | ~35 |
| `hk_tw_mo.m3u` | TVB、凤凰、台视、港台电视等 | ~14 |
| `extended.m3u` | 扩展版全量（地方台/境外/音乐） | ~8000 |

### 扩展版分类文件

扩展版额外拆成独立文件，方便只订阅感兴趣的部分：

```
dist/ext/
├── core.m3u        精选频道
├── local.m3u       地方台（市县级）
├── intl.m3u        境外频道全量
├── music.m3u       音乐 / MV
├── region/         境外按大区（13 个大区）
│   └── europe.m3u  north-america.m3u  south-asia.m3u ...
│       每个大区另有一份中文名文件（欧洲.m3u 等），内容相同，兼容旧订阅
└── country/        境外按国家（57 个，≥15 条才独立）
    └── us.m3u  in.m3u  de.m3u  se.m3u  ru.m3u  es.m3u ...
```

`manifest.json` 是机器可读的索引，只列出本轮实际产出的文件；
阈值变化导致掉出清单的旧分片会被 `build_extended.py` 自动清理，不会遗留死链。

### 订阅自检

首页顶部有「订阅自检」面板，可直接在浏览器里验证订阅能不能播：

1. 选订阅文件 + 抽样数量，点「开始检测」
2. 先校验文件能否下载、是否为合法 m3u，再并发探测抽样频道的连通性
3. 可达的频道可点「试播」，用 `hls.js` 在页面内直接出画面

探测用 `no-cors` 模式：流服务器普遍不发 CORS 头，普通 `fetch` 会误判，`no-cors`
只要不抛错就说明连接是通的（拿到不透明响应）。因此「可达」只代表连得上，
真正能出画面要靠「试播」确认——部分源要求特定 UA / Referer，播放器里能放、
浏览器里未必能放，这属于源的防盗链限制，不是订阅本身的问题。

HTTPS 页面上无法请求 `http://` 的源（混合内容），这类源会标记为「HTTP 限制」。
「全部频道」对扩展版会自动限制为 200 条，避免上万条探测跑太久。

示例订阅地址：

```
.../Auto-IPTV/iptv.m3u                完整版
.../Auto-IPTV/ext/country/us.m3u      只看美国台
.../Auto-IPTV/ext/region/欧洲.m3u      只看欧洲台
.../Auto-IPTV/ext/local.m3u           只看地方台
```

```
https://用户名.github.io/仓库名/iptv.m3u
```

国内访问 raw.githubusercontent.com 不稳时用 jsDelivr 镜像：

```
https://cdn.jsdelivr.net/gh/用户名/仓库名@main/dist/iptv.m3u
```

镜像有缓存，时效性弱于主站：

| 地址 | 缓存 | 说明 |
|---|---|---|
| Pages 主站 | 10 分钟 | 推荐，更新最及时 |
| jsDelivr 边缘节点 | 12 小时 | 缓存过期后自动回源 |
| jsDelivr 到浏览器 | 7 天 | 同一播放器可能长期拿到旧内容 |

工作流在每次推送后会主动调用 `purge.jsdelivr.net` 刷新镜像缓存（整仓 + 关键文件），
可显著缩短延迟，但受接口频率限制不保证 100% 命中；对时效敏感请直接用主站地址。

## 数据源

- [iptv-org/iptv](https://github.com/iptv-org/iptv)
- [cs3306/IPTV-Sources](https://github.com/cs3306/IPTV-Sources)
- [peterhchina/iptv](https://github.com/peterhchina/iptv)
- [bestK/iptv](https://github.com/bestK/iptv)

## 处理流程

```
下载 4 个源 (~18000 条)
   ↓  tvg-id 为主键归一化频道名，名称正则兜底
   ↓  剔除广告/购物/宗教/成人，剔除 CCTV 编号与 URL 不符的错标源
   ↓  URL 跨源去重
精选版：HTTP 探测 → 解析 master playlist → 拉首个 TS 分片
   ↓  三级全过才保留（淘汰率约 40%）
扩展版：HTTP 探测（快速过滤死链）
   ↓
dist/*.m3u + index.html
```

## 本地运行

```bash
# 完整流程（含扩展版检测，约 5-8 分钟）
./update.sh

# 跳过扩展版检测（更快，但扩展版会保留未过滤结果）
SKIP_EXTENDED=1 ./update.sh

# 只跑精选版（约 35 秒）
python3 build_iptv.py
python3 check.py output/all_sources.m3u --out check_all.json
python3 deepcheck.py
python3 finalize.py
```

`update.sh` 与 CI 的步骤一一对应：下载 → 合并 → 精选探测 → 深检 → 精选生成 →
扩展版构建 → 扩展版探测过滤 → 汇总 dist → 生成首页。本地跑完 `dist/` 即可直接提交。

## 目录说明

| 路径 | 说明 |
|---|---|
| `build_iptv.py` | 合并/归一化/去重/广告过滤，输出候选 |
| `check.py` | 一级 HTTP 探测 |
| `deepcheck.py` | 二级深度校验（子列表 + 首分片） |
| `finalize.py` | 生成精选版 m3u |
| `build_extended.py` | 生成扩展版 m3u；同时清理不再产出的历史分片 |
| `gen_index.py` | 生成 Pages 首页 |
| `update.sh` | 一键串联全流程（与 CI 步骤一致） |
| `dist/` | 输出目录，同时是 Pages 发布目录 |

## 说明

- 直播源由个人或第三方转播，随时可能失效，本项目只做聚合与校验，不托管任何流
- 仅供学习研究，请勿用于商业用途，版权归各频道所有
- 精选版做了三级验证，但 IPTV 源的半衰期通常只有数周，建议定期更新订阅
