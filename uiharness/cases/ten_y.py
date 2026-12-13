# -*- coding: utf-8 -*-
"""正解の「10」の位置と大きさ（11.10。DESIGN.md 3-1-6。11.7・11.8 の上下にずらすスライダーは撤去した）。

- 10 の見えている字の縦の中心を、上の段の字の下端（#pcode / #pday）と、式の字の上端のちょうど真ん中に置く（tenPlace()）
- 倍率は画面の形で分ける（11.52）: ゆったりした形（高さ 701 以上）は 3.0（DEV_DEFAULT.tenScaleN）・詰めた形（@media (max-height:700px)）は 3.5（tenScaleC。11.21 で 2.8 から上げた）。
  384×742・360×720（ゆったり）と 360×690・320×568（詰めた）で倍率と位置を見る（normal の回だけ）。10 の下の「正解」は 11.17 で出さなくなった（11.16 までは 10 に付いて --subY で動いた）
- 結果の画面（本編の中のデイリー）では計算しない（--roShift で読み出し行を式の上へ寄せる。11.17 から、10 の箱の下端が式の上端から
  normal 40px・compact 32px（RESULT_READ_GAP。ギブアップの後の「ギブアップ」と同じ決め方））
ここで見ること（字の上端・下端は、ゲームのコードを通さず、画面の写真の画素から出す。地の色から 40 より離れた画素のある行）:
- 10 の字の中心と、上の段の字の下端と式の字の上端の真ん中との差が 1px 以内（クラシックの 1 問目・いちばん長い解答例の問題（式が縮む））
- 10 の下に字が無い（#sub は空で、#sub の箱に字の画素が無い）・10 は上の段にも式にも重ならない
- ほかの要素（上の段・読み出し行・式の場所・トレイ・下の段）は、解く前と 1px も変わらない
- 正解していないとき（注意の文）は動かない・結果の画面ではずれ 0
- 古い保存データ（devVars の tenYN / tenYC・前のキー tenScale の前の既定 1.8・2.8・3.5）で壊れない。どれも新しい既定（3.0・3.5）にする。
  前のキーに開発者が自分で選んだ値（2.2 など）があれば、両方の形にその値を入れる。新しいキーがあれば前のキーは見ない。開発者パネルに上下のスライダーが無い
- 開発者パネルの倍率のスライダーは 1〜4（11.15。4 より上は 4 に止まる）。4 倍でも位置の決め方（上の段の字の下端と式の字の上端の真ん中）が
  保たれ、重ならない（クラシックの 1 問目・いちばん長い解答例）
- 数字の字（11.38。Oxanium・太さ 480・横 0.89・縦 1。開発者でなくても。11.40 から字のファイルに入れた）は上のどの確かめにも入っている。開発者のスライダー（11.36・11.37）で
  縦 1.6（上限）・太さ 200・800 にしても、伸ばした後の見えている字で 10 の位置は真ん中から 2px 以内・重ならない（クラシックの 1 問目。字の形で画素の端が 1px ほど揺れるので 2px）。
  式の字が式の場所（.exprwrap の overflow:hidden）で切れるのは見ない（11.36 の報告。GAME-SPEC 4-5）
"""
import base64
import json
import re
import time

from uiharness.cases import drag_out
from uiharness.cases.daily import NOW, PROG

NAME = "正解の 10 の位置と大きさ"
TH = 40
BOXES = ("(()=>{const r=s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();"
         "return [Math.round(b.left*10)/10,Math.round(b.top*10)/10,Math.round(b.width*10)/10,Math.round(b.height*10)/10]};"
         "return {top:r('#play .top'),readout:r('#play .readout'),field:r('#field'),exprwrap:r('#exprwrap'),"
         "tray:r('#tray'),foot:r('#play .foot')}})()")
# 解いてから結果の画面になるまで、描画のたびに 10 の箱の上端を記録する（__ty）
TRACE = ("window.__ty=[];(function f(){const b=$('eq').getBoundingClientRect();__ty.push([performance.now(),b.top,"
         "$('eq').classList.contains('hit')]);if(__ty.length<150)requestAnimationFrame(f)})()")
# 字を包む .ng（11.36）の縦の倍率。無ければ null
NGD = "(e=>e?+new DOMMatrix(getComputedStyle(e).transform).d.toFixed(3):null)(document.querySelector('%s'))"
# 上の段の、いま見えている行（本編 #pcode / #pday、Web #dinfo）
TOPS = "['#pcode','#pday','#dinfo'].filter(s=>{const e=document.querySelector(s);return !!(e&&e.offsetParent)})"


