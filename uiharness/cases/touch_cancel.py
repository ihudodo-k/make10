# -*- coding: utf-8 -*-
"""タッチの取り消し（pointercancel）でドラッグを戻す（11.3。Web のデイリーは D1.7。GAME-SPEC 4-3）。

実機（Galaxy S23 Ultra・Chrome・11.2）で、8 8 4 ! 2 の ! を押したままにしていたら、指を離していないのに ! が動いた。
再現（Input.dispatchTouchEvent。タッチのエミュレーション）で分かったこと:
- 置いた ! のつまめる範囲（11.2 の facPick。見た目では隣の数字の上）から押すと、ネイティブの行き先は .num。.num は
  touch-action が body の manipulation のままなので、少し動かすとブラウザーが pointercancel を出した（座標は (0,0)）
- startDrag() は pointercancel にも onUp を付けていて、(0,0) を「式の外で離した」と読み、! を外していた
- ! の真上から押したとき・範囲を 0 にしたとき（11.1）は、取り消しが出なかった（.tok は touch-action:none）
直したこと:
- 式の行（.exprwrap）に touch-action:none。式の上から始まったタッチは、数字・枠・隙間からでも取り消されない
- pointercancel は onCancel()。置かない・外さない。つまむ前の状態に戻す（ゴースト・枠・lift を消す。手数は数えない）
- endDrag() が pointermove・pointerup・pointercancel の 3 つとも外す（10.x までは {once:true} の片方が残った）
ここで見ること（タッチは本物の CDP の合図。マウスではない）:
- 数字の上（つまめる範囲）から始めたタッチで pointercancel が出ない・動かして離せば今までどおり運べる・外せる
- ドラッグ中に取り消しが来たら、式も手数も変わらず、枠・ゴースト・lift・吸着が消える（置いた ! ・トレイの ! ・置いた + ・置いた ( ）
- ドラッグが終わると、document に onUp / onCancel / onMove が残らない
- タップ配置の動きは変わらない・式の行の外（ホームなど）の touch-action は変わらない
Web のデイリーは verify_daily.py のケース touch_cancel が、同じ道具で見る。
"""
import time

NAME = "タッチの取り消しでドラッグを戻す"

SETUP = "clearAll();put('!',3);T().filter(t=>t.t==='num').forEach((t,i)=>{t.v=[8,8,4,2][i]});render();moves=0;"
SETUP2 = SETUP + "put('+',2);put('lp',0);render();moves=0;"          # ( 8 8 + 4 ! 2
TOKS = "T().map(x=>x.t==='num'?x.v:x.t==='op'?x.v:x.t==='fac'?'!':x.t==='lp'?'(':')').join(' ')"
LOG = ("window.__pc=0;if(!window.__pcOn){window.__pcOn=1;"
       "document.addEventListener('pointercancel',()=>window.__pc++,true)}")
STATE = ("[%s,moves,!!drag,ghost.style.display,document.querySelectorAll('#expr .zone.live').length,"
         "document.querySelectorAll('#expr .lift').length,document.querySelectorAll('#expr .hot').length,!!dragBox]" % TOKS)
# document に残っているドラッグの合図（関数の名前で数える）
LISTENERS = ("(()=>{const L=getEventListeners(document),n=(t,f)=>(L[t]||[]).filter(x=>x.listener.name===f).length;"
             "return [n('pointermove','onMove'),n('pointerup','onUp'),n('pointercancel','onUp'),n('pointercancel','onCancel')]})()")


