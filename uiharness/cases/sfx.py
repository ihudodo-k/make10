# -*- coding: utf-8 -*-
"""効果音（11.5 で試作し、11.6 で音を決め、11.11 で開発者パネルの節を常設にした。Web のデイリーは D1.9・D1.10・D1.12。GAME-SPEC 5-7）。

音は Web Audio API で合成する。AudioContext は、最初に画面に触れたとき（pointerdown）に作る。ここでは本物の音は鳴らさず、
ページの AudioContext を「作った声を記録するだけのもの」（FAKE）に差し替えて、どの場面でどの声が作られたかを見る。
期待（EXPECT）は、ユーザーが 2026-12-02 に選んだ音の声の並び（[波形, 高さ]。noise は [noise, フィルター, 周波数]）。ゲームの SFX の表は読まない。
- 既定の音（つまむ・吸着 = 短い木の粒・置く = 乾いたクリック・正解 = 低いマリンバ・ヒント = 柔らかい高い音・押せない記号 = 低い 2 回）。
  外す・差し替えるは鳴らす関数を呼ぶが、既定は「なし」で声を作らない（11.11）。操作は本物のマウス（CDP）
- 正解の音は、読み出し行の段階によらず、いつも段階 3 の声（11.11。winLevel を 1・2 に差し替えて確かめる）
- つまんでから 100ms の吸着は鳴らさない（つまむと同じ音が 2 回重ならない。置いた記号はつまむと元の位置に枠が開く。マウスとタッチ）
- オフ（設定の「効果音」）なら、どの場面も声（ノード）を作らない
- 触る前は鳴らない（AudioContext を作らない）・AudioContext が無いブラウザーで JS エラーが出ない
- 画面が隠れたら止め（suspend）、戻ったら再開する・吸着は 70ms あけないと続けて鳴らない・振動と両方オンなら両方とも出る
- 設定の行（日本語「効果音」・英語「Sound effects」）・古い保存データはオン・保存と読み直し・進捗をリセットしても変わらない
- 開発者パネルの効果音の節（11.11 で常設）: 場面ごとの案のボタンと「なし」・鳴らす・音量・今の案の 1 行・既定値に戻す。
  差し替えるの「置くと同じ」は、そのとき「置く」で選んでいる案を鳴らす（「置く」を変えるとついてくる）。
  開発者でない人は、保存に案があっても既定の音。古い保存データ（効果音のキーが無い・範囲の外・数でない）でも壊れない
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
SOUNDING = sorted(SCENES)          # 鳴らす関数を呼ぶ場面（11.11 から外す・差し替えるも呼ぶ。既定は「なし」）
# 開発者パネルで選べる案の数（「なし」を含む。11.5 追補の案と、11.11 で足したつまむの「短い木の粒」・差し替えるの「置くと同じ」）
COUNTS = {"pick": 6, "hover": 4, "drop": 5, "remove": 4, "swap": 5, "win": 11, "hint": 4, "deny": 4}
# 既定の案の番号（並びの中の位置）と名前
DEFAULTS = {"pick": (4, "短い木の粒"), "hover": (1, "短い木の粒"), "drop": (3, "乾いたクリック"), "remove": (3, "なし"),
            "swap": (4, "なし"), "win": (4, "低いマリンバ"), "hint": (1, "柔らかい高い音"), "deny": (2, "低い 2 回")}
# ほかの案の声の頭（11.5 追補の案。ゲームの表は読まない）
DROP_A = ["sine", 240]                     # 置く A 木を置くコトッ
DROP_B = ["sine", 1320]                    # 置く B ガラスの軽い音
REMOVE_A = [["sine", 620]]                 # 外す A 下がるスッ
WIN_A = [["sine", 523.25], ["sine", 659.25], ["sine", 783.99], ["sine", 1046.5]]   # 正解 A マリンバ風の和音（段階 3）
WIN_DEEP = [["sine", 110], ["sine", 164.81], ["sine", 220], ["sine", 440]]   # 正解 J 深い一音（段階 3）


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


def scenes(ui, solve, hint):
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


def common(ui, solve, hint, where, toggle, fresh):
    """本編とデイリーで同じ確かめ。toggle() は設定の効果音を切り替える。fresh() はまだ解いていない問題にする（正解の音をもう一度起こすため）"""
    ui.check("%s触る前: AudioContext はまだ作らない・鳴らそうとしても何もしない（エラーにしない）" % where,
             [ui.ev(FAKE), ui.ev("typeof sfxCtx!=='undefined'&&sfxCtx===null"), ui.ev("typeof sfx==='function'&&sfx('pick')"), ui.ev("__au.made")],
             [True, True, False, 0])
    quiet(ui, where)                         # 正解の前に（デイリーは解くと盤が止まる）
    ui.ev("__sfxCalls.length=0")
    got = scenes(ui, solve, hint)
    ui.check("%s最初に触れたときに AudioContext を 1 つだけ作る" % where, ui.ev("__au.made"), 1)
    want = dict(EXPECT, win=WIN[3])
    for k in SCENES:
        ui.check("%sオン: %s で、既定の音の声が作られる（外す・差し替えるは既定で「なし」）" % (where, k), got[k], want[k])
    ui.check("%sオン: 鳴らす関数は 8 つの場面のどれでも呼ばれる（外す・差し替えるも。11.11）" % where,
             sorted(set(ui.ev("__sfxCalls")) & set(SCENES)), SOUNDING)
    # オフ
    fresh()
    toggle()
    ui.check("%s設定の効果音をオフにする" % where, ui.ev("G.sfx"), False)
    ui.ev("__au.nodes=0;__sfxCalls.length=0")
    got = scenes(ui, solve, hint)
    ui.check("%sオフ: 8 つの場面のどれも声（ノード）を作らない（鳴らす関数は 8 つの場面で呼ばれている）" % where,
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
    common(ui, solve, hint, "", toggle, lambda: ui.ev("start('free')"))
    # 正解の音は段階によらず段階 3（読み出し行の段階 1・2 でも。振動と光り方は段階のまま）
    for lv in (1, 2, 3):
        ui.ev("start('free');window.__wl=winLevel;winLevel=()=>%d;clearAll();render()" % lv)
        time.sleep(0.3)
        take(ui)
        ui.ev("sfxLast={}")
        ui.solve(wait=0.4)
        ui.check("正解の段階 %d: 読み出し行は段階 %d のまま、音は段階 3 の声（低いマリンバ）" % (lv, lv), [ui.ev("hitLv"), take(ui)], [lv, WIN[3]])
        ui.ev("winLevel=__wl")
    ui.open({"ci": 0, "cleared": 120, "hintStock": 50})
    ui.ev("go('home');start('daily')")
    ui.ev(FAKE)
    ui.ev(PLACE)
    p = Pointer(ui, "mouse")
    press_chip(ui, p, free_op(ui))
    p.release()
    ui.ev("clearAll();render()")
    time.sleep(0.2)
    take(ui)
    ui.ev("window.__wl=winLevel;winLevel=()=>1;sfxLast={}")
    ui.solve(wait=0.4)
    ui.check("本編の中のデイリー: 正解の音も段階 3", take(ui), WIN[3])
    ui.ev("winLevel=__wl")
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
    dev_panel(ui)
    ui.check_no_errors("JS エラー 0")


def dev_sound(ui, js):
    """声を記録して返す（sfxPlay を直接呼ぶ。設定・間あけを見ない）"""
    take(ui)
    ui.ev(js)
    return take(ui)


def dev_panel(ui):
    """開発者パネルの効果音の節（11.11 で常設）"""
    ui.open({"ci": 0, "cleared": 0, "dev": True})
    ui.ev("go('home');start('free');devPanelShow(true)")
    ui.ev(FAKE)
    ui.ev("sfxCtx=new AudioContext()")
    rows = ui.ev("[...document.querySelectorAll('#dv-sfxrows > .dv')].map(r=>[r.querySelector('span').textContent,"
                 "[...r.querySelectorAll('button[data-sfx]')].map(b=>b.textContent),r.querySelectorAll('button[data-sfxplay]').length,"
                 "[...r.querySelectorAll('button')].filter(b=>/段階/.test(b.textContent)).length])")
    ui.check("パネル: 効果音の節があり、題は「効果音」（撤去の文言なし）・8 つの場面の行",
             [ui.ev("document.querySelector('[data-sec=\"sfx\"]').lastChild.textContent.trim()"), len(rows)], ["効果音", 8])
    ui.check("パネル: 場面ごとの案の数（最後は「なし」）・鳴らすボタンは 1 つ・段階のボタンは無い",
             [[len(r[1]), r[1][-1], r[2], r[3]] for r in rows], [[COUNTS[k], "なし", 1, 0] for k in SCENES])
    ui.check("パネル: 既定の案の名前（今の音）",
             [r[0] for r in rows],
             ["%s：%s（既定）" % (lbl, DEFAULTS[k][1]) for k, lbl in zip(SCENES, ["つまむ", "枠に吸着", "置く", "外す", "差し替える", "正解（いつも段階 3）", "ヒントを開く", "押せない記号"])])
    ui.check("パネル: 既定の案に輪・音量 40%・今の案の 1 行",
             [ui.ev("[...document.querySelectorAll('#dv-sfxrows button[data-sfx]')].filter(b=>b.style.outline).map(b=>b.dataset.sfx+b.dataset.i)"),
              ui.ev("$('dv-sfxVol').value"), ui.ev("$('dv-sfxVol-v').textContent"), ui.ev("$('dv-sfxline').value")],
             [["%s%d" % (k, DEFAULTS[k][0]) for k in SCENES], "40", "40%",
              "sfxVol:40 sfxPick:4 sfxHover:1 sfxDrop:3 sfxRemove:3 sfxSwap:4 sfxWin:4 sfxHint:1 sfxDeny:2"])
    btn = "document.querySelector('#dv-sfxrows button[data-sfx=\"%s\"][data-i=\"%d\"]').click()"
    play = "document.querySelector('#dv-sfxrows button[data-sfxplay=\"%s\"]').click()"
    snd = dev_sound(ui, btn % ("remove", 0))
    time.sleep(0.3)                        # 保存は 150ms 後
    ui.check("パネル: 案のボタンを押すと、その案を鳴らして選ぶ（外す A 下がるスッ）・保存される",
             [snd, ui.ev("G.devVars.sfxRemove"), ui.ev("JSON.parse(localStorage.getItem('make10.progress.v4')).devVars.sfxRemove")],
             [REMOVE_A, 0, 0])
    ui.check("パネル: 選んだ案が、場面で鳴る（sfx('remove')）", dev_sound(ui, "sfxLast={};sfx('remove')"), REMOVE_A)
    ui.check("パネル: 正解は鳴らすボタン 1 つで、段階 3 の声（深い一音を選ぶ）",
             [dev_sound(ui, btn % ("win", 9)), dev_sound(ui, play % "win"), dev_sound(ui, "sfxLast={};sfx('win')")], [WIN_DEEP, WIN_DEEP, WIN_DEEP])
    # 置くと同じ
    ui.ev(btn % ("drop", 0))
    ui.check("差し替える「置くと同じ」: 「置く」が A なら A の声", dev_sound(ui, btn % ("swap", 3))[:1], [DROP_A])
    ui.ev(btn % ("drop", 1))
    ui.check("差し替える「置くと同じ」: 「置く」を B に変えるとついてくる（場面でも鳴らすボタンでも）",
             [dev_sound(ui, "sfxLast={};sfx('swap')")[:1], dev_sound(ui, play % "swap")[:1], ui.ev("G.devVars.sfxSwap")], [[DROP_B], [DROP_B], 3])
    ui.ev(btn % ("drop", 4))
    ui.check("差し替える「置くと同じ」: 「置く」が「なし」なら鳴らない",
             [dev_sound(ui, "sfxLast={};sfx('swap')"), ui.ev("sfxLast={};sfx('swap')")], [[], False])
    # なし
    ui.ev("__au.nodes=0")
    for k in ("pick", "hint", "deny"):
        ui.ev(btn % (k, COUNTS[k] - 1))
    ui.check("「なし」を選んだ場面は、声（ノード）を作らない（つまむ・ヒント・押せない記号）",
             [ui.ev("sfxLast={};[sfx('pick'),sfx('hint'),sfx('deny')]"), ui.ev("__au.nodes"), take(ui)], [[False, False, False], 0, []])
    # 音量
    ui.ev("$('dv-sfxVol').value=0;$('dv-sfxVol').dispatchEvent(new Event('input'))")
    ui.ev(btn % ("hint", 1))
    ui.check("音量 0% なら鳴らない・1 行に出る",
             [dev_sound(ui, "sfxLast={};sfx('hint')"), ui.ev("$('dv-sfxVol-v').textContent"), ui.ev("$('dv-sfxline').value.startsWith('sfxVol:0 ')")], [[], "0%", True])
    ui.ev("$('dv-sfxVol').value=80;$('dv-sfxVol').dispatchEvent(new Event('input'))")
    ui.check("音量 80% で鳴る", dev_sound(ui, "sfxLast={};sfx('hint')"), [["sine", 880]])
    # 読み直し
    time.sleep(0.3)
    saved = ui.ev("JSON.parse(localStorage.getItem('make10.progress.v4'))")
    ui.open(saved)
    ui.ev("go('home');start('free');devPanelShow(true)")
    ui.check("保存して読み直しても、選んだ案と音量は残る",
             ui.ev("['sfxVol','sfxPick','sfxDrop','sfxRemove','sfxSwap','sfxWin','sfxHint','sfxDeny'].map(k=>G.devVars[k])"),
             [80, 5, 4, 0, 3, 9, 1, 3])
    ui.ev(FAKE)
    ui.ev("sfxCtx=new AudioContext()")
    # 開発者でない人は既定の音
    ui.ev("G.dev=false")
    ui.check("開発者でない人は、保存に案があっても既定の音（外す なし・正解 低いマリンバ・押せない記号 低い 2 回）",
             [dev_sound(ui, "sfxLast={};sfx('remove')"), dev_sound(ui, "sfxLast={};sfx('win')"), dev_sound(ui, "sfxLast={};sfx('deny')")],
             [[], WIN[3], EXPECT["deny"]])
    ui.ev("G.dev=true")
    # 既定値に戻す
    ui.ev("$('dv-reset').click()")
    ui.check("既定値に戻すと、効果音も既定の案と音量 40% に戻る",
             [ui.ev("['sfxVol','sfxPick','sfxHover','sfxDrop','sfxRemove','sfxSwap','sfxWin','sfxHint','sfxDeny'].map(k=>G.devVars[k])"),
              ui.ev("$('dv-sfxline').value")],
             [[40, 4, 1, 3, 3, 4, 4, 1, 2], "sfxVol:40 sfxPick:4 sfxHover:1 sfxDrop:3 sfxRemove:3 sfxSwap:4 sfxWin:4 sfxHint:1 sfxDeny:2"])
    ui.ev("devPanelShow(false)")
    # 古い保存データ: 効果音のキーが無い（11.6〜11.10）・範囲の外・数でない
    for label, dv in (("効果音のキーが無い（11.6〜11.10）", {"dur": 300, "tenScale": 2.8}),
                      ("範囲の外・数でない", {"dur": 300, "sfxVol": "x", "sfxDeny": 99, "sfxWin": -3, "sfxPick": None})):
        ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": dv})
        ui.ev("go('home');start('free')")
        ui.ev(FAKE)
        ui.ev("sfxCtx=new AudioContext()")
        got = [dev_sound(ui, "sfxLast={};sfx('%s')" % k) for k in ("deny", "win", "pick")]
        if label.startswith("効果音のキーが無い"):
            ui.check("古い保存データ（%s）: 既定の音で鳴る" % label, got, [EXPECT["deny"], WIN[3], WOOD])
        else:
            ui.check("古い保存データ（%s）: 壊れず、数でない値は既定（音量 40・つまむ 短い木の粒）、範囲の外の番号は端の案（押せない記号 99 → なし・正解 -3 → 最初の案）" % label,
                     [got, ui.ev("[G.devVars.sfxVol,G.devVars.sfxPick]"), ui.ev("devPanelShow(true),$('dv-sfxrows').children.length")],
                     [[[], WIN_A, WOOD], [40, 4], 8])
            ui.ev("devPanelShow(false)")
