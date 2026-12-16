# -*- coding: utf-8 -*-
"""画面の字をページの中から読む（11.47。APP-PLAN 2 章）。Web のデイリーの同じ確かめは verify_daily.py のケース localfont。

- Zen Kaku Gothic New を Google Fonts（fonts.googleapis.com・fonts.gstatic.com）から読まない（<link> も、読み込んだものにも無い）
- @font-face は docs/fonts/zenkaku/ の 3 つ（400・500・700・swap）で、どれも読める
- 字のファイルに、6 つの言語の辞書の字と、画面に出ている字（主な画面 × 6 つの言語・開発者パネル）が全部ある
  （辞書の文を変えて字が足りなくなったら、ここで止まる。直し方は `python make10.py fonts`）
- 絞った字に無い字が出ても、端末の字で出て崩れない（JS エラー 0・1 行・画面の中・幅がある）
- ファイル: OFL.txt（SIL OFL 1.1・Zen Kaku の著作権・Reserved Font Name 無し）・字の名前と太さ
見た目が Google Fonts のときと 1px も変わらないことは、11.47 の作業で画面を写して比べた（毎回は回さない。ネットが要るため。CHANGELOG 11.47）
"""
import json
import os
import time

NAME = "画面の字をページの中から読む"

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS = os.path.join(ROOT, "docs")
ZK = os.path.join(DOCS, "fonts", "zenkaku")
LANGS = ["ja", "en", "es", "pt-BR", "de", "fr"]
WEIGHTS = (400, 500, 700)
# 元の字（google/fonts の Zen Kaku Gothic New）に無い字。ページに出ても今までどおり端末の字で出る（開発者パネルの記号）
NOT_IN_SOURCE = set("Δ⏱▸▾")
# 絞った字に無い字（元の字にはある）。端末の字で出ることを見る
RARE = "鬱"   # 鬱

FACES = ("[...document.styleSheets].flatMap(s=>{try{return [...s.cssRules]}catch(e){return []}})"
         ".filter(r=>r instanceof CSSFontFaceRule&&/Zen Kaku/.test(r.style.fontFamily))"
         ".map(r=>[r.style.getPropertyValue('src').replace(/^url\\(\"?|\"?\\).*$/g,''),r.style.getPropertyValue('font-weight'),r.style.getPropertyValue('font-display')])")
NET = ("[...document.querySelectorAll('link[href]')].map(l=>l.href).concat(performance.getEntriesByType('resource').map(e=>e.name))"
       ".filter(u=>/fonts\\.(googleapis|gstatic)\\.com/.test(u))")
LOADED = ("window.__zk=null;Promise.all([400,500,700].map(w=>document.fonts.load(w+' 20px \"Zen Kaku Gothic New\"','あA'))).then(r=>{window.__zk=r.map(a=>a.map(f=>f.status))},e=>{window.__zk='error'})")
# 見えている文字（テキストノード）の字の全部
SEEN = ("(()=>{const tw=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n,s='';"
        "while((n=tw.nextNode())){const e=n.parentElement;if(!e||!e.getClientRects().length)continue;"
        "if(getComputedStyle(e).visibility==='hidden')continue;s+=n.data}return [...new Set(s)].join('')})()")


def cmap(w):
    from fontTools.ttLib import TTFont
    return {chr(c) for c in TTFont(os.path.join(ZK, "zk-%d.woff2" % w)).getBestCmap()}


def missing(chars, have):
    return sorted(c for c in set(chars) if ord(c) >= 0x20 and c not in have and c not in NOT_IN_SOURCE and not c.isspace())


