# -*- coding: utf-8 -*-
"""寸法のスライダー（11.1。開発者パネル。値を決めるための一時的な仕掛けで、決まったら撤去する。GAME-SPEC 3-4・DESIGN.md 6-5）。

4.3 で撤去した SIZE-TRIAL を、今のコードに合わせて組み直した:
- 対象は TOKEN_METRICS の全項目（16）と、置いた階乗のつまめる範囲 facHit（既定 0）。今の画面のモードの組を動かす
- 値は devVars.sizeN / sizeC に保存し、**開発者（G.dev）のときだけ** TOKEN_METRICS の上に重ねる
ここで見ること:
- 開発者でないときは、保存値があっても効かない（MET・CSS 変数・箱の幅・つまむ判定）
- 古い保存データ（sizeN / sizeC が無い・壊れている）で壊れない。読み込みで保存を書き換えない
- スライダーで動かすと、MET・CSS 変数・箱の幅・保存・受け渡しの 2 行が変わり、式の縮小・枠の配置・外す判定（10.5）・
  ヒントの箱・正解の「10」と線が、新しい寸法で描き直される
- 「寸法を初期値に戻す」で TOKEN_METRICS と同じになる。枠・吸着の「既定値に戻す」は寸法を残す
- つまめる範囲が 0 のときは、開発者でないときと同じ動き（式の横の 1 列を 1px ごとに押して比べる）。
  広げたときは、広げた範囲で階乗をつまみ、数字とは比べず、演算子とは中心の近い方
操作は本物のマウス（CDP）で行う。
"""
import json
import time

NAME = "寸法のスライダー（開発者パネル）"

KEYS = ["num", "numMx", "op", "fac", "par", "h", "facMl", "numF", "opF", "facF", "parF", "btn", "ic",
        "chipF", "trayGap", "trayPad"]
VARS = {"num": "--numW", "numMx": "--numMx", "op": "--opW", "fac": "--facW", "facMl": "--facMl", "par": "--parW",
        "h": "--tokH", "numF": "--numF", "opF": "--opF", "facF": "--facF", "parF": "--parF", "btn": "--btnW",
        "ic": "--icW", "chipF": "--chipF", "trayGap": "--trayGap", "trayPad": "--trayPad"}
# 試しに入れる値（どれもスライダーの範囲の中で、TOKEN_METRICS のどちらのモードとも違う）
TRY = {"num": 36, "numMx": 3, "op": 34, "fac": 22, "par": 20, "h": 64, "facMl": -5, "numF": 48, "opF": 36,
       "facF": 42, "parF": 40, "btn": 48, "ic": 30, "chipF": 40, "trayGap": 6, "trayPad": 11}
SAVE_KEY = "make10.progress.v4"
MODE = "(matchMedia(COMPACT_MQ).matches?'compact':'normal')"
SLOT = "(matchMedia(COMPACT_MQ).matches?'sizeC':'sizeN')"
# 今の MET（16 項目）・CSS 変数（px を外した数）・TOKEN_METRICS の今のモードの組
STATE = ("(()=>{const ks=%s,vs=%s,cs=getComputedStyle(document.documentElement);"
         "return {met:Object.fromEntries(ks.map(k=>[k,MET[k]])),"
         "css:Object.fromEntries(ks.map(k=>[k,parseFloat(cs.getPropertyValue(vs[k]))])),"
         "tm:Object.fromEntries(ks.map(k=>[k,TOKEN_METRICS[%s][k]]))}})()" % (json.dumps(KEYS), json.dumps(VARS), MODE))
# 箱の実物の幅（数字・演算子・階乗・括弧・丸ボタン）
BOXES = ("(()=>{const w=s=>{const e=document.querySelector(s);return e?e.getBoundingClientRect().width/(s.startsWith('#expr')?curExprScale:1):null};"
         "return {num:w('#expr .num'),op:w('#expr .tok.op'),fac:w('#expr .tok.fac'),par:w('#expr .tok.lp'),btn:w('#hint')}})()")
SETUP = "clearAll();put('!',1);put('+',2);put('lp',3);render();"   # n ! + ( n n n


