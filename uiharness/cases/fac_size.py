# -*- coding: utf-8 -*-
"""階乗の寸法と、置いた階乗のつまめる範囲（11.2。Web のデイリーは D1.6。GAME-SPEC 4-5・DESIGN.md 3-1）。

2026-12-01 に、開発者パネルの寸法のスライダー（11.1）で決めた値:
- compact（実機 Galaxy S23 Ultra の Chrome）: fac 17→18・facF 34→36・facHit 0→3
- normal（compact と同じだけ足した）: fac 19→20・facF 39→41・facHit 0→3
ほかの項目は変えていない。facHit（見た目は変えず、置いた ! をつまむ判定だけを左右に広げる）は、11.1 の開発者だけの仕掛けから、
全員に効く facPick()（本編と Web で同じ文）に移した。決め方は 11.1 と同じ:
- 演算子・括弧と重なる所は、指に近い中心の方（同じなら指の真下の方）
- 数字とは比べない（範囲の中なら !）
- タップ配置で記号を選んでいるときは、開いている枠を奪わない

ここで見ること（期待値はこのファイルに書いた数で、ゲームの TOKEN_METRICS を読まない）:
- 両方のモードで、! の箱・字・つまめる範囲が新しい値。! 以外の寸法は 11.1 と 1px も変わらない（MET・CSS 変数・箱の実物）
- 式の横の 1 列を 1px ごとに本物のマウスで押し、つまんだ記号が決め方どおり
- いちばん長い式（GAME-SPEC 4-5。((((5!)!)!)!)!+8!+3!+6!）で、式・枠・ヒントの箱がはみ出さない（360×640・390×844 も）
Web のデイリーで同じ判定になることは、verify_daily.py のケース fac_pick が、同じ道具で本編と並べて見る。
問題は制約の無い決まった 1 問で開く（2026-12-10。乱数のフリープレイの問題が ! を使えない問題だと、トレイから ! を運ぶ確かめが 10 回に 1 回ほど落ちていた）。
"""
import time

NAME = "階乗の寸法とつまめる範囲"

# 11.1 の値（! の 3 項目以外はこのまま）と、11.2 で変えた ! の 3 項目
OLD = {"normal": {"num": 32, "numMx": 2, "op": 30, "fac": 19, "par": 16, "h": 59, "facMl": -3, "facHit": 0,
                  "numF": 52, "opF": 32, "facF": 39, "parF": 42, "btn": 52, "ic": 28, "chipF": 38, "trayGap": 4, "trayPad": 9},
       "compact": {"num": 29, "numMx": 1, "op": 24, "fac": 17, "par": 12, "h": 50, "facMl": -3, "facHit": 0,
                   "numF": 44, "opF": 29, "facF": 34, "parF": 36, "btn": 44, "ic": 26, "chipF": 33, "trayGap": 4, "trayPad": 8}}
FAC = {"normal": {"fac": 20, "facF": 41, "facHit": 3}, "compact": {"fac": 18, "facF": 36, "facHit": 3}}
NEW = {m: {**OLD[m], **FAC[m]} for m in OLD}
VARS = {"num": "--numW", "numMx": "--numMx", "op": "--opW", "fac": "--facW", "facMl": "--facMl", "par": "--parW",
        "h": "--tokH", "numF": "--numF", "opF": "--opF", "facF": "--facF", "parF": "--parF", "btn": "--btnW",
        "ic": "--icW", "chipF": "--chipF", "trayGap": "--trayGap", "trayPad": "--trayPad"}
