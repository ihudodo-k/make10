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
- 数字のフォント（11.35。数字のフォントを決めるための一時的な仕掛け）: 開発者でないと効かない・選ぶと式の数字と正解の「10」だけが変わる・
  候補の 11 の字（11.36 で Aldrich・Oxanium を足した）が docs/fonts/ から読めて数字の形が今の字と違う・保存と書き出しの 1 行・既定値に戻す・古い／壊れた保存データ
- 数字の字の倍率（11.36。同じ仕掛け）: 横の倍率の既定で、0〜9 の見えている字の幅の平均が今の字と ±5% 以内（Michroma は範囲の端 0.6）・
  縦の倍率で数字の字（.ng）だけが伸び、数字の箱・式の並び・枠・トレイの箱は 1px も変わらない・フォントを替えると横は既定に戻り縦はそのまま・
  正解の「10」も同じ倍率・保存と書き出しの 1 行と読み直し・開発者でないと効かない（包みも無い）・倍率 1・1 なら包まない・古い／壊れた保存データ・既定値に戻す
- 数字の太さ（11.37。同じ仕掛け）: スライダーは 200〜800・10 刻み・既定 600。Oxanium（可変フォント）は太さで数字の線の太さ（字の面積と「1」の縦の線の幅）が変わる・
  今の字は読み込んでいる 400・500・700 のどれかに寄る（600 は 700 ＝今の見た目）・太さが 1 つしかない字ではスライダーが動かない（薄い・マウスで押しても値が変わらない）・
  線を描き足さない（-webkit-text-stroke が 0）・箱と並びは変わらない・横・縦の倍率はそのまま効く・正解の「10」も同じ太さ・フォントを替えても太さを持ち越す・
  保存と書き出しの 1 行と読み直し・開発者でないと効かない・古い保存データ（太さが無い）は 600・壊れた値・既定値に戻す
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
             ["tok+", "tray+", "btn+", "basic+", "vib+", "ten+", "numfont+", "ring+", "sfx+", "meas+", "copy-"])   # 効果音の節（11.11 で常設）・数字のフォント（11.35）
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

    # ══ 数字のフォント（11.35。一時的な仕掛け）══
    FAM = "(s=>{const e=document.querySelector(s);return e?getComputedStyle(e).fontFamily:null})"
    OTHERS = ["body", "#expr .tok.op", "#tray .chip", "#pcode", "#pdiff", "#hint", "#home"]
    OTH = "[%s].map(%s)" % (",".join(json.dumps(x) for x in OTHERS), FAM)
    NF = "[document.documentElement.classList.contains('numfont'),%s('#expr .num'),%s('#eq')]" % (FAM, FAM)
    ui.open({"ci": 0, "cleared": 0, "dev": False, "devVars": {"numFont": 2}})
    ui.ev("go('home');start('free')")
    body = ui.ev(FAM + "('body')")
    ui.solve(wait=1.2)
    ui.check("数字のフォント: 開発者でないと、保存に numFont 2 があっても今の字（式の数字も正解の 10 も body と同じ）",
             [ui.ev("$('eq').classList.contains('hit')"), ui.ev(NF)], [True, [False, body, body]])
    ui.open({"ci": 0, "cleared": 0, "dev": True})
    ui.ev("go('home');start('free')")
    others0 = ui.ev(OTH)
    ui.ev("devPanelShow(true)")
    ui.check("数字のフォント: パネルの選びは 12 個（今の字 ＋ 候補 11。11.36 で Aldrich・Oxanium を足した）・今は「Zen Kaku Gothic New（今）」",
             [ui.ev("document.querySelectorAll('#dv-numFonts button').length"), ui.text("dv-numFont-v"),
              ui.ev("[...document.querySelectorAll('#dv-numFonts button')].slice(-2).map(b=>b.textContent)")],
             [12, "Zen Kaku Gothic New（今）", ["Aldrich", "Oxanium"]])
    ui.ev("document.querySelector('#dv-numFonts button[data-nf=\"2\"]').click()")
    time.sleep(0.5)
    ui.check("数字のフォント: Oswald を選ぶと、式の数字だけが M10 Digits B（元は Oswald）",
             [ui.ev(NF)[:2], ui.text("dv-numFont-v")], [[True, '"M10 Digits B", "Zen Kaku Gothic New", system-ui, -apple-system, "Hiragino Sans", sans-serif'], "Oswald"])
    ui.check("数字のフォント: ほかの字（body・演算子・トレイ・上のバーのコードと難易度・丸ボタン・ホーム）は今のまま", ui.ev(OTH), others0)
    ui.ev("devPanelShow(false)")
    ui.solve(wait=1.2)
    ui.check("数字のフォント: 正解の「10」も同じ字（.eq.hit）", ui.ev("[$('eq').classList.contains('hit'),%s('#eq').startsWith('\"M10 Digits B\"')]" % FAM), [True, True])
    sv = saved(ui)
    ui.ev("devPanelShow(true)")
    ui.check("数字のフォント: 保存の devVars.numFont は 2・書き出しの 1 行の最後に numFont:2（11.36 から、その後に横・縦の倍率。11.37 から描く太さ）・DEV_DEFAULT には入れない",
             [sv.get("devVars", {}).get("numFont"), ui.ev("$('dv-copyline').value.split(' ').slice(-4).join(' ')"), ui.ev("'numFont' in DEV_DEFAULT")],
             [2, "numFont:2 numX:%s numY:1 numW:700" % ui.ev("NUM_FONTS[2][2]"), False])
    ui.ev("devPanelShow(false)")
    ui.open(sv)
    ui.ev("go('home');start('free')")
    ui.check("数字のフォント: 読み直しても Oswald のまま", ui.ev(NF)[:2], [True, '"M10 Digits B", "Zen Kaku Gothic New", system-ui, -apple-system, "Hiragino Sans", sans-serif'])
    # 候補の 9 つ: docs/fonts/ から読めて（外から読み込まない）、数字の形が今の字と違う
    ui.ev("window.__nf=null;Promise.all(NUM_FONTS.slice(1).map(([,f])=>document.fonts.load('700 52px \"'+f+'\"','0123456789'))).then(r=>{window.__nf=r.map(x=>x.length)},e=>{window.__nf=String(e)})")
    for _ in range(40):
        if ui.ev("window.__nf"):
            break
        time.sleep(0.1)
    got = ui.ev("(()=>{const c=document.createElement('canvas').getContext('2d'),w=f=>{c.font='700 100px '+f;return Math.round(c.measureText('0123456789').width)};"
                "const z=w('\"Zen Kaku Gothic New\"');return NUM_FONTS.slice(1).map(([n,f])=>{const ff=[...document.fonts].find(x=>x.family.replace(/\"/g,'')===f);"
                "return [n,ff?ff.status:null,w('\"'+f+'\"')!==z]})})()")
    ui.check("数字のフォント: 候補の 11 がどれも読めて（status loaded）、数字の幅が今の字と違う",
             [ui.ev("window.__nf"), got],
             [[1] * 11, [[n, "loaded", True] for n in ui.ev("NUM_FONTS.slice(1).map(x=>x[0])")]])
    ui.check("数字のフォント: 字は docs/fonts/ から読む（外のサーバーから読まない。@font-face の src）",
             ui.ev("[...document.styleSheets].flatMap(s=>{try{return [...s.cssRules]}catch(e){return []}}).filter(r=>r instanceof CSSFontFaceRule&&/M10 Digits/.test(r.style.fontFamily)).map(r=>/^url\\(\"?fonts\\/[a-z0-9]+\\/digits\\.woff2/.test(r.style.getPropertyValue('src')))"),
             [True] * 11)
    numscale(ui, FAM, OTH, others0)
    numweight(ui)
    # 既定値に戻すと今の字
    ui.ev("devPanelShow(true);$('dv-reset').click()")
    time.sleep(0.3)
    ui.check("数字のフォント: 「既定値に戻す」で今の字（numFont を持たない）", [ui.ev(NF)[0], ui.ev("'numFont' in G.devVars")], [False, False])
    ui.ev("devPanelShow(false)")
    # 古い・壊れた保存データ
    for v in (None, 0, -1, 99, 1.5, "3", [2]):
        dv = {"dur": 300} if v is None else {"dur": 300, "numFont": v}
        ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": dv})
        ui.ev("go('home');start('free')")
        ui.check("数字のフォント: 古い・壊れた保存データ（numFont %s）は今の字・numFont を持たない" % ("無し" if v is None else json.dumps(v)),
                 [ui.ev(NF)[0], ui.ev("'numFont' in G.devVars"), ui.ev(FAM + "('#expr .num')") == body], [False, False, True])
    ui.check_no_errors("数字のフォントで JS エラー 0")
    ui.check_no_errors("JS エラー 0")


