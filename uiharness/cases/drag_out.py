# -*- coding: utf-8 -*-
"""置いた記号を式の外へ出して外す（10.5。GAME-SPEC 4-3）。

10.4 までは、指が式エリア（#field）の外へ出たら外れ、その間は枠と地が赤くなって「ここで離すと外れます」が出た。
10.5 から:
- 赤い表示と文字は出さない（.field.trash・.trashmsg は無い）
- つまんでいる記号（ゴースト #ghost）の箱が、式の行（#expr）の箱と少しも重ならなくなったら外れる。
  少しでも重なっている間は、今までどおり近くの枠へ吸い付くか、差し替えか、どこにも当たらなければ元に戻る
- 完全に外に出ているときは、近くの枠への吸い付き（距離の許容）も、真上の枠への吸い付きも効かない
- 盤から新しく持ってきた記号は、今までどおり（式エリアの外で離しても何も起きない）
- 一緒に外れる ! の決まり（dropFacRun()）は変えない

位置は、ゲームのコード（dragBox など）を読まずに、ページに見えている箱から出す: 枠が開き切ったあとの #expr の箱と
#ghost の箱を、つまんだまま吸着していない所で測る。ゲームは「吸着して Δ だけ広がった幅」を式の行の箱にするので、
左右の「完全に外」は、測った箱からさらに MARGIN_X だけ離す（Δ の既定 18px の半分より大きく）。
"""
import time

NAME = "外へ出して外す"

TOKS = "T().map(x=>x.t==='num'?'n':x.t==='op'?x.v:x.t==='fac'?'!':x.t==='lp'?'(':')').join(' ')"
BASE = "n + n - n n"
SETUP = "clearAll();put('+',1);put('-',3);render();" + TOKS
INSIDE = 3       # 少し重なる: 箱の縁から 3px 内側
OUTSIDE = 3      # 完全に外（上下）: 箱の縁から 3px 外側
MARGIN_X = 12    # 完全に外（左右）: 吸着の Δ（既定 18px）の半分より大きく離す
# いまの「赤い合図」と吸着の様子: [field の class, field の枠の色, .trashmsg の有無, .hot の数]
LOOK = ("[$('field').className,getComputedStyle($('field')).borderTopColor,"
        "!!document.querySelector('.trashmsg'),document.querySelectorAll('.hot').length]")
CLEAR = ["field", "rgba(0, 0, 0, 0)", False]


def mouse(ui, typ, x, y):
    ui.c.ws.call("Input.dispatchMouseEvent",
                 {"type": typ, "x": x, "y": y, "button": "left",
                  "buttons": 1 if typ != "mouseReleased" else 0, "clickCount": 1})


def center(ui, sel):
    return ui.ev("(()=>{const b=document.querySelector(%r).getBoundingClientRect();"
                 "return [b.left+b.width/2,b.top+b.height/2]})()" % sel)


def rect(ui, sel):
    return ui.ev("(()=>{const b=document.querySelector(%r).getBoundingClientRect();"
                 "return {l:b.left,r:b.right,t:b.top,b:b.bottom}})()" % sel)


def hold(ui, sel):
    """sel をつまみ、上のバーまで運んで（どこにも吸着しない所）、枠が開き切るのを待つ。
    返すのは、そのときの式の行の箱・ゴーストの半分の幅と高さ・ゴーストの中心と指の差（上へ何 px）"""
    x, y = center(ui, sel)
    mouse(ui, "mousePressed", x, y)
    mouse(ui, "mouseMoved", x, y - 6)
    tx, ty = center(ui, ".top")
    for k in range(1, 6):
        mouse(ui, "mouseMoved", x + (tx - x) * k / 5, (y - 6) + (ty - (y - 6)) * k / 5)
        time.sleep(0.03)
    time.sleep(0.5)
    row = rect(ui, "#expr")
    g = rect(ui, "#ghost")
    gw, gh = (g["r"] - g["l"]) / 2, (g["b"] - g["t"]) / 2
    lift = ty - (g["t"] + g["b"]) / 2
    return row, gw, gh, lift


def ghost_at(ui, gx, gy, lift):
    """ゴーストの中心を (gx, gy) に置く位置へ指を動かし、落ち着くのを待つ。指の位置を返す"""
    px, py = gx, gy + lift
    mouse(ui, "mouseMoved", px, py + 1)
    time.sleep(0.03)
    mouse(ui, "mouseMoved", px, py)
    time.sleep(0.3)
    return px, py


def release(ui, px, py):
    mouse(ui, "mouseReleased", px, py)
    time.sleep(0.5)


def spots(row, gw, gh):
    """ゴーストの中心の位置。少し重なる・完全に外 × 上・下・左・右"""
    cx, cy = (row["l"] + row["r"]) / 2, (row["t"] + row["b"]) / 2
    return {
        "上": ((cx, row["t"] + INSIDE - gh), (cx, row["t"] - OUTSIDE - gh)),
        "下": ((cx, row["b"] - INSIDE + gh), (cx, row["b"] + OUTSIDE + gh)),
        "左": ((row["l"] + INSIDE - gw, cy), (row["l"] - MARGIN_X - gw, cy)),
        "右": ((row["r"] - INSIDE + gw, cy), (row["r"] + MARGIN_X + gw, cy)),
    }


