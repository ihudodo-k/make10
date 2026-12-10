# -*- coding: utf-8 -*-
"""画面の字をページの中から読む（D1.35。本編 11.47 と同じ。APP-PLAN 2 章）。中身の説明は本編のケース localfont。

- Google Fonts を読まない・@font-face は ../fonts/zenkaku/ の 3 つ（400・500・700・swap）で、どれも読める
- 字のファイルに、6 つの言語の辞書（STR_CORE・STR_DAILY）の字と、画面に出ている字（盤・遊び方・設定・統計・ギブアップの確認・解いた後 × 6 つの言語 × 白と黒）が全部ある
- 絞った字に無い字が出ても、端末の字で出て崩れない
"""
import datetime
import json
import time

from uiharness import daily_ui as dui
from uiharness.cases import localfont as M

NAME = "画面の字をページの中から読む"


def run(ui):
    start, rows = dui.page_data()
    no = 12

    def at(n, hour=10):
        d = start + datetime.timedelta(days=n - 1)
        tz = datetime.timezone(datetime.timedelta(hours=9))
        return int(datetime.datetime(d.year, d.month, d.day, hour, tzinfo=tz).timestamp() * 1000)

    try:
        have = {w: M.cmap(w) for w in M.WEIGHTS}
    except ImportError:
        ui.check("fontTools が無いので、字のファイルの中身は見ない", True, True)
        have = None

    ui.open(now=at(no), tz="Asia/Tokyo")
    time.sleep(0.5)
    ui.ev(M.LOADED)
    for _ in range(60):
        if ui.ev("window.__zk") is not None:
            break
        time.sleep(0.1)
    ui.check("Google Fonts（fonts.googleapis.com・fonts.gstatic.com）を読まない（<link> にも、読み込んだものにも無い）", ui.ev(M.NET), [])
    ui.check("@font-face は ../fonts/zenkaku/ の 3 つ（400・500・700・swap）", ui.ev(M.FACES),
             [["../fonts/zenkaku/zk-%d.woff2" % w, str(w), "swap"] for w in M.WEIGHTS])
    ui.check("3 つの太さがどれも読める（loaded）・ページの字の指定は今までどおり（M10 Digits → Zen Kaku Gothic New → system-ui）",
             [ui.ev("window.__zk"), ui.ev("getComputedStyle(document.body).fontFamily.split(',').slice(0,3).map(s=>s.trim())")],
             [[["loaded"]] * 3, ['"M10 Digits"', '"Zen Kaku Gothic New"', "system-ui"]])
    ui.check("読み込んだ字は ../fonts/zenkaku/ のもの（500 と 700 は盤で使う）",
             ui.ev("[500,700].map(w=>performance.getEntriesByType('resource').some(e=>e.name.endsWith('/fonts/zenkaku/zk-'+w+'.woff2')))"), [True, True])

    if have is not None:
        d = ui.ev("JSON.stringify([STR_CORE,STR_DAILY])")
        ui.check("字のファイル（3 つの太さ）に、6 つの言語の辞書の字が全部ある（足りなければ python make10.py fonts）",
                 {w: M.missing(d, have[w]) for w in M.WEIGHTS}, {w: [] for w in M.WEIGHTS})
        seen = set()
        for dark in (False, True):
            for lang in M.LANGS:
                for js in ("", "$('dhelp').click()", "$('dset').click()", "$('dstats').click()", "$('dgiveup').click()",
                           "$('dgiveup').click();$('gu-yes').click()"):
                    ui.open(now=at(no), tz="Asia/Tokyo", lang=lang, dark=dark)
                    if js:
                        ui.ev(js)
                    time.sleep(0.15)
                    seen |= set(ui.ev(M.SEEN))
        ui.check("字のファイルに、画面に出ている字が全部ある（6 つの言語 × 白と黒 × 盤・遊び方・設定・統計・ギブアップの確認・解いた後。%d 字）" % len(seen),
                 {w: M.missing(seen, have[w]) for w in M.WEIGHTS}, {w: [] for w in M.WEIGHTS})

    ui.open(now=at(no), tz="Asia/Tokyo")
    out = []
    for txt in ("あいうえお", "あい%sうえお" % M.RARE):
        ui.ev("toast(%s)" % json.dumps(txt))
        time.sleep(0.3)
        out.append(ui.ev("(()=>{const t=$('toast'),r=document.createRange();r.selectNodeContents(t);const q=[...r.getClientRects()].filter(x=>x.width>0);"
                         "const b=t.getBoundingClientRect();return [new Set(q.map(x=>Math.round(x.top))).size,b.left>=0&&b.right<=innerWidth,Math.round(b.height)]})()"))
    rw = ui.ev("(()=>{const t=$('toast'),r=document.createRange(),n=[...t.childNodes].find(x=>x.nodeType===3&&x.data.includes(%s)),i=n.data.indexOf(%s);r.setStart(n,i);r.setEnd(n,i+1);"
               "return Math.round(r.getBoundingClientRect().width/parseFloat(getComputedStyle(n.parentElement).fontSize)*100)/100})()" % (json.dumps(M.RARE), json.dumps(M.RARE)))
    ui.check("絞った字に無い字（%s）が出ても、端末の字で出る（幅 1em 前後）・1 行・画面の中・高さが変わらない" % M.RARE,
             [out[1][0], out[1][1], out[1][2] == out[0][2], 0.8 <= rw <= 1.2], [1, True, True, True])
    ui.check_no_errors("JS エラー 0")
