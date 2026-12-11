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

# 订阅自检面板的样式。单独放在普通字符串里（不用 f-string），
# 免得正文里的 f-string 需要把每个 CSS 大括号都写成 {{ }}。
TESTER_CSS = r"""
/* ---------- 订阅自检 ---------- */
.tester{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:15px 16px}
.t-row{display:flex;gap:8px;flex-wrap:wrap}
.t-row select{font-family:inherit;font-size:12.5px;color:var(--tx);background:var(--card2);
  border:1px solid var(--line2);border-radius:8px;padding:8px 10px;outline:none;
  cursor:pointer;flex:1;min-width:150px;transition:.14s}
.t-row select:focus{border-color:var(--blue);box-shadow:0 0 0 3px rgba(74,158,255,.12)}
.t-row #tnum{flex:0 0 auto;min-width:0}
.t-go{font-family:inherit;font-size:12.5px;font-weight:650;color:#08120b;
  background:var(--green);border:0;border-radius:8px;padding:9px 20px;
  cursor:pointer;transition:.15s;white-space:nowrap}
.t-go:hover{filter:brightness(1.1)}
.t-go:disabled{opacity:.45;cursor:default;filter:none}
.t-bar{height:3px;background:var(--line);border-radius:3px;overflow:hidden;
  margin:13px 0 0;display:none}
.t-bar.on{display:block}
.t-bar i{display:block;height:100%;width:0;background:var(--blue);transition:width .2s linear}
.t-note{font-size:11.5px;color:var(--tx3);margin-top:11px;line-height:1.75}
.t-note b{color:var(--tx2);font-weight:600}
.t-sum{display:flex;gap:7px;flex-wrap:wrap;margin-top:11px;font-size:11.5px;
  color:var(--tx2);align-items:center}
.t-sum .kv{display:inline-flex;align-items:center;gap:5px;background:var(--bg2);
  border:1px solid var(--line2);border-radius:7px;padding:4px 9px;
  font-variant-numeric:tabular-nums}
.t-sum .kv b{font-weight:700;color:var(--tx)}
.t-sum .kv.g b{color:var(--green)}
.t-sum .kv.r b{color:#f85149}
.t-sum .kv.a b{color:var(--amber)}
.t-note.err{color:#f85149}
.t-list{list-style:none;margin-top:11px;display:none;flex-direction:column;gap:5px;
  max-height:330px;overflow:auto;padding-right:2px}
.t-list.on{display:flex}
.t-list li{display:flex;align-items:center;gap:9px;font-size:12px;padding:7px 10px;
  background:var(--bg2);border:1px solid var(--line);border-radius:8px;min-width:0}
.st{font-size:10px;font-weight:650;padding:2.5px 7px;border-radius:5px;flex-shrink:0;
  min-width:56px;text-align:center;background:var(--card2);color:var(--tx3);
  border:1px solid var(--line2)}
.st-ok{background:rgba(63,185,80,.14);color:var(--green);border-color:rgba(63,185,80,.3)}
.st-err{background:rgba(248,81,73,.13);color:#f85149;border-color:rgba(248,81,73,.3)}
.st-block{background:rgba(224,165,54,.13);color:var(--amber);border-color:rgba(224,165,54,.3)}
.st-run{background:rgba(74,158,255,.13);color:var(--blue);border-color:rgba(74,158,255,.3)}
.t-name{flex:0 0 auto;max-width:34%;overflow:hidden;text-overflow:ellipsis;
  white-space:nowrap;font-weight:550}
.t-url{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;
  font-size:11px;color:var(--tx3);
  font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.t-play{font-family:inherit;font-size:11px;color:var(--tx2);background:var(--card2);
  border:1px solid var(--line2);border-radius:6px;padding:4px 10px;cursor:pointer;
  flex-shrink:0;transition:.14s}
.t-play:hover:not(:disabled){color:var(--tx);border-color:var(--blue);
  background:rgba(74,158,255,.1)}
.t-play:disabled{opacity:.35;cursor:default}

/* ---------- 试播播放器 ---------- */
.p-ov{position:fixed;inset:0;z-index:200;background:rgba(5,8,12,.82);
  backdrop-filter:blur(6px);display:flex;align-items:center;justify-content:center;
  padding:18px}
.p-box{width:min(880px,100%);background:var(--card);border:1px solid var(--line2);
  border-radius:13px;overflow:hidden;box-shadow:0 24px 70px rgba(0,0,0,.6)}
.p-head{display:flex;align-items:center;gap:10px;padding:11px 14px;
  border-bottom:1px solid var(--line);font-size:13px}
.p-head b{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600}
.p-close{font-family:inherit;font-size:19px;line-height:1;color:var(--tx3);
  background:none;border:0;cursor:pointer;padding:0 4px}
.p-close:hover{color:var(--tx)}
.p-video{display:block;width:100%;aspect-ratio:16/9;background:#000}
.p-tip{font-size:11.5px;color:var(--tx3);padding:9px 14px;line-height:1.6;
  border-top:1px solid var(--line)}
.p-tip:empty{display:none}
"""

