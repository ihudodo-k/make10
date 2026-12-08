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
- 全体の調整（11.12。高さ・明るさ・長さ・低音の厚み）: 11.11 の値（音量 40%・高さ 1・長さ 1・低音の厚み 0）なら 11.11 と声が 1 つも変わらない（FP_1111）・
  高さ 0.5 倍で半分・明るさの low-pass は全体で 1 つ・長さの倍率・低音の厚み・古い保存データ・開発者でないと既定（tune()）
- 既定はユーザーが決めた値（11.13。LINE0・DEFAULT_DV）。正解の音（win）には 4 本を掛けない（どの値でも声の高さ・長さ・数・つなぐ先が同じ。音量だけ効く）
- 開発者パネルの効果音の節（11.11 で常設）: 場面ごとの案のボタンと「なし」・鳴らす・音量・今の案の 1 行・既定値に戻す。
  差し替えるの「置くと同じ」は、そのとき「置く」で選んでいる案を鳴らす（「置く」を変えるとついてくる）。
  開発者でない人は、保存に案があっても既定の音。古い保存データ（効果音のキーが無い・範囲の外・数でない）でも壊れない
- 全部消す（11.23・D1.21。clear_checks()）: #clear を押して式が実際に空になったときだけ鳴る・空のとき・タップ配置で選んでいるだけのときは鳴らない・
  「なし」・設定オフで声を作らない。パネルの行（案 5 つと「なし」）・鳴らすボタン・1 行の書き出し・古い保存データ（sfxClear が無い）