def run(ui):
    ui.open({"ci": 0, "cleared": 0, "hintStock": 10})
    ui.ev("start('course');loadPuzzle(COURSE[0])")
    ui.check("組んだ形", ui.ev(SETUP), BASE)
    OP = "#expr .tok.op"

    # ══ 1. 赤い表示と文字が出ない ══
    ui.check("外す合図の文（.trashmsg）がページに無い", ui.ev("document.querySelector('.trashmsg')===null"), True)
    hold(ui, OP)        # 上のバー（式エリアの外）まで運んでいる
    ui.check("置いた記号を式エリアの外へ運んでいる間: 枠は赤くならず、文も出ない", ui.ev(LOOK)[:3], CLEAR)
    release(ui, *center(ui, ".top"))
    ui.check("式エリアの外で離すと外れる", ui.ev(TOKS), "n n - n n")

    # ══ 2. 4 方向: 少し重なっていれば外れない・完全に外なら外れる ══
    for side in ("上", "下", "左", "右"):
        ui.ev(SETUP)
        row, gw, gh, lift = hold(ui, OP)
        near, far = spots(row, gw, gh)[side]
        px, py = ghost_at(ui, *near, lift)
        ui.check("%s: ゴーストが式の行に少し重なっている間、赤い表示は無い" % side, ui.ev(LOOK)[:3], CLEAR)
        release(ui, px, py)
        got = ui.ev(TOKS)
        # 外れていなければ、+ は式に残る（元に戻る・別の枠へ入る・− に重ねて差し替える の どれか）
        ui.check("%s: 少し重なった位置で離すと外れない（元に戻るか、枠に入るか、差し替わる）" % side,
                 ["+" in got.split(), got in (BASE, "n n + n n") or len(got.split()) == 6], [True, True])

        ui.ev(SETUP)
        row, gw, gh, lift = hold(ui, OP)
        near, far = spots(row, gw, gh)[side]
        px, py = ghost_at(ui, *far, lift)
        look = ui.ev(LOOK)
        ui.check("%s: 完全に外に出た位置: 赤い表示は無く、どの枠にも吸い付かない" % side, look, CLEAR + [0])
        release(ui, px, py)
        ui.check("%s: 完全に外に出た位置で離すと外れる" % side, ui.ev(TOKS), "n n - n n")
    ui.check_no_errors("4 方向で JS エラー 0")

    # ══ 3. 完全に外なのに、指は式エリアの中・枠のすぐ近く（10.4 までなら吸い付いた位置） ══
    ui.ev(SETUP)
    row, gw, gh, lift = hold(ui, OP)
    cx = ui.ev("(()=>{const b=document.querySelector('.zone.live').getBoundingClientRect();return b.left+b.width/2})()")
    px, py = ghost_at(ui, cx, row["t"] - OUTSIDE - gh, lift)
    near = ui.ev("(()=>{const f=$('field').getBoundingClientRect(),x=%f,y=%f;"
                 "const inF=x>=f.left&&x<=f.right&&y>=f.top&&y<=f.bottom;"
                 "let d=1e9;document.querySelectorAll('.zone.live').forEach(z=>{const b=z.getBoundingClientRect();"
                 "const dx=Math.max(b.left-x,0,x-b.right),dy=Math.max(b.top-y,0,y-b.bottom);d=Math.min(d,Math.hypot(dx,dy))});"
                 "return [inF,d<=DEV_CATCH]})()" % (px, py))
    ui.check("確かめの前提: 指は式エリアの中で、開いた枠から許容距離（DEV_CATCH）の内", near, [True, True])
    ui.check("ゴーストが式の行の真上に出ていれば、枠のすぐ近くでも吸い付かない", ui.ev(LOOK), CLEAR + [0])
    release(ui, px, py)
    ui.check("そこで離すと外れる（枠には入らない）", ui.ev(TOKS), "n n - n n")

    # ══ 4. 新しく持ってきた記号は今までどおり ══
    ui.ev(SETUP)
    row, gw, gh, lift = hold(ui, '.chip[data-op="*"]')
    ui.check("盤から持ってきた記号を式エリアの外へ運んでも、赤い表示は無い", ui.ev(LOOK)[:3], CLEAR)
    release(ui, *center(ui, ".top"))
    ui.check("盤から持ってきた記号を外で離しても何も起きない", ui.ev(TOKS), BASE)
    ui.ev(SETUP)
    row, gw, gh, lift = hold(ui, '.chip[data-op="*"]')
    zx = ui.ev("(()=>{const b=document.querySelector('.zone.live').getBoundingClientRect();return b.left+b.width/2})()")
    px, py = ghost_at(ui, zx, row["t"] - OUTSIDE - gh, lift)
    release(ui, px, py)
    ui.check("盤から持ってきた記号は、ゴーストが式の行の外でも、指が枠の近くなら今までどおり入る",
             ui.ev(TOKS), "n + n - n * n")

    # ══ 5. 一緒に外れる ! の決まり（GAME-SPEC 4-3。dropFacRun()）は今までどおり ══
    ui.check("( n n ! ) ! n n を組む",
             ui.ev("clearAll();put('lp',0);put('!',3);put('rp',4);put('!',5);render();" + TOKS), "( n n ! ) ! n n")
    row, gw, gh, lift = hold(ui, "#expr .tok.rp")
    px, py = ghost_at(ui, *spots(row, gw, gh)["右"][1], lift)
    release(ui, px, py)
    ui.check(") を式の右の外へ出す: 後ろの ! も一緒に外れて、!! が残らない", ui.ev(TOKS), "( n n ! n n")
    ui.check_no_errors()