def mouse(ui, typ, x, y):
    ui.c.ws.call("Input.dispatchMouseEvent",
                 {"type": typ, "x": x, "y": y, "button": "left",
                  "buttons": 1 if typ != "mouseReleased" else 0, "clickCount": 1})


def slide(ui, k, v):
    """スライダーを動かす（input の合図。指で動かしたときと同じ処理が走る）"""
    ui.ev("(()=>{const e=$('dv-%s');e.value=%s;e.dispatchEvent(new Event('input',{bubbles:true}))})()" % (k, json.dumps(v)))
    time.sleep(0.05)


def saved(ui):
    time.sleep(0.3)          # save() は 150ms 待ってから書く
    return json.loads(ui.ev("localStorage.getItem(%s)" % json.dumps(SAVE_KEY)) or "{}")


def picks(ui, xs, y):
    """x ごとに押して、つまんだ記号（つままなければ None）を返す。毎回、盤を組み直す"""
    out = []
    for x in xs:
        ui.ev(SETUP)
        mouse(ui, "mousePressed", x, y)
        got = ui.ev("drag?drag.op:null")
        mouse(ui, "mouseReleased", x, y)
        time.sleep(0.02)
        ui.ev("if(drag){document.dispatchEvent(new PointerEvent('pointerup'))}")
        out.append(got)
    ui.ev(SETUP)
    return out


def row(ui):
    """数字 1 つ目の中心から ( の中心までを 1px ごと。y は階乗の中心"""
    ui.ev(SETUP)
    r = ui.ev("(()=>{const b=s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left,r.right,r.top,r.bottom]};"
              "return {n:b('#expr .num'),f:b('#expr .tok.fac'),o:b('#expr .tok.op'),p:b('#expr .tok.lp')}})()")
    x0, x1 = int((r["n"][0] + r["n"][1]) / 2), int((r["p"][0] + r["p"][1]) / 2)
    return r, [x + 0.5 for x in range(x0, x1 + 1)], (r["f"][2] + r["f"][3]) / 2


