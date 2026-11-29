# -*- coding: utf-8 -*-
"""置いた記号を式の外へ出して外す（10.5。GAME-SPEC 4-3）。

10.4 までは、指が式エリア（#field）の外へ出たら外れ、その間は枠と地が赤くなって「ここで離すと外れます」が出た。
10.5 から:
- 赤い表示と文字は出さない（.field.trash・.trashmsg は無い）
- つまんでいる記号（ゴースト #ghost）の**見えている字**が、式の行（#expr）の箱と少しも重ならなくなったら外れる。
  少しでも重なっている間は、今までどおり近くの枠へ吸い付くか、差し替えか、どこにも当たらなければ元に戻る
- 完全に外に出ているときは、近くの枠への吸い付き（距離の許容）も、真上の枠への吸い付きも効かない
- 盤から新しく持ってきた記号は、今までどおり（式エリアの外で離しても何も起きない）
- 一緒に外れる ! の決まり（dropFacRun()）は変えない

位置は、ゲームのコード（dragBox など）を読まずに出す:
- 式の行は、枠が開き切ったあとの #expr の箱を、つまんだまま吸着していない所で測る。ゲームは「吸着して Δ だけ広がった幅」を
  式の行の箱にするので、左右の「完全に外」は、測った箱からさらに MARGIN_X だけ離す（Δ の既定 18px の半分より大きく）
- 字の範囲は、画面の写真（Page.captureScreenshot）で、ゴーストのまわりの明るい画素（RGB がどれも BRIGHT より上）の
  範囲から出す（ink()）。ゲームの measureText とは別の出し方。ゲームの値（dragBox）は、写真と合っているかを見るときだけ読む
"""
import base64
import struct
import time
import zlib

NAME = "外へ出して外す"

TOKS = "T().map(x=>x.t==='num'?'n':x.t==='op'?x.v:x.t==='fac'?'!':x.t==='lp'?'(':')').join(' ')"
BASE = "n + n - n n"
SETUP = "clearAll();put('+',1);put('-',3);render();" + TOKS
INSIDE = 3       # 少し重なる: 字の縁が式の行の縁から 3px 内側
OUTSIDE = 3      # 完全に外（上下）: 字の縁が式の行の縁から 3px 外側
MARGIN_X = 12    # 完全に外（左右）: 吸着の Δ（既定 18px）の半分より大きく離す
BRIGHT = 60      # 字の画素とみなす明るさ（字は --paper の白。地は約 18 で、影は暗くするだけ。ふちの薄い画素も拾う）
INK_IN = 1.5     # ゲームの字の範囲が、写真の字の範囲より内側に入ってよい量。描くときに字が整数の画素へ寄せられる分
                 # （最大 0.5px）と、ふちのぼかしの分。実測は最大 1.3px（360 幅の × の下の縁。斜めの線のぼかし）
INK_OUT = 2.5    # 外へ出てよい量。measureText の字の形は「+」の上の縁で描いた字より約 2px 大きい（実測は最大 2.1px）。
                 # 大きい側の食い違いは「重なって見えるのに外れる」にはならない
# 記号ごとの置き方（4 つの数字の列に 1 つだけ置く）と、つまむ要素
SYMS = [("+", "put('+',1)"), ("-", "put('-',1)"), ("*", "put('*',1)"), ("/", "put('/',1)"),
        ("^", "put('^',1)"), ("!", "put('!',1)"), ("lp", "put('lp',0)"), ("rp", "put('rp',4)")]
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


def png_pixels(data):
    """PNG（8 ビット・RGB か RGBA・インターレースなし）を読んで、(幅, 高さ, 行ごとの bytes, 1 画素のバイト数) を返す"""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    i, idat, w = 8, b"", None
    while i < len(data):
        n, typ = struct.unpack(">I4s", data[i:i + 8])
        body = data[i + 8:i + 8 + n]
        if typ == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", body)
            assert depth == 8 and ctype in (2, 6) and inter == 0, (depth, ctype, inter)
            bpp = 3 if ctype == 2 else 4
        elif typ == b"IDAT":
            idat += body
        i += 12 + n
    raw, stride, rows, prev = zlib.decompress(idat), w * bpp, [], bytearray(w * bpp)
    for y in range(h):
        f, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b, c = prev[x], prev[x - bpp] if x >= bpp else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line))
        prev = line
    return w, h, rows, bpp