# 制約の無い問題（rc が N）を決まった 1 問で開く（11.47）。11.46 までは start('free') の乱数の問題で、! を使えない問題
# （トレイの ! が chip off）に当たると、トレイから ! を運ぶ確かめが 10 回に 1 回ほど落ちていた（ゲームは正しく断っていた）
OPEN_N = "MODE='free';loadPuzzle(ALL().find(p=>p.rc==='N'));go('play')"
FAC_ON = "!document.querySelector('#tray .chip[data-op=\"!\"]').classList.contains('off')"
MODE = "(matchMedia('(max-height:700px)').matches?'compact':'normal')"
SETUP = "clearAll();put('!',1);put('+',2);put('lp',3);render();"   # n ! + ( n n n
PLACE = r"""window.__place=function(s){clearAll();let i=0;
  for(const ch of s.replace(/\s+/g,'')){if(/[0-9]/.test(ch)){i++}else if(ch==='('){put('lp',i);i++}
    else if(ch===')'){put('rp',i);i++}else if(ch==='!'){put('!',i);i++}else{put(ch,i);i++}}
  render();return T().length};"""
LONGEST = "((((5!)!)!)!)!+8!+3!+6!"
# 実物の寸法: 箱の幅（縮小前）と字の大きさ
REAL = ("(()=>{const q=s=>document.querySelector(s),k=curExprScale,cs=e=>getComputedStyle(e);"
        "const w=(s,sc)=>{const e=q(s);return e?Math.round(e.getBoundingClientRect().width/(sc?k:1)*10)/10:null};"
        "const f=s=>{const e=q(s);return e?parseFloat(cs(e).fontSize):null};"
        "return {fac:w('#expr .tok.fac',1),facF:f('#expr .tok.fac'),num:w('#expr .num',1),numF:f('#expr .num'),"
        "op:w('#expr .tok.op',1),opF:f('#expr .tok.op'),par:w('#expr .tok.lp',1),parF:f('#expr .tok.lp'),"
        "h:Math.round(q('#expr .num').getBoundingClientRect().height/k*10)/10,chipF:f('#tray .chip')}})()")


def mouse(ui, typ, x, y):
    ui.c.ws.call("Input.dispatchMouseEvent",
                 {"type": typ, "x": x, "y": y, "button": "left",
                  "buttons": 1 if typ != "mouseReleased" else 0, "clickCount": 1})


def probe(ui, setup=SETUP, pad=12):
    """! の左 pad px から右 pad px までを 1px ごとに本物のマウスで押し、つまんだ記号を集める。
    返す: {"rows": [[x − ! の左端, 指の真下の記号, 真下の記号の中心, つまんだ記号], …], "fac": [左, 右], "hit": 広げる px（縮小込み）}
    指の真下は elementFromPoint（画面の当たり判定）で、ゲームの判定の関数は読まない。毎回、盤を組み直す"""
    ui.ev(setup)
    g = ui.ev("(()=>{const f=document.querySelector('#expr .tok.fac').getBoundingClientRect();"
              "return {l:f.left,r:f.right,y:(f.top+f.bottom)/2,hit:(MET.facHit||0)*curExprScale}})()")
    xs = [g["l"] - pad + 0.5 + i for i in range(int(g["r"] - g["l"]) + 2 * pad)]
    under = ui.ev("(%s).map(x=>{const e=document.elementFromPoint(x,%s),t=e&&e.closest('.tok');"
                  "if(!t)return [null,null];const b=t.getBoundingClientRect(),k=t.dataset.t;"
                  "const id=+t.dataset.id,tk=T().find(z=>z.id===id);"
                  "return [k==='op'?tk.v:k==='fac'?'!':k,(b.left+b.right)/2]})" % (xs, g["y"]))
    rows = []
    for x, (u, uc) in zip(xs, under):
        ui.ev(setup)
        mouse(ui, "mousePressed", x, g["y"])
        got = ui.ev("drag?drag.op:null")
        mouse(ui, "mouseReleased", x, g["y"])
        time.sleep(0.02)
        rows.append([round(x - g["l"], 1), u, uc, got])
    ui.ev(setup)
    return {"rows": rows, "fac": [g["l"], g["r"]], "hit": g["hit"]}


