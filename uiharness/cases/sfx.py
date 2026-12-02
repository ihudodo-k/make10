# -*- coding: utf-8 -*-
"""効果音（11.5。Web のデイリーは D1.9。GAME-SPEC 5-7）。

音は Web Audio API で合成する。AudioContext は、最初に画面に触れたとき（pointerdown）に作る。ここでは本物の音は鳴らさず、
ページの AudioContext を「作った声を記録するだけのもの」（FAKE）に差し替えて、どの場面でどの声が作られたかを見る。
期待は、ゲームの SFX の表のうち、選んでいる案の声の並び（[波形, 高さ]。noise は [noise, フィルター, 周波数]）。
- オンなら 8 つの場面（つまむ・吸着・置く・外す・差し替える・正解・ヒント・押せない記号）でそれぞれの案の声が作られる。操作は本物のマウス（CDP）
- オフ（設定の「効果音」）なら、8 つの場面のどれも声（ノード）を作らない。鳴らす関数（sfx）は呼ばれている
- 触る前は鳴らない（AudioContext を作らない）・AudioContext が無いブラウザーで JS エラーが出ない
- 画面が隠れたら止め（suspend）、戻ったら再開する・吸着は 70ms あけないと続けて鳴らない・振動と両方オンなら両方とも出る
- 設定の行（日本語「効果音」・英語「Sound effects」）・古い保存データはオン・保存と読み直し・進捗をリセットしても変わらない
- 開発者パネル: 案を選ぶと devVars に入り、その案が鳴る・音量 0 で鳴らない・書き出しの 1 行
Web のデイリーは verify_daily.py のケース sfx が、同じ道具で見る（設定の行は Web の設定）。
"""
import json
import time

