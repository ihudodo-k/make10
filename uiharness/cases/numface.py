# -*- coding: utf-8 -*-
"""数字の字（11.38 で式の数字と正解の「10」を Oxanium に決め、11.40 でページの数字の全部に。GAME-SPEC 4-5・DESIGN.md 2-1・BRAND.md）。

ページの font-family の先頭が数字だけの字 "M10 Digits"（docs/fonts/oxanium/digits.woff2。Oxanium の太さ 480 の固定の形を横 0.89 倍にした数字 0〜9 だけのもの。
unicode-range が 0〜9 だけ）なので、数字はどこでも Oxanium、ほかの文字は今の字（Zen Kaku Gothic New）。ここで見ること:
- 画面に出ている数字（文字の中の 0〜9）の全部: ホーム・問題の画面（上のバー・ヒントの残数・括弧の残り）・正解のカード・統計・設定（版）・遊び方（式の見本・見本の盤）・
  開発者パネル・トースト・本編の中のデイリー（解いた後・カレンダーの日付）で、字の指定の先頭が M10 Digits・描いた数字 1 文字の幅が 0.514em（Oxanium を横 0.89 倍。
  今の字の数字は 0.409〜0.508em）・0〜9 の幅が同じ（数が変わっても横に揺れない）
- 外すもの: 問題の共有コード #pcodev（英字と数字が混ざる）・入力欄（コードの入力 #codein・開発者パネルの書き出し）は今の字
- 字は 1 つの @font-face（digits.woff2・太さ 100〜900・swap・数字だけ）・先に読み始める（preload）・ファイルは数字だけで送り幅が同じ・OFL.txt がある・候補のファイルが残っていない
- 式の数字と正解の 10 の見た目は 11.38〜11.39 と同じ（画面の写真の字の端。11.39 の値を下の BASE に持つ。1px 以内）・字を包まない（CSS の倍率は 1）
- 古い保存データ（11.35〜11.39 の numFont・横・縦・太さ）で壊れない（開発者でないと既定）
- 字が読めないとき（要求を止める）: JS エラーが無く、数字は今の字で出て、数字の箱・式の並びは 1px も変わらず、10 は真ん中
- 字の読み込みが遅れたとき（要求を止めておいて後で通す）: 届く前は今の字で、10 は真ん中。届いた後に 10 の位置を決め直して、また真ん中
- 6 つの言語 × 320×568・360×640・360×690・390×844・1440×900（normal の回だけ）: 10 の位置と式のはみ出し（クラシックの 1 問目といちばん長い解答例）、
  統計とカレンダーで、数字のある短い文が 1 行に収まり（折り返さない）、画面の外へはみ出さない。統計のいちばん長い値（1000 / 1000 puzzles など）が項目に収まる（statFit()）
10 の位置の測り方はケース ten_y と同じ（画面の写真の画素）。開発者のスライダーはケース size_dev
"""
import base64
import json
import os
import re
import time

from uiharness import ui as U
from uiharness.cases import ten_y as T, drag_out
from uiharness.cases.daily import NOW, PROG
from uiharness.cases.size_dev import RECTS, LAYOUT, SETUP, fonts_ready

