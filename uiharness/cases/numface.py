# -*- coding: utf-8 -*-
"""数字の字（11.38。ユーザーが決めた。GAME-SPEC 4-5・DESIGN.md 2-1・BRAND.md）。

式の数字 .num・正解の「10」（.eq.hit）・遊び方の見本の盤の数字と 10（.dnum・.deq）を、開発者でなくても
Oxanium（docs/fonts/oxanium/digits.woff2。数字 0〜9 だけの可変フォント）・太さ 480・横 0.89・縦 1 にする。ここで見ること:
- 開発者でない人（保存データ無し）で、字・太さ・横の倍率（.ng の transform）が決めた値・字が読めている。演算子・括弧・トレイ・上のバー・丸ボタン・
  ホーム・読み出し行のほかの文は今の字（Zen Kaku Gothic New）
- 遊び方の見本の盤（.dnum・.deq）も同じ字。見本の記号（.dtok）は今の字
- 候補のファイルが残っていない（docs/fonts/ は oxanium だけ・@font-face は 1 つ・ソースに候補の名前が無い）・OFL.txt がある
- 古い保存データ（11.35〜11.37 の numFont・横・縦・太さ）で壊れない（開発者でないと既定）
- 字が読めないとき（要求を止める）: JS エラーが無く、数字は今の字で出て、数字の箱・式の並びは 1px も変わらず、10 は真ん中
- 字の読み込みが遅れたとき（要求を止めておいて後で通す）: 届く前は今の字で、10 は真ん中。届いた後に 10 の位置を決め直して、また真ん中
- 6 つの言語 × 320×568・360×640・360×690・390×844・1440×900（normal の回だけ）: クラシックの 1 問目といちばん長い解答例で、
  10 の位置（上の段の字の下端と式の字の上端の真ん中から 1px 以内・重ならない）と、式のはみ出しが無い（式が式の場所と画面の中・数字の字の箱が数字の箱の中・
  数字の字の画素が式の場所の中で切れない）
10 の位置の測り方はケース ten_y と同じ（画面の写真の画素）。開発者のスライダーはケース size_dev
"""
import json
import os
import time

from uiharness import ui as U
from uiharness.cases import ten_y as T
from uiharness.cases.size_dev import NG, RECTS, LAYOUT, SETUP, fonts_ready

NAME = "数字の字（Oxanium）"

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS = os.path.join(ROOT, "docs")
LANGS = ["ja", "en", "es", "pt-BR", "de", "fr"]
SIZES = [(320, 568), (360, 640), (360, 690), (390, 844), (1440, 900)]
FACE = "(s=>{const e=document.querySelector(s);if(!e)return null;const c=getComputedStyle(e);return [c.fontFamily.split(',')[0],c.fontWeight]})"
STATUS = "[...document.fonts].filter(f=>f.family.replace(/\"/g,'')==='M10 Digits').map(f=>f.status)"
DIG = ['"M10 Digits"', "480"]
ZEN = '"Zen Kaku Gothic New"'
# 今の字のままのもの（記号を置いた式で）
OTHERS = ["body", "#expr .tok.op", "#expr .tok.lp", "#expr .tok.fac", "#tray .chip", "#pcode", "#pdiff", "#hint", "#home", "#play .readout .eq", "#sub"]
OTH = "[%s].map(s=>{const f=%s(s);return [s,f&&f[0]]})" % (",".join(json.dumps(x) for x in OTHERS), FACE)
# 式のはみ出し: [式が式の場所の中, 式の場所が画面の中, 数字の字の箱（.ng。字の送り幅 × 横の倍率）が数字の箱の中（横）]
OVER = ("(()=>{const w=$('exprwrap').getBoundingClientRect(),x=$('expr').getBoundingClientRect(),in_=(a,b,k)=>a[k[0]]>=b[k[0]]-0.5&&a[k[1]]<=b[k[1]]+0.5;"
        "const ng=[...document.querySelectorAll('#expr .num')].map(e=>[e.getBoundingClientRect(),(e.querySelector('.ng')||e).getBoundingClientRect()]);"
        "return [in_(x,w,['left','right']),w.left>=0&&w.right<=innerWidth+0.5,ng.every(([b,g])=>in_(g,b,['left','right']))]})()")
# 縦: 式の場所の overflow を外し、数字の字だけを見せて、画面の写真で字の画素のある行が式の場所の中か（切れていないか）
DIGITS_ONLY = "#play *{visibility:hidden!important}#expr .num,#expr .num *{visibility:visible!important}"