# 自检逻辑。同样是普通字符串；运行时在同一 IIFE 内，可直接用 SITE / showToast。
TESTER_JS = r"""
  // ---------------- 订阅自检 ----------------
  var tfile = document.getElementById('tfile');
  var tnum = document.getElementById('tnum');
  var tgo = document.getElementById('tgo');
  var tbar = document.getElementById('tbar');
  var tprog = document.getElementById('tprog');
  var tsum = document.getElementById('tsum');
  var tlist = document.getElementById('tlist');
  var tnote = document.getElementById('tnote');
  var tbusy = false;
  var lastSample = [];

  // HTTPS 页面无法请求 HTTP 资源（混合内容），这类源在浏览器里注定放不了
  var PAGE_SECURE = location.protocol === 'https:';

  function esc(s){
    return String(s === null || s === undefined ? '' : s).replace(/[&<>"]/g, function(c){
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];
    });
  }

  function shortUrl(u, n){
    u = String(u || '');
    n = n || 56;
    return u.length > n ? u.slice(0, n) + '\u2026' : u;
  }

  // 解析 m3u：一个 EXTINF 后可能跟多条线路 URL
  function parseM3U(text){
    var items = [], cur = null;
    text.split('\n').forEach(function(raw){
      var l = raw.replace(/\r$/, '').trim();
      if(!l) return;
      if(l.indexOf('#EXTINF') === 0){
        var i = l.lastIndexOf(',');
        cur = {name: i >= 0 ? l.slice(i + 1).trim() : '', urls: []};
        items.push(cur);
      } else if(l.charAt(0) !== '#' && cur && /^(https?|rtmp|rtsp|udp|rtp):\/\//i.test(l)){
        cur.urls.push(l);
      }
    });
    return items;
  }

  // 连通性探测：cross-origin 流服务器普遍不发 CORS 头，普通 fetch 会误判，
  // 所以用 no-cors —— 只要不抛错就说明 DNS/连接/响应是通的（拿到不透明响应）。
  function probe(url, ms){
    return new Promise(function(res){
      var ctl = new AbortController();
      var done = false;
      var t = setTimeout(function(){
        if(done) return;
        done = true;
        ctl.abort();
        res({ok: false, why: '超时'});
      }, ms);
      fetch(url, {mode: 'no-cors', cache: 'no-store', redirect: 'follow', signal: ctl.signal})
        .then(function(){
          if(done) return;
          done = true;
          clearTimeout(t);
          res({ok: true});
        })
        .catch(function(e){
          if(done) return;
          done = true;
          clearTimeout(t);
          res({ok: false, why: (e && e.name === 'AbortError') ? '超时' : '连接失败'});
        });
    });
  }

  // 受限并发
  function pool(list, fn, conc){
    var idx = 0;
    function worker(){
      if(idx >= list.length) return Promise.resolve();
      var k = idx++;
      return Promise.resolve(fn(list[k], k)).then(worker);
    }
    var ws = [];
    for(var i = 0; i < Math.min(conc || 6, list.length); i++) ws.push(worker());
    return Promise.all(ws);
  }

  // hls.js 按需加载（只在点「试播」时才拉）
  var hlsLoading = false, hlsCbs = [];
  function loadHls(cb){
    if(window.Hls){ cb(); return; }
    hlsCbs.push(cb);
    if(hlsLoading) return;
    hlsLoading = true;
    var s = document.createElement('script');
    s.src = 'https://cdn.jsdelivr.net/npm/hls.js@1/dist/hls.min.js';
    s.async = true;
    s.onload = s.onerror = function(){
      var fns = hlsCbs.slice();
      hlsCbs.length = 0;
      hlsLoading = false;
      fns.forEach(function(f){ try { f(); } catch(e){} });
    };
    document.head.appendChild(s);
  }

  function openPlayer(it){
    if(!it || !it.u) return;
    var ov = document.createElement('div');
    ov.className = 'p-ov';
    ov.innerHTML = '<div class="p-box">' +
      '<div class="p-head"><b></b><button class="p-close" title="关闭">\u00d7</button></div>' +
      '<video class="p-video" controls playsinline autoplay muted></video>' +
      '<div class="p-tip"></div></div>';
    ov.querySelector('.p-head b').textContent = it.name || it.u;
    document.body.appendChild(ov);

    var v = ov.querySelector('video');
    var tip = ov.querySelector('.p-tip');
    var hls = null;
    var closed = false;

    function bye(){
      if(closed) return;
      closed = true;
      if(hls){ try { hls.destroy(); } catch(e){} }
      try { v.pause(); v.removeAttribute('src'); v.load(); } catch(e){}
      ov.remove();
    }
    ov.querySelector('.p-close').onclick = bye;
    ov.onclick = function(e){ if(e.target === ov) bye(); };
    document.addEventListener('keydown', function esc1(e){
      if(e.key === 'Escape'){ document.removeEventListener('keydown', esc1); bye(); }
    });

    tip.textContent = '正在尝试播放…（首次会从 CDN 加载 hls.js）';
    loadHls(function(){
      if(closed) return;
      if(window.Hls && window.Hls.isSupported()){
        hls = new window.Hls({enableWorker: true, lowLatencyMode: true,
                              manifestLoadingTimeOut: 12000});
        hls.loadSource(it.u);
        hls.attachMedia(v);
        hls.on(window.Hls.Events.MANIFEST_PARSED, function(){
          if(closed) return;
          tip.textContent = '';
          v.play().catch(function(){});
        });
        hls.on(window.Hls.Events.ERROR, function(ev, data){
          if(!data || !data.fatal || closed) return;
          tip.textContent = '播放失败：' + (data.details || '未知错误') +
            '（该源可能要求特定 UA / Referer，或已失效）';
        });
      } else {
        v.src = it.u;
        v.addEventListener('loadedmetadata', function(){ if(!closed) tip.textContent = ''; });
        v.addEventListener('error', function(){
          if(!closed) tip.textContent = '播放失败：浏览器无法直接播放该流（可能需要 hls.js，或该源已失效）';
        });
      }
    });
  }

  var R = {ready: 0};

  function renderSum(){
    var parts = [];
    function kv(cls, label, val){
      return '<span class="kv ' + cls + '">' + label + ' <b>' + val + '</b></span>';
    }
    if(R.parsed !== undefined) parts.push(kv('g', '频道', R.parsed));
    if(R.probed !== undefined) parts.push(kv('g', '可达', R.ok));
    if(R.probed !== undefined) parts.push(kv('r', '不可达', R.fail));
    if(R.blocked) parts.push(kv('a', 'HTTP 限制', R.blocked));
    tsum.innerHTML = parts.join('');
  }

  function setSt(li, cls, txt){
    var el = li.querySelector('[data-st]');
    if(!el) return;
    el.className = 'st ' + cls;
    el.textContent = txt;
  }

  function reset(){
    tsum.innerHTML = '';
    tlist.innerHTML = '';
    tlist.classList.remove('on');
    tbar.classList.remove('on');
    tprog.style.width = '0%';
    tnote.classList.remove('err');
    lastSample = [];
    R = {};
  }

  function done(){
    tbusy = false;
    tgo.disabled = false;
    tgo.textContent = '开始检测';
  }

  tgo.addEventListener('click', function(){
    if(tbusy) return;
    tbusy = true;
    tgo.disabled = true;
    tgo.textContent = '检测中…';
    reset();

    var path = tfile.value;
    var limit = parseInt(tnum.value, 10) || 0;
    var onSite = /^https?:/.test(location.href);
    var rel = onSite ? SITE + path : path;

    tnote.textContent = '正在读取 ' + rel + ' …';

    fetch(rel, {cache: 'no-store'})
      .then(function(r){
        if(!r.ok) throw new Error('HTTP ' + r.status);
        return r.text();
      })
      .then(function(text){
        var chans = parseM3U(text);
        var isM3U = /^#EXTM3U/i.test(text.replace(/^\s+/, '').slice(0, 16));
        if(!isM3U || !chans.length){
          tnote.classList.add('err');
          tnote.textContent = '订阅格式异常：文件不是有效的 m3u（' +
            (text.length ? (text.length / 1024).toFixed(1) + ' KB，' + chans.length + ' 个频道' : '空文件') + '）';
          done();
          return;
        }

        tbar.classList.add('on');
        tlist.classList.add('on');

        var all = [];
        chans.forEach(function(c){
          var u = c.urls[0];
          if(!u) return;
          all.push({name: c.name, u: u, lines: c.urls.length,
                    blocked: PAGE_SECURE && /^http:\/\//i.test(u)});
        });

        var totalUrl = 0;
        chans.forEach(function(c){ totalUrl += c.urls.length; });

        var sample = all.slice();
        if(limit > 0 && sample.length > limit){
          for(var i = sample.length - 1; i > 0; i--){
            var j = Math.floor(Math.random() * (i + 1));
            var tmp = sample[i]; sample[i] = sample[j]; sample[j] = tmp;
          }
          sample = sample.slice(0, limit);
        }
        // 全量探测保护：上千条会跑很久，自动降级为抽样
        var MAX_ALL = 200;
        var limited = false;
        if(limit === 0 && sample.length > MAX_ALL){
          limited = true;
          for(var i2 = sample.length - 1; i2 > 0; i2--){
            var j2 = Math.floor(Math.random() * (i2 + 1));
            var t2 = sample[i2]; sample[i2] = sample[j2]; sample[j2] = t2;
          }
          sample = sample.slice(0, MAX_ALL);
        }
        lastSample = sample;

        R = {parsed: chans.length, probed: 0, ok: 0, fail: 0, blocked: 0};
        renderSum();

        // 渲染抽样行
        var rows = [];
        sample.forEach(function(it, k){
          var li = document.createElement('li');
          li.innerHTML = '<span class="st st-run" data-st>等待</span>' +
            '<span class="t-name"></span>' +
            '<span class="t-url"></span>' +
            '<button class="t-play" data-play="' + k + '" disabled>试播</button>';
          li.querySelector('.t-name').textContent = it.name || '(未命名)';
          var ue = li.querySelector('.t-url');
          ue.textContent = shortUrl(it.u);
          ue.title = it.u;
          tlist.appendChild(li);
          rows.push(li);
        });

        var todo = [];
        sample.forEach(function(it, k){
          if(it.blocked){
            setSt(rows[k], 'st-block', 'HTTP 限制');
            R.blocked++;
            return;
          }
          if(!/^https?:\/\//i.test(it.u) && !/^(rtmp|rtsp|udp|rtp):\/\//i.test(it.u)){
            setSt(rows[k], 'st-err', '不支持');
            R.fail++;
            return;
          }
          todo.push({it: it, k: k});
        });
        R.probed = todo.length;
        renderSum();

        tnote.textContent = '订阅解析正常：' + chans.length + ' 个频道 / ' +
          totalUrl + ' 条线路，抽样 ' + sample.length + ' 条开始探测…' +
          (limited ? '（全量探测会很久，已自动限制为 ' + MAX_ALL + ' 条）' : '');

        var finished = 0;
        return pool(todo, function(x){
          return probe(x.it.u, 6000).then(function(r){
            finished++;
            if(r.ok){
              x.it.ok = true;
              setSt(rows[x.k], 'st-ok', '可达');
              R.ok++;
              var b = rows[x.k].querySelector('[data-play]');
              if(b) b.disabled = false;
            } else {
              x.it.ok = false;
              setSt(rows[x.k], 'st-err', r.why || '失败');
              R.fail++;
            }
            renderSum();
            tprog.style.width = (todo.length ? finished / todo.length * 100 : 100) + '%';
          });
        }, 6).then(function(){
          tprog.style.width = '100%';
          var rate = R.probed ? Math.round(R.ok / R.probed * 100) : 0;
          tnote.textContent = '检测完成：抽样 ' + sample.length + ' 条，可达 ' + R.ok +
            ' / ' + R.probed + '（' + rate + '%）' +
            (R.blocked ? '，另有 ' + R.blocked + ' 条为 HTTP 源，HTTPS 页面无法请求' : '') +
            '。可达只代表连得上，点「试播」可确认真能出画面。';
          done();
        });
      })
      .catch(function(e){
        tnote.classList.add('err');
        var msg = e && e.message ? e.message : '网络错误';
        var extra = '';
        if(/^HTTP 4/.test(msg)) extra = '。该订阅文件不存在或尚未生成';
        else if(/^HTTP 5/.test(msg)) extra = '。站点暂时不可用，请稍后重试';
        else if(location.protocol === 'file:') extra = '。本地预览请用 http 服务打开（file:// 会被浏览器拦截）';
        else extra = '。请检查网络或稍后重试';
        tnote.textContent = '订阅读取失败：' + msg + extra;
        done();
      });
  });

  // 试播
  tlist.addEventListener('click', function(e){
    var b = e.target.closest('[data-play]');
    if(!b || b.disabled) return;
    openPlayer(lastSample[parseInt(b.getAttribute('data-play'), 10)]);
  });
"""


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

    # 自检面板的可选订阅文件：精选版在前，扩展版按频道数排序
    file_options = []
    for path, title, *_rest in MAIN_FILES:
        ch, _ = stat(os.path.join(DIST, path))
        if ch:
            file_options.append(
                f'<option value="{path}"{" selected" if path == "iptv.m3u" else ""}>'
                f'{title} · {ch:,} 频道</option>')
    _ext_all = [(stat(os.path.join(EXT, fn))[0], fn, label)
                for fn, (label, _c) in (manifest.get("categories") or {}).items()]
    for ch, fn, label in sorted(_ext_all, key=lambda x: -x[0]):
        if ch:
            file_options.append(
                f'<option value="ext/{fn}">{label} · {ch:,} 频道</option>')
    file_options = "".join(file_options)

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
{TESTER_CSS}</style>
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

  <section>
    <div class="sec-head"><h2>订阅自检</h2>
      <span class="hint">验证订阅能否播放</span><span class="line"></span></div>
    <div class="tester">
      <div class="t-row">
        <select id="tfile">{file_options}</select>
        <select id="tnum">
          <option value="8" selected>抽样 8 条</option>
          <option value="16">抽样 16 条</option>
          <option value="30">抽样 30 条</option>
          <option value="0">全部频道</option>
        </select>
        <button class="t-go" id="tgo">开始检测</button>
      </div>
      <div class="t-bar" id="tbar"><i id="tprog"></i></div>
      <div class="t-sum" id="tsum"></div>
      <p class="t-note" id="tnote">先校验订阅文件能否下载、解析，再抽样探测频道连通性；
        可达的频道可点「试播」直接在浏览器里出画面。</p>
      <ul class="t-list" id="tlist"></ul>
    </div>
  </section>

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

{TESTER_JS}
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