def expected(p):
    """決め方（11.1・11.2）から、つまむはずの記号を出す"""
    l, r, hit = p["fac"][0], p["fac"][1], p["hit"]
    fc = (l + r) / 2
    out = []
    for dx, u, uc, _ in p["rows"]:
        x = l + dx
        inside = l - hit <= x <= r + hit
        if u == "!":
            out.append("!")
        elif u is None:
            out.append("!" if inside else None)              # 数字（つまめない）とは比べない
        elif inside:
            out.append("!" if abs(x - fc) < abs(x - uc) else u)   # 演算子・括弧とは中心の近い方（同じなら真下）
        else:
            out.append(u)
    return out


def check_metrics(ui, mode, where=""):
    want = NEW[mode]
    got = ui.ev("Object.fromEntries(%s.map(k=>[k,MET[k]]))" % list(want))
    ui.check("%s%s: ! の箱・字・つまめる範囲が新しい値（fac %d・facF %d・facHit %d）" % (where, mode, want["fac"], want["facF"], want["facHit"]),
             {k: got.get(k) for k in FAC[mode]}, FAC[mode])
    ui.check("%s%s: ! 以外の寸法は 11.1 と 1px も変わらない（MET の 14 項目）" % (where, mode),
             {k: v for k, v in got.items() if k not in FAC[mode]}, {k: v for k, v in OLD[mode].items() if k not in FAC[mode]})
    css = ui.ev("(()=>{const cs=getComputedStyle(document.documentElement);return Object.fromEntries(Object.entries(%s).map(([k,v])=>[k,parseFloat(cs.getPropertyValue(v))]))})()" % VARS)
    ui.check("%s%s: CSS 変数も同じ（16 項目。! の 2 つだけが変わった）" % (where, mode), css, {k: want[k] for k in VARS})
    real = ui.ev(REAL)
    ui.check("%s%s: 箱と字の実物（! の箱 %d・字 %dpx、ほかは今のまま）" % (where, mode, want["fac"], want["facF"]), real,
             {"fac": want["fac"], "facF": want["facF"], "num": want["num"], "numF": want["numF"], "op": want["op"], "opF": want["opF"],
              "par": want["par"], "parF": want["parF"], "h": want["h"], "chipF": want["chipF"]})


def longest(ui, label):
    """いちばん長い式で、式・枠・ヒントの箱がはみ出さない"""
    ui.ev(PLACE)
    ui.check("%s: いちばん長い式は 23 トークン（! 8 つ）" % label, ui.ev("__place(%r)" % LONGEST), 23)
    time.sleep(0.6)                  # 縮小は --dur で動くので、動き終わってから測る
    st = ui.ev("(()=>{const w=$('exprwrap').getBoundingClientRect(),e=$('expr').getBoundingClientRect();"
               "return [Math.abs(curExprScale-scaleFor(tokensWidth()))<1e-4,e.left>=w.left-0.5,e.right<=w.right+0.5,curExprScale>=MIN_SCALE]})()")
    ui.check("%s: 縮小率は scaleFor(tokensWidth())・式は式エリアの中・下限 50%% より上" % label, st, [True, True, True, True])
    # 枠が開いたとき: いちばん長い式は、どの記号をつまんでも行き先が無い（枠が開かない）。8 つ目の ! を置く直前
    # （最後の ! が無い式に、トレイから ! を運んでいる所）が、枠を含めていちばん広い
    ui.ev("__place(%r)" % LONGEST[:-1])
    time.sleep(0.6)
    x, y = ui.ev("(()=>{const c=document.querySelector('#tray .chip[data-op=\"!\"]').getBoundingClientRect();return [(c.left+c.right)/2,(c.top+c.bottom)/2]})()")
    mouse(ui, "mousePressed", x, y)
    mouse(ui, "mouseMoved", x, y - 4)
    time.sleep(0.5)
    st = ui.ev("(()=>{const w=$('exprwrap').getBoundingClientRect(),e=$('expr').getBoundingClientRect(),z=zoneCalc;"
               "return [!!drag&&drag.op==='!'&&z.count>0,e.left>=w.left-0.5,e.right<=w.right+0.5,curExprScale>=MIN_SCALE]})()")
    mouse(ui, "mouseMoved", x, y)
    mouse(ui, "mouseReleased", x, y)
    time.sleep(0.5)
    ui.check("%s: 最後の ! を運んでいて枠が開いても、式は式エリアの中" % label, st, [True, True, True, True])
    ui.ev("hintSet(2)")
    time.sleep(0.2)
    hb = ui.ev("(()=>{const b=$('hintbox'),r=b.getBoundingClientRect();"
               "return [b.classList.contains('show'),r.left>=-0.5,r.right<=innerWidth+0.5,b.scrollWidth<=b.clientWidth+1]})()")
    ui.ev("hintSet(0)")
    ui.check("%s: ヒントの箱は画面の中で、横にはみ出さない" % label, hb, [True, True, True, True])