# ══ 数字の字の倍率（11.36。数字のフォントを決めるための一時的な仕掛け）══
# .ng（字を包む span）の transform の横・縦の倍率。無ければ None
NG = "(s=>{const e=document.querySelector(s+' .ng');return e?(m=>[+m.a.toFixed(3),+m.d.toFixed(3)])(new DOMMatrix(getComputedStyle(e).transform)):null})"
# 式の中の要素（数字の箱・記号・枠）とトレイの記号の箱（画面の座標）
RECTS = ("[...document.querySelectorAll('#expr>*,#tray .chip,#exprwrap,#play .readout')].map(e=>{const b=e.getBoundingClientRect();"
         "return [e.classList[0],+b.left.toFixed(1),+b.top.toFixed(1),+b.width.toFixed(1),+b.height.toFixed(1)]})")
LAYOUT = "[tokensWidth(),curExprScale,MET.num,MET.numF,[...document.querySelectorAll('#expr .num')].map(e=>[e.offsetWidth,e.offsetHeight])]"
# 式の 1 つ目の数字の、字の箱（Range。transform が入る）の幅と高さ
INKBOX = "(()=>{const t=document.querySelector('#expr .num').firstChild;const r=document.createRange();r.selectNodeContents(t.nodeType===3?t:t.firstChild);const b=r.getBoundingClientRect();return [b.width,b.height]})()"
# 0〜9 の見えている字の幅の平均（canvas。ゲームのコードを通さない）
AVGW = ("((f,w=700)=>{const c=document.createElement('canvas').getContext('2d');c.font=w+' 1000px '+f;let s=0;"
        "for(const ch of '0123456789'){const m=c.measureText(ch);s+=m.actualBoundingBoxLeft+m.actualBoundingBoxRight}return s/10})")