def clip(ui):
    """[数字の字の画素の上端・下端, 式の場所の上端・下端]。字が式の場所で切れていなければ、前が後の中"""
    w = T.rect(ui, "#exprwrap")
    ui.ev("(()=>{const s=document.createElement('style');s.id='__dig';s.textContent=%s;document.head.appendChild(s);$('exprwrap').style.overflow='visible'})()" % json.dumps(DIGITS_ONLY))
    try:
        rows = T.ink_rows(ui, {"l": w["l"], "r": w["r"], "t": w["t"] - 60, "b": w["b"] + 60})
    finally:
        ui.ev("$('__dig').remove();$('exprwrap').style.overflow=''")
    return ([min(rows), max(rows) + 1] if rows else [0, 0]), [w["t"], w["b"]]


def check_clip(ui, label):
    (a, b), (t, bt) = clip(ui)
    ui.check("%s: 数字の字は式の場所の中（切れない。字 %d〜%d・式の場所 %.1f〜%.1f）" % (label, a, b, t, bt), [a >= t - 0.5, b <= bt + 0.5], [True, True])


def play(ui, save=None, lang="ja"):
    ui.open(save if save is not None else {"ci": 0, "cleared": 0}, lang=lang)
    ui.ev("go('home');start('course')")
    fonts_ready(ui, '480 52px "M10 Digits"')


def solved(ui, wait=0.9):
    ui.solve(wait=wait)
    ui.ev("hideWin()")
    time.sleep(0.4)


