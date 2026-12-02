# -*- coding: utf-8 -*-
"""効果音（11.5 で試作し、11.6 で音を決めた。Web のデイリーは D1.9・D1.10。GAME-SPEC 5-7）。

音は Web Audio API で合成する。AudioContext は、最初に画面に触れたとき（pointerdown）に作る。ここでは本物の音は鳴らさず、
ページの AudioContext を「作った声を記録するだけのもの」（FAKE）に差し替えて、どの場面でどの声が作られたかを見る。
期待（EXPECT）は、ユーザーが 2026-12-02 に選んだ音の声の並び（[波形, 高さ]。noise は [noise, フィルター, 周波数]）。ゲームの SFX の表は読まない。
- 鳴る場面は 6 つ（つまむ・吸着 = 短い木の粒・置く = 乾いたクリック・正解 = 低いマリンバ・ヒント = 柔らかい高い音・押せない記号 = 低い 2 回）。
  外す・差し替えるは鳴らさない（鳴らす関数も呼ばない）。操作は本物のマウス（CDP）
- つまんでから 100ms の吸着は鳴らさない（つまむと同じ音が 2 回重ならない。置いた記号はつまむと元の位置に枠が開く。マウスとタッチ）
- オフ（設定の「効果音」）なら、どの場面も声（ノード）を作らない
- 触る前は鳴らない（AudioContext を作らない）・AudioContext が無いブラウザーで JS エラーが出ない
- 画面が隠れたら止め（suspend）、戻ったら再開する・吸着は 70ms あけないと続けて鳴らない・振動と両方オンなら両方とも出る
- 設定の行（日本語「効果音」・英語「Sound effects」）・古い保存データはオン・保存と読み直し・進捗をリセットしても変わらない
- 11.5 の開発者パネルの効果音の節は無い。古い保存データの devVars に効果音のキーが残っていても捨てて、壊れない
Web のデイリーは verify_daily.py のケース sfx が、同じ道具で見る（設定の行は Web の設定）。
"""
import json
import time

from uiharness.cases.origin_zone import PLACE, Pointer, center
from uiharness.cases.touch_cancel import touch_off, touch_on

NAME = "効果音"

# 作った声を記録するだけの AudioContext
FAKE = r"""(()=>{window.__au={made:0,nodes:0,voices:[],ctx:null};
window.__FakeAC=class{constructor(){__au.made++;__au.ctx=this;this.state='running';this.currentTime=0;this.sampleRate=8000;this.destination={}}
  _p(){return {value:0,setValueAtTime(){},linearRampToValueAtTime(){},exponentialRampToValueAtTime(){}}}
  createGain(){__au.nodes++;return {gain:this._p(),connect(){}}}
  createOscillator(){__au.nodes++;const o={type:'sine',connect(){},start(){},stop(){}};
    o.frequency={setValueAtTime:(v)=>__au.voices.push([o.type,v]),exponentialRampToValueAtTime(){}};return o}
  createBuffer(c,n){return {getChannelData:()=>new Float32Array(n)}}
  createBufferSource(){__au.nodes++;return {buffer:null,connect(){},start(){},stop(){}}}
  createBiquadFilter(){__au.nodes++;const f={type:'',Q:{value:0},connect(){}};
    f.frequency={set value(v){__au.voices.push(['noise',f.type,v])}};return f}
  resume(){this.state='running';return Promise.resolve()}
  suspend(){this.state='suspended';return Promise.resolve()}};
window.AudioContext=__FakeAC;try{delete window.webkitAudioContext}catch(e){}
window.__sfxCalls=[];window.__sfxRes=[];if(typeof sfx==='function'){const o=sfx;sfx=function(k,l){__sfxCalls.push(k);const r=o(k,l);__sfxRes.push([k,r]);return r}}return true})()"""
# 期待: 決めた音の声の並び（2026-12-02 にユーザーが選んだ。11.6）
WOOD = [["noise", "bandpass", 3200]]                 # 短い木の粒（つまむ・吸着）
EXPECT = {"pick": WOOD, "hover": WOOD, "drop": [["noise", "bandpass", 1500]], "remove": [], "swap": [],
          "hint": [["sine", 880]], "deny": [["sine", 180], ["sine", 180]]}
WIN = {1: [["sine", 261.63], ["sine", 1046.5]], 2: [["sine", 261.63], ["sine", 329.63]],
       3: [["sine", 261.63], ["sine", 329.63], ["sine", 392], ["sine", 523.25]]}   # 低いマリンバ
SCENES = ["pick", "hover", "drop", "remove", "swap", "win", "hint", "deny"]
SOUNDING = ["deny", "drop", "hint", "hover", "pick", "win"]          # 鳴らす関数を呼ぶ場面（外す・差し替えるは呼ばない）


