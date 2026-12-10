# -*- coding: utf-8 -*-
"""数字の字（D1.29 で式の数字と正解の「10」を Oxanium に決め、D1.30 でページの数字の全部に。本編 11.38・11.40 と同じ。DAILY-SPEC 13 章）。

Web のデイリーも、ページの font-family の先頭が数字だけの字 "M10 Digits"（docs/fonts/oxanium/digits.woff2 を ../fonts/ から。Oxanium の太さ 480 の
固定の形を横 0.89 倍にしたもの）。本編と同じ文（照合は sync）。ここで見ること:
- 画面に出ている数字の全部: 問題の画面（上の段の番号と日付・ヒントの残数）・解いた後（時間・連続日数・みんなの結果の数と %）・統計とカレンダー・
  設定（音量の %）・遊び方（式の見本・見本の盤）・トーストで、字の指定の先頭が M10 Digits・数字 1 文字の幅 0.514em・0〜9 の幅が同じ
- 外すもの: データ移行のコード #mv-code とその入力 #mv-in は今の字
- 式の数字と 10 は字を包まない（CSS の倍率は 1）・字が読めないとき（要求を止める）: JS エラーが無く、数字の箱・式の並びは 1px も変わらず、10 は真ん中
- 白（既定）と黒（ダークモード）の両方
- 6 つの言語 × 320×568・360×640・360×690・390×844・1440×900（normal の回だけ）: 1 問目と解答例がいちばん長い日で、10 の位置と式のはみ出し、
  解いた後と統計で、数字のある短い文が 1 行に収まり、画面の外へはみ出さない。上のバーの番号と日付が、1 年のどの日付と番号 #999 でも収まる（D1.30 の dmidFit）
測り方は本編のケース numface・ten_y と同じ
"""
import datetime
import time

from uiharness import daily_ui as dui
from uiharness.cases import ten_y as T
from uiharness.cases import numface as M
from uiharness.cases.size_dev import RECTS, LAYOUT, fonts_ready

NAME = "数字の字（Oxanium）"
TZ = "Asia/Tokyo"
# 上のバーの真ん中に、1 年の日付と 3 桁の番号を入れていき、[欄からはみ出す日の数, 統計のボタンが画面の外に出る日の数]（D1.30。収まらないときは dmidFit() が左の空きをやめる）
TOPFIT = r"""(()=>{let over=0,out=0;for(let k=0;k<366;k++){const day=new Date(2027,0,1+k,12);
$("dinfo").innerHTML=t("daily.top_date_html",{no:999,md:new Intl.DateTimeFormat(LANG,DATE_FMT[LANG]).format(day),wd:new Intl.DateTimeFormat(LANG,{weekday:"short"}).format(day)});dmidFit();
const m=$('dmid');if(m.scrollWidth>m.clientWidth+0.5)over++;if($('dstats').getBoundingClientRect().right>innerWidth+0.5)out++}drawTop();return [over,out]})()"""
AGG = {"s": 412, "g": 96, "s0": 268, "b": [38, 121, 147, 82, 24]}