def run(ui):
    # ══ 開発者でない人（保存データ無し）══
    ui.open(None)
    ui.ev("go('home');start('course')")
    fonts_ready(ui, '480 52px "M10 Digits"')
    ui.ev(SETUP)
    time.sleep(0.3)
    rects0, lay0 = ui.ev(RECTS), ui.ev(LAYOUT)
    ui.check("開発者でない人: 字の読み込みは済んでいる（M10 Digits が 1 つ・loaded）", ui.ev(STATUS), ["loaded"])
    ui.check("開発者でない人: 式の数字は Oxanium（M10 Digits）・太さ 480・横 0.89・縦 1（どの数字も .ng で包む）",
             [ui.ev(FACE + "('#expr .num')"), ui.ev(NG + "('#expr .num')"),
              ui.ev("[...document.querySelectorAll('#expr .num')].every(e=>e.querySelector(':scope>.ng'))"),
              ui.ev("document.fonts.check('480 52px \"M10 Digits\"','0123456789')")],
             [DIG, [0.89, 1], True, True])
    ui.check("開発者でない人: ほかの字（記号・括弧・階乗・トレイ・上のバー・丸ボタン・ホーム・読み出し行・下の文）は今の字",
             ui.ev(OTH), [[s, ZEN] for s in OTHERS])
    ui.check("開発者でない人: 記号・トレイの太さも今のまま（演算子 600・トレイ 700）",
             [ui.ev(FACE + "('#expr .tok.op')")[1], ui.ev(FACE + "('#tray .chip')")[1]], ["600", "700"])
    ui.open(None)
    ui.ev("go('home');start('course')")
    ui.solve(wait=1.2)
    ui.check("開発者でない人: 正解の「10」も同じ字・太さ・横 0.89（10 の倍率 3.5 は #eq のまま）",
             [ui.ev("$('eq').className"), ui.ev(FACE + "('#eq')"), ui.ev(NG + "('#eq')"),
              round(ui.ev("new DOMMatrix(getComputedStyle($('eq')).transform).a"), 3)], ["eq hit", DIG, [0.89, 1], 3.5])
    # 遊び方の見本の盤
    ui.ev("hideWin();go('help')")
    time.sleep(0.4)
    ui.check("遊び方の見本の盤: 数字（.dnum）と 10（.deq）も同じ字・太さ・横 0.89。記号（.dtok）は今の字",
             [ui.ev("[...new Set([...document.querySelectorAll('#help .dnum,#help .deq')].map(e=>{const c=getComputedStyle(e);return c.fontFamily.split(',')[0]+' '+c.fontWeight}))]"),
              ui.ev("[...document.querySelectorAll('#help .dnum,#help .deq')].every(e=>{const g=e.querySelector(':scope>.ng');return g&&new DOMMatrix(getComputedStyle(g).transform).a.toFixed(2)==='0.89'})"),
              ui.ev("document.querySelectorAll('#help .dnum,#help .deq').length>8"),
              ui.ev("[...new Set([...document.querySelectorAll('#help .dtok')].map(e=>getComputedStyle(e).fontFamily.split(',')[0]))]")],
             [['"M10 Digits" 480'], True, True, [ZEN]])
    ui.check_no_errors("開発者でない人で JS エラー 0")

    # ══ 候補のファイルが残っていない ══
    src = open(os.path.join(DOCS, "index.html"), encoding="utf-8").read()
    ui.check("候補のファイル: docs/fonts/ は oxanium だけで、中は digits.woff2 と OFL.txt",
             [sorted(os.listdir(os.path.join(DOCS, "fonts"))), sorted(os.listdir(os.path.join(DOCS, "fonts", "oxanium")))],
             [["oxanium"], ["OFL.txt", "digits.woff2"]])
    ofl = open(os.path.join(DOCS, "fonts", "oxanium", "OFL.txt"), encoding="utf-8").read()
    ui.check("候補のファイル: OFL.txt は SIL OFL 1.1 で、Oxanium の著作権の表示がある",
             ["SIL OPEN FONT LICENSE Version 1.1" in ofl, "Copyright 2019 The Oxanium Project Authors" in ofl], [True, True])
    gone = ["saira", "oswald", "orbitron", "michroma", "chakra", "exo2", "inter", "plex", "space", "aldrich"]
    ui.check("候補のファイル: ソースに候補の場所・名前・フォントの選びが無い（NUM_FONTS・M10 Digits A〜K・#dv-numFonts）",
             [[g for g in gone if "fonts/%s/" % g in src], [c for c in "ABCDEFGHIJK" if "M10 Digits %s" % c in src], "NUM_FONTS" in src, "dv-numFonts" in src],
             [[], [], False, False])
    ui.check("候補のファイル: 数字の字の @font-face は 1 つ（docs/fonts/oxanium/digits.woff2・太さ 200 800・font-display swap・数字だけ）・先に読み始める（preload）",
             [ui.ev("[...document.styleSheets].flatMap(s=>{try{return [...s.cssRules]}catch(e){return []}}).filter(r=>r instanceof CSSFontFaceRule&&/M10/.test(r.style.fontFamily))"
                    ".map(r=>[r.style.fontFamily,/fonts\\/oxanium\\/digits\\.woff2/.test(r.style.getPropertyValue('src')),r.style.getPropertyValue('font-weight'),r.style.getPropertyValue('font-display'),r.style.getPropertyValue('unicode-range')])"),
              ui.ev("[...document.querySelectorAll('link[rel=preload]')].map(l=>[l.getAttribute('href'),l.getAttribute('as'),l.getAttribute('type'),l.hasAttribute('crossorigin')])")],
             [[['"M10 Digits"', True, "200 800", "swap", "U+30-39"]], [["fonts/oxanium/digits.woff2", "font", "font/woff2", True]]])

    # ══ 古い保存データ（開発者でない人）══
    for dv in ({"numFont": 3}, {"numFont": 11, "numX": 1.3, "numY": 1.5, "numW": 300}, {"numFont": "x", "numX": "1"}):
        play(ui, {"ci": 0, "cleared": 0, "dev": False, "devVars": dv})
        ui.ev(SETUP)
        time.sleep(0.2)
        ui.check("古い保存データ %s（開発者でない）: 字は Oxanium・太さ 480・横 0.89・縦 1・numFont を持たない・箱は同じ" % json.dumps(dv),
                 [ui.ev(FACE + "('#expr .num')"), ui.ev(NG + "('#expr .num')"), ui.ev("'numFont' in G.devVars"), ui.ev(RECTS) == rects0],
                 [DIG, [0.89, 1], False, True])
    ui.check_no_errors("古い保存データで JS エラー 0")

    # ══ 字が読めないとき ══
    ws = ui.c.ws
    ws.call("Network.enable")
    ws.call("Network.setBlockedURLs", {"urls": ["*digits.woff2*"]})
    try:
        ui.open({"ci": 0, "cleared": 0})
        ui.ev("go('home');start('course')")
        for _ in range(40):
            if ui.ev(STATUS) == ["error"]:
                break
            time.sleep(0.1)
        ui.ev(SETUP)
        time.sleep(0.3)
        ui.check("字が読めないとき: 字は読めていない（error）・数字は今の字で出る（指定は M10 Digits の次に今の字）・太さ 480・横 0.89 はそのまま",
                 [ui.ev(STATUS), ui.ev("getComputedStyle(document.querySelector('#expr .num')).fontFamily.split(',')[1].trim()"), ui.ev(NG + "('#expr .num')")],
                 [["error"], ZEN, [0.89, 1]])
        ui.check("字が読めないとき: 数字の箱・記号・枠・トレイ・式の場所・読み出し行は 1px も変わらない・式の幅・縮小率も同じ",
                 [ui.ev(RECTS) == rects0, ui.ev(LAYOUT) == lay0], [True, True])
        ui.open({"ci": 0, "cleared": 0})
        ui.ev("go('home');start('course')")
        time.sleep(0.5)
        solved(ui)
        T.check_place(ui, "字が読めないとき")
        ui.check_no_errors("字が読めないとき: JS エラー 0")
    finally:
        ws.call("Network.setBlockedURLs", {"urls": []})

    # ══ 字の読み込みが遅れたとき（要求を止めておき、後で通す）══
    delayed(ui, rects0)

    # ══ 6 つの言語 × 5 つの画面（normal の回だけ）══
    if ui.viewport == "normal":
        for w, h in SIZES:
            ui.c.metrics(w, h)
            for lang in LANGS:
                lb = "%s・%d×%d" % (lang, w, h)
                play(ui, lang=lang)
                solved(ui)
                ui.check("%s: 正解の 10 が Oxanium・太さ 480・横 0.89" % lb, [ui.ev(FACE + "('#eq')"), ui.ev(NG + "('#eq')")], [DIG, [0.89, 1]])
                T.check_place(ui, lb + "・クラシックの 1 問目")
                ui.check("%s・クラシックの 1 問目: 式のはみ出しが無い" % lb, ui.ev(OVER), [True] * 3)
                check_clip(ui, lb + "・クラシックの 1 問目")
                T.longest_free(ui)
                fonts_ready(ui, '480 52px "M10 Digits"')
                solved(ui)
                ui.check("%s・いちばん長い解答例: 式のはみ出しが無い（式は縮む）" % lb, [ui.ev(OVER), ui.ev("curExprScale<1")], [[True] * 3, True])
                check_clip(ui, lb + "・いちばん長い解答例")
                T.check_place(ui, lb + "・いちばん長い解答例")
        ui.c.metrics(430, 900)
    ui.check_no_errors("JS エラー 0")