def run(ui):
    mode = "compact" if ui.viewport == "compact" else "normal"
    ui.open({"ci": 0, "cleared": 0})
    ui.ev(OPEN_N)
    ui.check("（前提）制約の無い問題で、トレイの ! が使える", ui.ev(FAC_ON), True)
    ui.ev(SETUP)
    check_metrics(ui, mode)
    ui.check("%s: TOKEN_METRICS の両方の組（17 項目ずつ）が、このファイルの値と同じ" % mode,
             ui.ev("[TOKEN_METRICS.normal,TOKEN_METRICS.compact]"), [NEW["normal"], NEW["compact"]])

    p = probe(ui)
    got = [r[3] for r in p["rows"]]
    ui.check("%s: 式の横の 1 列（! の左右 12px）を 1px ごとに押すと、決め方どおりにつまむ（範囲 %dpx）" % (mode, FAC[mode]["facHit"]),
             got, expected(p))
    plain = [r[1] for r in p["rows"]]
    ui.check("%s: 範囲は実際に広がっている（指の真下が ! の所より、! をつまむ所が %d 点以上多い）" % (mode, 2),
             got.count("!") - plain.count("!") >= 2, True)
    # タップ配置で ) を選んでいるとき、! のすぐ右（位置 2）の開いた枠は奪わない
    ui.ev("G.tap=true;tapMode=true;" + SETUP + "held='rp';render()")
    z = ui.ev("(()=>{const z=document.querySelector('#expr .zone.live[data-p=\"2\"]');if(!z)return null;"
              "const b=z.getBoundingClientRect();return [b.left+1,b.top+b.height/2]})()")
    ui.check("%s: タップ配置で ) を選ぶと、! のすぐ右の枠が開く" % mode, z is not None, True)
    if z:
        mouse(ui, "mousePressed", z[0], z[1])
        mouse(ui, "mouseReleased", z[0], z[1])
        time.sleep(0.4)
        ui.check("%s: その枠の左の縁（つまめる範囲の中）を押すと、枠に ) を置く（! に奪われない）" % mode,
                 [ui.ev("T().map(x=>x.t==='num'?'n':x.t==='op'?x.v:x.t==='fac'?'!':x.t==='lp'?'(':')').join(' ')"), ui.ev("held")],
                 ["n ! ) + ( n n n", None])
    ui.ev("G.tap=false;tapMode=false;held=null;" + SETUP)

    longest(ui, mode)
    # 360×640（compact）・390×844（normal）でも
    if ui.viewport == "compact":
        for (w, h, md) in ((360, 640, "compact"), (390, 844, "normal")):
            ui.c.metrics(w, h)
            try:
                ui.open({"ci": 0, "cleared": 0})
                ui.ev(OPEN_N)
                ui.check("%d×%d は %s" % (w, h, md), ui.ev(MODE), md)
                ui.ev(SETUP)
                check_metrics(ui, md, "%d×%d " % (w, h))
                longest(ui, "%d×%d" % (w, h))
            finally:
                ui.c.metrics(360, 690)
        ui.open({"ci": 0, "cleared": 0})
    ui.check_no_errors("JS エラー 0")