def pick(ui, i):
    ui.ev("document.querySelector('#dv-numFonts button[data-nf=\"%d\"]').click()" % i)
    time.sleep(0.4)


def numscale(ui, FAM, OTH, others0):
    names = ui.ev("NUM_FONTS.map(x=>x[0])")
    defs = ui.ev("NUM_FONTS.map(x=>x[2])")
    # ── 既定の横の倍率: 見えている字の幅の平均が今の字と ±5% 以内（フォントはこの前で全部読んである）──
    z = ui.ev(AVGW + "('\"Zen Kaku Gothic New\"')")
    rows = ui.ev("NUM_FONTS.slice(1).map(([n,f,x],i)=>[n,x,%s('\"'+f+'\"',numWeight(i+1,NUM_W0))])" % AVGW)   # 太さは既定の 600 で描く太さ（11.37）
    ok = [[n, round(w * x / z, 3)] for n, x, w in rows if n != "Michroma"]
    ui.check("数字の字の倍率: 横の倍率の既定で、0〜9 の見えている字の幅の平均が今の字と ±5%% 以内（%s）" % ok,
             [abs(r - 1) <= 0.05 for _, r in ok], [True] * 10)
    mi = [r for r in rows if r[0] == "Michroma"][0]
    ui.check("数字の字の倍率: Michroma は同じ幅になる値（%.2f）が範囲より小さいので、範囲の端 0.6（幅は今の字の %.0f%%）" % (z / mi[2], mi[2] * 0.6 / z * 100),
             [mi[1], ui.ev("NUM_SX[0]"), z / mi[2] < 0.6], [0.6, 0.6, True])
    ui.check("数字の字の倍率: 範囲は横 0.6〜1.4・縦 0.8〜1.6", ui.ev("[NUM_SX,NUM_SY]"), [[0.6, 1.4], [0.8, 1.6]])
    # ── 倍率 1・1（今の字・パネルを触る前）は包まない ──
    ui.open({"ci": 0, "cleared": 0, "dev": True})
    ui.ev("go('home');start('free')")
    ui.ev(SETUP)
    time.sleep(0.3)
    ui.check("数字の字の倍率: 今の字・倍率 1・1 では包まない（.ng が無い・html に numsc が無い）",
             [ui.ev("document.querySelectorAll('.ng').length"), ui.ev("document.documentElement.classList.contains('numsc')")], [0, False])
    rects0, lay0, others0 = ui.ev(RECTS), ui.ev(LAYOUT), ui.ev(OTH)   # ほかの字は、記号を置いた式で比べる
    ui.ev("devPanelShow(true)")
    ui.check("数字の字の倍率: パネルのスライダーは横 0.6〜1.4・縦 0.8〜1.6（0.01 刻み）で、今の字では 1・1",
             ui.ev("['numX','numY'].map(k=>{const e=$('dv-'+k);return [e.min,e.max,e.step,e.value,$('dv-'+k+'-v').textContent]})"),
             [["0.6", "1.4", "0.01", "1", "1.00倍"], ["0.8", "1.6", "0.01", "1", "1.00倍"]])
    # ── Aldrich を選ぶ: 横はその字の既定 ──
    pick(ui, 10)
    ui.check("数字の字の倍率: Aldrich を選ぶと、横の倍率はその字の既定（%s）・縦は 1・数字の字だけが包まれる" % defs[10],
             [ui.ev("$('dv-numX').value"), ui.ev("$('dv-numY').value"), ui.ev(NG + "('#expr .num')"),
              ui.ev("document.querySelectorAll('#expr .num .ng').length===document.querySelectorAll('#expr .num').length"),
              ui.ev("document.querySelectorAll('.ng').length===document.querySelectorAll('#expr .num').length")],
             [str(defs[10]), "1", [defs[10], 1], True, True])
    ink0 = ui.ev(INKBOX)   # Aldrich・縦 1 の字の箱
    # ── 縦の倍率 1.5: 字だけが伸びる ──
    slide(ui, "numY", 1.5)
    time.sleep(0.3)
    ui.check("数字の字の倍率: 縦 1.5 にすると、数字の字（.ng）だけが横 %s・縦 1.5 に伸びる" % defs[10],
             [ui.ev(NG + "('#expr .num')"), ui.text("dv-numY-v")], [[defs[10], 1.5], "1.50倍"])
    ui.check("数字の字の倍率: 数字の箱・記号・枠・トレイの記号・式の場所・読み出し行の箱は 1px も変わらない（画面の座標）", ui.ev(RECTS), rects0)
    ui.check("数字の字の倍率: 式の幅（tokensWidth）・縮小率・MET の num・numF・数字の箱の offset の幅と高さも同じ", ui.ev(LAYOUT), lay0)
    ui.check("数字の字の倍率: ほかの字（body・演算子・トレイ・上のバー・丸ボタン・ホーム）のフォントは今のまま", ui.ev(OTH), others0)
    ib = ui.ev(INKBOX)
    ui.ev("devPanelShow(false)")
    # ── Oxanium に替える: 横は Oxanium の既定・縦はそのまま ──
    ui.ev("devPanelShow(true)")
    slide(ui, "numX", 1.1)   # 横を動かしてから替える（替えると既定に戻ること）
    ui.check("数字の字の倍率: Aldrich で横を 1.1 にする", ui.ev(NG + "('#expr .num')"), [1.1, 1.5])
    pick(ui, 11)
    ui.check("数字の字の倍率: Oxanium に替えると、横はその字の既定（%s）に戻り、縦は 1.5 のまま" % defs[11],
             [ui.ev("$('dv-numX').value"), ui.ev("$('dv-numY').value"), ui.ev(NG + "('#expr .num')")],
             [str(defs[11]), "1.5", [defs[11], 1.5]])
    slide(ui, "numX", 1.2)
    time.sleep(0.3)
    ui.check("数字の字の倍率: 横を 1.2 にすると字が横 1.2 倍（表示も）", [ui.ev(NG + "('#expr .num')"), ui.text("dv-numX-v")], [[1.2, 1.5], "1.20倍"])
    ui.check("数字の字の倍率: 横・縦を動かしても、数字の箱・並び・枠の箱は変わらない", [ui.ev(RECTS), ui.ev(LAYOUT)], [rects0, lay0])
    sv = saved(ui)
    ui.check("数字の字の倍率: 保存の devVars は numFont 11・numX 1.2・numY 1.5（DEV_DEFAULT には入れない）・書き出しの 1 行の最後に numFont:11 numX:1.2 numY:1.5 numW:600",
             [[sv.get("devVars", {}).get(k) for k in ("numFont", "numX", "numY")], ui.ev("$('dv-copyline').value.split(' ').slice(-4).join(' ')"),
              ui.ev("['numX','numY'].some(k=>k in DEV_DEFAULT)")],
             [[11, 1.2, 1.5], "numFont:11 numX:1.2 numY:1.5 numW:600", False])
    ui.ev("devPanelShow(false)")
    ui.open(sv)
    ui.ev("go('home');start('free')")
    time.sleep(0.3)
    ui.check("数字の字の倍率: 読み直しても Oxanium・横 1.2・縦 1.5", [ui.ev(NG + "('#expr .num')"), ui.ev(FAM + "('#expr .num')").startswith('"M10 Digits K"')], [[1.2, 1.5], True])
    ui.solve(wait=1.2)
    ui.check("数字の字の倍率: 正解の「10」も同じ字と倍率（.eq.hit の中の .ng。10 の倍率 3.5 は #eq のまま）",
             [ui.ev("$('eq').className"), ui.ev("$('eq').textContent"), ui.ev(NG + "('#eq')"), ui.ev(FAM + "('#eq')").startswith('"M10 Digits K"'),
              round(ui.ev("new DOMMatrix(getComputedStyle($('eq')).transform).a"), 3)],
             ["eq hit", "10", [1.2, 1.5], True, 3.5])
    # 縦 1.5 で、字の箱の高さが 1.5 倍（縦 1 のときと比べて）
    ui.check("数字の字の倍率: 縦 1.5 のとき、字の箱（Range）の高さは縦 1 のときの 1.5 倍（%.1f → %.1f）" % (ink0[1], ib[1]),
             abs(ib[1] / ink0[1] - 1.5) < 0.02, True)
    # ── 開発者でないと効かない ──
    ui.open({"ci": 0, "cleared": 0, "dev": False, "devVars": {"numFont": 11, "numX": 1.3, "numY": 1.5}})
    ui.ev("go('home');start('free')")
    ui.ev(SETUP)
    time.sleep(0.3)
    ui.check("数字の字の倍率: 開発者でないと、保存に numX 1.3・numY 1.5 があっても効かない（.ng が無い・numsc が無い・--nfX が無い・箱は同じ）",
             [ui.ev("document.querySelectorAll('.ng').length"), ui.ev("document.documentElement.classList.contains('numsc')"),
              ui.ev("document.documentElement.style.getPropertyValue('--nfX')"), ui.ev(RECTS)], [0, False, "", rects0])
    ui.open({"ci": 0, "cleared": 0, "dev": False, "devVars": {"numFont": 11, "numX": 1.3, "numY": 1.5}})
    ui.ev("go('home');start('free')")
    ui.solve(wait=1.2)
    ui.check("数字の字の倍率: 開発者でないと、正解の「10」も包まない（字だけ）", [ui.ev("$('eq').className"), ui.ev("$('eq').innerHTML")], ["eq hit", "10"])
    # ── 古い保存データ（11.35。倍率が無い）と壊れた値 ──
    ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, "numFont": 2}})
    ui.ev("go('home');start('free')")
    time.sleep(0.3)
    ui.check("数字の字の倍率: 古い保存データ（11.35 の numFont 2 だけ）は、横が Oswald の既定（%s）・縦 1・倍率を持たない" % defs[2],
             [ui.ev(NG + "('#expr .num')"), ui.ev("['numX','numY'].filter(k=>k in G.devVars)")], [[defs[2], 1], []])
    for x, y in (("1.2", "x"), (0.5, 1.7), (1.5, 0.7), (None, [1]), ({}, -1)):
        ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, "numFont": 2, "numX": x, "numY": y}})
        ui.ev("go('home');start('free')")
        time.sleep(0.2)
        ui.check("数字の字の倍率: 壊れた値（numX %s・numY %s）は持たず、横は既定・縦 1" % (json.dumps(x), json.dumps(y)),
                 [ui.ev(NG + "('#expr .num')"), ui.ev("['numX','numY'].filter(k=>k in G.devVars)")], [[defs[2], 1], []])
    # ── 既定値に戻す ──
    ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"numFont": 11, "numX": 1.3, "numY": 1.5}})
    ui.ev("go('home');start('free')")
    ui.ev("devPanelShow(true);$('dv-reset').click()")
    time.sleep(0.3)
    ui.check("数字の字の倍率: 「既定値に戻す」で倍率も無くなる（包みが無い・numX・numY を持たない）",
             [ui.ev("document.querySelectorAll('.ng').length"), ui.ev("['numFont','numX','numY'].filter(k=>k in G.devVars)")], [0, []])
    ui.ev("devPanelShow(false)")
    ui.check_no_errors("数字の字の倍率で JS エラー 0")