def delayed(ui, rects0):
    ws = ui.c.ws
    ui.open({"ci": 0, "cleared": 0})
    paused = []

    def pump(want):
        while True:
            m = ws.recv()
            if m.get("method") == "Fetch.requestPaused":
                paused.append(m["params"]["requestId"])
            if m.get("id") == want:
                return m.get("result", {})

    def ev2(expr):
        r = pump(ws.send("Runtime.evaluate", {"expression": expr, "returnByValue": True}))
        return (r.get("result") or {}).get("value")

    pump(ws.send("Fetch.enable", {"patterns": [{"urlPattern": "*digits.woff2*", "requestStage": "Request"}]}))
    try:
        pump(ws.send("Page.navigate", {"url": ui.url + "?lang=ja"}))
        for _ in range(200):
            if ev2("typeof G==='object'&&typeof go==='function'&&document.readyState!=='loading'") and paused:
                break
            time.sleep(0.05)
        for _ in range(20):          # 同じ字の 2 つ目の要求が出たら拾う
            ev2("1")
            time.sleep(0.05)
        ui.check("字が遅れたとき: 字の要求を止めている（%d 本）" % len(paused), len(paused) >= 1, True)
        ui.c.ev(U.SOLVE)
        ui.ev("G.hconf=false;go('home');start('course')")
        time.sleep(0.3)
        ui.check("字が遅れたとき: 届く前は字が読めていない（loading）・数字は今の字で出る",
                 [ui.ev(STATUS), ui.ev("document.fonts.check('480 52px \"M10 Digits\"','0')")], [["loading"], False])
        ui.ev(SETUP)
        time.sleep(0.3)
        ui.check("字が遅れたとき: 届く前も、数字の箱・記号・枠・トレイ・式の場所・読み出し行は 1px も変わらない", ui.ev(RECTS) == rects0, True)
        ui.ev("clearAll();render()")
        (a0, b0), (t0, bt0) = clip(ui)
        ui.check("字が遅れたとき: 届く前も数字は見えている（字の画素がある。font-display:swap）・式の場所の中（字 %d〜%d・式の場所 %.1f〜%.1f）" % (a0, b0, t0, bt0),
                 [b0 - a0 > 10, a0 >= t0 - 0.5, b0 <= bt0 + 0.5], [True, True, True])
        solved(ui)
        before = T.check_place(ui, "字が遅れたとき・届く前（今の字）")
        for rid in paused:
            ws.call("Fetch.continueRequest", {"requestId": rid})
        for _ in range(60):
            if ui.ev(STATUS) == ["loaded"]:
                break
            time.sleep(0.1)
        time.sleep(0.4)
        ui.check("字が遅れたとき: 通すと字が届く（loaded）・正解の 10 は Oxanium", [ui.ev(STATUS), ui.ev(FACE + "('#eq')")], [["loaded"], DIG])
        after = T.check_place(ui, "字が遅れたとき・届いた後（10 の位置を決め直す）")
        ui.check("字が遅れたとき: 届く前と後で、10 の字の上端・下端（%s → %s）" % (before["ten"], after["ten"]), True, True)
        ui.check_no_errors("字が遅れたとき: JS エラー 0")
    finally:
        ws.call("Fetch.disable")