NAME = "数字の字（Oxanium）"

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS = os.path.join(ROOT, "docs")
LANGS = ["ja", "en", "es", "pt-BR", "de", "fr"]
SIZES = [(320, 568), (360, 640), (360, 690), (390, 844), (1440, 900)]
M10 = '"M10 Digits"'
ZEN = '"Zen Kaku Gothic New"'
K = 0.514          # 数字 1 文字の送り幅（em）。フォントのファイルの hmtx（578 × 0.89 → 514）
STATUS = "[...document.fonts].filter(f=>f.family.replace(/\"/g,'')==='M10 Digits').map(f=>f.status)"
# 画面に出ている、0〜9 を含む文字の全部（見えていないもの・隠れた画面は除く）。
# [文字（先頭 24 字）, 要素, 外すもの（共有コード・移行のコード・入力欄）か, 字の指定の先頭, 数字 1 文字の幅（em。transform の中は null）, 行の数,
#  その要素の字で 0〜9 を描いたときの幅の最大と最小の差（px。揺れ）]
WALK = r"""(()=>{const out=[],EX='#pcodev,#mv-code,#codein,#mv-in,input,textarea';
const tw=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;const all=[];
while((n=tw.nextNode()))all.push(n);
for(n of all){if(!/[0-9]/.test(n.data))continue;const e=n.parentElement;if(!e||!e.getClientRects().length)continue;
 const cs=getComputedStyle(e);if(cs.visibility==='hidden')continue;
 let tr=false,hid=false;for(let a=e;a;a=a.parentElement){const c=getComputedStyle(a);if(c.transform!=='none')tr=true;if(+c.opacity===0)hid=true}
 if(hid)continue;
 const i=n.data.search(/[0-9]/),r=document.createRange();r.setStart(n,i);r.setEnd(n,i+1);const w=r.getBoundingClientRect().width;
 const fs=parseFloat(cs.fontSize),ls=parseFloat(cs.letterSpacing)||0;
 const rr=document.createRange();rr.selectNodeContents(n);const tops=new Set([...rr.getClientRects()].filter(q=>q.width>0).map(q=>Math.round(q.top)));
 const t=document.createTextNode('0123456789');e.appendChild(t);const ws=[];for(let d=0;d<10;d++){const q=document.createRange();q.setStart(t,d);q.setEnd(t,d+1);ws.push(q.getBoundingClientRect().width)}t.remove();
 const sel=e.id?'#'+e.id:e.tagName.toLowerCase()+(typeof e.className==='string'&&e.className.trim()?'.'+e.className.trim().split(/\s+/).join('.'):'');
 out.push([n.data.trim().slice(0,24),sel,!!e.closest(EX),cs.fontFamily.split(',')[0].trim(),tr?null:+((w-ls)/fs).toFixed(4),tops.size,+(Math.max(...ws)-Math.min(...ws)).toFixed(3)])}
return out})()"""
# 画面の外へはみ出す要素（見えている要素の箱が画面の左右の外）
OUTSIDE = ("[...document.querySelectorAll('body *')].filter(e=>{if(!e.getClientRects().length)return false;const c=getComputedStyle(e);"
           "if(c.visibility==='hidden'||e.id==='ghost')return false;const b=e.getBoundingClientRect();"
           "return b.width>0&&(b.left<-0.5||b.right>innerWidth+0.5)}).map(e=>e.id||e.className).slice(0,8)")
# 統計のいちばん長い値（ケース en と同じ）と、項目の幅からはみ出す数字と単位（11.40 の statFit()）
LONGEST_STATS = ("G.ci=1000;G.seen=Array.from({length:12345},(_,i)=>'X'+i);G.chalDone=CHAL.map(codeOf);"
                 "G.stats={n:9,sec:8991,best:999,band:{'3-8':1000,'9-13':1000,'14-16':1000,'17+':CHAL.length}};"
                 "G.hist=[{c:codeOf(FREE.find(p=>p.rc!=='N')),d:44,s:9999,m:'free',p:1,st:1}];go('stats')")
STAT_OVER = ("[...document.querySelectorAll('#statlist .stat')].filter(s=>{const v=s.querySelector('.sv');return v.scrollWidth>s.clientWidth+0.5})"
             ".map(s=>s.textContent)")
# 式のはみ出し: [式が式の場所の中, 式の場所が画面の中, 数字の字の箱が数字の箱の中（横）]
OVER = ("(()=>{const w=$('exprwrap').getBoundingClientRect(),x=$('expr').getBoundingClientRect(),in_=(a,b,k)=>a[k[0]]>=b[k[0]]-0.5&&a[k[1]]<=b[k[1]]+0.5;"
        "const ng=[...document.querySelectorAll('#expr .num')].map(e=>{const r=document.createRange();r.selectNodeContents(e);return [e.getBoundingClientRect(),r.getBoundingClientRect()]});"
        "return [in_(x,w,['left','right']),w.left>=0&&w.right<=innerWidth+0.5,ng.every(([b,g])=>in_(g,b,['left','right']))]})()")