def ink(ui):
    """ゴーストの見えている字の範囲を、写真の明るい画素から出す。ゴーストの中心からの差 [左, 右, 上, 下]（px）"""
    g = rect(ui, "#ghost")
    x0, y0 = int(g["l"]) - 4, int(g["t"]) - 4
    clip = {"x": x0, "y": y0, "width": int(g["r"] - g["l"]) + 9, "height": int(g["b"] - g["t"]) + 9, "scale": 1}
    data = base64.b64decode(ui.c.ws.call("Page.captureScreenshot", {"format": "png", "clip": clip})["data"])
    w, h, rows, bpp = png_pixels(data)
    xs, ys = [], []
    for y, line in enumerate(rows):
        for x in range(w):
            if min(line[x * bpp:x * bpp + 3]) > BRIGHT:
                xs.append(x)
                ys.append(y)
    assert xs, "ゴーストの字が写っていない"
    cx, cy = (g["l"] + g["r"]) / 2, (g["t"] + g["b"]) / 2
    return [x0 + min(xs) - cx, x0 + max(xs) + 1 - cx, y0 + min(ys) - cy, y0 + max(ys) + 1 - cy]


def hold(ui, sel):
    """sel をつまみ、上のバーまで運んで（どこにも吸着しない所）、枠が開き切るのを待つ。そこで式の行の箱を測り、
    ゴーストを何も無い所（式の行の上）へ動かして、見えている字の範囲を写真で測る。
    返すのは、式の行の箱・字の範囲（ゴーストの中心からの差 [左, 右, 上, 下]）・ゴーストの中心と指の差（上へ何 px）"""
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
    lift = ty - (g["t"] + g["b"]) / 2
    ghost_at(ui, (row["l"] + row["r"]) / 2, row["t"] - 70, lift)
    return row, ink(ui), lift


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


def spots(row, k):
    """ゴーストの中心の位置。字が式の行に少し重なる・完全に外 × 上・下・左・右。k は字の範囲 [左, 右, 上, 下]"""
    il, ir, it, ib = k
    cx, cy = (row["l"] + row["r"]) / 2, (row["t"] + row["b"]) / 2
    return {
        "上": ((cx, row["t"] + INSIDE - ib), (cx, row["t"] - OUTSIDE - ib)),
        "下": ((cx, row["b"] - INSIDE - it), (cx, row["b"] + OUTSIDE - it)),
        "左": ((row["l"] + INSIDE - ir, cy), (row["l"] - MARGIN_X - ir, cy)),
        "右": ((row["r"] - INSIDE - il, cy), (row["r"] + MARGIN_X - il, cy)),
    }