def run(ui):
    start, rows = dui.page_data()
    day = lambda n: (start + datetime.timedelta(days=n - 1)).isoformat()      # noqa: E731
    first, longest = rows[0], max(rows, key=lambda r: len(r["sol"]))

    def at(n, hour=10):
        d = start + datetime.timedelta(days=n - 1)
        tz = datetime.timezone(datetime.timedelta(hours=9))
        return int(datetime.datetime(d.year, d.month, d.day, hour, tzinfo=tz).timestamp() * 1000)

    no = 12
    rec = {"v": 1, "cur": None, "days": {str(k): {"r": "s", "t": 61000 + k * 7000, "h": k % 3, "sh": 0, "e": rows[k - 1]["sol"]} for k in range(1, no) if k != 5}}

    def opened(r, lang="ja", **k):
        ui.open(date=day(r["no"]), lang=lang, **k)
        fonts_ready(ui, '52px "M10 Digits"')
        time.sleep(0.2)

    def solved(r):
        ui.ev("showResult=()=>{}")                     # 結果の画面になる前で止めて測る（ケース ten_y と同じ）
        ui.solve(r["sol"], wait=0.9)

    def live(lang="ja", dark=True):
        """記録のある日に開いて解き、結果の画面まで出す（みんなの結果つき）"""
        ui.open(now=at(no), tz=TZ, lang=lang, dark=dark, store=rec, api={"mode": "ok", "agg": AGG})
        fonts_ready(ui, '52px "M10 Digits"')
        ui.solve(rows[no - 1]["sol"], wait=1.6)

    opened(first)
    rects0, lay0 = ui.ev(RECTS), ui.ev(LAYOUT)
    ui.check("既定は DEV_DEFAULT の numW 480・numX 1・numY 1、字のファイルは太さ 480・横 0.89（NUM_FILE。本編と同じ文）",
             [ui.ev("[DEV_DEFAULT.numW,DEV_DEFAULT.numX,DEV_DEFAULT.numY]"), ui.ev("[NUM_FILE.w,NUM_FILE.x]")], [[480, 1, 1], [480, 0.89]])
    ui.check("字の読み込みは済んでいる（M10 Digits が 1 つ・loaded。../fonts/oxanium/digits.woff2）・先に読み始める（preload）",
             [ui.ev(M.STATUS),
              ui.ev("[...document.styleSheets].flatMap(s=>{try{return [...s.cssRules]}catch(e){return []}}).filter(r=>r instanceof CSSFontFaceRule&&/M10/.test(r.style.fontFamily)).map(r=>/\\.\\.\\/fonts\\/oxanium\\/digits\\.woff2/.test(r.style.getPropertyValue('src')))"),
              ui.ev("[...document.querySelectorAll('link[rel=preload]')].map(l=>l.getAttribute('href'))")],
             [["loaded"], [True], ["../fonts/oxanium/digits.woff2"]])
    ui.check("ページの字の指定の先頭が M10 Digits・式の数字と 10 は字を包まない（CSS の倍率は 1）",
             [ui.ev("['body','#expr .num','#dinfo','#tray .chip','#hint'].map(s=>getComputedStyle(document.querySelector(s)).fontFamily.split(',').slice(0,2).map(x=>x.trim()))"),
              ui.ev("document.querySelectorAll('.ng').length"), ui.ev("document.documentElement.classList.contains('numsc')")],
             [[[M.M10, M.ZEN]] * 5, 0, False])
    M.check_walk(ui, "問題の画面（上の段・ヒントの残数・式）", least=5)
    solved(first)
    ui.check("正解の「10」は M10 Digits・包まない", [ui.ev("$('eq').className"), ui.ev("getComputedStyle($('eq')).fontFamily.split(',')[0]"), ui.ev("$('eq').querySelector('.ng')")],
             ["eq hit", M.M10, None])
    T.check_place(ui, "1 問目")
    for dark in (False, True):
        mode = "黒" if dark else "白"
        live(dark=dark)
        M.check_walk(ui, "%s・解いた後（時間・連続日数・みんなの結果の数と %%）" % mode, least=8, short_one_line=True)
        ui.ev("dstats.click()")
        time.sleep(0.5)
        M.check_walk(ui, "%s・統計とカレンダー" % mode, least=15, short_one_line=True)
        live(dark=dark)
        ui.ev("dset.click()")
        time.sleep(0.4)
        M.check_walk(ui, "%s・設定（音量の %%・版）" % mode, least=2)
        ui.ev("$('t-move').click()")
        time.sleep(0.4)
        ui.check("%s・外すもの: データ移行のコード #mv-code とその入力 #mv-in は今の字" % mode,
                 ui.ev("['#mv-code','#mv-in'].map(s=>getComputedStyle(document.querySelector(s)).fontFamily.split(',')[0])"), [M.ZEN, M.ZEN])
    opened(first)
    ui.ev("document.getElementById('dhelp').click()")
    time.sleep(0.5)
    items = M.check_walk(ui, "遊び方（式の見本・見本の盤・数）", least=8)
    ui.check("遊び方: 式の見本と見本の盤の数字（.dnum）も M10 Digits",
             [any(x[1].startswith("code") for x in items), ui.ev("[...new Set([...document.querySelectorAll('.dnum,.deq,#dhelpbody code')].map(e=>getComputedStyle(e).fontFamily.split(',')[0]))]")],
             [True, [M.M10]])
    ui.check_no_errors("JS エラー 0")

    # ══ 字が読めないとき ══
    ws = ui.c.ws
    ws.call("Network.enable")
    ws.call("Network.setBlockedURLs", {"urls": ["*digits.woff2*"]})
    try:
        ui.open(date=day(first["no"]))
        for _ in range(40):
            if ui.ev(M.STATUS) == ["error"]:
                break
            time.sleep(0.1)
        ui.check("字が読めないとき: 字は読めていない（error）・数字は今の字で出る・数字の箱・式の並びは 1px も変わらない",
                 [ui.ev(M.STATUS), ui.ev("getComputedStyle(document.querySelector('#expr .num')).fontFamily.split(',')[1].trim()"),
                  ui.ev(RECTS) == rects0, ui.ev(LAYOUT) == lay0], [["error"], M.ZEN, True, True])
        solved(first)
        T.check_place(ui, "字が読めないとき")
        live()
        ui.check("字が読めないとき: 解いた後の画面がはみ出さない", ui.ev(M.OUTSIDE), [])
        ui.check_no_errors("字が読めないとき: JS エラー 0")
    finally:
        ws.call("Network.setBlockedURLs", {"urls": []})

    # ══ 6 つの言語 × 5 つの画面（normal の回だけ）══
    if ui.viewport == "normal":
        for w, h in M.SIZES:
            ui.resize(w, h)
            for lang in M.LANGS:
                for label, r in (("1 問目", first), ("解答例がいちばん長い日（#%d）" % longest["no"], longest)):
                    lb = "%s・%d×%d・%s" % (lang, w, h, label)
                    opened(r, lang)
                    solved(r)
                    T.check_place(ui, lb)
                    ui.check("%s: 式のはみ出しが無い" % lb, ui.ev(M.OVER), [True] * 3)
                    M.check_clip(ui, lb)
                lb = "%s・%d×%d" % (lang, w, h)
                ui.check("%s: 上のバーの番号と日付（1 年のどの日付・番号 #999 でも）が 1 行で欄に収まり、統計のボタンが画面の中" % lb, ui.ev(TOPFIT), [0, 0])
                live(lang)
                M.check_walk(ui, lb + "・解いた後", least=8, short_one_line=True)
                ui.ev("dstats.click()")
                time.sleep(0.5)
                M.check_walk(ui, lb + "・統計とカレンダー", least=15, short_one_line=True)
        ui.restore()
    ui.check_no_errors("JS エラー 0")
