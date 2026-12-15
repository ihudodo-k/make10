# -*- coding: utf-8 -*-
"""正解の演出（D1.15。本編 11.14 と同じ光り方。DAILY-SPEC 13-5・13-11）。

D1.14 までは、Web のデイリーは正解しても光らなかった（読み出し行の段階が無い）。D1.15 から、本編の段階 3 の光り方
（置いた演算子・階乗が順に光る .shine と、背景の模様が浮かぶ #bg.flash）を、どの日の問題でも出す。光らせる関数 winFx() は本編と同じ文。
設定のカードの「正解の演出」（効果音の次。保存は set.fx。無ければオン）がオフなら、どちらも出さない。
「10」が金になる・大きくなる・「正解」の文字・振動・効果音は、オフでも今のまま。
- オン: 光る・模様が浮かぶ・「10」の金と大きさ・振動 16ms・正解の声
- オフ: 光らず模様も出ない。ほかは出る
- 設定の行（日本語・英語）・保存（set.fx 0）・読み直し・古い保存（set.fx が無い・形の違う値）はオン・データ移行で受け取る設定にも入る
- 設定のカードが 1 行高くなっても、画面に収まり、閉じるボタン（×）に届く（どの画面でも。360×640 を含む）
"""
import datetime
import time

from uiharness import daily_ui as dui
from uiharness.cases.sfx import FAKE, WIN

NAME = "正解の演出（光り方と設定）"

STATE = r"""(()=>{const ops=document.querySelectorAll('#expr .tok.op,#expr .tok.fac').length,
  sh=document.querySelectorAll('#expr .tok.shine').length,e=$('eq'),c=getComputedStyle(e),
  i=document.createElement('i');i.style.color='var(--gold)';document.body.appendChild(i);const gold=getComputedStyle(i).color;i.remove();
  return {ops,shine:sh,flash:$('bg').classList.contains('flash'),ten:e.textContent,hit:e.classList.contains('hit'),gold:c.color===gold,
    scale:Math.round(new DOMMatrix(c.transform).a*100)/100,sub:$('sub').textContent,vib:__VIB.slice(),voices:__au.voices.slice()}})()"""
OLD = {"v": 1, "days": {}, "set": {"easy": 0, "tap": 0, "dark": 0, "sfx": 1, "lang": "auto"}}


def prep(ui):
    ui.ev("window.__VIB=[];Object.defineProperty(navigator,'vibrate',{value:x=>{__VIB.push(x);return true},configurable:true})")
    ui.ev(FAKE)
    ui.ev("sfxCtx=new AudioContext()")


def solve(ui, sol):
    ui.ev("$('bg').classList.remove('flash');__au.voices=[];__VIB.length=0")
    ui.solve(sol, wait=0)
    time.sleep(0.26 + 0.6)                     # dailySolved()（解いて 0.26 秒後）から約 0.6 秒。模様の演出 0.85 秒の途中
    return ui.ev(STATE)


