# -*- coding: utf-8 -*-
"""最終テストの小さな直し（11.26。最終テスト C-1〜C-5）。Web のデイリーの同じ直しは verify_daily.py のケース qa_fixes。

C-1 問題を開く前に設定のタップ配置を切り替えると、hideZones() が S（まだ無い）を読んで JS エラーになっていた
C-2 開発者の印が無くても、保存にある開発者の値（10 の倍率・吸着・動きの長さ・振動・パネルの位置）が効いていた
C-3 集計の返事の数どうしが合わない（ヒントなし > 解いた数・帯の和 ≠ 解いた数）ときも、そのまま出していた
C-4 文字を大きくする設定（1.3 倍）で、全解答の箱の式と k/N が重なっていた
C-5 開発者パネルの見出し「compact · 開発者パネル」が 320〜360px で切れていた
"""
import json
import time

NAME = "最終テストの小さな直し"

DV = {"tenScaleN": 7, "tenScaleC": 7, "catch": 99, "swapCatch": 98, "dur": 999, "vibPick": 99, "devTop": 1}
# 全要素の字の大きさを k 倍にする（Android の文字の大きさの設定の近似。qa/visual.py と同じ）
FONT = ("((k)=>{const L=[...document.querySelectorAll('*')].map(e=>[e,parseFloat(getComputedStyle(e).fontSize)]);"
        "for(const [e,f] of L)e.style.setProperty('font-size',(f*k)+'px','important')})(%s)")
# 全解答の箱（2 段）の、行・式・k/N の上下
BOX = ("(()=>{const b=document.querySelector('#hint-sol.hbody.two');if(!b||!b.offsetParent)return null;"
       "const R=e=>e.getBoundingClientRect(),r=R(b.closest('.hintrow')),c=R(b.querySelector('code')),h=R(b.querySelector('.hbin')),s=R(b.querySelector('.hsub'));"
       "const q=x=>Math.round(x*10)/10;return {row:[q(r.top),q(r.height)],hbinMid:q(h.top+h.height/2-r.top),subBottom:q(r.bottom-s.bottom),gap:q(s.top-c.bottom)}})()")


def open_sols(ui, save=None):
    ui.open(save or {"ci": 0, "cleared": 0, "hintStock": 10})
    ui.ev("start('course');G.hints[codeOf(cur)]=2;for(let i=0;i<3;i++)$('hint').click()")
    time.sleep(0.3)