def run(ui):
    ui.open({"ci": 0, "cleared": 0, "hintStock": 10})
    ui.ev("start('course');loadPuzzle(COURSE[0])")
    ui.check("組んだ形", ui.ev(SETUP), BASE)
    OP = "#expr .tok.op"

    # ══ 1. 赤い表示と文字が出ない ══
    ui.check("外す合図の文（.trashmsg）がページに無い", ui.ev("document.querySelector('.trashmsg')===null"), True)
    hold(ui, OP)
    ui.check("置いた記号を式エリアの外へ運んでいる間: 枠は赤くならず、文も出ない", ui.ev(LOOK)[:3], CLEAR)
    release(ui, *center(ui, ".top"))
    ui.check("式エリアの外で離すと外れる", ui.ev(TOKS), "n n - n n")

    # ══ 2. 4 方向: 字が少し重なっていれば外れない・字が完全に外なら外れる ══
    for side in ("上", "下", "左", "右"):
        ui.ev(SETUP)
        row, k, lift = hold(ui, OP)
        near, far = spots(row, k)[side]
        px, py = ghost_at(ui, *near, lift)
        ui.check("%s: 字が式の行に少し重なっている間、赤い表示は無い" % side, ui.ev(LOOK)[:3], CLEAR)
        release(ui, px, py)
        got = ui.ev(TOKS)
        # 外れていなければ、+ は式に残る（元に戻る・別の枠へ入る・− に重ねて差し替える のどれか）
        ui.check("%s: 字が少し重なった位置で離すと外れない（元に戻るか、枠に入るか、差し替わる）" % side,
                 ["+" in got.split(), got in (BASE, "n n + n n") or len(got.split()) == 6], [True, True])

        ui.ev(SETUP)
        row, k, lift = hold(ui, OP)
        near, far = spots(row, k)[side]
        px, py = ghost_at(ui, *far, lift)
        look = ui.ev(LOOK)
        # 字は離れて見えるが、ゴーストの要素の箱（字の行の高さを含む）はまだ式の行に掛かっている（上下）
        if side in ("上", "下"):
            g, r = rect(ui, "#ghost"), rect(ui, "#expr")
            ui.check("%s: 確かめの前提: 字は式の行の外だが、ゴーストの要素の箱はまだ式の行に重なっている" % side,
                     g["t"] < r["b"] and g["b"] > r["t"], True)
        ui.check("%s: 字が完全に外に出た位置: 赤い表示は無く、どの枠にも吸い付かない" % side, look, CLEAR + [0])
        release(ui, px, py)
        ui.check("%s: 字が式から離れて見えている位置で離すと外れる" % side, ui.ev(TOKS), "n n - n n")
    ui.check_no_errors("4 方向で JS エラー 0")

    # ══ 3. 字が完全に外なのに、指は式エリアの中・枠のすぐ近く（10.4 までなら吸い付いた位置） ══
    ui.ev(SETUP)
    row, k, lift = hold(ui, OP)
    cx = ui.ev("(()=>{const b=document.querySelector('.zone.live').getBoundingClientRect();return b.left+b.width/2})()")
    px, py = ghost_at(ui, cx, row["t"] - OUTSIDE - k[3], lift)
    near = ui.ev("(()=>{const f=$('field').getBoundingClientRect(),x=%f,y=%f;"
                 "const inF=x>=f.left&&x<=f.right&&y>=f.top&&y<=f.bottom;"
                 "let d=1e9;document.querySelectorAll('.zone.live').forEach(z=>{const b=z.getBoundingClientRect();"
                 "const dx=Math.max(b.left-x,0,x-b.right),dy=Math.max(b.top-y,0,y-b.bottom);d=Math.min(d,Math.hypot(dx,dy))});"
                 "return [inF,d<=DEV_CATCH]})()" % (px, py))
    ui.check("確かめの前提: 指は式エリアの中で、開いた枠から許容距離（DEV_CATCH）の内", near, [True, True])
    ui.check("字が式の行の上に出ていれば、枠のすぐ近くでも吸い付かない", ui.ev(LOOK), CLEAR + [0])
    release(ui, px, py)
    ui.check("そこで離すと外れる（枠には入らない）", ui.ev(TOKS), "n n - n n")

    # ══ 4. 記号ごと: ゲームの字の範囲が写真と合う・字の上の縁で外れる／外れない ══
    for op, place in SYMS:
        g = ui.ev("GLYPH[%r]" % op)
        one = ui.ev("clearAll();%s;render();T().length" % place)
        sel = "#expr .tok:not(.num)"
        row, k, lift = hold(ui, sel)
        game = ui.ev("[dragBox.il,dragBox.ir,dragBox.it,dragBox.ib]")
        # 左と上は負の向きが外側。外側へ出る量 = 写真 − ゲーム（左・上）／ゲーム − 写真（右・下）
        out = [k[0] - game[0], game[1] - k[1], k[2] - game[2], game[3] - k[3]]
        ui.check("%s: ゲームの字の範囲は写真の字の範囲を含み（内へ %.1fpx まで）、外へは %.1fpx まで（写真 %s・ゲーム %s）"
                 % (g, INK_IN, INK_OUT, [round(v, 1) for v in k], [round(v, 1) for v in game]),
                 all(-INK_IN <= d <= INK_OUT for d in out), True)
        near, far = spots(row, k)["上"]
        release(ui, *ghost_at(ui, *near, lift))
        ui.check("%s: 字が少し重なった位置で離すと外れない" % g, ui.ev("T().length"), one)
        ui.ev("clearAll();%s;render()" % place)
        row, k, lift = hold(ui, sel)
        near, far = spots(row, k)["右"]
        release(ui, *ghost_at(ui, *far, lift))
        ui.check("%s: 字が式の右へ完全に出た位置で離すと外れる" % g, ui.ev("T().length"), one - 1)

    # ══ 5. 新しく持ってきた記号は今までどおり ══
    ui.ev(SETUP)
    hold(ui, '.chip[data-op="*"]')
    ui.check("盤から持ってきた記号を式エリアの外へ運んでも、赤い表示は無い", ui.ev(LOOK)[:3], CLEAR)
    release(ui, *center(ui, ".top"))
    ui.check("盤から持ってきた記号を外で離しても何も起きない", ui.ev(TOKS), BASE)
    ui.ev(SETUP)
    row, k, lift = hold(ui, '.chip[data-op="*"]')
    zx = ui.ev("(()=>{const b=document.querySelector('.zone.live').getBoundingClientRect();return b.left+b.width/2})()")
    px, py = ghost_at(ui, zx, row["t"] - OUTSIDE - k[3], lift)
    release(ui, px, py)
    ui.check("盤から持ってきた記号は、字が式の行の外でも、指が枠の近くなら今までどおり入る",
             ui.ev(TOKS), "n + n - n * n")

    # ══ 6. 一緒に外れる ! の決まり（GAME-SPEC 4-3。dropFacRun()）は今までどおり ══
    ui.check("( n n ! ) ! n n を組む",
             ui.ev("clearAll();put('lp',0);put('!',3);put('rp',4);put('!',5);render();" + TOKS), "( n n ! ) ! n n")
    row, k, lift = hold(ui, "#expr .tok.rp")
    release(ui, *ghost_at(ui, *spots(row, k)["右"][1], lift))
    ui.check(") を式の右の外へ出す: 後ろの ! も一緒に外れて、!! が残らない", ui.ev(TOKS), "( n n ! n n")
    ui.check_no_errors()
