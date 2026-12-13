# -*- coding: utf-8 -*-
"""正解の演出（11.14。GAME-SPEC 8 章・5-7・DESIGN.md 4 章）。

11.13 までは、読み出し行の段階（hitLv）で光り方が変わった（段階 2 から置いた記号が順に光る .shine・段階 3 で背景の模様 #bg.flash）。
11.14 から、段階によらず、どの問題でも段階 3 の光り方（.shine と .flash の両方）。振動の強さは今のまま段階で変える。
設定の「正解の演出」（G.fx。既定オン。効果音の行のすぐ後）がオフなら、.shine も .flash も出さない。
「10」が金になる・大きくなる・「正解」の文字・振動・効果音は、オフでも今のまま。
- 段階 1・2・3（d=8・13・14）と本編の中のデイリーで、光り方が同じ（演算子・階乗がみな光る・背景の模様が浮かぶ）。振動は段階ごと
- オフ: 光らず、模様も出ない。「10」の金・大きさ（--tenScale）・「正解」・振動・効果音（正解の声）は出る
- 設定の行（日本語「正解の演出」・英語「Solve animation」）・保存（fx:false）・読み直し・古い保存データ（fx が無い）はオン・進捗をリセットしても変わらない
"""
import time

from uiharness.cases.sfx import FAKE, WIN

NAME = "正解の演出（光り方と設定）"

SAVE = "JSON.parse(localStorage.getItem('make10.progress.v4'))"
# win() の後に読む: 光った記号・背景の模様・「10」・「正解」・振動・正解の声
STATE = r"""(()=>{const ops=document.querySelectorAll('#expr .tok.op,#expr .tok.fac').length,
  sh=document.querySelectorAll('#expr .tok.shine').length,e=$('eq'),c=getComputedStyle(e),
  i=document.createElement('i');i.style.color='var(--gold)';document.body.appendChild(i);const gold=getComputedStyle(i).color;i.remove();
  return {ops,shine:sh,flash:$('bg').classList.contains('flash'),ten:e.textContent,hit:e.classList.contains('hit'),gold:c.color===gold,
    scale:Math.round(new DOMMatrix(c.transform).a*100)/100,sub:$('sub').textContent,vib:__VIB.slice(),voices:__au.voices.slice()}})()"""
LEVELS = [(1, "loadPuzzle(ALL().find(p=>p.d===8))", [16]),
          (2, "loadPuzzle(ALL().find(p=>p.d===13))", [[16, 36, 18]]),
          (3, "loadPuzzle(ALL().find(p=>p.d===14))", [[18, 40, 26]])]


def prep(ui):
    ui.ev("window.__VIB=[];Object.defineProperty(navigator,'vibrate',{value:x=>{__VIB.push(x);return true},configurable:true})")
    ui.ev(FAKE)
    ui.ev("sfxCtx=new AudioContext()")


def solve(ui, load):
    """問題を出して解き、win() の後（光り始めから約 0.7 秒。模様の演出 0.85 秒の途中）の様子を返す"""
    ui.ev("go('home');start('free');" + load)
    time.sleep(0.2)
    ui.ev("$('bg').classList.remove('flash');__au.voices=[];sfxLast={}")
    ui.ev("__solve();__VIB.length=0")
    time.sleep(0.9)
    return ui.ev(STATE)


