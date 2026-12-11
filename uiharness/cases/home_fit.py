# -*- coding: utf-8 -*-
"""ホームが一画面に収まる（11.51。GAME-SPEC 7 章・DESIGN.md 6-4）。

11.50 までは、ホームの間の余白（主役の上・モードの上・共有コードの上）が margin の決まった値で、
高さで 2 つの形（@media (max-height:700px) が詰めた形）を切り替えるだけだった。ゆったりした形の中身は 730px で、
広告の枠と余白（78px）を引いた残りが 730px 以上、つまり画面の高さが 808px 以上でないと収まらず、
高さ 701〜807 では幅に依らず縦にスクロールしていた（実機の Galaxy・384×742 で 66px）。詰めた形も 320×568 で 57px はみ出していた。
11.51 から、間の余白は空白の要素 .hgap（.hg-hero・.hg-modes・.hg-share）で、ホームは縦の flex。
収まらない高さのときだけ、3 つの空白が元の高さの比のとおりに縮む。収まる高さでは元の値（80・104・40 / 40・56・18px）のまま。

見ること（6 つの言語。クラシックを 137 問進めた保存。挑戦の行に値が出る）:
- 幅 360・384・412 × 高さ 640〜900 を 10px ごとと、320×568・390×844・430×900・1440×900 で、ホームが縦にスクロールせず、
  共有コードの欄が広告の枠より上にある
- 収まる高さでは、空白が 11.50 の余白と同じ値（見た目を変えない）
- 縮むときは 3 つが同じ比で縮む（384×742）。開き直しても、大きさを変えたときと同じ
- 共有コードの欄はホームのいちばん下のまま・空白は読み上げない
画面の大きさを変えるのは normal の回だけ（compact の回は同じことの繰り返しになるので見ない）。終わったら 430×900 に戻す。
"""
import time

NAME = "ホームが一画面に収まる（高さに合わせて余白が縮む）"

LANGS = ["ja", "en", "es", "pt-BR", "de", "fr"]
GRID = [(w, h) for w in (360, 384, 412) for h in range(640, 901, 10)]
EXTRA = [(320, 568), (390, 844), (430, 900), (1440, 900)]
FULL_N = [80, 104, 40]          # ゆったりした形（高さ 701 以上）の空白。11.50 の margin と同じ
FULL_C = [40, 56, 18]           # 詰めた形（高さ 700 以下）
SAVE = {"ci": 137, "cleared": 137, "seen": list(range(137))}

# [ホームのスクロールの量, 共有コードの欄の下端 − 広告の枠の上端, 3 つの空白の高さ（小数 1 桁）]
ST = r"""(()=>{const h=$('home'),s=document.querySelector('.share').getBoundingClientRect(),
 b=$('banner').getBoundingClientRect(),g=[...document.querySelectorAll('#home>.hgap')].map(e=>Math.round(e.getBoundingClientRect().height*10)/10);
 return [h.scrollHeight-h.clientHeight,Math.round(s.bottom-b.top),g]})()"""


def at(ui, w, h):
    ui.c.metrics(w, h)
    time.sleep(0.06)
    return ui.ev(ST)


def run(ui):
    if ui.viewport != "normal":
        return
    try:
        body(ui)
    finally:
        ui.c.metrics(430, 900)


def body(ui):
    bad, below, full = [], [], []
    for lang in LANGS:
        ui.open(SAVE, lang=lang)
        ui.ev("go('home')")
        for (w, h) in GRID + EXTRA:
            sc, sb, g = at(ui, w, h)
            if sc > 0:
                bad.append([lang, w, h, sc])
            if sb > 0:
                below.append([lang, w, h, sb])
            want = FULL_C if h <= 700 else FULL_N
            fits = (h >= 625) if h <= 700 else (h >= 808)
            if fits and [round(x) for x in g] != want:
                full.append([lang, w, h, g])
    ui.check("ホームが縦にスクロールしない（幅 360・384・412 × 高さ 640〜900 を 10px ごと・320×568・390×844・430×900・1440×900・6 つの言語）",
             bad, [])
    ui.check("共有コードの欄は、どの大きさでも広告の枠より上", below, [])
    ui.check("収まる高さでは、間の空白は 11.50 の余白と同じ（80・104・40px、高さ 700 以下は 40・56・18px）", full, [])

    # 縮むときは 3 つが同じ比で縮む。大きさを変えても、その大きさで開き直しても同じ
    ui.open(SAVE)
    ui.ev("go('home')")
    sc, sb, g = at(ui, 384, 742)
    k = [round(g[i] / FULL_N[i], 2) for i in range(3)]
    ui.check("384×742（実機の Galaxy の広さ）: スクロールしない・3 つの空白は同じ比で縮む（比の差 0.02 以下）・元より小さい",
             [sc, max(k) - min(k) <= 0.02, all(x < 1 for x in k)], [0, True, True])
    ui.c.metrics(384, 742)
    ui.open(SAVE)
    ui.ev("go('home')")
    time.sleep(0.1)
    sc2, sb2, g2 = ui.ev(ST)
    ui.check("384×742: 開き直しても、大きさを変えたときと同じ空白", [sc2, [round(x) for x in g2]], [0, [round(x) for x in g]])

    ui.c.metrics(430, 900)
    ui.open(SAVE)
    ui.ev("go('home')")
    ui.check("共有コードの欄はホームのいちばん下・空白は 3 つで読み上げない・主役・モード・欄に上の margin が無い",
             ui.ev("[$('home').lastElementChild===document.querySelector('.share'),"
                   "[...document.querySelectorAll('#home>.hgap')].map(e=>e.className+'|'+e.getAttribute('aria-hidden')),"
                   "['.hero','.modes','.share'].map(q=>getComputedStyle(document.querySelector(q)).marginTop)]"),
             [True, ["hgap hg-hero|true", "hgap hg-modes|true", "hgap hg-share|true"], ["0px", "0px", "0px"]])
    ui.check_no_errors()