def run(ui):
    start, rows = dui.page_data()
    # 演算子と階乗のある日（光る記号がある）
    pick = [(i + 1, r) for i, r in enumerate(rows[:60]) if any(c in r["sol"] for c in "+-*/^!")][:2]

    # ══ オン（?date= のテスト表示。保存は読まない・既定でオン） ══
    no, row = pick[0]
    ui.open(date=(start + datetime.timedelta(days=no - 1)).isoformat())
    ui.check("既定（保存が無い）: 正解の演出はオン", [ui.ev("G.fx"), ui.ev("DATA.set.fx")], [True, 1])
    prep(ui)
    s = solve(ui, row["sol"])
    ui.check("オン（%d 日目 %s）: 置いた演算子・階乗がみな光り（.shine）、背景の模様が浮かぶ（#bg.flash）。本編の段階 3 と同じ" % (no, row["sol"]),
             [s["ops"] > 0, s["shine"] == s["ops"], s["flash"]], [True, True, True])
    ui.check("オン: 模様は sweep・0.85 秒", ui.ev("(c=>[c.animationName,c.animationDuration])(getComputedStyle($('bg')))"), ["sweep", "0.85s"])
    tw = 3.5 if ui.ev("innerHeight") <= 700 else 3     # D1.36 から画面の形で分ける（ゆったりした形 3.0・詰めた形 3.5）
    ui.check("オン: 「10」は金で大きく（この画面の形で %s 倍）・「正解」・振動 16ms・正解の声（低いマリンバ）" % tw,
             [s["ten"], s["hit"], s["gold"], s["scale"], s["sub"], s["vib"], s["voices"]], ["10", True, True, tw, "", [16], WIN[3]])
    time.sleep(1.0)
    ui.check("オン: 演出が終わると模様は見えない", ui.ev("getComputedStyle($('bg')).opacity"), "0")

    # ══ オフ（テスト表示のまま、設定で切る） ══
    no, row = pick[1]
    ui.open(date=(start + datetime.timedelta(days=no - 1)).isoformat())
    prep(ui)
    ui.ev("$('dset').click()")
    time.sleep(0.3)
    ui.ev("$('t-fx').click()")
    ui.ev("$('dset-close').click()")
    time.sleep(0.4)
    s = solve(ui, row["sol"])
    ui.check("オフ（%d 日目 %s）: 演算子・階乗は光らず、背景の模様も出ない" % (no, row["sol"]),
             [s["ops"] > 0, s["shine"], s["flash"], ui.ev("getComputedStyle($('bg')).opacity")], [True, 0, False, "0"])
    ui.check("オフ: 「10」の金・大きさ（%s 倍）・「正解」・振動・正解の声は出る" % tw,
             [s["ten"], s["hit"], s["gold"], s["scale"], s["sub"], s["vib"], s["voices"]], ["10", True, True, tw, "", [16], WIN[3]])
    ui.check_no_errors("正解の演出: JS エラー 0")

    # ══ 設定の行と保存（?date= を付けないと保存する） ══
    ui.open(store=OLD)
    ui.ev("$('dset').click()")
    time.sleep(0.3)
    ui.check("設定: 「正解の演出」の行は効果音の次・古い保存（set.fx が無い）はオン",
             [ui.ev("[...$('dsetsheet').querySelectorAll('.toggle:not(.langlist .toggle)')].map(b=>b.id)"), ui.ev("$('t-fx').textContent"),
              ui.ev("$('t-fx').classList.contains('on')"), ui.ev("$('t-fx').getAttribute('aria-pressed')"), ui.ev("G.fx")],
             [["t-easy", "t-tap", "t-dark", "t-sfx", "t-sfxvol", "t-fx", "t-lang", "t-move"], "正解の演出", True, "true", True])
    ui.check("設定: 行の高さ・左右・スイッチの大きさは効果音の行と同じ（53px・7px・44×25px）",
             ui.ev("['t-sfx','t-fx'].map(id=>{const b=$(id),r=b.getBoundingClientRect(),s=b.querySelector('.sw').getBoundingClientRect(),"
                   "c=document.querySelector('#dsetsheet .dcard').getBoundingClientRect();return [r.height,r.left-c.left,c.right-r.right,s.width,s.height]})"),
             [[53, 7, 7, 44, 25]] * 2)
    fit = ui.ev("(()=>{const c=document.querySelector('#dsetsheet .dcard').getBoundingClientRect(),x=$('dset-close').getBoundingClientRect(),"
                "m=$('t-move').getBoundingClientRect(),cx=x.left+x.width/2,cy=x.top+x.height/2,hit=document.elementFromPoint(cx,cy);"
                "return [c.top>=0,c.bottom<=innerHeight,m.bottom<=c.bottom+0.5,x.top>=0,!!hit&&(hit===$('dset-close')||$('dset-close').contains(hit))]})()")
    ui.check("設定のカードは 1 行高くなっても画面に収まる（上端・下端・最後の行）・閉じるボタン（×）が画面の中で押せる（%d×%d）"
             % tuple(ui.ev("[innerWidth,innerHeight]")), fit, [True, True, True, True, True])
    ui.ev("$('t-fx').click()")
    time.sleep(0.2)
    saved = ui.saved(raw=True)
    ui.check("設定: 切り替えると、デイリーの保存の set.fx が 0（効果音は 1 のまま。本編の保存のキーは使わない）",
             [saved["set"].get("fx"), saved["set"].get("sfx"), ui.ev("G.fx"), ui.ev("$('t-fx').getAttribute('aria-pressed')"),
              ui.ev("localStorage.getItem('make10.progress.v4')")], [0, 1, False, "false", None])
    ui.ev("$('dset-close').click()")
    time.sleep(0.3)
    # 保存にオフがあれば、今日の問題を解いても光らない
    ui.open(store={**OLD, "set": {**OLD["set"], "fx": 0}})
    ui.check("保存に set.fx:0 があれば、読み直してもオフ", [ui.ev("G.fx"), ui.ev("DATA.set.fx")], [False, 0])
    prep(ui)
    if ui.ev("typeof PUZZLE!=='undefined'&&!!PUZZLE&&playing()"):
        s = solve(ui, ui.ev("PUZZLE.sol"))
        ui.check("保存がオフのまま今日の問題を解く: 光らず、模様も出ない・「10」は金", [s["shine"], s["flash"], s["ten"], s["gold"]], [0, False, "10", True])
    for label, bad in (("set.fx が文字", "x"), ("set.fx が null", None)):
        ui.open(store={**OLD, "set": {**OLD["set"], "fx": bad}})
        ui.check("古い保存（%s）: 壊れず、オンとして読む" % label, [ui.ev("G.fx"), ui.ev("DATA.set.fx")], [True, 1])
    # 英語
    ui.open(store=OLD, lang="en")
    ui.check("英語の設定の行は「Solve animation」", ui.ev("$('t-fx').textContent"), "Solve animation")
    ui.check("辞書の文は本編の設定の行と同じ（日本語・英語）",
             [dui.read(dui.DAILY_HTML).count('"daily.set_fx":"正解の演出"'), dui.read(dui.DAILY_HTML).count('"daily.set_fx":"Solve animation"'),
              dui.read(dui.MAIN_HTML).count('"settings.fx":"正解の演出"'), dui.read(dui.MAIN_HTML).count('"settings.fx":"Solve animation"')],
             [1, 1, 1, 1])
    ui.check_no_errors("設定: JS エラー 0")