# 縦: 式の場所の overflow を外し、数字の字だけを見せて、画面の写真で字の画素のある行が式の場所の中か（切れていないか）
DIGITS_ONLY = "#play *{visibility:hidden!important}#expr .num,#expr .num *{visibility:visible!important}"
# 式の数字と正解の 10 の字の端（画面の写真。端の画素の濃さで小数まで）。11.39（可変フォント・太さ 480・CSS の横 0.89）で測った値。
# [左・上・右・下]。クラシックの 1 問目（8 7 5 2）と、いちばん長い解答例の問題。最後が 10。
# 11.52: ゆったりした形（normal）の 10 は倍率が 3.5 → 3.0 になったので、10 だけ測り直した（幅 163.3 → 140.1px・縦の中心 260.1px は同じ）。数字と詰めた形は 11.39 の値のまま
BASE = {
    "normal": {"c1": [[105.39, 469.05, 126.84, 505.0], [171.39, 469.05, 192.84, 505.0], [237.39, 469.05, 258.84, 505.0], [303.39, 469.05, 324.84, 505.0], [146.65, 206.25, 286.78, 314.0]],
               "long": [[58.37, 470.05, 78.46, 503.62], [135.78, 470.05, 156.1, 503.62], [274.37, 470.05, 294.41, 503.62], [351.73, 470.05, 372.1, 503.62], [146.65, 206.25, 286.78, 314.0]]},
    "compact": {"c1": [[88.49, 343.37, 106.84, 374.0], [143.49, 343.37, 161.84, 374.0], [198.49, 343.37, 216.84, 374.0], [253.49, 343.37, 271.84, 374.0], [124.81, 152.0, 237.78, 239.0]],
                "long": [[47.84, 343.92, 65.41, 372.94], [113.68, 343.92, 131.21, 372.94], [227.46, 343.92, 244.73, 372.94], [292.88, 343.92, 310.46, 372.94], [124.81, 152.0, 237.78, 239.0]]},
}
ONLY = "#play *{visibility:hidden!important}#expr .num,#expr .num *,#eq,#eq *{visibility:visible!important}"


def ink_edges(ui):
    """式の数字と正解の 10 の字の端 [左・上・右・下]（画面の写真。端の列・行の濃さを、いちばん濃い所に対する割合で足す）"""
    ui.ev("(()=>{const s=document.createElement('style');s.id='__o';s.textContent=%s;document.head.appendChild(s)})()" % json.dumps(ONLY))
    time.sleep(0.2)
    try:
        W, H = ui.ev("[innerWidth,innerHeight]")
        data = base64.b64decode(ui.c.ws.call("Page.captureScreenshot", {"format": "png", "clip": {"x": 0, "y": 0, "width": W, "height": H, "scale": 1}})["data"])
        w, h, rows, bpp = drag_out.png_pixels(data)
        bg = [int(v) for v in re.findall(r"[\d.]+", ui.ev("getComputedStyle(document.body).backgroundColor"))[:3]]
        boxes = ui.ev("[...document.querySelectorAll('#expr .num'),$('eq')].map(e=>{const b=e.getBoundingClientRect();return [b.left,b.top,b.right,b.bottom]})")
        res = []
        for (l, t, r, bb) in boxes:
            col, row = {}, {}
            for y in range(max(0, int(t) - 40), min(h, int(bb) + 40)):
                line = rows[y]
                for x in range(max(0, int(l) - 20), min(w, int(r) + 20)):
                    px = line[x * bpp:x * bpp + 3]
                    c = max(abs(px[i] - bg[i]) for i in range(3)) / 255.0
                    if c > 0.02:
                        col[x] = max(col.get(x, 0), c)
                        row[y] = max(row.get(y, 0), c)
            if not col:
                res.append(None)
                continue
            x0, x1, y0, y1 = min(col), max(col), min(row), max(row)
            mx = max(col.values())
            res.append([round(x0 + 1 - col[x0] / mx, 2), round(y0 + 1 - row[y0] / mx, 2), round(x1 + col[x1] / mx, 2), round(y1 + row[y1] / mx, 2)])
        return res
    finally:
        ui.ev("$('__o').remove()")