# ══ 数字の太さ（11.37。数字のフォントを決めるための一時的な仕掛け）══
# 要素の今の字（計算された font-weight と font-family）で 0〜9 と「1」を canvas に描き、字の面積（濃さの合計）と「1」の縦の線の幅（真ん中の行の濃い画素）を測る。
# 描くのはブラウザーが要素に選んだ字そのもの（ゲームのコードは通さない）
INK = ("(sel=>{const e=document.querySelector(sel),cs=getComputedStyle(e),f=cs.fontWeight+' 100px '+cs.fontFamily;"
       "const c=document.createElement('canvas');c.width=900;c.height=200;const x=c.getContext('2d',{willReadFrequently:true});x.font=f;x.textBaseline='alphabetic';"
       "x.fillText('0123456789',10,150);let a=0;const d=x.getImageData(0,0,900,200).data;for(let i=3;i<d.length;i+=4)a+=d[i];"
       "x.clearRect(0,0,900,200);x.fillText('1',10,150);const m=x.measureText('1'),y=Math.round(150-m.actualBoundingBoxAscent/2);"
       "const r=x.getImageData(0,y,200,1).data;let st=0;for(let i=3;i<r.length;i+=4)if(r[i]>127)st++;"
       "return [cs.fontWeight,Math.round(a/255),st]})")