def touch_on(ui):
    ui.c.ws.call("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})


def touch_off(ui):
    ui.c.ws.call("Emulation.setTouchEmulationEnabled", {"enabled": False})


def touch(ui, typ, x=None, y=None):
    pts = [] if typ in ("touchEnd", "touchCancel") else [{"x": x, "y": y, "id": 1, "radiusX": 8, "radiusY": 8, "force": 1}]
    ui.c.ws.call("Input.dispatchTouchEvent", {"type": typ, "touchPoints": pts})


def listeners(ui):
    r = ui.c.ws.call("Runtime.evaluate", {"expression": LISTENERS, "returnByValue": True, "includeCommandLineAPI": True})
    return r["result"].get("value")


def fac_points(ui):
    """! の真上・4 の上（! の左の縁から 1.5px。つまめる範囲の中）・2 の上（右の縁から 1.5px）と、y"""
    f = ui.ev("(()=>{const b=document.querySelector('#expr .tok.fac').getBoundingClientRect();return [b.left,b.right,(b.top+b.bottom)/2]})()")
    return {"fac": (f[0] + f[1]) / 2, "on4": f[0] - 1.5, "on2": f[1] + 1.5}, f[2]


def slide(ui, x, y, dx, dy, n=7):
    for k in range(1, n + 1):
        touch(ui, "touchMove", x + dx * k / n, y + dy * k / n)
        time.sleep(0.04)


def check_all(ui, where=""):
    """本編とデイリーで同じ確かめ。盤は 8 8 4 ! 2"""
    ui.ev(LOG)
    # ── 数字の上（つまめる範囲）から始めて動かしても、取り消しが出ない ──
    for spot in ("on4", "on2"):
        ui.ev(SETUP)
        ui.ev("__pc=0")
        xs, y = fac_points(ui)
        x = xs[spot]
        ui.check("%s%s の上: 指の真下は記号ではない ―― 数字か、数字の左右の空き（式の行。normal の 2 の左）。つまめる範囲の中" % (where, spot[2]),
                 # 11.38・D1.29 から数字の字は .num の中の .ng（横の倍率で包む）。.ng は数字として数える
                 ui.ev("(e=>e.classList.contains('ng')&&e.parentElement.classList.contains('num')?'num':e.className)(document.elementFromPoint(%s,%s))" % (x, y)) in ("num", "expr"), True)
        touch(ui, "touchStart", x, y)
        time.sleep(0.05)
        slide(ui, x, y, 21, -14)
        time.sleep(0.2)
        held = [ui.ev("__pc"), ui.ev("drag&&drag.op"), ui.ev(TOKS)]
        touch(ui, "touchEnd")
        time.sleep(0.5)
        ui.check("%s%s の上から ! をつまんで動かす: pointercancel が出ず、指を離すまで ! を持っている（式はそのまま）" % (where, spot[2]),
                 held, [0, "!", "8 8 4 ! 2"])
    # ── ふつうに動かして離す: 運べる・外せる ──
    ui.ev(SETUP)
    xs, y = fac_points(ui)
    touch(ui, "touchStart", xs["on4"], y)
    time.sleep(0.05)
    slide(ui, xs["on4"], y, 4, -2, 3)
    time.sleep(0.45)                                   # 枠が開き終わるのを待つ
    z = ui.ev("(()=>{const z=document.querySelector('#expr .zone.live[data-p=\"5\"]');if(!z)return null;"
              "const b=z.getBoundingClientRect();return [(b.left+b.right)/2,(b.top+b.bottom)/2]})()")
    if z:
        slide(ui, xs["on4"] + 4, y - 2, z[0] - xs["on4"] - 4, z[1] - y + 2)
        time.sleep(0.2)
        touch(ui, "touchEnd")
        time.sleep(0.5)
    ui.check("%s4 の上から ! をつまみ、右端の枠へ運んで離す: ! が動き、手数 1（今までどおり）" % where,
             [z is not None, ui.ev(TOKS), ui.ev("moves"), ui.ev("__pc")], [True, "8 8 4 2 !", 1, 0])
    ui.ev(SETUP)
    xs, y = fac_points(ui)
    touch(ui, "touchStart", xs["on2"], y)
    time.sleep(0.05)
    slide(ui, xs["on2"], y, 0, -160, 10)
    time.sleep(0.2)
    touch(ui, "touchEnd")
    time.sleep(0.5)
    ui.check("%s2 の上から ! をつまみ、式の上の外へ出して離す: ! が外れる・手数は数えない（今までどおり）" % where,
             [ui.ev(TOKS), ui.ev("moves"), ui.ev("__pc")], ["8 8 4 2", 0, 0])
    lis = listeners(ui)
    ui.check("%sドラッグが終わると、document に onMove・onUp・onCancel が残らない" % where, lis, [0, 0, 0, 0])

    # ── ドラッグ中に取り消しが来たら、つまむ前に戻す ──
    cases = [("置いた ! （4 の上から）", SETUP, None), ("トレイの !", SETUP2, "#tray .chip[data-op='!']"),
             ("置いた +", SETUP2, "#expr .tok.op"), ("置いた (", SETUP2, "#expr .tok.lp")]
    for label, setup, sel in cases:
        ui.ev(setup)
        before = ui.ev(TOKS)
        if sel is None:
            xs, y = fac_points(ui)
            x = xs["on4"]
        else:
            x, y = ui.ev("(()=>{const b=document.querySelector(%r).getBoundingClientRect();return [(b.left+b.right)/2,(b.top+b.bottom)/2]})()" % sel)
        touch(ui, "touchStart", x, y)
        time.sleep(0.05)
        slide(ui, x, y, 20, -16)
        time.sleep(0.45)
        mid = [ui.ev("!!drag"), ui.ev("ghost.style.display"), ui.ev("document.querySelectorAll('#expr .zone.live').length") > 0]
        lis_mid = listeners(ui)
        touch(ui, "touchCancel")
        time.sleep(0.6)
        ui.check("%s%s: 取り消しの前はドラッグ中（ゴーストが出て枠が開く）・合図は 1 つずつ" % (where, label),
                 [mid, lis_mid], [[True, "block", True], [1, 1, 0, 1]])
        ui.check("%s%s: 取り消しが来たら、式も手数も変わらず、ドラッグ・ゴースト・枠・lift・吸着が消える" % (where, label),
                 ui.ev(STATE), [before, 0, False, "none", 0, 0, 0, False])
        ui.check("%s%s: 取り消しの後、document に合図が残らない" % (where, label), listeners(ui), [0, 0, 0, 0])

    # ── タップ配置は変わらない ──
    ui.ev("G.tap=true;tapMode=true;" + SETUP + "held='rp';render()")
    z = ui.ev("(()=>{const z=document.querySelector('#expr .zone.live[data-p=\"4\"]');if(!z)return null;"
              "const b=z.getBoundingClientRect();return [(b.left+b.right)/2,(b.top+b.bottom)/2]})()")
    if z:
        touch(ui, "touchStart", z[0], z[1]); time.sleep(0.05); touch(ui, "touchEnd"); time.sleep(0.4)
    after_place = [ui.ev(TOKS), ui.ev("held")]
    xs, y = fac_points(ui)
    touch(ui, "touchStart", xs["fac"], y); time.sleep(0.05); touch(ui, "touchEnd"); time.sleep(0.4)
    ui.check("%sタップ配置: ) を選んで枠をタップすると置き、置いた ! をタップすると外す（今までどおり）" % where,
             [z is not None, after_place, ui.ev(TOKS)], [True, ["8 8 4 ! ) 2", None], "8 8 4 ) 2"])
    ui.ev("G.tap=false;tapMode=false;held=null;" + SETUP)


def run(ui):
    ui.open({"ci": 0, "cleared": 0})
    ui.ev("go('home');start('free')")
    touch_on(ui)
    try:
        check_all(ui)
        ui.check("式の行は touch-action:none・ほか（body・遊び方・統計・設定）は今までどおり",
                 ui.ev("['#exprwrap','body','#help','#stats','#settings','#home'].map(s=>{const e=document.querySelector(s);return e?getComputedStyle(e).touchAction:null})"),
                 ["none", "manipulation", "auto", "auto", "auto", "auto"])
    finally:
        touch_off(ui)
    ui.check_no_errors("JS エラー 0")