def check_base(ui, key, label):
    got = ink_edges(ui)
    want = BASE[ui.viewport][key]
    d = [max(abs(a - b) for a, b in zip(g, w_)) if g else 99 for g, w_ in zip(got, want)]
    ui.check("%s: 式の数字と正解の 10 の字の端が 11.39 と同じ（1px 以内。ずれの最大 %s px）" % (label, [round(x, 2) for x in d]),
             [len(got) == len(want), all(x <= 1.0 for x in d)], [True, True])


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


def check_walk(ui, label, least=1, short_one_line=False):
    """画面に出ている数字の全部が M10 Digits（外すものは今の字）・1 文字の幅が 0.514em・0〜9 の幅が同じ"""
    items = ui.ev(WALK)
    fam = [x[:2] + [x[3]] for x in items if x[3] != (ZEN if x[2] else M10)]
    wid = [x[:2] + [x[4]] for x in items if x[4] is not None and not x[2] and abs(x[4] - K) > 0.004]
    # 0〜9 の幅の差は、ブラウザーの幅の刻み（1/64px = 0.016px）の 1 つまでは同じとみなす（今の字なら 1px 近く違う）。倍率の中（正解の 10 など）は見ない
    jig = [x[:2] + [x[6]] for x in items if not x[2] and x[4] is not None and x[6] > 0.02]
    ui.check("%s: 数字のある文字 %d 個（%d 個以上）の字の指定の先頭が M10 Digits（外すものは今の字）" % (label, len(items), least),
             [len(items) >= least, fam], [True, []])
    ui.check("%s: 数字 1 文字の幅は %.3fem（M10 Digits で描いている）・0〜9 の幅が同じ（横に揺れない）" % (label, K), [wid, jig], [[], []])
    if short_one_line:
        wrap = [x[:2] for x in items if len(x[0]) <= 14 and x[5] > 1]
        ui.check("%s: 数字のある短い文（14 文字まで）が 1 行に収まる・画面の外へはみ出す要素が無い" % label, [wrap, ui.ev(OUTSIDE)], [[], []])
    return items


def play(ui, save=None, lang="ja"):
    ui.open(save if save is not None else {"ci": 0, "cleared": 0}, lang=lang)
    ui.ev("go('home');start('course')")
    fonts_ready(ui, '52px "M10 Digits"')


def solved(ui, wait=0.9):
    ui.solve(wait=wait)
    ui.ev("hideWin()")
    time.sleep(0.4)


def stats_save(ui):
    code, code2 = ui.ev("codeOf(COURSE[0])"), ui.ev("codeOf(COURSE[1])")
    hist = [{"c": code, "d": 3, "s": 12, "m": "course"}, {"c": code2, "d": 14, "s": 3599, "m": "chal"}]
    return {"ci": 2, "cleared": 2, "hist": hist, "stats": {"n": 2, "sec": 3611, "band": {"3-8": 1, "14-16": 1}},
            "seen": [code, code2], "hints": {code: 2}, "hintStock": 1234}