def take(ui):
    """記録した声を読んで、空にする"""
    return ui.ev("(()=>{const v=__au.voices;__au.voices=[];return v})()")


def free_op(ui):
    """運ぶ演算子: 問題の決まりで使えない記号（トレイで押せない）を避ける"""
    return ui.ev("['*','-','/','^'].find(o=>!document.querySelector('#tray .chip[data-op=\"'+o+'\"]').classList.contains('off'))")


def press_chip(ui, p, op):
    x, y = center(ui, "#tray .chip[data-op='%s']" % op)
    p.press(x, y)
    return x, y


def scenes(ui, solve, hint, win_lv):
    """8 つの場面を本物のマウスで起こし、場面ごとに作られた声を返す。solve()・hint() は場面を起こす関数"""
    ui.ev(PLACE)
    got = {}
    p = Pointer(ui, "mouse")
    # 運ぶ演算子: 問題の決まりで使えない記号（トレイで押せない）を避ける
    mv = free_op(ui)
    # つまむ・吸着・置く（トレイの × を、開いた枠へ）
    ui.ev("__place('8+842')")
    time.sleep(0.5)
    take(ui)
    x, y = press_chip(ui, p, mv)
    time.sleep(0.05)
    got["pick"] = take(ui)
    p.move(x, y - 60, 4)
    time.sleep(0.5)
    z = ui.ev("(()=>{const z=document.querySelector('#expr .zone.live');if(!z)return null;const b=z.getBoundingClientRect();return [(b.left+b.right)/2,(b.top+b.bottom)/2]})()")
    take(ui)
    p.move(z[0], z[1] + 12)
    time.sleep(0.15)
    got["hover"] = take(ui)
    p.release()
    got["drop"] = take(ui)
    # 差し替える（トレイの × を、置いた + の上へ）
    ui.ev("__place('8+842')")
    time.sleep(0.5)
    x, y = press_chip(ui, p, mv)
    p.move(x, y - 60, 4)
    time.sleep(0.4)
    op = center(ui, "#expr .tok.op")
    p.move(op[0], op[1] + 12)
    time.sleep(0.15)
    take(ui)
    p.release()
    got["swap"] = take(ui)
    # 外す（置いた + を、式の上の外へ）
    ui.ev("__place('8+842')")
    time.sleep(0.5)
    x, y = center(ui, "#expr .tok.op")
    p.press(x, y)
    p.move(x, y - 170, 8)
    time.sleep(0.15)
    take(ui)
    p.release()
    got["remove"] = take(ui)
    # 押せない記号（( を 4 つ使い切ると、トレイの ( が押せない）
    ui.ev("__place('((((8842')")
    time.sleep(0.4)
    take(ui)
    press_chip(ui, p, "lp")
    p.release()
    got["deny"] = take(ui)
    # ヒントを開く
    ui.ev("clearAll();render()")
    time.sleep(0.3)
    take(ui)
    hint()
    time.sleep(0.2)
    got["hint"] = take(ui)
    # 正解
    ui.ev("clearAll();render()")
    time.sleep(0.2)
    take(ui)
    solve()
    got["win"] = take(ui)
    return got


def quiet(ui, where):
    """置いた記号をつまむと、元の位置の枠にすぐ吸着する。つまんでから 100ms の吸着は鳴らさない（同じ音が 2 回重ならない）。
    100ms を過ぎて別の枠に来たら、吸着は鳴る。マウスとタッチ"""
    ui.ev(PLACE)
    for kind in ("mouse", "touch"):
        if kind == "touch":
            touch_on(ui)
        try:
            p = Pointer(ui, kind)
            ui.ev("__place('8+842')")
            time.sleep(0.5)
            x, y = center(ui, "#expr .tok.op")
            take(ui)
            ui.ev("__sfxCalls.length=0;__sfxRes.length=0;sfxLast={}")
            p.press(x, y)
            p.move(x + 1, y, 1)
            time.sleep(0.15)
            first = [take(ui), ui.ev("__sfxRes.slice(0,2)"), ui.ev("(()=>{const h=document.querySelector('#expr .zone.hot');return h?+h.dataset.p:null})()")]
            to = ui.ev("(()=>{const z=[...document.querySelectorAll('#expr .zone.live')].filter(z=>+z.dataset.p!==1)[0];"
                       "if(!z)return null;const b=z.getBoundingClientRect();return [(b.left+b.right)/2,(b.top+b.bottom)/2]})()")
            p.move(to[0], to[1] + 12)
            time.sleep(0.15)
            later = take(ui)
            p.release()
            take(ui)
            ui.check("%s%s: 置いた記号をつまむと、すぐ元の位置の枠に吸着するが、鳴るのはつまむ音だけ（[場面, 鳴らしたか] が つまむ 鳴る・吸着 鳴らない）" % (where, "マウス" if kind == "mouse" else "タッチ"),
                     first, [WOOD, [["pick", True], ["hover", False]], 1])
            ui.check("%s%s: 100ms を過ぎて別の枠に来たら、吸着は鳴る" % (where, "マウス" if kind == "mouse" else "タッチ"), later, WOOD)
        finally:
            if kind == "touch":
                touch_off(ui)