def rect(ui, sel):
    return ui.ev("(()=>{const b=document.querySelector(%s).getBoundingClientRect();return {l:b.left,t:b.top,r:b.right,b:b.bottom}})()"
                 % json.dumps(sel))


def hide(ui, sels, on):
    ui.ev("for(const s of %s)document.querySelectorAll(s).forEach(e=>e.style.visibility=%s);"
          "document.querySelectorAll('.copyable').forEach(e=>e.style.textDecoration=%s)"
          % (json.dumps(sels), json.dumps("hidden" if on else ""), json.dumps("none" if on else "")))


def ink_rows(ui, r):
    """箱 r の中で、地の色から離れた画素のある行（画面の y）"""
    bg = [int(v) for v in re.findall(r"[\d.]+", ui.ev("getComputedStyle(document.body).backgroundColor"))[:3]]
    x0, y0 = max(0, int(r["l"]) - 2), max(0, int(r["t"]) - 2)
    w, h = int(r["r"]) - x0 + 3, int(r["b"]) - y0 + 3
    data = base64.b64decode(ui.c.ws.call("Page.captureScreenshot", {"format": "png", "clip": {"x": x0, "y": y0, "width": w, "height": h, "scale": 1}})["data"])
    W, H, rows, bpp = drag_out.png_pixels(data)
    out = []
    for y, line in enumerate(rows):
        for x in range(W):
            px = line[x * bpp:x * bpp + 3]
            if max(abs(px[i] - bg[i]) for i in range(3)) > TH:
                out.append(y0 + y)
                break
    return out


def measure(ui, pad=0):
    """[上の段の字の下端, 式の字の上端, 10 の字の上端・下端, #sub の箱の中の字の行の数]（画面の y。下端は最後の行の次）"""
    others = ["#devpanel", "#result", "#ruleline"]
    hide(ui, ["#eq", "#sub"] + others, True)
    tb = max(max(ink_rows(ui, rect(ui, s))) + 1 for s in ui.ev(TOPS))
    hide(ui, ["#eq", "#sub"] + others, False)
    hide(ui, ["#play .readout"] + others, True)
    et = min(ink_rows(ui, rect(ui, "#exprwrap")))
    hide(ui, ["#play .readout"] + others, False)
    hide(ui, ["#sub", "#play .top", "#field"] + others, True)
    r = rect(ui, "#eq")
    g = ink_rows(ui, {**r, "t": r["t"] - pad, "b": r["b"] + pad})   # pad: 字が #eq の箱の外へ伸びるとき（11.36 の縦の倍率）
    hide(ui, ["#sub", "#play .top", "#field"] + others, False)
    hide(ui, ["#eq"] + others, True)
    s = ink_rows(ui, rect(ui, "#sub"))
    hide(ui, ["#eq"] + others, False)
    return {"tb": tb, "et": et, "ten": [min(g), max(g) + 1], "sub": len(s)}


def check_place(ui, label, pad=0, tol=1):
    """正解した画面で、真ん中に置かれていること・10 の下に字が無いこと・重ならないこと"""
    m = measure(ui, pad)
    mid = (m["tb"] + m["et"]) / 2
    c = (m["ten"][0] + m["ten"][1]) / 2
    ui.check("%s: 10 の字の中心（%.1f）が、上の段の字の下端（%d）と式の字の上端（%d）の真ん中（%.1f）から %dpx 以内"
             % (label, c, m["tb"], m["et"], mid, tol), abs(c - mid) <= tol, True)
    ui.check("%s: 10 の下に「正解」の文字は無い（11.17。#sub は空・#sub の箱に字の画素が無い）" % label,
             [ui.ev("$('sub').textContent"), ui.ev("$('sub').className"), m["sub"]], ["", "sub", 0])
    ui.check("%s: 10 は上の段にも式にも重ならない（余白 %dpx・%dpx）" % (label, m["ten"][0] - m["tb"], m["et"] - m["ten"][1]),
             [m["ten"][0] > m["tb"], m["ten"][1] < m["et"]], [True, True])
    return m


def longest_free(ui):
    """解答例がいちばん長い問題を、フリープレイで開く（式が縮む）"""
    return ui.ev("(()=>{const all=[...COURSE,...FREE,...CHAL];let b=all[0];for(const p of all)if(p.sol.length>b.sol.length)b=p;"
                 "MODE='free';loadPuzzle(b);go('play');return b.sol})()")