def run(ui):
    # ══ 開発者でない人（保存データ無し）══
    ui.open(None)
    ui.ev("go('home');start('course')")
    fonts_ready(ui, '52px "M10 Digits"')
    ui.ev(SETUP)
    time.sleep(0.3)
    rects0, lay0 = ui.ev(RECTS), ui.ev(LAYOUT)
    ui.check("開発者でない人: 字の読み込みは済んでいる（M10 Digits が 1 つ・loaded）", ui.ev(STATUS), ["loaded"])
    ui.check("開発者でない人: ページの字の指定の先頭が M10 Digits（body）・式の数字と記号も同じ指定（数字だけが Oxanium になる）",
             ui.ev("['body','#expr .num','#expr .tok.op','#tray .chip','#hint'].map(s=>getComputedStyle(document.querySelector(s)).fontFamily.split(',').slice(0,2).map(x=>x.trim()))"),
             [[M10, ZEN]] * 5)
    ui.check("開発者でない人: 式の数字と正解の 10 は字を包まない（CSS の倍率は 1。太さ 480・横 0.89 は字のファイルに入っている）・元の可変フォントを読まない",
             [ui.ev("document.querySelectorAll('.ng').length"), ui.ev("document.documentElement.classList.contains('numsc')"),
              ui.ev("document.documentElement.classList.contains('numvar')"), ui.ev("[...document.fonts].some(f=>/M10 Digits W/.test(f.family))")],
             [0, False, False, False])
    check_walk(ui, "問題の画面（上のバー・括弧の残り・ヒントの残数・式）", least=5)
    ui.check("外すもの: 問題の共有コード #pcodev は今の字（英字と数字が混ざる）",
             ui.ev("getComputedStyle($('pcodev')).fontFamily.split(',')[0]"), ZEN)
    play(ui)
    solved(ui)
    check_base(ui, "c1", "クラシックの 1 問目")
    ui.check("正解の「10」は M10 Digits・包まない（10 の倍率（ゆったりした形 3.0・詰めた形 3.5。11.52）は #eq のまま）",
             [ui.ev("$('eq').className"), ui.ev("getComputedStyle($('eq')).fontFamily.split(',')[0]"), ui.ev("$('eq').querySelector('.ng')"),
              round(ui.ev("new DOMMatrix(getComputedStyle($('eq')).transform).a"), 3)], ["eq hit", M10, None, 3.5 if ui.viewport == "compact" else 3])
    T.longest_free(ui)
    fonts_ready(ui, '52px "M10 Digits"')
    solved(ui)
    check_base(ui, "long", "いちばん長い解答例")
    # 正解のカード
    play(ui)
    ui.solve(wait=1.2)
    check_walk(ui, "正解のカード", least=2)
    # ホーム・統計・設定・遊び方
    ui.open(stats_save(ui))
    ui.ev("go('home')")
    time.sleep(0.3)
    check_walk(ui, "ホーム", least=1)
    ui.ev("go('stats')")
    time.sleep(0.3)
    check_walk(ui, "統計（数・時間・難易度・最近の問題）", least=6, short_one_line=True)
    ui.ev("go('settings')")
    time.sleep(0.3)
    # 設定で数字が見えるのは版だけ（音量の % は aria-valuetext だけで画面に出ない。11.42 までの 2 個目は広告の枠の仮の文「320×50」で、11.43 で消した）
    items = check_walk(ui, "設定（版）", least=1)
    ui.check("設定: 数字のある文字は版 #appver（広告の枠に文字が無い）", [x[1] for x in items], ["#appver"])
    ui.ev("go('help')")
    time.sleep(0.4)
    items = check_walk(ui, "遊び方（式の見本・見本の盤・数）", least=8)
    ui.check("遊び方: 式の見本（2 ^ 3 など）と見本の盤の数字（.dnum）も M10 Digits",
             [any(x[1].startswith("code") for x in items), ui.ev("[...new Set([...document.querySelectorAll('#help .dnum,#help .deq,#help code')].map(e=>getComputedStyle(e).fontFamily.split(',')[0]))]")],
             [True, [M10]])
    ui.ev("toast(t('toast.daily_reward',{n:2}))")
    time.sleep(0.3)
    check_walk(ui, "トースト（ヒント +2）", least=1)
    # 開発者パネル・入力欄
    ui.open({"ci": 0, "cleared": 0, "dev": True})
    ui.ev("go('home');start('course')")
    ui.ev("devPanelShow(true)")
    time.sleep(0.4)
    check_walk(ui, "開発者パネル", least=10)
    ui.check("外すもの: 入力欄（コードの入力・開発者パネルの書き出し）は今の字",
             ui.ev("[...new Set(['#codein','#dv-copyline','#dv-sizeline'].map(s=>getComputedStyle(document.querySelector(s)).fontFamily.split(',')[0]))]"), [ZEN])
    ui.ev("devPanelShow(false)")
    # 本編の中のデイリー（解いた後・カレンダー）
    ui.open(PROG, now=NOW)
    ui.click("m-daily")
    ui.solve(wait=2.0)
    check_walk(ui, "本編の中のデイリー・解いた後", least=2)
    ui.click("dstats")
    time.sleep(0.4)
    check_walk(ui, "本編の中のデイリーの記録（カレンダーの日付・数）", least=10, short_one_line=True)
    ui.check_no_errors("開発者でない人で JS エラー 0")

    # ══ ファイル ══
    src = open(os.path.join(DOCS, "index.html"), encoding="utf-8").read()
    ui.check("ファイル: docs/fonts/ は oxanium と zenkaku（画面の字。11.47。中はケース localfont が見る）で、oxanium の中は digits.woff2（数字の字）・digits-wght.woff2（開発者が太さを動かすときの元の可変フォント）・OFL.txt",
             [sorted(os.listdir(os.path.join(DOCS, "fonts"))), sorted(os.listdir(os.path.join(DOCS, "fonts", "oxanium")))],
             [["oxanium", "zenkaku"], ["OFL.txt", "digits-wght.woff2", "digits.woff2"]])
    ofl = open(os.path.join(DOCS, "fonts", "oxanium", "OFL.txt"), encoding="utf-8").read()
    ui.check("ファイル: OFL.txt は SIL OFL 1.1 で、Oxanium の著作権の表示があり、Reserved Font Name が無い",
             ["SIL OPEN FONT LICENSE Version 1.1" in ofl, "Copyright 2019 The Oxanium Project Authors" in ofl, "with Reserved Font Name" in ofl], [True, True, False])
    ui.check("ファイル: ソースに候補の場所・名前・フォントの選びが無い（NUM_FONTS・M10 Digits A〜K・#dv-numFonts）",
             [[c for c in "ABCDEFGHIJK" if "M10 Digits %s" % c in src], "NUM_FONTS" in src, "dv-numFonts" in src], [[], False, False])
    ui.check("ファイル: 数字の字の @font-face は 1 つ（digits.woff2・太さ 100 900・font-display swap・数字だけ）・先に読み始める（preload）",
             [ui.ev("[...document.styleSheets].flatMap(s=>{try{return [...s.cssRules]}catch(e){return []}}).filter(r=>r instanceof CSSFontFaceRule&&/M10/.test(r.style.fontFamily))"
                    ".map(r=>[r.style.fontFamily,/fonts\\/oxanium\\/digits\\.woff2/.test(r.style.getPropertyValue('src')),r.style.getPropertyValue('font-weight'),r.style.getPropertyValue('font-display'),r.style.getPropertyValue('unicode-range')])"),
              ui.ev("[...document.querySelectorAll('link[rel=preload]')].map(l=>[l.getAttribute('href'),l.getAttribute('as'),l.getAttribute('type'),l.hasAttribute('crossorigin')])")],
             [[[M10, True, "100 900", "swap", "U+30-39"]], [["fonts/oxanium/digits.woff2", "font", "font/woff2", True]]])
    try:
        from fontTools.ttLib import TTFont
        f = TTFont(os.path.join(DOCS, "fonts", "oxanium", "digits.woff2"))
        adv = {f["hmtx"][g][0] for g in ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")}
        nm = {r.nameID: r.toUnicode() for r in f["name"].names}
        ui.check("ファイル: digits.woff2 は数字 0〜9 だけ・送り幅は 0〜9 で同じ 514・固定の形（fvar が無い）・名前は M10 Digits・Oxanium の著作権と OFL の表示",
                 [sorted(f.getBestCmap()), sorted(adv), "fvar" in f, nm.get(1), "Oxanium Project Authors" in nm.get(0, ""), "Open Font License" in nm.get(13, "")],
                 [list(range(0x30, 0x3A)), [514], False, "M10 Digits", True, True])
    except ImportError:
        ui.check("ファイル: fontTools が無いので digits.woff2 の中身は見ない", True, True)

    # ══ 古い保存データ（開発者でない人）══
    for dv in ({"numFont": 3}, {"numFont": 11, "numX": 1.3, "numY": 1.5, "numW": 300}, {"numFont": "x", "numX": "1"}, {"numW": 480, "numX": 0.89, "numY": 1}):
        play(ui, {"ci": 0, "cleared": 0, "dev": False, "devVars": dv})
        ui.ev(SETUP)
        time.sleep(0.2)
        ui.check("古い保存データ %s（開発者でない）: 字は M10 Digits・包まない・numFont を持たない・箱は同じ" % json.dumps(dv),
                 [ui.ev("getComputedStyle(document.querySelector('#expr .num')).fontFamily.split(',')[0]"), ui.ev("document.querySelectorAll('.ng').length"),
                  ui.ev("'numFont' in G.devVars"), ui.ev(RECTS) == rects0],
                 [M10, 0, False, True])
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
        items = ui.ev(WALK)
        ui.check("字が読めないとき: 字は読めていない（error）・数字は今の字で出る（指定は M10 Digits の次に今の字。1 文字の幅が 0.514em でない）",
                 [ui.ev(STATUS), ui.ev("getComputedStyle(document.querySelector('#expr .num')).fontFamily.split(',')[1].trim()"),
                  all(abs(x[4] - K) > 0.004 for x in items if x[4] is not None and not x[2])],
                 [["error"], ZEN, True])
        ui.check("字が読めないとき: 数字の箱・記号・枠・トレイ・式の場所・読み出し行は 1px も変わらない・式の幅・縮小率も同じ",
                 [ui.ev(RECTS) == rects0, ui.ev(LAYOUT) == lay0], [True, True])
        ui.open({"ci": 0, "cleared": 0})
        ui.ev("go('home');start('course')")
        time.sleep(0.5)
        solved(ui)
        T.check_place(ui, "字が読めないとき")
        ui.open(stats_save(ui))
        ui.ev("go('stats')")
        time.sleep(0.3)
        ui.check("字が読めないとき: 統計の画面がはみ出さない", ui.ev(OUTSIDE), [])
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
                T.check_place(ui, lb + "・クラシックの 1 問目")
                ui.check("%s・クラシックの 1 問目: 式のはみ出しが無い" % lb, ui.ev(OVER), [True] * 3)
                check_clip(ui, lb + "・クラシックの 1 問目")
                T.longest_free(ui)
                fonts_ready(ui, '52px "M10 Digits"')
                solved(ui)
                ui.check("%s・いちばん長い解答例: 式のはみ出しが無い（式は縮む）" % lb, [ui.ev(OVER), ui.ev("curExprScale<1")], [[True] * 3, True])
                check_clip(ui, lb + "・いちばん長い解答例")
                T.check_place(ui, lb + "・いちばん長い解答例")
                ui.open(stats_save(ui), lang=lang)
                ui.ev("go('stats')")
                time.sleep(0.3)
                check_walk(ui, lb + "・統計", least=6, short_one_line=True)
                ui.ev(LONGEST_STATS)
                time.sleep(0.2)
                ui.check("%s・統計（いちばん長い値。1000 / 1000 など）: 数字と単位が項目の幅に収まる（収まらない項目だけ statFit() が数字を小さくする）" % lb,
                         ui.ev(STAT_OVER), [])
                ui.open(PROG, now=NOW, lang=lang)
                ui.click("m-daily")
                ui.click("dstats")
                time.sleep(0.3)
                check_walk(ui, lb + "・デイリーの記録", least=10, short_one_line=True)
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
                 [ui.ev(STATUS), ui.ev("document.fonts.check('52px \"M10 Digits\"','0')")], [["loading"], False])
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
        ui.check("字が遅れたとき: 通すと字が届く（loaded）・正解の 10 は M10 Digits", [ui.ev(STATUS), ui.ev("getComputedStyle($('eq')).fontFamily.split(',')[0]")], [["loaded"], M10])
        after = T.check_place(ui, "字が遅れたとき・届いた後（10 の位置を決め直す）")
        ui.check("字が遅れたとき: 届く前と後で、10 の字の上端・下端（%s → %s）" % (before["ten"], after["ten"]), True, True)
        ui.check_no_errors("字が遅れたとき: JS エラー 0")
    finally:
        ws.call("Fetch.disable")