from uiharness.cases.origin_zone import PLACE, Pointer, center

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
window.__sfxCalls=[];if(typeof sfx==='function'){const o=sfx;sfx=function(k,l){__sfxCalls.push(k);return o(k,l)}}return true})()"""
# 期待: SFX の表の、案 i（段階 lv）の声の並び
WANT = ("((k,lv)=>{const dv=G.devVars||DEV_DEFAULT,i=dv['sfx'+k[0].toUpperCase()+k.slice(1)]|0,v=SFX[k][i],"
        "vs=v.lv?v.lv[lv-1]:v;return vs.map(o=>o.w==='noise'?['noise',o.ft||'bandpass',o.f]:[o.w,o.f])})")
SCENES = ["pick", "hover", "drop", "remove", "swap", "win", "hint", "deny"]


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
    """8 つの場面を本物のマウスで起こし、場面ごとに作られた声を返す。solve()・hint() は場面を起こす関数、win_lv は正解の段階"""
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
    want = {k: ui.ev("%s(%s,%d)" % (WANT, json.dumps(k), win_lv() if k == "win" else 1)) for k in SCENES}
    return got, want


def common(ui, solve, hint, win_lv, where, toggle, fresh):
    """本編とデイリーで同じ確かめ。toggle() は設定の効果音を切り替える。fresh() はまだ解いていない問題にする（正解の音をもう一度起こすため）"""
    ui.check("%s触る前: AudioContext はまだ作らない・鳴らそうとしても何もしない（エラーにしない）" % where,
             [ui.ev(FAKE), ui.ev("typeof sfxCtx!=='undefined'&&sfxCtx===null"), ui.ev("typeof sfx==='function'&&sfx('pick')"), ui.ev("__au.made")],
             [True, True, False, 0])
    got, want = scenes(ui, solve, hint, win_lv)
    ui.check("%s最初に触れたときに AudioContext を 1 つだけ作る" % where, ui.ev("__au.made"), 1)
    for k in SCENES:
        ui.check("%sオン: %s で、選んでいる案の声が作られる" % (where, k), got[k], want[k])
    # オフ
    fresh()
    toggle()
    ui.check("%s設定の効果音をオフにする" % where, ui.ev("G.sfx"), False)
    ui.ev("__au.nodes=0;__sfxCalls.length=0")
    got, _ = scenes(ui, solve, hint, win_lv)
    ui.check("%sオフ: 8 つの場面のどれも声（ノード）を作らない（鳴らす関数は 8 つとも呼ばれている）" % where,
             [{k: v for k, v in got.items() if v}, ui.ev("__au.nodes"), sorted(set(ui.ev("__sfxCalls")) & set(SCENES))],
             [{}, 0, sorted(SCENES)])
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


# 既定の案（2026-12-02 にユーザーが選んだ。11.5 追補 2）。ゲームの DEV_DEFAULT とは別に書く
CHOSEN = {"sfxVol": 40, "sfxPick": 4, "sfxHover": 1, "sfxDrop": 3, "sfxRemove": 3, "sfxSwap": 3, "sfxWin": 4, "sfxHint": 1, "sfxDeny": 2}


def run(ui):
    ui.open({"ci": 0, "cleared": 0, "hintStock": 50})
    ui.check("既定の案は、ユーザーが選んだもの（つまむ・外す・差し替えるは「なし」）", ui.ev("Object.fromEntries(%s.map(k=>[k,DEV_DEFAULT[k]]))" % json.dumps(list(CHOSEN))), CHOSEN)
    ui.check("既定で「なし」の場面（つまむ・外す・差し替える）は、最後の案", ui.ev("['pick','remove','swap'].map(k=>SFX[k].length-1)"), [4, 3, 3])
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
    # トレイの記号を開いた枠へ運んで置く（振動はつまむ・吸着・置く、音は既定で吸着・置く。つまむは既定が「なし」）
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
    # 開発者パネル: 案を選ぶ・音量
    ui.open({"ci": 0, "cleared": 0, "dev": True})
    ui.ev("go('home');start('free')")
    ui.ev(FAKE)
    ui.ev(PLACE)
    ui.ev("__place('8+842')")
    time.sleep(0.4)
    p = Pointer(ui, "mouse")
    press_chip(ui, p, free_op(ui))
    p.release()
    ui.ev("devPanelShow(true)")
    ui.ev("document.querySelector('#dv-sfxrows button[data-sfx=\"pick\"][data-i=\"2\"]').click()")
    take(ui)
    ui.ev("sfxLast={}")
    ui.ev("sfx('pick')")
    ui.check("開発者パネル: つまむの案 C を選ぶと devVars.sfxPick が 2 になり、その案が鳴る・書き出しの 1 行に入る",
             [ui.ev("G.devVars.sfxPick"), take(ui), "sfxPick:2" in ui.ev("$('dv-sfxline').value"),
              ui.ev("$('dv-sfxline').value.split(' ').map(x=>x.split(':')[0])")],
             [2, ui.ev("%s('pick',1)" % WANT), True,
              ["sfxVol", "sfxPick", "sfxHover", "sfxDrop", "sfxRemove", "sfxSwap", "sfxWin", "sfxHint", "sfxDeny"]])
    # 「なし」（11.5 追補）: どの場面も最後の案は声を作らない。パネルのボタンは「なし」
    ui.check("どの場面も、最後の案は「なし」（声が 0）・パネルの案の数と同じ・ボタンの文字は「なし」",
             ui.ev("Object.keys(SFX).map(k=>{const v=SFX[k][SFX[k].length-1],n=(v.lv?v.lv.flat():v).length,"
                   "bs=[...document.querySelectorAll('#dv-sfxrows button[data-sfx=\"'+k+'\"]')];"
                   "return [k,n,bs.length===SFX[k].length&&SFX_NAME[k][1].length===SFX[k].length,bs[bs.length-1].textContent]})"),
             [[k, 0, True, "なし"] for k in SCENES])
    made = {}
    for k in SCENES:
        n = ui.ev("SFX[%s].length-1" % json.dumps(k))
        ui.ev("document.querySelector('#dv-sfxrows button[data-sfx=\"%s\"][data-i=\"%d\"]').click()" % (k, n))
        ui.ev("sfxLast={};__au.nodes=0")
        made[k] = [ui.ev("sfx(%s,3)" % json.dumps(k)), ui.ev("__au.nodes")]
    ui.check("開発者パネル: 8 つの場面それぞれで「なし」を選ぶと、鳴らしても声を 1 つも作らない",
             made, {k: [False, 0] for k in SCENES})
    ui.check("正解の案は 10 と「なし」の 11。低い音の案（段階 1 のいちばん低い音が 270Hz 未満）が 5 つ以上",
             ui.ev("[SFX.win.length,SFX.win.filter(v=>v.lv[0].length&&Math.min(...v.lv[0].map(o=>o.f))<270).length>=5,"
                   "SFX.win.slice(0,10).every(v=>v.lv.every(l=>l.length>0))]"), [11, True, True])
    ui.ev("(()=>{const e=$('dv-sfxVol');e.value=0;e.dispatchEvent(new Event('input'))})()")
    ui.ev("sfxLast={};__au.nodes=0")
    ui.check("開発者パネル: 音量 0 なら鳴らない", [ui.ev("sfx('drop')"), ui.ev("__au.nodes")], [False, 0])
    ui.check_no_errors("JS エラー 0")