def common(ui, solve, hint, win_lv, where, toggle, fresh):
    """本編とデイリーで同じ確かめ。toggle() は設定の効果音を切り替える。fresh() はまだ解いていない問題にする（正解の音をもう一度起こすため）"""
    ui.check("%s触る前: AudioContext はまだ作らない・鳴らそうとしても何もしない（エラーにしない）" % where,
             [ui.ev(FAKE), ui.ev("typeof sfxCtx!=='undefined'&&sfxCtx===null"), ui.ev("typeof sfx==='function'&&sfx('pick')"), ui.ev("__au.made")],
             [True, True, False, 0])
    quiet(ui, where)                         # 正解の前に（デイリーは解くと盤が止まる）
    got = scenes(ui, solve, hint, win_lv)
    ui.check("%s最初に触れたときに AudioContext を 1 つだけ作る" % where, ui.ev("__au.made"), 1)
    want = dict(EXPECT, win=WIN[win_lv()])
    for k in SCENES:
        ui.check("%sオン: %s で、決めた音の声が作られる（外す・差し替えるは鳴らない）" % (where, k), got[k], want[k])
    # オフ
    fresh()
    toggle()
    ui.check("%s設定の効果音をオフにする" % where, ui.ev("G.sfx"), False)
    ui.ev("__au.nodes=0;__sfxCalls.length=0")
    got = scenes(ui, solve, hint, win_lv)
    ui.check("%sオフ: 8 つの場面のどれも声（ノード）を作らない（鳴らす関数は、鳴らす 6 つの場面で呼ばれている）" % where,
             [{k: v for k, v in got.items() if v}, ui.ev("__au.nodes"), sorted(set(ui.ev("__sfxCalls")) & set(SCENES))],
             [{}, 0, SOUNDING])
    toggle()
    ui.check("%s設定の効果音をオンに戻す" % where, ui.ev("G.sfx"), True)
    # 吸着は 70ms あける
    ui.check("%s吸着は、続けて鳴らない（70ms あける。50ms 後は鳴らず 80ms 後は鳴る）。ほかの場面は 25ms（10ms 後は鳴らず 30ms 後は鳴る）" % where,
             ui.ev("(()=>{const n=performance.now(),r=[];sfxLast={};r.push(sfx('hover'),sfx('hover'));"
                   "sfxLast={hover:n-50};r.push(sfx('hover'));sfxLast={hover:n-80};r.push(sfx('hover'));"
                   "sfxLast={drop:n-10};r.push(sfx('drop'));sfxLast={drop:n-30};r.push(sfx('drop'));return r})()"),
             [True, False, False, True, False, True])
    # 隠れたら止め、戻ったら再開
    st = ui.ev("(()=>{const h=v=>{Object.defineProperty(document,'hidden',{get:()=>v,configurable:true});document.dispatchEvent(new Event('visibilitychange'))};"
               "h(true);const a=__au.ctx.state;__au.voices=[];sfxLast={};const b=sfx('drop');h(false);const c=__au.ctx.state;sfxLast={};"
               "const d=sfx('drop');delete document.hidden;return [a,b,c,d]})()")
    ui.check("%s画面が隠れたら止め（鳴らない）、戻ったら再開する" % where, st, ["suspended", False, "running", True])