def run(ui):
    # ── C-1 ─────────────────────────────────────────────
    ui.open(None)
    ui.ev("go('settings')")
    ui.click("t-tap")
    ui.check("C-1: 問題を開く前に設定のタップ配置を切り替えても JS エラー 0・切り替わる", [ui.errors(), ui.ev("[G.tap,tapMode]")], [[], [True, True]])
    ui.ev("hideZones()")
    ui.check("C-1: 問題を開く前に hideZones() を呼んでも何もしない（JS エラー 0）", ui.errors(), [])
    ui.ev("go('home');start('course')")
    ui.check("C-1: その後に問題を開くと、タップ配置で遊べる", ui.ev("[tapMode,!!S,T().length]"), [True, True, 4])
    # ── C-2 ─────────────────────────────────────────────
    vib = "window.__VIB=[];navigator.vibrate=x=>{__VIB.push(x);return true};"
    root = "getComputedStyle(document.documentElement)"
    probe = ("[%s.getPropertyValue('--tenScale').trim(),%s.getPropertyValue('--dur').trim(),DEV_CATCH,DEV_SWAP,"
             "(buzz('vibPick'),__VIB.slice(-1)[0]),$('devpanel').classList.contains('dvtop')]" % (root, root))
    TEN = "3.5" if ui.viewport == "compact" else "3"      # 10 の倍率の既定は画面の形で分ける（11.52）
    ui.open({"ci": 0, "cleared": 0, "dev": False, "devVars": DV})
    ui.ev(vib)
    ui.check("C-2: 開発者でないと、保存にある開発者の値は効かない（10 の倍率は既定（ゆったりした形 3・詰めた形 3.5。11.52）・動き 0.3s・吸着 40／40・振動 16ms・パネルは下）",
             ui.ev(probe), [TEN, "0.3s", 40, 40, 16, False])
    ui.enter_dev()   # 11.49 から、合い言葉はケースだけの文字列（devKey() を差し替える）
    time.sleep(0.2)
    ui.check("C-2: 合い言葉で開発者になると、その場で保存の値が効く（7・0.999s・99／98・99ms・上）",
             [ui.ev("G.dev"), ui.ev(probe)], [True, ["7", "0.999s", 99, 98, 99, True]])
    ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": DV})
    ui.ev(vib)
    ui.check("C-2: 開発者なら、開いたときから保存の値が効く（開発者の端末の見た目は変わらない）",
             ui.ev(probe), ["7", "0.999s", 99, 98, 99, True])
    ui.open({"ci": 0, "cleared": 0, "dev": True})
    ui.ev(vib)
    ui.check("C-2: 開発者でも、保存に値が無ければ既定", ui.ev(probe), [TEN, "0.3s", 40, 40, 16, False])
    # ── C-3 ─────────────────────────────────────────────
    ok = {"n": 5, "s": 40, "g": 3, "s0": 12, "b": [10, 10, 10, 10, 0]}
    ui.check("C-3: 集計の返事は、数どうしが合うときだけ使う（合う・ヒントなし > 解いた数・帯の和 ≠ 解いた数・ヒントなし = 解いた数・全部 0）",
             ui.ev("[%s].map(j=>aggOk(j,5))" % ",".join(json.dumps(x) for x in (
                 ok, dict(ok, s0=41), dict(ok, b=[10, 10, 10, 10, 1]), dict(ok, s0=40), {"n": 5, "s": 0, "g": 0, "s0": 0, "b": [0, 0, 0, 0, 0]}))),
             [True, False, False, True, True])
    # ── C-4 ─────────────────────────────────────────────
    open_sols(ui)
    b1 = ui.ev(BOX)
    ui.check("C-4: 1 倍では今までと同じ（行 48px・式は行の真ん中・k/N の下端は行の下端から 1px・式と k/N は重ならない）",
             [b1["row"][1], abs(b1["hbinMid"] - 24) <= 0.1, abs(b1["subBottom"] - 1) <= 0.1, b1["gap"] >= 0], [48, True, True, True])
    ui.ev(FONT % 1.3)
    time.sleep(0.2)
    b2 = ui.ev(BOX)
    ui.check("C-4: 字 1.3 倍で、式と k/N が重ならない（箱が伸びる）・k/N の下端は行の下端から 1px", [b2["gap"] >= 0, b2["row"][1] > 48, abs(b2["subBottom"] - 1) <= 0.1],
             [True, True, True])
    # ── C-5 ─────────────────────────────────────────────
    ui.open({"ci": 0, "cleared": 0, "dev": True})
    ui.ev("devPanelShow(true)")
    time.sleep(0.2)
    h = ui.ev("(()=>{const h=document.querySelector('#devhead h3'),r=h.getBoundingClientRect(),s=[...h.children].map(e=>e.getBoundingClientRect());"
              "return {cut:h.scrollWidth>h.clientWidth+1,inside:s.every(x=>x.right<=r.right+0.5&&x.left>=r.left-0.5),title:h.textContent.replace($('dv-mode').textContent,''),"
              "lines:new Set(s.map(x=>Math.round(x.top))).size,btn:document.querySelector('#devhead>span').getBoundingClientRect().left>=r.right-0.5}})()")
    ui.check("C-5: 開発者パネルの見出しが切れない（モードと題が見出しの中・題は「開発者パネル」のまま・ボタンに重ならない）",
             [h["cut"], h["inside"], h["title"], h["btn"]], [False, True, "開発者パネル", True])
    ui.ev("devPanelShow(false)")
    ui.check_no_errors("小さな直しで JS エラー 0")