Web のデイリーは verify_daily.py のケース sfx が、同じ道具で見る（設定の行は Web の設定）。
"""
import hashlib
import json
import time

from uiharness.cases.origin_zone import PLACE, Pointer, center
from uiharness.cases.touch_cancel import touch_off, touch_on

NAME = "効果音"

# 作った声を記録するだけの AudioContext
FAKE = r"""(()=>{window.__au={made:0,nodes:0,voices:[],log:[],filters:[],ctx:null,lim:0,limNext:0,limNode:null,limGain:null};
window.__FakeAC=class{constructor(){__au.made++;__au.ctx=this;this.state='running';this.currentTime=0;this.sampleRate=8000;this.destination={dest:1}}
  _p(n){return {value:0,setValueAtTime(v,t){__au.log.push([n,'set',v,t])},linearRampToValueAtTime(v,t){__au.log.push([n,'lin',v,t])},exponentialRampToValueAtTime(v,t){__au.log.push([n,'exp',v,t])}}}
  createGain(){if(__au.limNext){__au.limNext=0;const g={gain:{value:0},to:null,connect:d=>{g.to=d.dest?'out':'?'}};__au.limGain=g;return g}
    __au.nodes++;const g={gain:this._p('gain'),connect:d=>__au.log.push(['to',d.dest?'out':d.lp?'lp':d.lim?'lim':'?'])};return g}
  createDynamicsCompressor(){__au.lim++;__au.limNext=1;const p=()=>({value:0});
    const k={lim:1,threshold:p(),knee:p(),ratio:p(),attack:p(),release:p(),to:null,connect(d){k.to=d}};__au.limNode=k;return k}
  createOscillator(){__au.nodes++;const o={type:'sine',connect(){},start:t=>__au.log.push(['start',t]),stop:t=>__au.log.push(['stop',t])};
    o.frequency={setValueAtTime:(v,t)=>{__au.voices.push([o.type,v]);__au.log.push(['osc',o.type,v,t])},exponentialRampToValueAtTime:(v,t)=>__au.log.push(['glide',v,t])};return o}
  createBuffer(c,n){return {getChannelData:()=>new Float32Array(n)}}
  createBufferSource(){__au.nodes++;return {buffer:null,connect(){},start:t=>__au.log.push(['start',t]),stop:t=>__au.log.push(['stop',t])}}
  createBiquadFilter(){__au.nodes++;const f={type:'',Q:{value:0},lp:0,hz:[],connect:d=>{if(d.dest){f.lp=1;f.out=1}if(d.lim){f.lp=1;f.lim=1}},
    disconnect:()=>{f.out=0;f.lim=0}};__au.filters.push(f);
    f.frequency={set value(v){__au.voices.push(['noise',f.type,v]);__au.log.push(['nf',f.type,v])},setValueAtTime:(v,t)=>f.hz.push(v)};return f}
  resume(){this.state='running';return Promise.resolve()}
  suspend(){this.state='suspended';return Promise.resolve()}};
window.AudioContext=__FakeAC;try{delete window.webkitAudioContext}catch(e){}
window.__sfxCalls=[];window.__sfxRes=[];if(typeof sfx==='function'){const o=sfx;sfx=function(k,l){__sfxCalls.push(k);const r=o(k,l);__sfxRes.push([k,r]);return r}}return true})()"""
# 11.11（d85ba4e）のページで、既定の値のまま DUMP を取った記録の SHA-256（本編・Web とも同じ。43 の案・504 件）。
# 11.12 の全体の調整（高さ・明るさ・長さ・低音の厚み）が既定なら、声の高さ・長さ・大きさ・つなぐ先が 1 つも変わらないことをこれで見る
FP_1111 = "87c67d63dd8e12640a28c88df167a1816d5d4bd81b519a61acd934d152dd26c4"
# 全部の場面の全部の案を sfxPlay で鳴らし、作った声の記録（高さ・終わりの高さ・大きさ・時刻・つなぐ先）を場面と案ごとに返す（11.12）
DUMP = r"""(()=>{const r={};for(const [k,n] of Object.entries(%s)){for(let i=0;i<n;i++){__au.log=[];sfxPlay(k,i);r[k+i]=__au.log}}__au.log=[];return r})()"""
# 期待: 決めた音の声の並び（11.13 でユーザーが決めた既定。高さ 0.82 倍を掛け、低音の厚み 100% で sine / triangle の声のすぐ後に 1 オクターブ下を重ねる）
P = 0.82                                             # 既定の高さ（JS と同じく 元の Hz × 0.82。1 オクターブ下は 元の Hz / 2 × 0.82）
WOOD = [["noise", "bandpass", 3200 * P]]             # 短い木の粒（つまむ。吸着の案 B も同じ声）
EXPECT = {"pick": WOOD, "hover": [], "drop": [["noise", "bandpass", 1500 * P]], "remove": [["noise", "lowpass", 1200 * P]],
          "swap": [["noise", "bandpass", 1500 * P]],                                   # 差し替える = 置くと同じ（乾いたクリック）
          "hint": [["sine", 880 * P], ["sine", 440 * P]], "deny": [["sine", 180 * P], ["sine", 90 * P], ["sine", 180 * P], ["sine", 90 * P]]}
WIN = {1: [["sine", 261.63], ["sine", 1046.5]], 2: [["sine", 261.63], ["sine", 329.63]],
       3: [["sine", 261.63], ["sine", 329.63], ["sine", 392], ["sine", 523.25]]}   # 低いマリンバ
SCENES = ["pick", "hover", "drop", "remove", "swap", "win", "hint", "deny"]
SOUNDING = sorted(SCENES)          # 鳴らす関数を呼ぶ場面（11.11 から外す・差し替えるも呼ぶ。既定は「なし」）
# 開発者パネルで選べる案の数（「なし」を含む。11.5 追補の案と、11.11 で足したつまむの「短い木の粒」・差し替えるの「置くと同じ」）
COUNTS = {"pick": 6, "hover": 4, "drop": 5, "remove": 4, "swap": 5, "win": 11, "hint": 4, "deny": 4}
# 既定の案の番号（並びの中の位置）と名前（11.13。番号がこの名前の案を指すことは、パネルの行の名前で見る）
DEFAULTS = {"pick": (4, "短い木の粒"), "hover": (3, "なし"), "drop": (3, "乾いたクリック"), "remove": (1, "息のような音"),
            "swap": (3, "置くと同じ"), "win": (4, "低いマリンバ"), "hint": (1, "柔らかい高い音"), "deny": (2, "低い 2 回"),
            "clear": (2, "木の粒が 3 つ下がる")}
# 開発者パネルの行（11.23 から 9 つ。全部消すは #clear を押したときに鳴る。scenes() の 8 つの場面と FP_1111 の記録には入れない）
PANEL = SCENES + ["clear"]
PCOUNTS = dict(COUNTS, clear=6)
PANEL_LABEL = ["つまむ", "枠に吸着", "置く", "外す", "差し替える", "正解（いつも段階 3）", "ヒントを開く", "押せない記号", "全部消す"]
# 全部消すの声（11.23。ゲームの表は読まない）: C 木の粒が 3 つ下がる（既定。高さ 0.82 倍）・A 短く下がるスッ（全体の調整なし）
CLEAR_C = [["noise", "bandpass", 3000 * P], ["noise", "bandpass", 2300 * P], ["noise", "bandpass", 1700 * P]]
CLEAR_A = [["sine", 700]]
# 今の案の 1 行の既定（11.13 でユーザーが決めた。開発者パネルの書き出しの 1 行のまま）
# 11.23: 全部消す（sfxClear）を足した。既定は C 木の粒が 3 つ下がる（2）
LINE0 = ("sfxVol:300 sfxPitch:0.82 sfxBright:20000 sfxLen:0.95 sfxSub:100 "
         "sfxPick:4 sfxHover:3 sfxDrop:3 sfxRemove:1 sfxSwap:3 sfxWin:4 sfxHint:1 sfxDeny:2 sfxClear:2")
DEFAULT_DV = {k: (float(v) if "." in v else int(v)) for k, v in (x.split(":") for x in LINE0.split())}
# 11.11 の音の値（音量 40%・全体の調整なし）。これを入れると 11.11 と同じ記録（FP_1111）になる
NEUTRAL = "sfxVol:40,sfxPitch:1,sfxBright:20000,sfxLen:1,sfxSub:0"
# ほかの案の声の頭（11.5 追補の案。ゲームの表は読まない）
DROP_A = ["sine", 240]                     # 置く A 木を置くコトッ
DROP_B = ["sine", 1320]                    # 置く B ガラスの軽い音
REMOVE_A = [["sine", 620]]                 # 外す A 下がるスッ
WIN_A = [["sine", 523.25], ["sine", 659.25], ["sine", 783.99], ["sine", 1046.5]]   # 正解 A マリンバ風の和音（段階 3）
WIN_DEEP = [["sine", 110], ["sine", 164.81], ["sine", 220], ["sine", 440]]   # 正解 J 深い一音（段階 3）


def clear_checks(ui, where):
    """全部消す（#clear）の効果音（11.23・D1.21。本編・Web 共通）。開発者でない人（DEV_DEFAULT）の音で見る。
    置いた記号があって式が実際に空になったときだけ鳴る・空のときは鳴らない（タップ配置で記号を選んでいるだけのときも）・
    タップ配置でも同じ・「なし」で鳴らない・設定オフで声を作らない。#clear は本物のマウスで押す"""
    ui.ev(FAKE)
    ui.ev("sfxCtx=new AudioContext()")
    ui.ev(PLACE)
    p = Pointer(ui, "mouse")

    def press():
        x, y = center(ui, "#clear")
        ui.ev("sfxLast={};__sfxCalls.length=0;__au.nodes=0")
        take(ui)
        p.press(x, y)
        p.release()
        time.sleep(0.15)
        return [take(ui), ui.ev("__toks()"), "clear" in ui.ev("__sfxCalls")]

    def place():
        ui.ev("__place('8+842')")
        time.sleep(0.3)

    place()
    ui.check("%s全部消す: 置いた記号があるとき #clear を押すと、式が空になり、既定の音（C 木の粒が 3 つ下がる）が鳴る" % where,
             press(), [CLEAR_C, "nnnn", True])
    ui.check("%s全部消す: 何も置いていないとき（数字だけ）に押しても鳴らない（鳴らす関数も呼ばない）" % where, press(), [[], "nnnn", False])
    # タップ配置: 記号を選んでいるだけでは鳴らない・置いた記号があれば鳴る
    ui.ev("tapMode=true;held=null")
    x, y = center(ui, "#tray .chip[data-op='%s']" % free_op(ui))
    p.press(x, y)
    p.release()
    time.sleep(0.1)
    held = ui.ev("held!==null")
    ui.check("%s全部消す（タップ配置）: 記号を選んでいるだけ（式は数字だけ）なら鳴らず、選んだ記号は放す" % where,
             [held] + press() + [ui.ev("held")], [True, [], "nnnn", False, None])
    place()
    ui.check("%s全部消す（タップ配置）: 置いた記号があれば鳴る" % where, press(), [CLEAR_C, "nnnn", True])
    ui.ev("tapMode=false;held=null")
    # 「なし」
    ui.ev("window.__sc=DEV_DEFAULT.sfxClear;DEV_DEFAULT.sfxClear=%d" % (PCOUNTS["clear"] - 1))
    place()
    got = press()
    ui.check("%s全部消す: 案が「なし」なら、式は空になるが声（ノード）を作らない" % where, [got, ui.ev("__au.nodes")], [[[], "nnnn", True], 0])
    ui.ev("DEV_DEFAULT.sfxClear=__sc")
    # 設定オフ
    ui.ev("G.sfx=false")
    place()
    got = press()
    ui.check("%s全部消す: 設定の効果音がオフなら、式は空になるが声（ノード）を作らない" % where, [got, ui.ev("__au.nodes")], [[[], "nnnn", True], 0])
    ui.ev("G.sfx=true")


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
    100ms を過ぎて別の枠に来たら、吸着は鳴る。マウスとタッチ。
    11.13 から吸着の既定は「なし」なので、この確かめの間だけ既定（DEV_DEFAULT）の吸着を案 B 短い木の粒にする"""
    ui.ev(PLACE)
    ui.ev("DEV_DEFAULT.sfxHover=1")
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
    ui.ev("DEV_DEFAULT.sfxHover=%d" % DEFAULTS["hover"][0])


def common(ui, solve, hint, where, toggle, fresh):
    """本編とデイリーで同じ確かめ。toggle() は設定の効果音を切り替える。fresh() はまだ解いていない問題にする（正解の音をもう一度起こすため）"""
    ui.check("%s触る前: AudioContext はまだ作らない・鳴らそうとしても何もしない（エラーにしない）" % where,
             [ui.ev(FAKE), ui.ev("typeof sfxCtx!=='undefined'&&sfxCtx===null"), ui.ev("typeof sfx==='function'&&sfx('pick')"), ui.ev("__au.made")],
             [True, True, False, 0])
    ui.check("%s既定の値（DEV_DEFAULT）は、ユーザーが決めた 1 行のとおり（11.13）" % where,
             ui.ev("Object.fromEntries(Object.entries(DEV_DEFAULT).filter(([k])=>k.startsWith('sfx')))"), DEFAULT_DV)
    quiet(ui, where)                         # 正解の前に（デイリーは解くと盤が止まる）
    ui.ev("__sfxCalls.length=0")
    got = scenes(ui, solve, hint)
    ui.check("%s最初に触れたときに AudioContext を 1 つだけ作り、出口のリミッターも 1 つだけ作る（11.30。場面をいくつ鳴らしても 1 つ）" % where,
             [ui.ev("__au.made"), ui.ev("__au.lim")], [1, 1])
    want = dict(EXPECT, win=WIN[3])
    for k in SCENES:
        ui.check("%sオン: %s で、既定の音の声が作られる（吸着は既定で「なし」・正解は元の高さ・ほかは高さ 0.82 倍と 1 オクターブ下）" % (where, k), got[k], want[k])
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
    ui.check("%s吸着は、続けて鳴らない（70ms あける。50ms 後は鳴らず 80ms 後は鳴る。吸着を案 B にして）。ほかの場面は 25ms（10ms 後は鳴らず 30ms 後は鳴る）" % where,
             ui.ev("(()=>{DEV_DEFAULT.sfxHover=1;const n=performance.now(),r=[];sfxLast={};r.push(sfx('hover'),sfx('hover'));"
                   "sfxLast={hover:n-50};r.push(sfx('hover'));sfxLast={hover:n-80};r.push(sfx('hover'));"
                   "sfxLast={drop:n-10};r.push(sfx('drop'));sfxLast={drop:n-30};r.push(sfx('drop'));DEV_DEFAULT.sfxHover=%d;return r})()" % DEFAULTS["hover"][0]),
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
    ui.check("設定: 「効果音」の行は振動のすぐ後（次は正解の演出。11.14）・オンの見た目",
             [ui.ev("[...$('settings').querySelectorAll('.toggle')].map(b=>b.id).slice(0,5)"), ui.ev("$('t-sfx').textContent"),
              ui.ev("$('t-sfx').classList.contains('on')")], [["t-easy", "t-vib", "t-sfx", "t-sfxvol", "t-fx"], "効果音", True])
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
    # 全部消す（11.23）
    ui.open({"ci": 0, "cleared": 0})
    ui.ev("go('home');start('free')")
    clear_checks(ui, "")
    ui.check_no_errors("全部消すの音で JS エラー 0")
    dev_panel(ui)
    tune(ui)
    ui.open({"ci": 0, "cleared": 0})
    ui.ev("go('home');start('free')")
    vol_checks(ui, "")
    vol_ui(ui, "", main_page)
    ui.check_no_errors("JS エラー 0")


def main_page(ui, store=None, lang="ja"):
    """本編: 保存を入れて開き、設定を開く。保存は (保存の値, その中の音量) を返す関数も持つ"""
    ui.open(store if store is not None else {"ci": 0, "cleared": 0}, lang=lang)
    ui.ev("go('settings')")
    time.sleep(0.25)


MAIN_IO = {"saved": "JSON.parse(localStorage.getItem('make10.progress.v4')).sfxVol", "vol": "G.sfxVol",
           "store": lambda v: {"ci": 3, "cleared": 3, "sfxVol": v}, "store_old": lambda: {"ci": 3, "cleared": 3}, "kept": "G.ci", "kept_want": 3,
           "reset": True, "rows": ["t-easy", "t-vib", "t-sfx", "t-sfxvol", "t-fx", "t-tap", "t-hconf"], "root": "settings"}


def vol_ui(ui, where, page, io=MAIN_IO):
    """設定の音量の行（11.30・D1.26。本編・Web 共通）。page(ui, store, lang) で、保存を入れて開き、設定を出す"""
    page(ui)
    ui.ev(FAKE)
    root = io["root"]
    ui.check("%s設定の音量: 効果音の行のすぐ下に「音量」の行・0〜100%%（5 刻み）・既定 80%%・名前（aria-label）も「音量」" % where,
             [ui.ev("[...$('%s').querySelectorAll('.toggle:not(.langlist .toggle)')].map(b=>b.id)" % root)[:len(io["rows"])],
              ui.ev("$('t-sfxvol').textContent"), ui.ev("[$('sfxvol').min,$('sfxvol').max,$('sfxvol').step,$('sfxvol').value,$('sfxvol').disabled]"),
              ui.ev("$('sfxvol').getAttribute('aria-label')"), ui.ev(io["vol"])],
             [io["rows"], "音量", ["0", "100", "5", "80", False], "音量", 80])
    ui.check("%s設定の音量: 見た目はスイッチの行と同じ（行の高さ・字の大きさと太さ・左右の空き）・スライダーは指で押せる高さ（32px）・行の中に収まる" % where,
             ui.ev("(()=>{const r=$('t-sfxvol'),s=$('t-sfx'),a=getComputedStyle(r),b=getComputedStyle(s),i=$('sfxvol').getBoundingClientRect(),"
                   "rb=r.getBoundingClientRect(),l=r.firstElementChild.getBoundingClientRect();"
                   "return [Math.round(rb.height)===Math.round(s.getBoundingClientRect().height),a.fontSize===b.fontSize,a.fontWeight===b.fontWeight,"
                   "a.paddingLeft===b.paddingLeft,a.paddingRight===b.paddingRight,Math.round(i.height),i.right<=rb.right-13,l.right<i.left]})()"),
             [True, True, True, True, True, 32, True, True])
    p = Pointer(ui, "mouse")

    def thumb_x(v):
        return ui.ev("(()=>{const b=$('sfxvol').getBoundingClientRect();return b.left+8+(b.width-16)*%s/100})()" % v)
    y = center(ui, "#sfxvol")[1]
    # マウスで動かす: 動かしている間は鳴らさず、離したら置く音を 1 回
    ui.ev("__sfxCalls.length=0")
    p.press(thumb_x(80), y)
    p.move(thumb_x(40), y, 5)
    during = ui.ev("__sfxCalls.filter(k=>k==='drop').length")
    p.release()
    ui.check("%s設定の音量: マウスで 80%% → 40%% へ動かす・動かしている間は鳴らさず、離したら置く音を 1 回だけ鳴らす・保存される" % where,
             [during, ui.ev("__sfxCalls.filter(k=>k==='drop').length"), ui.ev("$('sfxvol').value"), ui.ev(io["vol"]), ui.ev(io["saved"])],
             [0, 1, "40", 40, 40])
    # 指で縦にスワイプ: 値が変わらない
    touch_on(ui)
    try:
        t = Pointer(ui, "touch")
        ui.ev("__sfxCalls.length=0")
        t.press(thumb_x(20), y)
        t.move(thumb_x(20) + 3, y + 90, 6)
        t.release()
        ui.check("%s設定の音量: 指でスライダーの上から縦にスワイプしても、値は変わらない（11.9 と同じ）" % where, ui.ev("$('sfxvol').value"), "40")
        ui.ev("__sfxCalls.length=0")
        t.press(thumb_x(40), y)
        t.move(thumb_x(60), y + 2, 6)
        during = ui.ev("__sfxCalls.filter(k=>k==='drop').length")
        t.release()
        ui.check("%s設定の音量: 指で横に動かすと、押した所から動いたぶんだけ変わり（40%% → 60%%）、離したら 1 回鳴る" % where,
                 [during, ui.ev("$('sfxvol').value"), ui.ev("__sfxCalls.filter(k=>k==='drop').length")], [0, "60", 1])
        ui.ev("__sfxCalls.length=0")
        t.press(thumb_x(10), y)
        t.release()
        ui.check("%s設定の音量: 指で押して離すだけなら値は変わらず（押した所へ飛ばない）、今の大きさで 1 回鳴る" % where,
                 [ui.ev("$('sfxvol').value"), ui.ev("__sfxCalls.filter(k=>k==='drop').length")], ["60", 1])
    finally:
        touch_off(ui)
    # 0% なら鳴らない
    ui.ev("$('sfxvol').value=0;$('sfxvol').dispatchEvent(new Event('input',{bubbles:true}))")
    ui.ev("__au.nodes=0;__sfxCalls.length=0;__sfxRes.length=0;$('sfxvol').dispatchEvent(new Event('change',{bubbles:true}))")
    ui.check("%s設定の音量: 0%% にすると、離したときの音も含めて鳴らない（声を作らない）・効果音のスイッチはオンのまま" % where,
             [ui.ev(io["vol"]), ui.ev("__sfxRes"), ui.ev("__au.nodes"), ui.ev("$('t-sfx').classList.contains('on')")],
             [0, [["drop", False]], 0, True])
    ui.ev("$('sfxvol').value=60;$('sfxvol').dispatchEvent(new Event('input',{bubbles:true}));$('sfxvol').dispatchEvent(new Event('change',{bubbles:true}))")
    # 効果音をオフにすると、薄くして動かせない
    ui.ev("$('t-sfx').click()")
    time.sleep(0.2)
    ui.ev("__sfxCalls.length=0")
    p.press(thumb_x(60), y)
    p.move(thumb_x(10), y, 4)
    p.release()
    ui.check("%s設定の音量: 効果音をオフにすると、スライダーは動かせず（disabled）薄い・マウスで動かしても値は変わらず鳴らない" % where,
             [ui.ev("$('sfxvol').disabled"), ui.ev("+getComputedStyle($('sfxvol')).opacity<1"), ui.ev("$('sfxvol').value"),
              ui.ev("__sfxCalls.filter(k=>k==='drop').length")], [True, True, "60", 0])
    ui.ev("$('t-sfx').click()")
    time.sleep(0.2)
    ui.check("%s設定の音量: オンに戻すと動かせる" % where, ui.ev("$('sfxvol').disabled"), False)
    if io["reset"]:
        ui.ev("$('reset').click()")
        ui.ev("$('reset').click()")
        time.sleep(0.4)
        ui.check("%s設定の音量: 進捗をリセットしても変わらない（60%%）" % where, [ui.ev(io["vol"]), ui.ev(io["saved"])], [60, 60])
    # 古い保存データ・壊れた値
    page(ui, io["store_old"]())
    ui.check("%s設定の音量: 古い保存データ（音量のキーが無い）は 80%%" % where, [ui.ev(io["vol"]), ui.ev("$('sfxvol').value")], [80, "80"])
    for bad in ("x", 150, -5, None, True):
        page(ui, io["store"](bad))
        ui.check("%s設定の音量: 壊れた値（%s）は、その項目だけ 80%%（ほかの項目は読む）" % (where, json.dumps(bad)),
                 [ui.ev(io["vol"]), ui.ev(io["kept"])], [80, io["kept_want"]])
    page(ui, io["store"](35))
    ui.check("%s設定の音量: 保存に 35 があれば 35%%" % where, [ui.ev(io["vol"]), ui.ev("$('sfxvol').value")], [35, "35"])
    # 6 つの言語・320×568 で行が収まる
    ui.c.metrics(320, 568)
    try:
        for lg, word in (("ja", "音量"), ("en", "Volume"), ("es", "Volumen"), ("pt-BR", "Volume"), ("de", "Lautstärke"), ("fr", "Volume")):
            page(ui, None, lg)
            ui.check("%s設定の音量（%s・320×568）: 名前は「%s」で 1 行・スライダーと重ならず、行の中に収まる" % (where, lg, word),
                     ui.ev("(()=>{const r=$('t-sfxvol').getBoundingClientRect(),l=$('t-sfxvol').firstElementChild,lb=l.getBoundingClientRect(),"
                           "i=$('sfxvol').getBoundingClientRect();return [l.textContent,l.getClientRects().length,lb.right<=i.left-8,"
                           "i.right<=r.right,r.right<=innerWidth,i.width>=100]})()"),
                     [word, 1, True, True, True, True])
    finally:
        ui.c.metrics(*((430, 900) if ui.viewport == "normal" else (360, 690)))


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
    ui.check("パネル: 効果音の節があり、題は「効果音」（撤去の文言なし）・9 つの場面の行（11.23 で全部消すを足した）",
             [ui.ev("document.querySelector('[data-sec=\"sfx\"]').lastChild.textContent.trim()"), len(rows)], ["効果音", 9])
    ui.check("パネル: 場面ごとの案の数（最後は「なし」）・鳴らすボタンは 1 つ・段階のボタンは無い",
             [[len(r[1]), r[1][-1], r[2], r[3]] for r in rows], [[PCOUNTS[k], "なし", 1, 0] for k in PANEL])
    ui.check("パネル: 既定の案の名前（今の音）",
             [r[0] for r in rows],
             ["%s：%s（既定）" % (lbl, DEFAULTS[k][1]) for k, lbl in zip(PANEL, PANEL_LABEL)])
    ui.check("パネル: 既定の案に輪・音量 100%・今の案の 1 行（ユーザーが決めた 1 行のまま）",
             [ui.ev("[...document.querySelectorAll('#dv-sfxrows button[data-sfx]')].filter(b=>b.style.outline).map(b=>b.dataset.sfx+b.dataset.i)"),
              ui.ev("$('dv-sfxVol').value"), ui.ev("$('dv-sfxVol-v').textContent"), ui.ev("$('dv-sfxline').value")],
             [["%s%d" % (k, DEFAULTS[k][0]) for k in PANEL], "300", "300%",
              LINE0])
    ui.check("パネル: 全体の音量のスライダーは 0〜300%（5 刻み。11.30 で 200・11.31 で 300）",
             ui.ev("[$('dv-sfxVol').min,$('dv-sfxVol').max,$('dv-sfxVol').step]"), ["0", "300", "5"])
    ui.ev("$('dv-sfxVol').value=300;$('dv-sfxVol').dispatchEvent(new Event('input'))")
    ui.check("パネル: 全体の音量を 300% にすると devVars に入り、表示に出る", [ui.ev("G.devVars.sfxVol"), ui.ev("$('dv-sfxVol-v').textContent")], [300, "300%"])
    # ここからは案の選び方を見るので、全体の調整を 11.11 の値（高さ 1・長さ 1・低音の厚み 0）にしておく
    ui.ev("G.devVars={...DEV_DEFAULT,...(G.devVars||{}),sfxPitch:1,sfxLen:1,sfxSub:0}")
    btn = "document.querySelector('#dv-sfxrows button[data-sfx=\"%s\"][data-i=\"%d\"]').click()"
    play = "document.querySelector('#dv-sfxrows button[data-sfxplay=\"%s\"]').click()"
    snd = dev_sound(ui, btn % ("remove", 0))
    time.sleep(0.3)                        # 保存は 150ms 後
    ui.check("パネル: 案のボタンを押すと、その案を鳴らして選ぶ（外す A 下がるスッ）・保存される",
             [snd, ui.ev("G.devVars.sfxRemove"), ui.ev("JSON.parse(localStorage.getItem('make10.progress.v4')).devVars.sfxRemove")],
             [REMOVE_A, 0, 0])
    ui.check("パネル: 選んだ案が、場面で鳴る（sfx('remove')）", dev_sound(ui, "sfxLast={};sfx('remove')"), REMOVE_A)
    # 全部消す（11.23）: 案のボタンで鳴らして選ぶ・鳴らすボタン・場面（sfx('clear')）
    snd = dev_sound(ui, btn % ("clear", 0))
    ui.check("パネル: 全部消すの案のボタン（A 短く下がるスッ）で、その案を鳴らして選ぶ・鳴らすボタンと場面でも同じ声",
             [snd, ui.ev("G.devVars.sfxClear"), dev_sound(ui, play % "clear"), dev_sound(ui, "sfxLast={};sfx('clear')")],
             [CLEAR_A, 0, CLEAR_A, CLEAR_A])
    ui.check("パネル: 全部消すは 1 行の書き出しの最後（sfxClear:0）", ui.ev("$('dv-sfxline').value.endsWith(' sfxDeny:2 sfxClear:0')"), True)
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
    for k in ("pick", "hint", "deny", "clear"):
        ui.ev(btn % (k, PCOUNTS[k] - 1))
    ui.check("「なし」を選んだ場面は、声（ノード）を作らない（つまむ・ヒント・押せない記号・全部消す）",
             [ui.ev("sfxLast={};[sfx('pick'),sfx('hint'),sfx('deny'),sfx('clear')]"), ui.ev("__au.nodes"), take(ui)], [[False, False, False, False], 0, []])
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
    ui.check("開発者でない人は、保存に案があっても既定の音（外す 息のような音・正解 低いマリンバ・押せない記号 低い 2 回）",
             [dev_sound(ui, "sfxLast={};sfx('remove')"), dev_sound(ui, "sfxLast={};sfx('win')"), dev_sound(ui, "sfxLast={};sfx('deny')")],
             [EXPECT["remove"], WIN[3], EXPECT["deny"]])
    ui.ev("G.dev=true")
    # 既定値に戻す
    ui.ev("$('dv-reset').click()")
    ui.check("既定値に戻すと、効果音も既定の案と音量 300% に戻る",
             [ui.ev("['sfxVol','sfxPick','sfxHover','sfxDrop','sfxRemove','sfxSwap','sfxWin','sfxHint','sfxDeny','sfxClear'].map(k=>G.devVars[k])"),
              ui.ev("$('dv-sfxline').value")],
             [[300, 4, 3, 3, 1, 3, 4, 1, 2, 2], LINE0])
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
            ui.check("古い保存データ（%s。全部消すの sfxClear も無い。11.22 まで）: 壊れず、全部消すは既定の案（C）で鳴る" % label,
                     [ui.ev("G.devVars.sfxClear"), dev_sound(ui, "sfxLast={};sfx('clear')")], [2, CLEAR_C])
        else:
            ui.check("古い保存データ（%s）: 壊れず、数でない値は既定（音量 300・つまむ 短い木の粒）、範囲の外の番号は端の案（押せない記号 99 → なし・正解 -3 → 最初の案）" % label,
                     [got, ui.ev("[G.devVars.sfxVol,G.devVars.sfxPick]"), ui.ev("devPanelShow(true),$('dv-sfxrows').children.length")],
                     [[[], WIN_A, WOOD], [300, 4], 9])
            ui.ev("devPanelShow(false)")


def fp(dump):
    return hashlib.sha256(json.dumps(dump, sort_keys=True).encode()).hexdigest()


def dump(ui):
    return ui.ev(DUMP % json.dumps(COUNTS))


def scaled(a, b, k):
    """b が a の高さ（osc・glide・nf）だけを k 倍にしたものか。正解の案（win…）は 4 本が効かないので、1 つも変わらないこと（11.13）"""
    if a.keys() != b.keys():
        return False
    for key in a:
        if len(a[key]) != len(b[key]):
            return False
        if key.startswith("win"):
            if a[key] != b[key]:
                return False
            continue
        for x, y in zip(a[key], b[key]):
            i = {"osc": 2, "glide": 1, "nf": 2}.get(x[0])
            if i is None:
                if x != y:
                    return False
            elif abs(y[i] - x[i] * k) > 1e-6 or x[:i] + x[i + 1:] != y[:i] + y[i + 1:]:
                return False
    return True


def gscaled(a, b, k):
    """b が a の大きさ（立ち上がりの頂点）だけを k 倍にしたものか（高さ・時刻・声の数・つなぐ先は同じ）"""
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if x[:2] == ["gain", "lin"]:
            if abs(y[2] - x[2] * k) > 1e-9 or x[3] != y[3]:
                return False
        elif x != y:
            return False
    return True


def lim_out(v):
    """つなぐ先のリミッター（lim）を出口（out）と読み替える（大きさだけを比べるため）"""
    return [["to", "out"] if e == ["to", "lim"] else e for e in v]


def vol_checks(ui, where):
    """音量（11.30・D1.26。本編・Web 共通）。実際の大きさ = 全体の基準（DEV_DEFAULT.sfxVol。0〜300%。11.31 から）× 設定の音量（G.sfxVol。0〜100%）。
    100% 以下は 11.29 と同じ声（大きさ・つなぐ先）・100% を超えるときだけリミッター（全体で 1 つ）を通す。開発者でない人（DEV_DEFAULT）で見る"""
    ui.ev(FAKE)
    ui.ev("sfxCtx=new AudioContext();window.__gd=G.dev;window.__gv=G.sfxVol;G.dev=false;window.__dd={...DEV_DEFAULT}")
    ui.check("%s音量: 全体の基準の既定は 300%%（11.32 の続き。11.30〜11.32 は 150）・上限 300%%（11.31）・設定の音量の既定は 80%%" % where,
             ui.ev("[DEV_DEFAULT.sfxVol,SFX_VOL_MAX,SFX_USER_VOL]"), [300, 300, 80])
    ui.ev("Object.assign(DEV_DEFAULT,{%s})" % NEUTRAL)

    def at(base, user):
        ui.ev("DEV_DEFAULT.sfxVol=%s;G.sfxVol=%s" % (json.dumps(base), json.dumps(user)))
        return dump(ui)
    tos = lambda d: sorted({e[1] for v in d.values() for e in v if e[0] == "to"})   # noqa: E731
    b40 = at(40, 100)
    ui.check("%s音量: 基準 40%%・設定 100%%（合わせて 40%%）は 11.11 と同じ記録・リミッターを作らない" % where,
             [fp(b40), ui.ev("__au.lim")], [FP_1111, 0])
    d100 = at(100, 100)
    ui.check("%s音量: 合わせて 100%% までは、11.29 と同じ声（大きさは 40%% の 2.5 倍・つなぐ先は出口に直接）・リミッターを作らない" % where,
             [[k for k in b40 if not gscaled(b40[k], d100[k], 2.5)], tos(d100), ui.ev("__au.lim")], [[], ["out"], 0])
    ui.check("%s音量: 基準 125%% × 設定 80%% = 100%% は、基準 100%% × 設定 100%% と 1 つも変わらない（リミッターを通さない）" % where,
             [fp(at(125, 80)) == fp(d100), fp(at(200, 50)) == fp(d100), ui.ev("__au.lim")], [True, True, 0])
    d120 = at(150, 80)
    ui.check("%s音量: 基準 150%% × 設定 80%% = 120%%（11.30〜11.32 の既定）は、40%% の 3 倍の大きさで、どの声もリミッターへつなぐ・リミッターは 1 つ" % where,
             [[k for k in b40 if not gscaled(b40[k], lim_out(d120[k]), 3)], tos(d120), ui.ev("__au.lim")], [[], ["lim"], 1])
    d200 = at(200, 100)
    ui.check("%s音量: 基準 200%% × 設定 100%% は 40%% の 5 倍・同じリミッターを使い回す（作るのは 1 つだけ）" % where,
             [[k for k in b40 if not gscaled(b40[k], lim_out(d200[k]), 5)], ui.ev("__au.lim")], [[], 1])
    ui.check("%s音量: リミッターは しきい値 -6dB・ratio 20・knee 0・attack 1ms・release 100ms で、後ろの GainNode（1/1.4825）から出口へ" % where,
             ui.ev("[...['threshold','ratio','knee','attack','release'].map(n=>__au.limNode[n].value),__au.limNode.to===__au.limGain,"
                   "Math.round(__au.limGain.gain.value*1e6)/1e6,__au.limGain.to]"),
             [-6, 20, 0, 0.001, 0.1, True, round(1 / 1.4825, 6), "out"])
    d300 = at(300, 100)
    ui.check("%s音量: 基準 300%% × 設定 100%% は 40%% の 7.5 倍・リミッターは 1 つのまま（11.31）" % where,
             [[k for k in b40 if not gscaled(b40[k], lim_out(d300[k]), 7.5)], ui.ev("__au.lim")], [[], 1])
    ui.check("%s音量: 範囲の外は端・数でない値は既定（基準 400 → 300%%・設定 150 や \"x\" → 80%%）" % where,
             [fp(at(400, 100)) == fp(d300), fp(at(150, 150)) == fp(d120), fp(at(150, "x")) == fp(d120)], [True, True, True])
    at(150, 0)
    ui.ev("__au.nodes=0")
    ui.check("%s音量: 設定 0%% なら鳴らない（声を作らない）。基準 0%% も同じ" % where,
             [ui.ev("sfxLast={};[sfx('drop'),sfx('win'),sfxPlay('hint')]"), ui.ev("__au.nodes"),
              ui.ev("DEV_DEFAULT.sfxVol=0;G.sfxVol=100;sfxLast={};[sfx('drop'),__au.nodes]")], [[False, False, False], 0, [False, 0]])
    ui.ev("Object.assign(DEV_DEFAULT,__dd);G.dev=__gd;G.sfxVol=__gv")
    peaks_300(ui, where)


# 本物の Web Audio（OfflineAudioContext）で、基準 300%・設定 100% の出口の最大振幅を測る（11.31）。
# リミッターは時刻 0 に作り、声は 0.5 秒（作ったばかりのリミッターが落ち着いた後）に鳴らす。
# 音の素のノイズ（sfxNoise）は前の AudioContext（ケースの差し替え）で作ったものを使わないよう、測る間だけ空にする。
# 「全部」は 8 つの場面を同時に鳴らしたもの（1 つの声はリミッターが無くても 1 を超えないので、リミッターが効いていることはこれで見る）
PEAK_JS = r"""(()=>{window.__pk=null;(async()=>{
  const keys=['pick','drop','remove','swap','win','hint','deny','clear'],out={};
  const dd={...DEV_DEFAULT},gd=G.dev,gv=G.sfxVol,sc=sfxCtx,so=[sfxOut,sfxOutCtx,sfxOutTo,sfxLim,sfxLimCtx,sfxNoise];
  DEV_DEFAULT.sfxVol=300;G.dev=false;G.sfxVol=100;
  try{
    for(const k of [...keys,'all']){
      const ctx=new OfflineAudioContext(1,88200,44100);
      Object.defineProperty(ctx,'state',{get:()=>'running'});Object.defineProperty(ctx,'currentTime',{get:()=>0.5});
      sfxCtx=ctx;sfxOut=null;sfxOutTo=null;sfxLim=null;sfxNoise=null;sfxLimiter();
      const ok=k==='all'?keys.map(x=>sfxPlay(x)).every(Boolean):sfxPlay(k);
      const d=(await ctx.startRendering()).getChannelData(0);let p=0;for(let i=0;i<d.length;i++){const a=Math.abs(d[i]);if(a>p)p=a}
      out[k]=[ok,Math.round(p*1000)/1000];
    }
  }catch(e){out.err=String(e)}
  Object.assign(DEV_DEFAULT,dd);G.dev=gd;G.sfxVol=gv;sfxCtx=sc;[sfxOut,sfxOutCtx,sfxOutTo,sfxLim,sfxLimCtx,sfxNoise]=so;window.__pk=out})();return 1})()"""


def peaks_300(ui, where):
    ui.ev(PEAK_JS)
    for _ in range(100):
        time.sleep(0.1)
        pk = ui.ev("window.__pk")
        if pk:
            break
    ui.check("%s音量（本物の音で測る）: 基準 300%%・設定 100%% で、8 つの場面と 8 つを同時に鳴らしたときのどれも、出口の最大振幅は 1 以下（リミッターの後。11.31）" % where,
             [bool(pk) and "err" not in pk, {k: v for k, v in (pk or {}).items() if not (isinstance(v, list) and v[0] and v[1] <= 1)}], [True, {}])
    # リミッターがあると、押せない記号 0.538（いつも同じ）・8 つ同時は 0.55〜0.60（ノイズで変わる。30 回）。
    # リミッターを通さないと、押せない記号 0.829・8 つ同時は 0.93〜1.31（30 回）なので、0.6 と 0.7 で分かれる
    ui.check("%s音量（本物の音で測る）: 300%% のいちばん大きい場面（押せない記号）は 0.6 以下・8 つ同時でも 0.7 以下（リミッターが頭を抑えている）・音は出ている（0.3 より大きい）" % where,
             [0.3 < ((pk or {}).get("deny") or [0, 0])[1] <= 0.6, 0.3 < ((pk or {}).get("all") or [0, 0])[1] <= 0.7], [True, True])


def ends(v):
    """消え終わる時刻（gain の exp の行き先）"""
    return [e[3] for e in v if e[0] == "gain" and e[1] == "exp"]


def osc(v):
    return [(e[1], round(e[2], 3)) for e in v if e[0] == "osc"]


def default_fp(ui, where):
    """開発者でない人の既定（DEV_DEFAULT）で、全部の案を鳴らす（本編・Web 共通）。
    11.11 の値（NEUTRAL）を DEV_DEFAULT に一時だけ入れると 11.11 と同じ記録・既定（11.13）では正解の音が元のまま・ほかの場面には 4 本が効く。
    (11.11 の値の記録, 既定の記録) を返す"""
    ui.ev(FAKE)
    ui.ev("sfxCtx=new AudioContext();window.__gd=G.dev;window.__gv=G.sfxVol;G.dev=false;G.sfxVol=100")
    dd = dump(ui)
    nf = ui.ev("__au.filters.filter(f=>f.out).length")
    ui.ev("window.__dd={...DEV_DEFAULT};Object.assign(DEV_DEFAULT,{%s})" % NEUTRAL)
    base = dump(ui)
    ui.ev("Object.assign(DEV_DEFAULT,__dd);G.dev=__gd;G.sfxVol=__gv")
    ui.check("%s11.11 の値（音量 40%%・高さ 1・長さ 1・低音の厚み 0）: 43 の案すべてで、声の高さ・終わりの高さ・大きさ・時刻・つなぐ先が 11.11 と 1 つも変わらない（記録の SHA-256 が一致）・フィルターも作らない" % where,
             [fp(base), sum(len(v) for v in base.values()), ui.ev("__au.filters.filter(f=>f.out).length")], [FP_1111, 504, 0])
    ui.check("%s既定（11.13。基準は 11.30 から 150%%・11.32 の続きから 300%%）: 正解の 11 の案は、元の高さ・長さ・声の数のまま、音量だけ 40%% → 300%%（大きさ 7.5 倍）で、100%% を超えるのでリミッターへつなぐ" % where,
             [[k for k in base if k.startswith("win") and not gscaled(base[k], lim_out(dd[k]), 7.5)],
              sorted({e[1] for k in dd if k.startswith("win") for e in dd[k] if e[0] == "to"})], [[], ["lim"]])
    ui.check("%s既定（11.13）: 正解でない場面には 4 本が効く（ヒント B・押せない記号 低い 2 回: 高さ 0.82 倍と 1 オクターブ下・長さ 0.95 倍でヒント B は 0.122 秒で消える・明るさはフィルターなし）" % where,
             [osc(dd["hint1"]), osc(dd["deny2"]), [round(x, 6) for x in ends(dd["hint1"])], nf],
             [[("sine", round(880 * P, 3)), ("sine", round(440 * P, 3))], [("sine", round(180 * P, 3)), ("sine", round(90 * P, 3))] * 2, [0.122, 0.122], 0])
    return base, dd


def tune(ui):
    """全体の調整（11.12）。開発者で、値を devVars に入れて sfxPlay を直接呼ぶ。正解の音には効かない（11.13）"""
    ui.open({"ci": 0, "cleared": 0, "dev": True, "sfxVol": 100})
    ui.ev("go('home');start('free')")
    base, dflt = default_fp(ui, "")
    setv = lambda js: ui.ev("G.devVars={...DEV_DEFAULT,...(G.devVars||{}),%s}" % js)      # noqa: E731
    setv(NEUTRAL)
    ui.check("開発者が 11.11 の値を入れると、11.11 と同じ記録", fp(dump(ui)), FP_1111)
    # 高さ
    setv("sfxPitch:.5")
    half = dump(ui)
    ui.check("高さ 0.5 倍: 正解でない案は、声の高さ・終わりの高さ・noise のフィルターの周波数がちょうど半分で、ほかは変わらない・正解の案は 1 つも変わらない", scaled(base, half, .5), True)
    setv("sfxPitch:1.5")
    ui.check("高さ 1.5 倍: 正解でない案は 1.5 倍・正解の案は変わらない", scaled(base, dump(ui), 1.5), True)
    setv("sfxPitch:1")
    # 明るさ
    ui.ev("__au.filters=[]")
    setv("sfxBright:1000")
    d1 = dump(ui)
    setv("sfxBright:2500")
    ui.ev("sfxPlay('hint',1)")
    outs = ui.ev("__au.filters.filter(f=>f.out).map(f=>[f.type,f.hz.length,f.hz[0],f.hz[f.hz.length-1]])")
    ui.check("明るさ 1000Hz → 2500Hz: 出口の low-pass は全体で 1 つだけ作られ（正解でない案を 33 回鳴らしても。正解では周波数を入れない）、周波数が動く",
             outs, [["lowpass", 33, 1000, 2500]])
    to = lambda win: sorted({e[1] for k, v in d1.items() if k.startswith("win") == win for e in v if e[0] == "to"})   # noqa: E731
    ui.check("明るさがいちばん上でないとき: 正解でない声はみな low-pass へつなぐ・正解の声は出口に直接つなぐ・高さと長さは変わらない",
             [to(False), to(True), scaled(base, {k: [e if e[0] != "to" else ["to", "out"] for e in v] for k, v in d1.items()}, 1)],
             [["lp"], ["out"], True])
    setv("sfxBright:20000")
    ui.ev("__au.log=[];sfxPlay('hint',1)")
    ui.check("明るさをいちばん上に戻すと、フィルターを通さず出口に直接つなぐ（新しいフィルターも作らない）",
             [ui.ev("__au.log.filter(e=>e[0]==='to')"), ui.ev("__au.filters.filter(f=>f.out).length")], [[["to", "out"]], 1])
    # 長さ
    setv("sfxLen:2")
    d2 = dump(ui)
    stops = lambda v: [e[1] for e in v if e[0] == "stop"]                         # noqa: E731
    ui.check("長さ 2 倍: 消える時刻が 鳴り始め ＋ 立ち上がり ＋ 2 × d（ヒント B 柔らかい高い音: 0.005 ＋ 0.003 ＋ 0.24）・止めるのは 0.02 秒後",
             [[round(x, 6) for x in ends(d2["hint1"])], [round(x, 6) for x in stops(d2["hint1"])]], [[0.248], [0.268]])
    ui.check("長さ 2 倍: 正解でない場面の声は、どれも既定より長く消える・正解の案は 1 つも変わらない（低いマリンバは 0.21 ＋ 0.003 ＋ 0.4 秒のまま）",
             [all(e2 > e1 for k in base if not k.startswith("win") for e1, e2 in zip(ends(base[k]), ends(d2[k]))),
              [k for k in base if k.startswith("win") and d2[k] != base[k]], round(max(ends(d2["win4"])) - 0.005, 6)],
             [True, [], 0.613])
    setv("sfxLen:.5")
    ui.check("長さ 0.5 倍: ヒント B は 0.005 ＋ 0.003 ＋ 0.06", [round(x, 6) for x in ends(dump(ui)["hint1"])], [0.068])
    setv("sfxLen:1")
    # 低音の厚み
    setv("sfxSub:50")
    d3 = dump(ui)
    peaks = lambda v: [round(e[2], 6) for e in v if e[0] == "gain" and e[1] == "lin"]   # noqa: E731
    ui.check("低音の厚み 50%: ヒント C 2 音上がるの 2 つの声のそれぞれに、1 オクターブ下の同じ形の声を半分の大きさで重ねる",
             [osc(d3["hint2"]), peaks(d3["hint2"])],
             [[("sine", 660), ("sine", 330), ("sine", 880), ("sine", 440)], [0.04, 0.02, 0.04, 0.02]])
    ui.check("低音の厚み 50%: noise の声には重ねない（置く 乾いたクリック・吸着 短い木の粒）・triangle には重ねる（押せない記号 A）・正解には重ねない（低いマリンバ）",
             [d3["drop3"] == base["drop3"], d3["hover1"] == base["hover1"], [o[0] for o in osc(d3["deny0"])], d3["win4"] == base["win4"]],
             [True, True, ["triangle", "triangle"], True])
    setv("sfxSub:0")
    ui.check("低音の厚み 0 に戻すと、声は増えない（11.11 と同じ記録）", fp(dump(ui)), FP_1111)
    # 正解の音には 4 本とも効かない（まとめて動かしても）。音量だけは効く
    for js in ("sfxPitch:.5,sfxBright:400,sfxLen:2,sfxSub:100", "sfxPitch:1.5,sfxBright:1000,sfxLen:.5,sfxSub:100",
               "sfxPitch:.82,sfxBright:20000,sfxLen:.95,sfxSub:100"):
        setv(js)
        d = dump(ui)
        ui.check("4 本をまとめて動かす（%s）: 正解の 11 の案は声の高さ・長さ・数・つなぐ先が 1 つも変わらない・正解でない案は変わる" % js,
                 [[k for k in base if k.startswith("win") and d[k] != base[k]], any(d[k] != base[k] for k in base if not k.startswith("win"))], [[], True])
    setv(NEUTRAL)
    setv("sfxVol:100")
    ui.check("音量だけは正解の音にも効く（40% → 100% で、11 の案とも大きさだけ 2.5 倍）",
             (lambda d: [k for k in base if k.startswith("win") and not gscaled(base[k], d[k], 2.5)])(dump(ui)), [])
    setv(NEUTRAL)
    # 試聴ボタンも 4 本を通る（正解の鳴らすボタンは通らない）
    setv("sfxPitch:.5")
    ui.ev("devPanelShow(true)")
    ui.ev("__au.voices=[];document.querySelector('#dv-sfxrows button[data-sfxplay=\"deny\"]').click()")
    ui.check("パネルの鳴らすボタンも高さを通る（押せない記号 低い 2 回 180Hz → 90Hz）", ui.ev("__au.voices"), [["sine", 90], ["sine", 90]])
    ui.ev("__au.voices=[];document.querySelector('#dv-sfxrows button[data-sfx=\"hint\"][data-i=\"1\"]').click()")
    ui.check("パネルの案のボタンも高さを通る（ヒント 880Hz → 440Hz）", ui.ev("__au.voices"), [["sine", 440]])
    ui.ev("__au.voices=[];document.querySelector('#dv-sfxrows button[data-sfxplay=\"win\"]').click()")
    ui.check("パネルの正解の鳴らすボタンは高さを通らない（低いマリンバのまま）", ui.ev("__au.voices"), WIN[3])
    # パネルの 4 本
    ui.ev("$('dv-reset').click()")
    ui.check("パネル: 4 本のスライダーと既定の表示（高さ 0.82 倍・明るさ フィルターなし・長さ 0.95 倍・低音の厚み 100%）",
             ui.ev("['sfxPitch','sfxBright','sfxLen','sfxSub'].map(k=>[$('dv-'+k).value,$('dv-'+k+'-v').textContent])"),
             [["0.82", "0.82倍"], ["1000", "フィルターなし（今と同じ）"], ["0.95", "0.95倍"], ["100", "100%"]])
    ui.check("パネル: 4 本の説明に「正解の音には効かない」",
             ui.ev("['sfxPitch','sfxBright','sfxLen','sfxSub'].map(k=>$('dv-'+k).previousElementSibling.querySelector('span').textContent.includes('正解の音には効かない'))"),
             [True] * 4)
    for k, v in (("sfxPitch", "0.7"), ("sfxLen", "1.5"), ("sfxSub", "30"), ("sfxBright", "0")):
        ui.ev("$('dv-%s').value=%s;$('dv-%s').dispatchEvent(new Event('input'))" % (k, v, k))
    time.sleep(0.3)
    ui.check("パネル: 動かすと devVars に入り（明るさはつまみの左端で 400Hz）、表示と 1 行に出て、保存される",
             [ui.ev("['sfxPitch','sfxBright','sfxLen','sfxSub'].map(k=>G.devVars[k])"), ui.ev("$('dv-sfxBright-v').textContent"),
              ui.ev("$('dv-sfxline').value.split(' ').slice(0,5).join(' ')"),
              ui.ev("(s=>[s.sfxPitch,s.sfxBright,s.sfxLen,s.sfxSub])(JSON.parse(localStorage.getItem('make10.progress.v4')).devVars)")],
             [[0.7, 400, 1.5, 30], "400Hz", "sfxVol:300 sfxPitch:0.7 sfxBright:400 sfxLen:1.5 sfxSub:30", [0.7, 400, 1.5, 30]])
    ui.ev("$('dv-sfxBright').value=500;$('dv-sfxBright').dispatchEvent(new Event('input'))")
    ui.check("パネル: 明るさのつまみは対数（真ん中で 400 × 50^0.5 ≒ 2828Hz）", ui.ev("G.devVars.sfxBright"), 2828)
    ui.ev("devPanelShow(false)")
    # 開発者でない人は既定
    ui.ev("G.dev=false")
    ui.ev("__au.filters=[]")
    ui.check("開発者でない人は、保存に 4 本の値があっても既定（既定の記録と同じ・フィルターなし）",
             [fp(dump(ui)) == fp(dflt), ui.ev("__au.filters.filter(f=>f.out).length")], [True, 0])
    # 古い保存データ
    for label, dv in (("4 本の値が無い（11.11）", {"dur": 300, "sfxVol": 40, "sfxWin": 4}),
                      ("4 本が数でない・範囲の外", {"dur": 300, "sfxPitch": "x", "sfxBright": None, "sfxLen": 99, "sfxSub": -5})):
        ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": dv, "sfxVol": 100})
        ui.ev("go('home');start('free')")
        ui.ev(FAKE)
        ui.ev("sfxCtx=new AudioContext()")
        d = dump(ui)
        if dv.get("sfxLen") is None:
            ui.check("古い保存データ（%s）: 4 本は既定として読む（ヒント B は高さ 0.82 倍と 1 オクターブ下・0.122 秒で消える）" % label,
                     [ui.ev("['sfxPitch','sfxBright','sfxLen','sfxSub'].map(k=>G.devVars[k])"), osc(d["hint1"]), [round(x, 6) for x in ends(d["hint1"])]],
                     [[0.82, 20000, 0.95, 100], [("sine", round(880 * P, 3)), ("sine", round(440 * P, 3))], [0.122, 0.122]])
        else:
            ui.check("古い保存データ（%s）: 壊れず、数でない値は既定・範囲の外は端（長さ 99 → 2 倍・低音の厚み -5 → 0）" % label,
                     [ui.ev("['sfxPitch','sfxBright','sfxLen','sfxSub'].map(k=>G.devVars[k])"), round(max(ends(d["hint1"])), 6), sum(len(v) for v in d.values())],
                     [[0.82, 20000, 99, -5], 0.248, 504])
    ui.check_no_errors("全体の調整: JS エラー 0")