def run(ui):
    try:
        have = {w: cmap(w) for w in WEIGHTS}
    except ImportError:
        ui.check("fontTools が無いので、字のファイルの中身は見ない", True, True)
        have = None

    # ── 外から読まない・3 つの @font-face が読める ──
    ui.open(None)
    ui.ev("go('home');start('course')")
    time.sleep(0.5)
    ui.ev(LOADED)
    for _ in range(60):
        if ui.ev("window.__zk") is not None:
            break
        time.sleep(0.1)
    ui.check("Google Fonts（fonts.googleapis.com・fonts.gstatic.com）を読まない（<link> にも、読み込んだものにも無い）", ui.ev(NET), [])
    ui.check("@font-face は fonts/zenkaku/ の 3 つ（400・500・700・swap）", ui.ev(FACES),
             [["fonts/zenkaku/zk-%d.woff2" % w, str(w), "swap"] for w in WEIGHTS])
    ui.check("3 つの太さがどれも読める（loaded）・ページの字の指定は今までどおり（M10 Digits → Zen Kaku Gothic New → system-ui）",
             [ui.ev("window.__zk"), ui.ev("getComputedStyle(document.body).fontFamily.split(',').slice(0,3).map(s=>s.trim())")],
             [[["loaded"]] * 3, ['"M10 Digits"', '"Zen Kaku Gothic New"', "system-ui"]])
    ui.check("読み込んだ字は fonts/zenkaku/ のもの（500 と 700 は問題の画面で使う）",
             ui.ev("[500,700].map(w=>performance.getEntriesByType('resource').some(e=>e.name.endsWith('/fonts/zenkaku/zk-'+w+'.woff2')))"), [True, True])

    if have is not None:
        # ── 辞書の字 ──
        d = ui.ev("JSON.stringify([STR_CORE,STR_APP])")
        ui.check("字のファイル（3 つの太さ）に、6 つの言語の辞書の字が全部ある（足りなければ python make10.py fonts）",
                 {w: missing(d, have[w]) for w in WEIGHTS}, {w: [] for w in WEIGHTS})
        ui.check("3 つの太さの字の組が同じ", [have[400] == have[500], have[500] == have[700]], [True, True])
        # ── 画面に出ている字 ──
        seen = set()
        for lang in LANGS:
            ui.open({"ci": 3, "cleared": 3}, lang=lang)
            for js in ("go('home')", "go('home');start('course')", "go('settings')", "go('help')", "go('stats')", "go('licenses')", "go('home');dlyOpen()"):
                ui.ev(js)
                time.sleep(0.15)
                seen |= set(ui.ev(SEEN))
            ui.ev("go('home');start('course')")
            ui.solve(wait=0.6)
            seen |= set(ui.ev(SEEN))
        ui.open({"ci": 3, "cleared": 3, "dev": True})
        ui.ev("go('home');start('course');devPanelShow(true)")
        time.sleep(0.3)
        seen |= set(ui.ev(SEEN))
        ui.check("字のファイルに、画面に出ている字が全部ある（6 つの言語 × ホーム・問題・正解・設定・遊び方・統計・本編の中のデイリーと、開発者パネル。%d 字）" % len(seen),
                 {w: missing(seen, have[w]) for w in WEIGHTS}, {w: [] for w in WEIGHTS})
        ui.check("絞った字に無い字の見本（%s）は、字のファイルに無い" % RARE, [RARE in have[w] for w in WEIGHTS], [False] * 3)

    # ── 絞った字に無い字 ──
    ui.open(None)
    ui.ev("go('home')")
    out = []
    for txt in ("あいうえお", "あい%sうえお" % RARE):
        ui.ev("toast(%s)" % json.dumps(txt))
        time.sleep(0.3)
        out.append(ui.ev("(()=>{const t=$('toast'),r=document.createRange();r.selectNodeContents(t);const q=[...r.getClientRects()].filter(x=>x.width>0);"
                         "const b=t.getBoundingClientRect();return [new Set(q.map(x=>Math.round(x.top))).size,b.left>=0&&b.right<=innerWidth,Math.round(b.height)]})()"))
    rw = ui.ev("(()=>{const t=$('toast'),r=document.createRange(),n=t.firstChild,i=n.data.indexOf(%s);r.setStart(n,i);r.setEnd(n,i+1);"
               "return Math.round(r.getBoundingClientRect().width/parseFloat(getComputedStyle(t).fontSize)*100)/100})()" % json.dumps(RARE))
    ui.check("絞った字に無い字（%s）が出ても、端末の字で出る（幅 1em 前後）・1 行・画面の中・高さが変わらない" % RARE,
             [out[1][0], out[1][1], out[1][2] == out[0][2], 0.8 <= rw <= 1.2], [1, True, True, True])
    ui.check_no_errors("JS エラー 0")

    # ── ファイル ──
    ui.check("ファイル: docs/fonts/ は oxanium と zenkaku・zenkaku の中は OFL.txt と 3 つの太さ",
             [sorted(os.listdir(os.path.join(DOCS, "fonts"))), sorted(os.listdir(ZK))],
             [["oxanium", "zenkaku"], ["OFL.txt", "zk-400.woff2", "zk-500.woff2", "zk-700.woff2"]])
    ofl = open(os.path.join(ZK, "OFL.txt"), encoding="utf-8").read()
    ui.check("ファイル: OFL.txt は SIL OFL 1.1 で、Zen Kaku Gothic の著作権の表示があり、Reserved Font Name が無い",
             ["SIL OPEN FONT LICENSE Version 1.1" in ofl, "The Zen Kaku Gothic Project Authors" in ofl, "with Reserved Font Name" in ofl], [True, True, False])
    try:
        from fontTools.ttLib import TTFont
        got = []
        for w in WEIGHTS:
            f = TTFont(os.path.join(ZK, "zk-%d.woff2" % w))
            nm = {r.nameID: r.toUnicode() for r in f["name"].names if r.platformID == 3 and r.langID == 0x409}
            got.append([f.flavor, nm.get(1, "").startswith("Zen Kaku Gothic New"), f["OS/2"].usWeightClass,
                        "Open Font License" in nm.get(13, ""), "googlefonts/zen-kakugothic" in nm.get(0, ""),
                        os.path.getsize(os.path.join(ZK, "zk-%d.woff2" % w)) < 200_000])
        ui.check("ファイル: 3 つとも woff2・名前は Zen Kaku Gothic New・太さ 400・500・700・著作権と OFL の表示がある・1 つ 200KB 未満",
                 got, [["woff2", True, w, True, True, True] for w in WEIGHTS])
    except ImportError:
        pass