WSTATE = ("[document.documentElement.classList.contains('numwt'),document.documentElement.style.getPropertyValue('--nfW'),"
          "getComputedStyle(document.querySelector('#expr .num')).fontWeight]")
WSLIDER = "[$('dv-numW').min,$('dv-numW').max,$('dv-numW').step,$('dv-numW').value,$('dv-numW').disabled,$('dv-numW-v').textContent]"


def fonts_ready(ui, spec):
    ui.ev("window.__fl=null;document.fonts.load(%s,'0123456789').then(()=>{window.__fl=1},()=>{window.__fl=2})" % json.dumps(spec))
    for _ in range(40):
        if ui.ev("window.__fl"):
            break
        time.sleep(0.1)


def numweight(ui):
    ui.check("数字の太さ: 範囲は 200〜800・既定 600・Oxanium は可変フォントの 200〜800・今の字は 400・500・700・太さが 1 つの字は数",
             ui.ev("[NUM_W,NUM_W0,NUM_WT[11],NUM_WT[0],NUM_WT.filter(x=>typeof x==='number').length]"),
             [[200, 800], 600, {"min": 200, "max": 800}, [400, 500, 700], 10])
    ui.check("数字の太さ: Oxanium の字は可変フォント（@font-face の太さ 200 800）",
             ui.ev("[...document.styleSheets].flatMap(s=>{try{return [...s.cssRules]}catch(e){return []}}).filter(r=>r instanceof CSSFontFaceRule&&r.style.fontFamily.includes('M10 Digits K')).map(r=>r.style.getPropertyValue('font-weight'))"),
             ["200 800"])
    ui.open({"ci": 0, "cleared": 0, "dev": True})
    ui.ev("go('home');start('free')")
    ui.ev(SETUP)
    time.sleep(0.3)
    rects0, lay0 = ui.ev(RECTS), ui.ev(LAYOUT)
    ui.ev("devPanelShow(true)")
    ui.check("数字の太さ: 今の字・触る前は、スライダーが 200〜800・10 刻みで 700（既定の 600 は今の字では 700）・動かせる・html に numwt が無い・字は 700",
             [ui.ev(WSLIDER), ui.ev(WSTATE)], [["200", "800", "10", "700", False, "700（400・500・700 から）"], [False, "", "700"]])
    # ── 今の字: 読み込んでいる太さに寄る ──
    for spec in ("400 52px \"Zen Kaku Gothic New\"", "500 52px \"Zen Kaku Gothic New\"", "700 52px \"Zen Kaku Gothic New\""):
        fonts_ready(ui, spec)
    ink = {}
    for v, want in ((450, "500"), (620, "700"), (200, "400"), (800, "700"), (530, "500")):
        slide(ui, "numW", v)
        time.sleep(0.2)
        got = [ui.ev("$('dv-numW').value"), ui.ev(WSTATE), ui.ev(RECTS) == rects0, ui.ev(LAYOUT) == lay0]
        ui.check("数字の太さ: 今の字で %d にすると、読み込んでいる %s に寄り、数字の字がその太さ（箱と並びは同じ）" % (v, want),
                 got, [want, [want != "700", want if want != "700" else "", want], True, True])
        ink[want] = ui.ev(INK + "('#expr .num')")
    ui.check("数字の太さ: 今の字は 400 < 500 < 700 の順に、数字の字の面積と「1」の縦の線が太い（%s）" % ink,
             [ink["400"][1] < ink["500"][1] < ink["700"][1], ink["400"][2] < ink["500"][2] <= ink["700"][2], ink["400"][2] < ink["700"][2]], [True, True, True])
    ui.check("数字の太さ: 線を描き足して太く見せない（数字の -webkit-text-stroke が 0）",
             ui.ev("[getComputedStyle(document.querySelector('#expr .num')).webkitTextStrokeWidth,getComputedStyle($('eq')).webkitTextStrokeWidth]"), ["0px", "0px"])
    # ── Oxanium: 200〜800 ──
    slide(ui, "numW", 600)   # 今の字では 700 に寄る（保存は 700）
    pick(ui, 11)
    fonts_ready(ui, "600 52px \"M10 Digits K\"")
    ui.check("数字の太さ: Oxanium を選ぶと、今の字で選んだ 700 を持ち越す（スライダー 700・動かせる・numwt・字は 700）",
             [ui.ev(WSLIDER), ui.ev(WSTATE)], [["200", "800", "10", "700", False, "700"], [True, "700", "700"]])
    oink = {}
    for v in (600, 200, 300, 450, 800):
        slide(ui, "numW", v)
        time.sleep(0.2)
        ui.check("数字の太さ: Oxanium で %d（字の太さ %d・表示・箱と並びは同じ・横・縦の倍率は既定のまま 1 なら包まない）" % (v, v),
                 [ui.ev(WSTATE), ui.text("dv-numW-v"), ui.ev(RECTS) == rects0, ui.ev(LAYOUT) == lay0],
                 [[True, str(v), str(v)], str(v), True, True])
        oink[v] = ui.ev(INK + "('#expr .num')")
    ui.check("数字の太さ: Oxanium の 800 でも、線を描き足して太く見せない（-webkit-text-stroke が 0）",
             ui.ev("getComputedStyle(document.querySelector('#expr .num')).webkitTextStrokeWidth"), "0px")
    a = [oink[v][1] for v in (200, 300, 450, 600, 800)]
    st = [oink[v][2] for v in (200, 300, 450, 600, 800)]
    ui.check("数字の太さ: Oxanium は 200 < 300 < 450 < 600 < 800 の順に、数字の字の面積と「1」の縦の線が太い（面積 %s・線 %s px）" % (a, st),
             [all(a[i] < a[i + 1] for i in range(4)), all(st[i] <= st[i + 1] for i in range(4)), st[0] * 2 < st[4]], [True, True, True])
    # 横・縦の倍率はそのまま効く
    slide(ui, "numW", 300)
    slide(ui, "numY", 1.4)
    time.sleep(0.2)
    ui.check("数字の太さ: 太さ 300 でも、横・縦の倍率が効く（横は Oxanium の既定・縦 1.4）・箱と並びは同じ",
             [ui.ev(NG + "('#expr .num')"), ui.ev(WSTATE), ui.ev(RECTS) == rects0, ui.ev(LAYOUT) == lay0],
             [[ui.ev("NUM_FONTS[11][2]"), 1.4], [True, "300", "300"], True, True])
    # ── 太さが 1 つしかない字: 動かせない ──
    pick(ui, 10)
    ui.check("数字の太さ: Aldrich を選ぶと、スライダーは薄くて動かせない（disabled・400・この字は 1 つだけ）・numwt が無い・太さ 300 は保存に残る",
             [ui.ev(WSLIDER), ui.ev("getComputedStyle($('dv-numW')).opacity"), ui.ev(WSTATE)[:2], ui.ev("G.devVars.numW")],
             [["200", "800", "10", "400", True, "400（この字は 1 つだけ）"], "0.35", [False, ""], 300])
    ui.ev("$('dv-numW').scrollIntoView({block:'center'})")
    time.sleep(0.2)
    b = ui.ev("(b=>[b.left,b.top,b.width,b.height])($('dv-numW').getBoundingClientRect())")
    y = b[1] + b[3] / 2
    mouse(ui, "mousePressed", b[0] + b[2] * 0.1, y)
    mouse(ui, "mouseMoved", b[0] + b[2] * 0.9, y)
    mouse(ui, "mouseReleased", b[0] + b[2] * 0.9, y)
    time.sleep(0.3)
    ui.check("数字の太さ: Aldrich では、スライダーをマウスで押して動かしても値が変わらない（400・保存の 300 のまま）",
             [ui.ev("$('dv-numW').value"), ui.ev("G.devVars.numW")], ["400", 300])
    dis = []
    for i in range(1, 11):
        pick(ui, i)
        dis.append([ui.ev("NUM_FONTS[%d][0]" % i), ui.ev("$('dv-numW').disabled"), ui.ev("$('dv-numW').value")])
    ui.check("数字の太さ: Oxanium と今の字のほかの 10 の字は、どれもスライダーを動かせない（値はその字の太さ）", dis,
             [[n, True, "400" if n in ("Michroma", "Aldrich") else "700"] for n, _, _ in dis])
    pick(ui, 11)
    ui.check("数字の太さ: Oxanium に戻すと、太さ 300 のまま", [ui.ev(WSLIDER)[3:], ui.ev(WSTATE)], [["300", False, "300"], [True, "300", "300"]])
    sv = saved(ui)
    ui.check("数字の太さ: 保存の devVars.numW は 300（DEV_DEFAULT には入れない）・書き出しの 1 行の最後に numW:300",
             [sv.get("devVars", {}).get("numW"), ui.ev("$('dv-copyline').value.split(' ').pop()"), ui.ev("'numW' in DEV_DEFAULT")],
             [300, "numW:300", False])
    ui.ev("devPanelShow(false)")
    ui.open(sv)
    ui.ev("go('home');start('free')")
    time.sleep(0.3)
    ui.check("数字の太さ: 読み直しても Oxanium の 300", ui.ev(WSTATE), [True, "300", "300"])
    ui.solve(wait=1.2)
    ui.check("数字の太さ: 正解の「10」も同じ太さ（.eq.hit の字は 300）",
             [ui.ev("$('eq').className"), ui.ev("getComputedStyle($('eq')).fontWeight"), ui.ev(INK + "('#eq')")[0]], ["eq hit", "300", "300"])
    # ── 開発者でないと効かない ──
    for dv in ({"numFont": 11, "numW": 300}, {"numW": 400}):
        ui.open({"ci": 0, "cleared": 0, "dev": False, "devVars": dv})
        ui.ev("go('home');start('free')")
        ui.ev(SETUP)
        time.sleep(0.3)
        ui.check("数字の太さ: 開発者でないと、保存に %s があっても効かない（numwt が無い・--nfW が無い・字は 700・箱は同じ）" % json.dumps(dv),
                 [ui.ev(WSTATE), ui.ev(RECTS)], [[False, "", "700"], rects0])
        ui.open({"ci": 0, "cleared": 0, "dev": False, "devVars": dv})   # 記号を置いた式の上では解かない
        ui.ev("go('home');start('free')")
        ui.solve(wait=1.2)
        ui.check("数字の太さ: 開発者でないと、正解の「10」も 700（%s）" % json.dumps(dv),
                 [ui.ev("$('eq').className"), ui.ev("getComputedStyle($('eq')).fontWeight")], ["eq hit", "700"])
    # ── 古い保存データ（11.36 まで。太さが無い）と壊れた値 ──
    ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, "numFont": 11, "numX": 1.1, "numY": 1.2}})
    ui.ev("go('home');start('free')")
    time.sleep(0.3)
    ui.check("数字の太さ: 古い保存データ（11.36 の Oxanium・横 1.1・縦 1.2。太さが無い）は 600 として読み、倍率はそのまま・numW を持たない",
             [ui.ev(WSTATE), ui.ev(NG + "('#expr .num')"), ui.ev("'numW' in G.devVars")], [[True, "600", "600"], [1.1, 1.2], False])
    ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300}})
    ui.ev("go('home');start('free')")
    time.sleep(0.3)
    ui.check("数字の太さ: 古い保存データ（今の字。太さが無い）は今の字の 700 のまま（numwt が無い）", ui.ev(WSTATE), [False, "", "700"])
    for v in ("300", 150, 900, None, [300], {}, -600):
        ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, "numFont": 11, "numW": v}})
        ui.ev("go('home');start('free')")
        time.sleep(0.2)
        ui.check("数字の太さ: 壊れた値（numW %s）は持たず、600" % json.dumps(v), [ui.ev(WSTATE), ui.ev("'numW' in G.devVars")], [[True, "600", "600"], False])
    # ── 既定値に戻す ──
    ui.open({"ci": 0, "cleared": 0, "dev": True, "devVars": {"numFont": 11, "numW": 300}})
    ui.ev("go('home');start('free')")
    ui.ev("devPanelShow(true);$('dv-reset').click()")
    time.sleep(0.3)
    ui.check("数字の太さ: 「既定値に戻す」で太さも無くなる（今の字の 700・numW を持たない）", [ui.ev(WSTATE), ui.ev("'numW' in G.devVars")], [[False, "", "700"], False])
    ui.ev("devPanelShow(false)")
    ui.check_no_errors("数字の太さで JS エラー 0")
