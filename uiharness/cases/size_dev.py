# -*- coding: utf-8 -*-
"""寸法のスライダー（11.1。開発者パネル。値を決めるための一時的な仕掛けで、決まったら撤去する。GAME-SPEC 3-4・DESIGN.md 6-5）。

4.3 で撤去した SIZE-TRIAL を、今のコードに合わせて組み直した:
- 対象は TOKEN_METRICS の全項目（11.2 から 17。置いた階乗のつまめる範囲 facHit も TOKEN_METRICS にあり、全員に効く facPick() が読む）。今の画面のモードの組を動かす
- 値は devVars.sizeN / sizeC に保存し、**開発者（G.dev）のときだけ** TOKEN_METRICS の上に重ねる
ここで見ること:
- 開発者でないときは、保存値があっても効かない（MET・CSS 変数・箱の幅・つまむ判定）
- 古い保存データ（sizeN / sizeC が無い・壊れている）で壊れない。読み込みで保存を書き換えない
- スライダーで動かすと、MET・CSS 変数・箱の幅・保存・受け渡しの 2 行が変わり、式の縮小・枠の配置・外す判定（10.5）・
  ヒントの箱・正解の「10」と線が、新しい寸法で描き直される
- 「寸法を初期値に戻す」で TOKEN_METRICS と同じになる。枠・吸着の「既定値に戻す」は寸法を残す
- 数字の字のスライダー（11.36・11.37 で足し、11.38 で常設。字は Oxanium）: 節の題・候補の選びが無い・太さ 200〜800・横 0.6〜1.4・縦 0.8〜1.6 で既定 480・1・1（11.40 から横・縦は字のファイルに対して。
  太さ 480・横 0.89 はファイルに入っている。太さを動かすと元の可変フォントで、横にファイルの 0.89 を掛ける）・
  太さで字の線の太さが変わる（線を描き足さない）・横・縦で字だけが伸び、箱と並びは変わらない・正解の「10」も同じ・保存と書き出しの 1 行と読み直し・
  横・縦 1・1 なら包まない・開発者でないと既定・古い保存データ（numFont は捨てる）・範囲の外と壊れた値は既定・既定値に戻す。全員に効く既定はケース numface
- つまめる範囲（11.2 から既定 3px。全員に効く）: 開発者でなければ保存した値は効かず、TOKEN_METRICS の値で広がる。
  スライダーを 0 にすると広げない（指の真下の記号をつまむ）。8 にすると 8px 広がる。決め方はケース fac_size と同じ道具で見る
操作は本物のマウス（CDP）で行う。
"""
import json
import time