def check_result(ui, label):
    """解いた直後は真ん中、結果の画面ではずれ 0。その間は下へだけ動く（上へ飛ばない）・結果の画面の位置で止まる"""
    ys = [round(r[1], 1) for r in ui.ev("__ty") if r[2]]
    ui.check("%s: 結果の画面ではずれ 0（--tenY）・10 の下は空" % label,
             [ui.ev("document.documentElement.style.getPropertyValue('--tenY')"), ui.ev("$('sub').textContent"),
              ui.ev("$('play').classList.contains('done')")], ["0.00px", "", True])
    want = 32 if ui.ev("matchMedia(COMPACT_MQ).matches") else 40
    gap = ui.ev("$('exprwrap').getBoundingClientRect().top-$('eq').getBoundingClientRect().bottom")
    ui.check("%s: 結果の画面では、10 の箱の下端から式の箱の上端まで %dpx（--roShift。11.17 から「正解」の代わりに 10 の下端で測る。1.5px まで）・%s"
             % (label, want, round(gap, 1)), abs(gap - want) <= 1.5, True)   # ページは整数の offset で測るので 1.5px まで
    ups = [round(b - a, 1) for a, b in zip(ys, ys[1:]) if b < a - 0.5]
    ui.check("%s: 解いてから結果の画面の位置まで、10 は下へだけ動く（上へ動いた所 %s）・最後は結果の画面の位置（%s → %s）"
             % (label, ups, ys[0] if ys else None, ys[-1] if ys else None),
             [ups, len(ys) > 10, abs(ys[-1] - round(ui.ev("$('eq').getBoundingClientRect().top"), 1)) < 0.5 if ys else False],
             [[], True, True])


TEN_N, TEN_C = 3, 3.5     # 11.52: ゆったりした形・詰めた形の 10 の倍率


def form_scale(ui):
    """今の画面の形の、既定の倍率"""
    return TEN_C if ui.ev("matchMedia(COMPACT_MQ).matches") else TEN_N


def forms(ui):
    """ゆったりした形は 3.0・詰めた形は 3.5（11.52）。画面の大きさを変えて、開き直して解く。normal の回だけ"""
    if ui.viewport != "normal":
        return
    try:
        for (w, h, want) in ((384, 742, TEN_N), (360, 720, TEN_N), (360, 690, TEN_C), (320, 568, TEN_C)):
            ui.c.metrics(w, h)
            ui.open({"ci": 0, "cleared": 0})
            ui.ev("go('home');start('course')")
            time.sleep(0.3)
            ui.solve(wait=0.9)
            ui.ev("hideWin()")
            time.sleep(0.3)
            ui.check("%d×%d（%s）: 正解した 10 は倍率 %s・--tenScale も同じ" % (w, h, "詰めた形" if want == TEN_C else "ゆったりした形", want),
                     [round(ui.ev("new DOMMatrix(getComputedStyle($('eq')).transform).a"), 3), ui.ev("getComputedStyle(document.documentElement).getPropertyValue('--tenScale').trim()")],
                     [want, "%g" % want])
            check_place(ui, "%d×%d" % (w, h))
        # 開いたまま形をまたぐ（高さを変える）と、倍率と位置が付いてくる
        ui.c.metrics(384, 690)
        time.sleep(0.4)
        ui.check("開いたまま 384×742 → 384×690 にすると、10 は詰めた形の 3.5", round(ui.ev("new DOMMatrix(getComputedStyle($('eq')).transform).a"), 3), TEN_C)
        check_place(ui, "384×742 → 384×690")
    finally:
        ui.c.metrics(430, 900)