def run(ui):
    mode = "compact" if ui.viewport == "compact" else "normal"
    slot = "sizeC" if mode == "compact" else "sizeN"
    junk = {k: v + 7 for k, v in TRY.items()}
    junk["facHit"] = 12

    # ══ 開発者でないときは、保存値があっても効かない ══
    ui.open({"ci": 0, "cleared": 0, "dev": False, "devVars": {"sizeN": junk, "sizeC": junk}})
    ui.ev("go('home');start('free')")
    ui.ev(SETUP)
    st = ui.ev(STATE)
    ui.check("開発者でない: 保存に寸法があっても、MET は TOKEN_METRICS のまま（16 項目）", st["met"], st["tm"])
    ui.check("開発者でない: CSS 変数も TOKEN_METRICS のまま", st["css"], st["tm"])
    tm = st["tm"]
    ui.check("開発者でない: 箱の幅も TOKEN_METRICS のまま（数字・演算子・階乗・括弧・丸ボタン）",
             {k: round(v, 1) for k, v in ui.ev(BOXES).items()},
             {"num": tm["num"], "op": tm["op"], "fac": tm["fac"], "par": tm["par"], "btn": tm["btn"]})
    r, xs, y = row(ui)
    base = picks(ui, xs, y)
    ui.check("開発者でない: 式の横の 1 列を押すと、階乗・演算子・括弧の上だけでつまむ（比べる元）",
             [sorted(set(x for x in base if x)), base.count("!") > 0], [["!", "+", "lp"], True])

    # ══ 古い保存データ（sizeN / sizeC が無い）・壊れた値 ══
    old = {"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, "delta": 18}}
    ui.open(old)
    raw = ui.ev("localStorage.getItem(%s)" % json.dumps(SAVE_KEY))
    ui.ev("go('home');start('free')")
    st = ui.ev(STATE)
    ui.check("古い保存データ（sizeN / sizeC が無い）: MET と CSS 変数は TOKEN_METRICS のまま",
             [st["met"], st["css"]], [st["tm"], st["tm"]])
    ui.check("古い保存データ: devVars に sizeN / sizeC を作らない・読み込みで保存を書き換えない",
             [ui.ev("['sizeN','sizeC'].filter(k=>k in G.devVars)"), raw == json.dumps(old, ensure_ascii=False, separators=(",", ":")) or raw == json.dumps(old)],
             [[], True])
    ui.ev("devPanelShow(true)")
    ui.check("古い保存データ: パネルのスライダーは TOKEN_METRICS の値・つまめる範囲は 0",
             ui.ev("Object.fromEntries([...document.querySelectorAll('#devbody .dvsize')].map(e=>[e.dataset.k,+e.value]))"),
             {**{k: tm[k] for k in KEYS}, "facHit": 0} if mode == ui.ev(MODE) else None)
    ui.ev("devPanelShow(false)")
    ui.open({"ci": 0, "cleared": 0, "dev": True,
             "devVars": {"sizeN": "abc", "sizeC": {"num": "x", "h": 60, "bogus": 3, "op": None, "par": [1]}}})
    ui.ev("go('home');start('free')")
    ui.check("壊れた値: 文字の組は捨て、数でない値・知らない名前は捨てる（h だけが残る）",
             ui.ev("[G.devVars.sizeN===undefined,JSON.stringify(G.devVars.sizeC||null)]"), [True, '{"h":60}'])
    ui.check("壊れた値: 効くのは残った値だけ（compact のときの h）",
             ui.ev("MET.h"), 60 if mode == "compact" else tm["h"])
    ui.check_no_errors("古い・壊れた保存データで JS エラー 0")

    # ══ スライダーで動かす（開発者） ══
    ui.open({"ci": 0, "cleared": 0, "dev": True})
    ui.ev("go('home');start('free')")
    ui.ev(SETUP)
    ui.ev("devPanelShow(true)")
    ui.check("パネルの上に、どちらのモードを編集しているか（題の前。省略されずに見える）",
             [ui.text("dv-mode"), ui.ev("(()=>{const m=$('dv-mode').getBoundingClientRect(),h=document.querySelector('#devhead h3').getBoundingClientRect();return m.right<=h.right+0.5&&m.width>0})()")],
             ["%s · " % mode, True])
    ui.check("寸法の 3 節は既定で開く（節の並びは、寸法の 3 節の後に今までの節）",
             ui.ev("[...document.querySelectorAll('#devbody h3.sec')].map(h=>h.dataset.sec+(h.querySelector('.mk').textContent==='▾'?'+':'-'))"),
             ["tok+", "tray+", "btn+", "basic+", "vib+", "ten+", "ring+", "meas+", "copy-"])
    for k, v in TRY.items():
        slide(ui, k, v)
    st = ui.ev(STATE)
    ui.check("スライダー 16 本: MET が動かした値になる", st["met"], TRY)
    ui.check("スライダー 16 本: CSS 変数も同じ値", st["css"], TRY)
    ui.check("スライダー: 箱の幅も同じ値（数字・演算子・階乗・括弧・丸ボタン）",
             {k: round(v, 1) for k, v in ui.ev(BOXES).items()},
             {"num": TRY["num"], "op": TRY["op"], "fac": TRY["fac"], "par": TRY["par"], "btn": TRY["btn"]})
    sv = saved(ui)
    ui.check("スライダー: 今のモードの組（%s）だけに保存し、TOKEN_METRICS は変えない" % slot,
             [sv["devVars"].get(slot), slot == "sizeN" and "sizeC" in sv["devVars"] or slot == "sizeC" and "sizeN" in sv["devVars"],
              ui.ev("JSON.stringify(TOKEN_METRICS[%s])" % MODE) == json.dumps(tm, separators=(",", ":"))],
             [TRY, False, True])
    lines = ui.ev("$('dv-sizeline').value").split("\n")
    other = "normal" if mode == "compact" else "compact"
    want_other = ui.ev("Object.keys(TOKEN_METRICS.normal).map(k=>k+':'+TOKEN_METRICS[%s][k]).join(' ')+' facHit:0'" % json.dumps(other))
    want_mine = " ".join("%s:%s" % (k, TRY[k]) for k in ui.ev("Object.keys(TOKEN_METRICS.normal)")) + " facHit:0"
    ui.check("受け渡しの欄: normal と compact の 2 行・今のモードは動かした値・もう片方は TOKEN_METRICS",
             [len(lines), lines[0].split()[0], lines[1].split()[0],
              " ".join(lines[0 if mode == "normal" else 1].split()[1:]), " ".join(lines[1 if mode == "normal" else 0].split()[1:])],
             [2, "normal", "compact", want_mine, want_other])
    ui.check("幅の算術: 動かした後も tokensWidth() と式の実測幅が合う",
             ui.ev("Math.abs(tokensWidth()-$('expr').offsetWidth)<1"), True)

    # 長い式で縮む: 数字を太くして縮小率が scaleFor(tokensWidth()) になる
    ui.ev("clearAll();put('lp',0);put('lp',1);put('!',3);put('rp',4);put('!',5);put('*',6);put('lp',7);put('-',9);put('rp',11);put('!',12);put('^',13);render()")
    slide(ui, "num", 44)
    slide(ui, "numF", 60)
    ui.check("長い式: 寸法を太くすると縮み、縮小率は scaleFor(tokensWidth()) と同じ（transform も）",
             ui.ev("[curExprScale<1,Math.abs(curExprScale-scaleFor(tokensWidth()))<1e-4,"
                   "$('expr').style.transform==='scale('+curExprScale.toFixed(4)+')']"), [True, True, True])
    # 枠の配置と外す判定（10.5）: つまむと、新しい寸法で枠の幅と式の行の箱を出す
    ui.ev(SETUP)
    x, yy = ui.ev("(()=>{const b=document.querySelector('#expr .tok.op').getBoundingClientRect();return [b.left+b.width/2,b.top+b.height/2]})()")
    mouse(ui, "mousePressed", x, yy)
    mouse(ui, "mouseMoved", x, yy - 4)
    time.sleep(0.45)
    got = ui.ev("(()=>{const z=zoneCalc,full=tokensWidth()+z.used*z.count+z.delta,k=scaleFor(full);"
                "return [z.count>0,devSnap.zone.toks===tokensWidth(),Math.abs((dragBox.b-dragBox.t)-MET.h*k)<0.01,MET.h]})()")
    mouse(ui, "mouseReleased", x, yy - 4)
    time.sleep(0.5)
    ui.check("枠と外す判定: つまむと、枠は新しいトークン幅で配置し、式の行の箱の高さは新しい h × 縮小率",
             got, [True, True, True, TRY["h"]])
    # ヒントの箱と正解の「10」
    ui.ev("hintSet(2)")
    time.sleep(0.2)
    slide(ui, "h", 70)
    ui.check("ヒントの箱: 開いたまま寸法を変えても、同じ段階で開いたまま描き直す",
             ui.ev("[hintLv,$('hintbox').classList.contains('show'),$('hintbox').textContent.length>0]"), [2, True, True])
    ui.ev("hintSet(0);clearAll();render()")
    ui.solve()
    got = ui.ev("[$('eq').className.includes('hit'),$('eq').textContent,"
                "Math.abs(parseFloat($('ruleline').style.getPropertyValue('--ruleY'))-(MET.h*scaleFor(tokensWidth())/2+RULE_GAP))<0.01,MET.h]")
    ui.check("正解の「10」: 新しい寸法でも 10 が出て、正解の線は新しい h の下に引く", got, [True, "10", True, 70])
    slide(ui, "num", 30)
    ui.check("正解の後に寸法を変えても、10 のまま", [ui.ev("$('eq').className.includes('hit')"), ui.text("eq")], [True, "10"])
    ui.check_no_errors("スライダーを動かして JS エラー 0")

    # ══ 初期値に戻す ══
    ui.ev("$('dv-reset').click()")
    ui.check("枠・吸着の「既定値に戻す」は寸法を残す", ui.ev("MET.num"), 30)
    ui.ev("$('dv-size-reset').click()")
    st = ui.ev(STATE)
    ui.check("寸法を初期値に戻す: MET と CSS 変数が TOKEN_METRICS と同じ（16 項目）", [st["met"], st["css"]], [st["tm"], st["tm"]])
    ui.check("寸法を初期値に戻す: 保存から sizeN / sizeC が消え、2 行とも TOKEN_METRICS",
             [[k for k in ("sizeN", "sizeC") if k in saved(ui)["devVars"]],
              ui.ev("$('dv-sizeline').value.split('\\n').map(l=>l.split(/\\s+/).slice(1).join(' '))")],
             [[], ui.ev("['normal','compact'].map(m=>Object.keys(TOKEN_METRICS.normal).map(k=>k+':'+TOKEN_METRICS[m][k]).join(' ')+' facHit:0')")])

    # ══ つまめる範囲 ══
    ui.ev("devPanelShow(false)")
    r, xs, y = row(ui)
    ui.check("つまめる範囲 0（開発者）: 式の横の 1 列のどこを押しても、開発者でないときと同じ記号をつまむ",
             picks(ui, xs, y), base)
    hit = 8
    slide(ui, "facHit", hit)
    k = ui.ev("curExprScale")
    got = picks(ui, xs, y)
    nl, nr = r["n"][0], r["n"][1]
    fl, fr = r["f"][0], r["f"][1]
    ol, orr = r["o"][0], r["o"][1]
    fc, oc = (fl + fr) / 2, (ol + orr) / 2
    want = []
    # 期待は「今つまむ記号（base）」と、広げた範囲の中かどうかから出す（箱の縁は、画面の当たり判定と 0.5px ずれることがあるので、
    # 縁で場合を分けず、今の当たり（base）で分ける）
    for x, b in zip(xs, base):
        inside = fl - hit * k <= x <= fr + hit * k
        if b == "!" or (b is None and inside):
            want.append("!")                                  # 今つまめる所は変わらない・数字の側は数字と比べない
        elif b == "+" and inside:
            want.append("!" if abs(x - fc) < abs(x - oc) else "+")   # 演算子の側: 中心の近い方（同じなら演算子）
        else:
            want.append(b)
    ui.check("つまめる範囲 %dpx: 数字の側は %dpx まで階乗・演算子の側は中心の近い方・ほかは今と同じ" % (hit, hit),
             got, want)
    ui.check("つまめる範囲 %dpx: 実際に広がっている（数字の側で %d 点・今より多く階乗をつまむ）" % (hit, sum(1 for x in xs if fl - hit * k <= x < fl)),
             got.count("!") > base.count("!"), True)
    # 開いている枠（タップ配置で記号を選んでいるとき）は奪わない。) を選ぶと、階乗のすぐ右（位置 2）の枠が開く
    ui.ev("G.tap=true;tapMode=true;" + SETUP + "held='rp';render()")
    zx = ui.ev("(()=>{const z=document.querySelector('#expr .zone.live[data-p=\"2\"]');if(!z)return null;"
               "const b=z.getBoundingClientRect();return [b.left+2,b.top+b.height/2,b.width]})()")   # 枠の左の縁の近く（広げた範囲の中）
    ui.check("タップ配置で ) を選ぶと、階乗のすぐ右の枠が開く（つまめる範囲の中）",
             [zx is not None, zx and zx[2] > 0, zx and ui.ev("document.querySelector('#expr .tok.fac').getBoundingClientRect().right") + hit * k > zx[0]],
             [True, True, True])
    if zx:
        mouse(ui, "mousePressed", zx[0], zx[1])
        mouse(ui, "mouseReleased", zx[0], zx[1])
        time.sleep(0.4)
        ui.check("タップ配置: 開いた枠を押すと、枠に ) を置き（階乗に奪われない）、選んでいた記号は放す",
                 [ui.ev("T().map(x=>x.t==='num'?'n':x.t==='op'?x.v:x.t==='fac'?'!':x.t==='lp'?'(':')').join(' ')"), ui.ev("held")],
                 ["n ! ) + ( n n n", None])
    ui.ev("G.tap=false;tapMode=false;held=null;" + SETUP)

    # 開発者でない人には、保存した facHit も効かない（上の base と同じ）
    ui.open({"ci": 0, "cleared": 0, "dev": False, "devVars": {slot: {"facHit": 20}}})
    ui.ev("go('home');start('free')")
    r, xs, y = row(ui)
    ui.check("開発者でない: つまめる範囲を保存していても、つまむ判定は今と同じ", picks(ui, xs, y), base)
    ui.check_no_errors("JS エラー 0")