from uiharness.cases.fac_size import probe, expected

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
    tm_full = ui.ev("({...TOKEN_METRICS[%s]})" % MODE)      # 17 項目（facHit も）。スライダーを動かした後と比べる
    ui.check("開発者でない: 箱の幅も TOKEN_METRICS のまま（数字・演算子・階乗・括弧・丸ボタン）",
             {k: round(v, 1) for k, v in ui.ev(BOXES).items()},
             {"num": tm["num"], "op": tm["op"], "fac": tm["fac"], "par": tm["par"], "btn": tm["btn"]})
    pr = probe(ui)
    ui.check("開発者でない: 保存に facHit 12 があっても、つまむ判定は TOKEN_METRICS の facHit（%s）で決め方どおり" % ui.ev("TOKEN_METRICS[%s].facHit" % MODE),
             [ui.ev("MET.facHit===TOKEN_METRICS[%s].facHit" % MODE), [r[3] for r in pr["rows"]]], [True, expected(pr)])
    base = [r[3] for r in pr["rows"]]

    # ══ 古い保存データ（sizeN / sizeC が無い）・壊れた値 ══
    old = {"ci": 0, "cleared": 0, "dev": True, "devGate": 1, "devVars": {"dur": 300, "delta": 18}}   # devGate（11.49）が無いと ui.open() が足し、保存の文字が変わる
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
    ui.check("古い保存データ: パネルのスライダーは TOKEN_METRICS の値（つまめる範囲も）",
             ui.ev("Object.fromEntries([...document.querySelectorAll('#devbody .dvsize')].map(e=>[e.dataset.k,+e.value]))"),
             {**{k: tm[k] for k in KEYS}, "facHit": ui.ev("TOKEN_METRICS[%s].facHit" % MODE)} if mode == ui.ev(MODE) else None)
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
             ["tok+", "tray+", "btn+", "basic+", "vib+", "ten+", "numfont+", "ring+", "sfx+", "meas+", "prog+", "copy-"])   # 効果音の節（11.11 で常設）・数字の字（11.35。11.38 から常設）・進捗（11.50）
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
              ui.ev("TOKEN_METRICS[%s]" % MODE) == tm_full],
             [TRY, False, True])
    lines = ui.ev("$('dv-sizeline').value").split("\n")
    other = "normal" if mode == "compact" else "compact"
    want_other = ui.ev("Object.keys(TOKEN_METRICS.normal).map(k=>k+':'+TOKEN_METRICS[%s][k]).join(' ')" % json.dumps(other))
    want_mine = " ".join("%s:%s" % (k, TRY.get(k, ui.ev("TOKEN_METRICS[%s][%s]" % (MODE, json.dumps(k)))))
                         for k in ui.ev("Object.keys(TOKEN_METRICS.normal)"))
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
             [[], ui.ev("['normal','compact'].map(m=>Object.keys(TOKEN_METRICS.normal).map(k=>k+':'+TOKEN_METRICS[m][k]).join(' '))")])

    # ══ つまめる範囲（スライダー）══
    ui.ev("devPanelShow(false)")
    slide(ui, "facHit", 0)
    pr = probe(ui)
    ui.check("つまめる範囲 0（スライダー）: 広げない ―― どこを押しても、指の真下の記号をつまむ",
             [r[3] for r in pr["rows"]], [r[1] for r in pr["rows"]])
    hit = 8
    slide(ui, "facHit", hit)
    k = ui.ev("curExprScale")
    pr = probe(ui)
    got = [r[3] for r in pr["rows"]]
    ui.check("つまめる範囲 %dpx（スライダー）: 決め方どおり（数字の側は %dpx まで ! ・演算子の側は中心の近い方）" % (hit, hit),
             [pr["hit"], got], [hit * k, expected(pr)])
    ui.check("つまめる範囲 %dpx: 既定（%s）より多く ! をつまむ" % (hit, ui.ev("TOKEN_METRICS[%s].facHit" % MODE)),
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

    # 開発者でない人には、保存した facHit も効かない（TOKEN_METRICS の値で、上の base と同じ）
    ui.open({"ci": 0, "cleared": 0, "dev": False, "devVars": {slot: {"facHit": 20}}})
    ui.ev("go('home');start('free')")
    ui.check("開発者でない: つまめる範囲 20 を保存していても、つまむ判定は TOKEN_METRICS の値のまま（上と同じ）",
             [r[3] for r in probe(ui)["rows"]], base)

    numface_dev(ui)
    ui.check_no_errors("数字の字のスライダーで JS エラー 0")
    ui.check_no_errors("JS エラー 0")


# ══ 数字の字のスライダー（11.36・11.37 で足し、11.38 で常設。字は Oxanium）══
# 11.40 から、字のファイル docs/fonts/oxanium/digits.woff2 に太さ 480・横 0.89 が入っている（NUM_FILE）。スライダーの横・縦はファイルに対して掛ける倍率（既定 1・1 で包まない）。
# 太さを 480 から動かすと、元の可変フォント "M10 Digits W"（digits-wght.woff2）にして、横にファイルの 0.89 を掛ける（html.numvar）。
# 全員に効く既定（ページの数字の全部が M10 Digits）は、ケース numface が見る。ここは開発者のスライダー
# .ng（字を包む span）の transform の横・縦の倍率。無ければ None
NG = "(s=>{const e=document.querySelector(s+' .ng');return e?(m=>[+m.a.toFixed(3),+m.d.toFixed(3)])(new DOMMatrix(getComputedStyle(e).transform)):null})"
# 式の中の要素（数字の箱・記号・枠）とトレイの記号の箱（画面の座標）
RECTS = ("[...document.querySelectorAll('#expr>*,#tray .chip,#exprwrap,#play .readout')].map(e=>{const b=e.getBoundingClientRect();"
         "return [e.classList[0],+b.left.toFixed(1),+b.top.toFixed(1),+b.width.toFixed(1),+b.height.toFixed(1)]})")
LAYOUT = "[tokensWidth(),curExprScale,MET.num,MET.numF,[...document.querySelectorAll('#expr .num')].map(e=>[e.offsetWidth,e.offsetHeight])]"
# 要素の今の字（計算された font-weight と font-family）で 0〜9 と「1」を canvas に描き、字の面積（濃さの合計）と「1」の縦の線の幅（真ん中の行の濃い画素）を測る。
# 描くのはブラウザーが要素に選んだ字そのもの（ゲームのコードは通さない）
INK = ("(sel=>{const e=document.querySelector(sel),cs=getComputedStyle(e),f=cs.fontWeight+' 100px '+cs.fontFamily;"
       "const c=document.createElement('canvas');c.width=900;c.height=200;const x=c.getContext('2d',{willReadFrequently:true});x.font=f;x.textBaseline='alphabetic';"
       "x.fillText('0123456789',10,150);let a=0;const d=x.getImageData(0,0,900,200).data;for(let i=3;i<d.length;i+=4)a+=d[i];"
       "x.clearRect(0,0,900,200);x.fillText('1',10,150);const m=x.measureText('1'),y=Math.round(150-m.actualBoundingBoxAscent/2);"
       "const r=x.getImageData(0,y,200,1).data;let st=0;for(let i=3;i<r.length;i+=4)if(r[i]>127)st++;"
       "return [cs.fontWeight,Math.round(a/255),st]})")
# [html の numsc・numvar・--nfW・式の数字の字の指定の先頭]
WSTATE = ("[document.documentElement.classList.contains('numsc'),document.documentElement.classList.contains('numvar'),"
          "document.documentElement.style.getPropertyValue('--nfW'),getComputedStyle(document.querySelector('#expr .num')).fontFamily.split(',')[0]]")
SLIDERS = "['numW','numX','numY'].map(k=>{const e=$('dv-'+k);return [e.min,e.max,e.step,e.value,e.disabled,$('dv-'+k+'-v').textContent]})"
DEF = {"numW": 480, "numX": 1, "numY": 1}
M10, M10W = '"M10 Digits"', '"M10 Digits W"'


def fonts_ready(ui, spec):
    ui.ev("window.__fl=null;document.fonts.load(%s,'0123456789').then(()=>{window.__fl=1},()=>{window.__fl=2})" % json.dumps(spec))
    for _ in range(40):
        if ui.ev("window.__fl"):
            break
        time.sleep(0.1)


def want_state(w, x, y):
    """太さ w・横 x・縦 y のときの [WSTATE, NG]。太さが 480 でなければ元の可変フォントで、横にファイルの 0.89 を掛ける"""
    v = w != 480
    ex = round(x * 0.89, 3) if v else x
    sc = ex != 1 or y != 1
    return [[sc, v, str(w), M10W if v else M10], [ex, y] if sc else None]


def numface_dev(ui):
    ui.check("数字の字: 既定は DEV_DEFAULT の numW 480・numX 1・numY 1（11.40 から横・縦は字のファイルに対して）・ファイルは太さ 480・横 0.89（NUM_FILE）・"
             "候補の一覧（NUM_FONTS）は無い・範囲は太さ 200〜800・横 0.6〜1.4・縦 0.8〜1.6",
             [ui.ev("[DEV_DEFAULT.numW,DEV_DEFAULT.numX,DEV_DEFAULT.numY]"), ui.ev("[NUM_FILE.w,NUM_FILE.x]"), ui.ev("typeof NUM_FONTS"), ui.ev("[NUM_W,NUM_SX,NUM_SY]")],
             [[480, 1, 1], [480, 0.89], "undefined", [[200, 800], [0.6, 1.4], [0.8, 1.6]]])
    ui.open({"ci": 0, "cleared": 0, "dev": True})
    ui.ev("go('home');start('free')")
    ui.ev(SETUP)
    time.sleep(0.3)
    fonts_ready(ui, '52px "M10 Digits"')
    rects0, lay0 = ui.ev(RECTS), ui.ev(LAYOUT)
    ui.ev("devPanelShow(true)")
    ui.check("数字の字: 節の題は「数字の字（Oxanium）」（「仮」「比べる」の言葉が無い）・フォントの選びが無い",
             [ui.ev("document.querySelector('#devbody h3.sec[data-sec=\"numfont\"]').textContent.slice(1)"), ui.ev("!!$('dv-numFonts')"), ui.ev("!!$('dv-numFont-v')")],
             ["数字の字（Oxanium）", False, False])
    ui.check("数字の字: スライダーは太さ 200〜800（10 刻み）・横 0.6〜1.4・縦 0.8〜1.6（0.01 刻み）で、既定の 480・1・1",
             ui.ev(SLIDERS), [["200", "800", "10", "480", False, "480"], ["0.6", "1.4", "0.01", "1", False, "1.00倍"], ["0.8", "1.6", "0.01", "1", False, "1.00倍"]])
    ui.check("数字の字: 書き出しの 1 行に numW:480 numX:1 numY:1（DEV_DEFAULT から。numFont は無い）",
             [all(t in ui.ev("$('dv-copyline').value").split(" ") for t in ("numW:480", "numX:1", "numY:1")), "numFont" in ui.ev("$('dv-copyline').value")], [True, False])
    ui.check("数字の字: 触る前は、字のファイルのまま（包まない・numvar 無し・M10 Digits）", [ui.ev(WSTATE), ui.ev(NG + "('#expr .num')")], want_state(480, 1, 1))
    ui.check("数字の字: 触る前は、元の可変フォントを読まない（M10 Digits W が無い）",
             ui.ev("[...document.fonts].some(f=>f.family.replace(/\"/g,'')==='M10 Digits W')"), False)
    # ── 太さ ──
    ink = {480: ui.ev(INK + "('#expr .num')")}
    for v in (300, 800, 200):
        slide(ui, "numW", v)
        fonts_ready(ui, '%d 52px "M10 Digits W"' % v)
        time.sleep(0.2)
        ui.check("数字の字: 太さ %d（元の可変フォント・横はファイルの 0.89・表示・箱と並びは同じ）" % v,
                 [ui.ev(WSTATE), ui.ev(NG + "('#expr .num')"), ui.text("dv-numW-v"), ui.ev(RECTS) == rects0, ui.ev(LAYOUT) == lay0],
                 want_state(v, 1, 1) + [str(v), True, True])
        ink[v] = ui.ev(INK + "('#expr .num')")
    a = [ink[v][1] for v in (200, 300, 480, 800)]
    st = [ink[v][2] for v in (200, 300, 480, 800)]
    ui.check("数字の字: 200 < 300 < 480 < 800 の順に、数字の字の面積と「1」の縦の線が太い（面積 %s・線 %s px。480 は字のファイル）" % (a, st),
             [all(a[i] < a[i + 1] for i in range(3)), all(st[i] <= st[i + 1] for i in range(3)), st[0] * 2 < st[3]], [True, True, True])
    ui.check("数字の字: 線を描き足して太く見せない（-webkit-text-stroke が 0）",
             ui.ev("getComputedStyle(document.querySelector('#expr .num')).webkitTextStrokeWidth"), "0px")
    slide(ui, "numW", 480)
    time.sleep(0.2)
    ui.check("数字の字: 太さを 480 に戻すと、字のファイルに戻る（包まない・numvar 無し）", [ui.ev(WSTATE), ui.ev(NG + "('#expr .num')")], want_state(480, 1, 1))
    # ── 横・縦 ──
    slide(ui, "numW", 300)
    slide(ui, "numY", 1.5)
    slide(ui, "numX", 1.2)
    time.sleep(0.3)
    ui.check("数字の字: 太さ 300・横 1.2・縦 1.5 にすると、数字の字（.ng）だけが伸びる（横は 1.2 × ファイルの 0.89。表示も）",
             [ui.ev(NG + "('#expr .num')"), ui.text("dv-numX-v"), ui.text("dv-numY-v")], [want_state(300, 1.2, 1.5)[1], "1.20倍", "1.50倍"])
    ui.check("数字の字: 数字の箱・記号・枠・トレイの記号・式の場所・読み出し行の箱は 1px も変わらない・式の幅・縮小率・数字の箱の大きさも同じ",
             [ui.ev(RECTS) == rects0, ui.ev(LAYOUT) == lay0], [True, True])
    sv = saved(ui)
    ui.check("数字の字: 保存の devVars は numW 300・numX 1.2・numY 1.5・書き出しの 1 行も",
             [[sv.get("devVars", {}).get(k) for k in ("numW", "numX", "numY")],
              all(t in ui.ev("$('dv-copyline').value").split(" ") for t in ("numW:300", "numX:1.2", "numY:1.5"))], [[300, 1.2, 1.5], True])
    ui.ev("devPanelShow(false)")
    ui.open(sv)
    ui.ev("go('home');start('free')")
    ui.solve(wait=1.2)
    fonts_ready(ui, '300 52px "M10 Digits W"')
    ui.check("数字の字: 読み直しても太さ 300・横 1.2・縦 1.5（正解の「10」も同じ）",
             [ui.ev(WSTATE), ui.ev(NG + "('#expr .num')"), ui.ev("$('eq').className"), ui.ev("getComputedStyle($('eq')).fontWeight"), ui.ev(NG + "('#eq')")],
             [want_state(300, 1.2, 1.5)[0], want_state(300, 1.2, 1.5)[1], "eq hit", "300", want_state(300, 1.2, 1.5)[1]])
    # ── 太さ 480 で横だけ・縦だけ ──
    ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"numX": 1.1, "numY": 1}})
    ui.ev("go('home');start('free')")
    ui.solve(wait=1.2)
    ui.check("数字の字: 太さ 480・横 1.1 は字のファイルに 1.1 を掛ける（0.89 は掛けない）・10 も",
             [ui.ev(WSTATE), ui.ev(NG + "('#expr .num')"), ui.ev(NG + "('#eq')")], want_state(480, 1.1, 1) + [[1.1, 1]])
    # ── 開発者でないと効かない ──
    ui.open({"ci": 0, "cleared": 0, "dev": False, "devVars": {"numW": 300, "numX": 1.2, "numY": 1.5}})
    ui.ev("go('home');start('free')")
    ui.ev(SETUP)
    time.sleep(0.3)
    ui.check("数字の字: 開発者でないと、保存に numW 300・numX 1.2・numY 1.5 があっても既定（字のファイルのまま）・箱は同じ",
             [ui.ev(WSTATE), ui.ev(NG + "('#expr .num')"), ui.ev(RECTS) == rects0], want_state(480, 1, 1) + [True])
    # ── 古い保存データ（11.35〜11.39。numFont がある・横・縦・太さが無い・11.38〜11.39 の既定 numX 0.89）と範囲の外・壊れた値 ──
    for dv in ({"dur": 300}, {"dur": 300, "numFont": 2}, {"dur": 300, "numFont": 11, "numX": 0.88}, {"dur": 300, "numFont": 0, "numW": 600},
               {"dur": 300, "numW": 480, "numX": 0.89, "numY": 1}):
        ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": dv})
        ui.ev("go('home');start('free')")
        time.sleep(0.2)
        want = {**DEF, **{k: v for k, v in dv.items() if k in DEF}}
        ui.check("数字の字: 古い保存データ %s は、numFont を捨て、太さ %s・横 %s・縦 %s（横・縦は字のファイルに対して）" % (json.dumps(dv), want["numW"], want["numX"], want["numY"]),
                 [ui.ev("'numFont' in G.devVars"), ui.ev("[G.devVars.numW,G.devVars.numX,G.devVars.numY]"), ui.ev(WSTATE), ui.ev(NG + "('#expr .num')")],
                 [False, [want["numW"], want["numX"], want["numY"]]] + want_state(want["numW"], want["numX"], want["numY"]))
    for k, v in (("numW", 150), ("numW", 900), ("numW", "300"), ("numX", 0.5), ("numX", 1.5), ("numX", None), ("numY", 0.7), ("numY", 1.7), ("numY", [1])):
        ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, k: v}})
        ui.ev("go('home');start('free')")
        time.sleep(0.2)
        ui.check("数字の字: 範囲の外・壊れた値（%s %s）は既定（480・1・1）" % (k, json.dumps(v)),
                 [ui.ev("[G.devVars.numW,G.devVars.numX,G.devVars.numY]"), ui.ev(WSTATE), ui.ev(NG + "('#expr .num')")],
                 [[480, 1, 1]] + want_state(480, 1, 1))
    # ── 既定値に戻す ──
    ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"numW": 300, "numX": 1.2, "numY": 1.5}})
    ui.ev("go('home');start('free')")
    ui.ev("devPanelShow(true);$('dv-reset').click()")
    time.sleep(0.3)
    ui.check("数字の字: 「既定値に戻す」で 480・1・1（字のファイルのまま）", [ui.ev("[G.devVars.numW,G.devVars.numX,G.devVars.numY]"), ui.ev(WSTATE), ui.ev(NG + "('#expr .num')")],
             [[480, 1, 1]] + want_state(480, 1, 1))
    ui.ev("devPanelShow(false)")