def run(ui):
    ui.open({"ci": 0, "cleared": 0, "hintStock": 10})
    ui.check("古い保存データ（fx が無い）: 正解の演出はオン", ui.ev("G.fx"), True)
    prep(ui)
    scale = ui.ev("DEV_DEFAULT[matchMedia(COMPACT_MQ).matches?'tenScaleC':'tenScaleN']")   # 形で分けた倍率（11.52）
    for lv, load, vib in LEVELS:
        s = solve(ui, load)
        pre = "オン・段階 %d: " % lv
        ui.check(pre + "段階は %d（読み出し行の段階）" % lv, ui.ev("lastWin.lv"), lv)
        ui.check(pre + "置いた演算子・階乗がみな光り（.shine）、背景の模様が浮かぶ（#bg.flash）。段階 3 と同じ", [s["ops"] > 0, s["shine"] == s["ops"], s["flash"]], [True, True, True])
        ui.check(pre + "「10」は金で大きく（%s 倍）・下の「正解」は出ない（11.17）・振動は段階ごとの型・正解の声（低いマリンバ）" % scale,
                 [s["ten"], s["hit"], s["gold"], s["scale"], s["sub"], s["vib"], s["voices"]], ["10", True, True, scale, "", vib, WIN[3]])
    # 背景の模様の動き（段階 1 でも sweep・0.85 秒。終わると見えない）
    ui.ev("go('home');start('free');" + LEVELS[0][1])
    time.sleep(0.2)
    ui.ev("__solve()")
    time.sleep(0.26 + 0.30)
    ui.check("オン・段階 1: 模様は sweep・0.85 秒で、山のあたりで浮かんでいる（不透明度 0.5 以上）",
             ui.ev("(c=>[c.animationName,c.animationDuration,parseFloat(c.opacity)>=0.5])(getComputedStyle($('bg')))"), ["sweep", "0.85s", True])
    time.sleep(1.0)
    ui.check("オン・段階 1: 演出が終わると模様は見えない", ui.ev("getComputedStyle($('bg')).opacity"), "0")

    # 設定の行
    ui.ev("go('settings')")
    ui.check("設定: 「正解の演出」の行は効果音のすぐ後・オンの見た目",
             [ui.ev("[...$('settings').querySelectorAll('.toggle')].map(b=>b.id).slice(0,5)"), ui.ev("$('t-fx').textContent"),
              ui.ev("$('t-fx').classList.contains('on')")], [["t-easy", "t-vib", "t-sfx", "t-sfxvol", "t-fx"], "正解の演出", True])
    ui.check("設定: 行の高さと文字は効果音の行と同じ",
             ui.ev("['t-sfx','t-fx'].map(id=>{const b=$(id),c=getComputedStyle(b);return [b.getBoundingClientRect().height,c.fontSize,c.fontWeight]})"),
             [ui.ev("(b=>{const c=getComputedStyle(b);return [b.getBoundingClientRect().height,c.fontSize,c.fontWeight]})($('t-sfx'))")] * 2)
    ui.click("t-fx")
    time.sleep(0.4)
    ui.check("設定: オフにすると見た目がオフ・保存に fx:false（効果音・振動は変わらない）",
             [ui.ev("$('t-fx').classList.contains('on')"), ui.ev("G.fx"), ui.ev(SAVE + ".fx"), ui.ev("[G.sfx,G.vib]")], [False, False, False, [True, True]])
    ui.ev("goBack()")
    time.sleep(0.3)
    # オフ: 光らない。ほかは今のまま
    for lv, load, vib in LEVELS:
        s = solve(ui, load)
        pre = "オフ・段階 %d: " % lv
        ui.check(pre + "演算子・階乗は光らず、背景の模様も出ない", [s["ops"] > 0, s["shine"], s["flash"], ui.ev("getComputedStyle($('bg')).opacity")],
                 [True, 0, False, "0"])
        ui.check(pre + "「10」の金・大きさ・振動・正解の声はオフでも出る（下の「正解」は 11.17 から出ない）",
                 [s["ten"], s["hit"], s["gold"], s["scale"], s["sub"], s["vib"], s["voices"]], ["10", True, True, scale, "", vib, WIN[3]])
    # 本編の中のデイリー（win() から dlySolved() へ）
    ui.open({"ci": 0, "cleared": 120, "hintStock": 10})
    prep(ui)
    ui.ev("go('home');start('daily')")
    time.sleep(0.3)
    ui.ev("$('bg').classList.remove('flash');__au.voices=[]")
    ui.ev("__solve()")
    time.sleep(0.9)
    s = ui.ev(STATE)
    ui.check("本編の中のデイリー（オン）: 光り方は同じ（演算子・階乗がみな光り、模様が浮かぶ）・「10」・正解の声",
             [s["ops"] > 0, s["shine"] == s["ops"], s["flash"], s["ten"], s["voices"]], [True, True, True, "10", WIN[3]])
    ui.open({"ci": 0, "cleared": 120, "hintStock": 10, "fx": False})
    prep(ui)
    ui.ev("go('home');start('daily')")
    time.sleep(0.3)
    ui.ev("$('bg').classList.remove('flash');__au.voices=[]")
    ui.ev("__solve()")
    time.sleep(0.9)
    s = ui.ev(STATE)
    ui.check("本編の中のデイリー（オフ）: 光らず模様も出ない・「10」と正解の声は出る",
             [s["ops"] > 0, s["shine"], s["flash"], s["ten"], s["voices"]], [True, 0, False, "10", WIN[3]])

    # 保存・読み直し・リセット
    ui.open({"ci": 0, "cleared": 0, "fx": False})
    ui.check("保存にオフ（fx:false）があれば、読み直してもオフ", ui.ev("G.fx"), False)
    ui.ev("go('settings')")
    ui.reset_progress()   # 11.50 から開発者パネルのボタン
    time.sleep(0.4)
    ui.check("進捗をリセットしても、正解の演出の設定は変わらない（オフのまま）", [ui.ev("G.fx"), ui.ev(SAVE + ".fx")], [False, False])
    ui.click("t-fx")
    time.sleep(0.4)
    ui.check("オンに戻すと保存に fx:true", [ui.ev("G.fx"), ui.ev(SAVE + ".fx")], [True, True])
    for label, save in (("fx が数でない値（\"x\"）", {"ci": 0, "cleared": 0, "fx": "x"}), ("fx が null", {"ci": 0, "cleared": 0, "fx": None})):
        ui.open(save)
        ui.check("古い保存データ（%s）: 壊れず、オンとして読む" % label, ui.ev("G.fx"), True)
    # 英語
    ui.open({"ci": 0, "cleared": 0}, lang="en")
    ui.ev("go('settings')")
    ui.check("英語の設定の行は「Solve animation」", ui.ev("$('t-fx').textContent"), "Solve animation")
    ui.check("辞書: 日本語「正解の演出」・英語「Solve animation」（感嘆の ! と括弧を使わない）",
             ui.ev("[STR_APP.ja['settings.fx'],STR_APP.en['settings.fx']]"),
             ["正解の演出", "Solve animation"])
    ui.check_no_errors("JS エラー 0")