def run(ui):
    ui.open({"ci": 0, "cleared": 0, "hintStock": 50})
    ui.ev("go('home');start('free')")
    ui.check("古い保存データ（G.sfx が無い）: 効果音はオン", ui.ev("G.sfx"), True)

    def solve():
        ui.solve(wait=0.4)

    def hint():
        ui.ev("$('hint').click()")

    def toggle():
        ui.ev("go('settings')")
        ui.click("t-sfx")
        ui.ev("goBack()")
        time.sleep(0.3)
    common(ui, solve, hint, lambda: ui.ev("hitLv"), "", toggle, lambda: ui.ev("start('free')"))
    # 振動と両方オン
    ui.ev("window.__vib=0;navigator.vibrate=()=>{__vib++;return true};G.vib=true;__au.nodes=0;sfxLast={}")
    ui.ev("__place('8+842')")
    time.sleep(0.4)
    p = Pointer(ui, "mouse")
    # トレイの記号を開いた枠へ運んで置く（振動も音も、つまむ・吸着・置く）
    x, y = press_chip(ui, p, free_op(ui))
    p.move(x, y - 60, 4)
    time.sleep(0.4)
    z = center(ui, "#expr .zone.live")
    p.move(z[0], z[1] + 12)
    time.sleep(0.15)
    p.release()
    ui.check("振動と効果音の両方がオンなら、両方とも出る（運んで置く）", [ui.ev("__vib") > 0, ui.ev("__au.nodes") > 0], [True, True])
    # 設定の行・保存・リセット
    ui.ev("go('settings')")
    ui.check("設定: 「効果音」の行は振動のすぐ後・オンの見た目",
             [ui.ev("[...$('settings').querySelectorAll('.toggle')].map(b=>b.id).slice(0,4)"), ui.ev("$('t-sfx').textContent"),
              ui.ev("$('t-sfx').classList.contains('on')")], [["t-easy", "t-vib", "t-sfx", "t-tap"], "効果音", True])
    ui.click("t-sfx")
    time.sleep(0.4)
    ui.check("設定: オフにすると保存に sfx:false", ui.ev("JSON.parse(localStorage.getItem('make10.progress.v4')).sfx"), False)
    ui.click("reset")
    ui.click("reset")
    time.sleep(0.4)
    ui.check("進捗をリセットしても、効果音の設定は変わらない（オフのまま）",
             [ui.ev("G.sfx"), ui.ev("JSON.parse(localStorage.getItem('make10.progress.v4')).sfx")], [False, False])
    ui.open({"ci": 0, "cleared": 0, "sfx": False})
    ui.check("保存にオフ（sfx:false）があれば、読み直してもオフ", ui.ev("G.sfx"), False)
    ui.open({"ci": 0, "cleared": 0}, lang="en")
    ui.ev("go('settings')")
    ui.check("英語の設定の行は「Sound effects」", ui.ev("$('t-sfx').textContent"), "Sound effects")
    # AudioContext が無いブラウザー
    ui.open({"ci": 0, "cleared": 0})
    ui.ev("go('home');start('free');delete window.AudioContext;try{delete window.webkitAudioContext}catch(e){};window.AudioContext=undefined")
    ui.ev(PLACE)
    ui.ev("__place('8+842')")
    time.sleep(0.4)
    p = Pointer(ui, "mouse")
    x, y = press_chip(ui, p, free_op(ui))
    p.move(x, y - 60, 3)
    p.release()
    ui.ev("clearAll();render()")
    ui.solve(wait=0.4)
    ui.check("AudioContext が無いブラウザー: 触っても作らず、音なしで動く（正解まで）", [ui.ev("sfxCtx"), ui.text("eq")], [None, "10"])
    ui.check_no_errors("AudioContext が無くても JS エラー 0")
    # 11.5 の開発者パネルの効果音の節は無い。古い保存データの devVars に効果音のキーが残っていても捨てる
    old = {"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, "sfxVol": 80, "sfxPick": 2, "sfxWin": 7, "sfxDeny": 9}}
    ui.open(old)
    ui.ev("go('home');start('free');devPanelShow(true)")
    ui.check("古い保存データの devVars の効果音のキー（11.5）は捨てる・開発者パネルに効果音の節が無い・DEV_DEFAULT にも無い",
             [ui.ev("Object.keys(G.devVars).filter(k=>k.startsWith('sfx'))"), ui.ev("!!document.querySelector('#dv-sfxrows,#dv-sfxVol,#dv-sfxline,[data-sec=\"sfx\"]')"),
              ui.ev("Object.keys(DEV_DEFAULT).filter(k=>k.startsWith('sfx'))"), ui.ev("G.devVars.dur")],
             [[], False, [], 300])
    ui.ev("devPanelShow(false)")             # パネルはトレイに重なるので閉じてから押す
    ui.ev(FAKE)
    ui.ev(PLACE)
    ui.ev("__place('8+842')")
    time.sleep(0.4)
    p = Pointer(ui, "mouse")
    x, y = press_chip(ui, p, "lp")
    p.release()
    ui.ev("__place('((((8842')")
    time.sleep(0.3)
    take(ui)
    ui.ev("sfxLast={}")
    press_chip(ui, p, "lp")
    p.release()
    ui.check("古い保存データでも、決めた音が鳴る（押せない記号 = 低い 2 回）", take(ui), EXPECT["deny"])
    ui.check_no_errors("JS エラー 0")