def run(ui):
    ui.check("倍率の既定は、ゆったりした形 3.0・詰めた形 3.5（DEV_DEFAULT.tenScaleN・tenScaleC。11.52）・前のキー tenScale は無い",
             ui.ev("[DEV_DEFAULT.tenScaleN,DEV_DEFAULT.tenScaleC,'tenScale' in DEV_DEFAULT]"), [TEN_N, TEN_C, False])
    forms(ui)
    # ── クラシックの 1 問目 ──
    ui.open({"ci": 0, "cleared": 0})
    ui.ev("go('home');start('course')")
    time.sleep(0.3)
    before = ui.ev(BOXES)
    ui.solve(wait=0.9)
    ui.ev("hideWin()")
    time.sleep(0.3)
    ui.check("クラシック: 正解した 10 は倍率 %s（transform の拡大。この画面の形の既定）" % form_scale(ui), round(ui.ev("new DOMMatrix(getComputedStyle($('eq')).transform).a"), 3), form_scale(ui))
    check_place(ui, "クラシックの 1 問目")
    ui.check("クラシック: 上の段・読み出し行・式の場所・トレイ・下の段は、解く前と 1px も変わらない", ui.ev(BOXES), before)
    # 正解していないとき: 注意の文は動かない
    ui.ev("put('lp',0);render()")
    time.sleep(0.2)
    ui.check("正解していない（括弧が合わない）: 注意の文「括弧が不対応」の 1 行だけ（11.19。下の段は空）で、ずれは 0（読み出し行も下の段も動かない）",
             [ui.ev("$('eq').textContent"), ui.ev("$('sub').className"), ui.ev("$('sub').textContent"), ui.ev("getComputedStyle($('sub')).transform"),
              ui.ev("document.documentElement.style.getPropertyValue('--tenY')")], ["括弧が不対応", "sub", "", "none", "0.00px"])

    # ── いちばん長い解答例（式が縮む）──
    ui.open({"ci": 0, "cleared": 0})
    sol = longest_free(ui)
    time.sleep(0.3)
    ui.solve(wait=0.9)
    ui.ev("hideWin()")
    time.sleep(0.5)
    ui.check("いちばん長い解答例（%s）: 正解していて、式は縮んでいる" % sol,
             [ui.ev("$('eq').className"), ui.ev("curExprScale<1")], ["eq hit", True])
    check_place(ui, "いちばん長い解答例")

    # ── 古い保存データ: 上下のスライダーの値と、前の既定の倍率 1.8・2.8 ──
    ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, "tenScale": 1.8, "tenYN": 30, "tenYC": -12}})
    ui.ev("go('home');start('course')")
    ui.solve(wait=0.9)
    ui.ev("hideWin()")
    time.sleep(0.3)
    ui.check("古い保存データ: tenYN / tenYC と前のキー tenScale は捨て、前の既定の倍率 1.8 は新しい既定（3.0・3.5）にする（11.52）",
             ui.ev("[G.devVars.tenYN,G.devVars.tenYC,G.devVars.tenScale,G.devVars.tenScaleN,G.devVars.tenScaleC]"), [None, None, None, TEN_N, TEN_C])
    check_place(ui, "古い保存データ（開発者）")
    # 前の既定 2.8・3.5 のまま保存されていても、新しい既定にする（11.21・11.52）
    for old in (2.8, 3.5):
        ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, "tenScale": old}})
        ui.check("古い保存データ: 前の既定の倍率 %s は新しい既定（ゆったりした形 3.0・詰めた形 3.5）にする（11.52）" % old,
                 ui.ev("[G.devVars.tenScaleN,G.devVars.tenScaleC,'tenScale' in G.devVars]"), [TEN_N, TEN_C, False])
    # 新しいキーがある保存では、前のキーは見ない
    ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, "tenScale": 2.2, "tenScaleN": 2.6}})
    ui.check("新しいキーがあれば前のキーは見ない（tenScaleN 2.6 のまま・tenScaleC は既定）", ui.ev("[G.devVars.tenScaleN,G.devVars.tenScaleC]"), [2.6, TEN_C])
    ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, "tenScale": 2.8}})
    ui.ev("devPanelShow(true)")
    ui.check("開発者パネル: 上下のスライダーは無く、倍率のスライダーは 2 つ（ゆったりした形・詰めた形。1〜4・0.05 刻み）・書き出しに tenY と前のキーが無い",
             [ui.ev("!!document.getElementById('dv-tenY')"), ui.ev("!!document.getElementById('dv-tenScale')"),
              ui.ev("['N','C'].map(k=>[$('dv-tenScale'+k).min,$('dv-tenScale'+k).max,$('dv-tenScale'+k).step,$('dv-tenScale'+k+'-v').textContent])"),
              "tenY" in ui.ev("$('dv-copyline').value"), '"tenScale"' in ui.ev("$('dv-copyline').value")],
             [False, False, [["1", "4", "0.05", "3倍"], ["1", "4", "0.05", "3.5倍"]], False, False])
    ui.ev("devPanelShow(false)")
    # 開発者が前の既定でない倍率を選んでいたら、両方の形にそれを使う（位置も合う。11.52）
    ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, "tenScale": 2.2}})
    ui.check("前のキーに開発者が選んだ 2.2: 両方の形に 2.2", ui.ev("[G.devVars.tenScaleN,G.devVars.tenScaleC]"), [2.2, 2.2])
    ui.ev("go('home');start('course')")
    ui.solve(wait=0.9)
    ui.ev("hideWin()")
    time.sleep(0.3)
    ui.check("開発者が選んだ倍率 2.2 はそのまま", round(ui.ev("new DOMMatrix(getComputedStyle($('eq')).transform).a"), 3), 2.2)
    check_place(ui, "倍率 2.2")
    # ── 倍率 4（11.15。スライダーの上限）: スライダーで動かし、位置の決め方が保たれる ──
    for label, start in (("クラシックの 1 問目", "go('home');start('course')"), ("いちばん長い解答例", None)):
        ui.open({"ci": 0, "cleared": 0, "dev": True})
        if start:
            ui.ev(start)
        else:
            longest_free(ui)
        time.sleep(0.3)
        ui.solve(wait=0.9)
        ui.ev("hideWin();devPanelShow(true)")
        k = "tenScaleC" if form_scale(ui) == TEN_C else "tenScaleN"      # 今の画面の形のスライダー
        ui.ev("(e=>{e.value=4.2;e.dispatchEvent(new Event('input',{bubbles:true}))})($('dv-%s'))" % k)
        ui.check("倍率 4（%s・%s）: スライダーは 4 まで動き（4.2 を入れても 4）、表示と devVars に 4" % (label, k),
                 [ui.ev("$('dv-%s').value" % k), ui.ev("$('dv-%s-v').textContent" % k), ui.ev("G.devVars.%s" % k)], ["4", "4倍", 4])
        ui.ev("devPanelShow(false)")
        time.sleep(0.6)
        ui.check("倍率 4（%s）: 正解した 10 は 4 倍（transform の拡大）" % label, round(ui.ev("new DOMMatrix(getComputedStyle($('eq')).transform).a"), 3), 4)
        check_place(ui, "倍率 4・%s" % label)
    # ── 本編の中のデイリー: 解いた直後と結果の画面 ──
    ui.open(PROG, now=NOW)
    ui.click("m-daily")
    ui.ev("window.__dsr=dlyShowResult;dlyShowResult=()=>{}")      # 結果の画面になる前で止めて測る
    ui.solve(wait=0.9)
    check_place(ui, "本編の中のデイリー（結果の画面の前）")
    ui.open(PROG, now=NOW)
    ui.click("m-daily")
    ui.ev(TRACE)
    ui.solve(wait=2.0)
    check_result(ui, "本編の中のデイリー")
    # ── 数字の字（11.38）を開発者のスライダーで動かしたとき（11.36・11.37）──
    # 11.40 から、横・縦は字のファイル（太さ 480・横 0.89 入り）に対して掛ける。太さを 480 から動かすと元の可変フォントで、横にファイルの 0.89 を掛ける
    for dv in ({"numY": 1.6}, {"numW": 200}, {"numW": 800}, {"numW": 200, "numY": 1.6}, {"numW": 800, "numY": 1.6}, {"numX": 1, "numY": 1}, {"numX": 1.2}):
        ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": dv})
        ui.ev("go('home');start('course')")
        ui.ev("window.__fr=0;document.fonts.ready.then(()=>{render();window.__fr=1})")
        for _ in range(50):
            if ui.ev("window.__fr"):
                break
            time.sleep(0.05)
        time.sleep(0.2)
        ui.solve(wait=0.9)
        ui.ev("hideWin()")
        time.sleep(0.4)
        w, x, y = dv.get("numW", 480), dv.get("numX", 1), dv.get("numY", 1)
        lb = "数字の字の太さ %d・横 %s・縦 %s" % (w, x, y)
        ex = round(x * 0.89, 3) if w != 480 else x
        sc = None if (ex, y) == (1, 1) else y
        fam = '"M10 Digits W"' if w != 480 else '"M10 Digits"'
        ui.check("%s: 式の数字と 10 の字の縦の倍率（.ng。1・1 なら包まない）・字（480 は字のファイル・ほかは元の可変フォント）" % lb,
                 [ui.ev(NGD % "#expr .num .ng"), ui.ev(NGD % "#eq .ng"),
                  ui.ev("[getComputedStyle(document.querySelector('#expr .num')).fontFamily.split(',')[0],getComputedStyle($('eq')).fontFamily.split(',')[0]]")], [sc, sc, [fam, fam]])
        check_place(ui, lb, pad=120, tol=2)
    ui.check_no_errors("JS エラー 0")
