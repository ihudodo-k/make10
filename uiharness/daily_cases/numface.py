# -*- coding: utf-8 -*-
"""数字の字（D1.29。本編 11.38 と同じ。DAILY-SPEC 13 章）。

Web のデイリーも、式の数字・正解の「10」・遊び方の見本の盤の数字と 10 を Oxanium（docs/fonts/oxanium/digits.woff2 を ../fonts/ から）・
太さ 480・横 0.89・縦 1 にする（DEV_DEFAULT の numW・numX・numY。本編と同じ文。照合は sync）。ここで見ること:
- 字・太さ・横の倍率が決めた値・字が読めている・ほかの字（上の段・記号・トレイ・読み出し行）は今の字（Zen Kaku Gothic New）
- 遊び方の見本の盤（.dnum・.deq）も同じ字
- 字が読めないとき（要求を止める）: JS エラーが無く、数字の箱・式の並びは 1px も変わらず、10 は真ん中
- 6 つの言語 × 320×568・360×640・360×690・390×844・1440×900（normal の回だけ）: 1 問目と解答例がいちばん長い日で、10 の位置と式のはみ出し
測り方は本編のケース numface・ten_y と同じ（画面の写真の画素）
"""
import datetime
import time

from uiharness import daily_ui as dui
from uiharness.cases import ten_y as T
from uiharness.cases import numface as M
from uiharness.cases.size_dev import NG, RECTS, LAYOUT, fonts_ready

NAME = "数字の字（Oxanium）"
OTHERS = ["body", "#dinfo", "#tray .chip", "#play .readout .eq", "#hint"]


def run(ui):
    start, rows = dui.page_data()
    day = lambda n: (start + datetime.timedelta(days=n - 1)).isoformat()      # noqa: E731
    first, longest = rows[0], max(rows, key=lambda r: len(r["sol"]))

    def opened(r, lang="ja"):
        ui.open(date=day(r["no"]), lang=lang)
        fonts_ready(ui, '480 52px "M10 Digits"')
        time.sleep(0.2)

    def solved(r):
        ui.ev("showResult=()=>{}")                     # 結果の画面になる前で止めて測る（ケース ten_y と同じ）
        ui.solve(r["sol"], wait=0.9)

    opened(first)
    rects0, lay0 = ui.ev(RECTS), ui.ev(LAYOUT)
    ui.check("既定は DEV_DEFAULT の numW 480・numX 0.89・numY 1（本編と同じ文）", ui.ev("[DEV_DEFAULT.numW,DEV_DEFAULT.numX,DEV_DEFAULT.numY]"), [480, 0.89, 1])
    ui.check("字の読み込みは済んでいる（M10 Digits が 1 つ・loaded。../fonts/oxanium/digits.woff2）・先に読み始める（preload）",
             [ui.ev(M.STATUS),
              ui.ev("[...document.styleSheets].flatMap(s=>{try{return [...s.cssRules]}catch(e){return []}}).filter(r=>r instanceof CSSFontFaceRule&&/M10/.test(r.style.fontFamily)).map(r=>/\\.\\.\\/fonts\\/oxanium\\/digits\\.woff2/.test(r.style.getPropertyValue('src')))"),
              ui.ev("[...document.querySelectorAll('link[rel=preload]')].map(l=>l.getAttribute('href'))")],
             [["loaded"], [True], ["../fonts/oxanium/digits.woff2"]])
    ui.check("式の数字は Oxanium（M10 Digits）・太さ 480・横 0.89・縦 1（どの数字も .ng で包む）",
             [ui.ev(M.FACE + "('#expr .num')"), ui.ev(NG + "('#expr .num')"),
              ui.ev("[...document.querySelectorAll('#expr .num')].every(e=>e.querySelector(':scope>.ng'))")], [M.DIG, [0.89, 1], True])
    others = "[%s].map(s=>{const f=%s(s);return [s,f&&f[0]]})" % (",".join('"%s"' % x for x in OTHERS), M.FACE)
    ui.check("ほかの字（上の段・トレイ・読み出し行・丸ボタン）は今の字", ui.ev(others), [[s, M.ZEN] for s in OTHERS])
    solved(first)
    ui.check("正解の「10」も同じ字・太さ・横 0.89", [ui.ev("$('eq').className"), ui.ev(M.FACE + "('#eq')"), ui.ev(NG + "('#eq')")], ["eq hit", M.DIG, [0.89, 1]])
    T.check_place(ui, "1 問目")
    # 遊び方の見本の盤
    opened(first)
    ui.ev("document.getElementById('dhelp').click()")
    time.sleep(0.5)
    ui.check("遊び方の見本の盤: 数字（.dnum）と 10（.deq）も同じ字・太さ・横 0.89",
             [ui.ev("[...new Set([...document.querySelectorAll('.dnum,.deq')].map(e=>{const c=getComputedStyle(e);return c.fontFamily.split(',')[0]+' '+c.fontWeight}))]"),
              ui.ev("[...document.querySelectorAll('.dnum,.deq')].every(e=>{const g=e.querySelector(':scope>.ng');return g&&new DOMMatrix(getComputedStyle(g).transform).a.toFixed(2)==='0.89'})"),
              ui.ev("document.querySelectorAll('.dnum,.deq').length>4")],
             [['"M10 Digits" 480'], True, True])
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
                    ui.check("%s: 正解の 10 が Oxanium・太さ 480・横 0.89" % lb, [ui.ev("$('eq').className"), ui.ev(M.FACE + "('#eq')"), ui.ev(NG + "('#eq')")],
                             ["eq hit", M.DIG, [0.89, 1]])
                    T.check_place(ui, lb)
                    ui.check("%s: 式のはみ出しが無い" % lb, ui.ev(M.OVER), [True] * 3)
                    M.check_clip(ui, lb)
        ui.restore()
    ui.check_no_errors("JS エラー 0")
