# -*- coding: utf-8 -*-
"""開発者パネルのスライダーを指で縦にスワイプしても、値が変わらない（11.9。GAME-SPEC 4-5）。

11.8 までは、パネル（画面の下 40dvh の窓）を指で縦にスクロールすると、スライダーの線の上から始めたときに、
押した瞬間（pointerdown）にブラウザーが値を指の位置へ飛ばし、その後でスクロールが始まって（pointercancel）値が残った。
11.9 から、パネルのスライダーは pointer-events:none で、#devbody（touch-action:pan-y）がスライダーを動かす。
- タッチ: 押しただけでは値を変えない。横に 6px 動き、縦より横の動きが大きくなったら、押した所からの横の動きのぶんだけ値を動かす
  （つまみは指と 1:1 で動き、押した所へ飛ばない）。ブラウザーが縦のスクロールを始めたら（pointercancel）、元の値に戻す
- マウス: 今までどおり、押した所へ値を合わせ、そのまま横に動かせる
ここで見ること（CDP のタッチ。Emulation.setTouchEmulationEnabled で指の入力にする）:
- 線の上（つまみから離れた所）とつまみの上から、上へ・下へスワイプすると、どのスライダーの値も変わらず、input も 1 回も起きず、パネルがスクロールする
- 横に動かすと、動かしたぶんだけ値が変わる（最初の 8px でもう動く・押した所へ飛ばない）・保存される・盤に効く
- 押して離すだけでは変わらない
- マウスで線を押すとその位置へ・横に動かせる
- 節の折りたたみ・パネルのボタン（上へ / 下へ・たたむ）・パネルの中のボタンは、指で押して今までどおり動く
"""
import time

NAME = "開発者パネルのスライダーを指で縦にスワイプ"

SID = "dv-numF"          # 寸法の節（既定で開いている）の、式の数字の字の大きさ。動かすと盤に効く
VID = "dv-dur"           # 縦のスワイプを見るスライダー。パネルの中ほど（上へも下へもスクロールできる所）にある
VALS = "(()=>{const o={};for(const e of document.querySelectorAll('#devbody input[type=range]'))o[e.id]=e.value;return o})()"
BOX = "(()=>{const b=$('%s').getBoundingClientRect();return {l:b.left,r:b.right,t:b.top,b:b.bottom}})()"
# スライダーの input を数える（縦のスワイプで 1 回も起きないこと）
COUNT = ("window.__IN=0;document.addEventListener('input',e=>{if(e.target.closest&&e.target.closest('#devbody'))__IN++},true)")


def touch(ui, typ, x=None, y=None):
    ui.c.ws.call("Input.dispatchTouchEvent",
                 {"type": typ, "touchPoints": [] if typ == "touchEnd" else [{"x": x, "y": y, "id": 0}]})


def gesture(ui, x, y, dx, dy, n=10):
    touch(ui, "touchStart", x, y)
    time.sleep(0.05)
    for k in range(1, n + 1):
        touch(ui, "touchMove", x + dx * k / n, y + dy * k / n)
        time.sleep(0.016)
    touch(ui, "touchEnd")
    time.sleep(0.4)


def mouse(ui, typ, x, y):
    ui.c.ws.call("Input.dispatchMouseEvent", {"type": typ, "x": x, "y": y, "button": "left",
                                              "buttons": 0 if typ == "mouseReleased" else 1, "clickCount": 1})


def tap(ui, sel):
    x, y = ui.ev("(()=>{const b=document.querySelector(%r).getBoundingClientRect();return [(b.left+b.right)/2,(b.top+b.bottom)/2]})()" % sel)
    touch(ui, "touchStart", x, y)
    time.sleep(0.05)
    touch(ui, "touchEnd")
    time.sleep(0.4)


def middle(ui, sid=SID):
    """スライダーをパネルの真ん中へ寄せ、その箱を返す"""
    ui.ev("(()=>{const p=$('devpanel'),e=$('%s');p.scrollTop+=e.getBoundingClientRect().top-(p.getBoundingClientRect().top+p.clientHeight/2)})()" % sid)
    time.sleep(0.2)
    return ui.ev(BOX % sid)


def thumb_x(ui, b, sid=SID):
    """つまみの中心（Chrome の既定のつまみ 16px。端から 8px 内側を両端に動く）"""
    v, lo, hi = ui.ev("[+$('%s').value,+$('%s').min,+$('%s').max]" % (sid, sid, sid))
    return b["l"] + 8 + (b["r"] - b["l"] - 16) * (v - lo) / (hi - lo)


def run(ui):
    ui.c.ws.call("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})
    try:
        body(ui)
    finally:
        ui.c.ws.call("Emulation.setTouchEmulationEnabled", {"enabled": False})


def body(ui):
    ui.open({"ci": 0, "cleared": 0, "dev": True})
    ui.ev("go('home');start('course');devPanelShow(true)")
    time.sleep(0.4)
    ui.ev(COUNT)
    ui.check("パネルのスライダーは pointer-events:none・#devbody は touch-action:pan-y",
             [ui.ev("getComputedStyle($('%s')).pointerEvents" % SID), ui.ev("getComputedStyle($('devbody')).touchAction")],
             ["none", "pan-y"])

    # ── 縦のスワイプ: 値は変わらず、パネルがスクロールする ──
    for where in ("線の左寄り（25%）", "線の右寄り（85%）", "つまみの上"):
        for dy in (-120, 120):
            b = middle(ui, VID)
            ui.check("（前提）%s の上下どちらにも 120px 以上スクロールできる" % VID,
                     ui.ev("(()=>{const p=$('devpanel');return p.scrollTop>=120&&p.scrollHeight-p.clientHeight-p.scrollTop>=120})()"), True)
            x = {"線の左寄り（25%）": b["l"] + (b["r"] - b["l"]) * 0.25, "線の右寄り（85%）": b["l"] + (b["r"] - b["l"]) * 0.85}.get(where) or thumb_x(ui, b, VID)
            y = (b["t"] + b["b"]) / 2
            v0, s0, n0 = ui.ev(VALS), ui.ev("$('devpanel').scrollTop"), ui.ev("__IN")
            gesture(ui, x, y, 3 if dy < 0 else -3, dy)       # 指は少し斜めにも動く
            v1, s1, n1 = ui.ev(VALS), ui.ev("$('devpanel').scrollTop"), ui.ev("__IN")
            ui.check("%sから%sへ 120px スワイプ: どのスライダーの値も変わらない・input は 0 回・パネルが 60px 以上スクロールする"
                     % (where, "上" if dy < 0 else "下"),
                     [v1 == v0, n1 - n0, (s0 - s1 if dy > 0 else s1 - s0) >= 60], [True, 0, True])

    # ── 押して離すだけ: 変わらない（線の上を押しても、押した所へ飛ばない）──
    b = middle(ui)
    v0 = ui.ev(VALS)
    gesture(ui, b["l"] + (b["r"] - b["l"]) * 0.2, (b["t"] + b["b"]) / 2, 0, 0, n=1)
    ui.check("線の左寄りを押して離すだけ: 値は変わらない", ui.ev(VALS) == v0, True)

    # ── 横に動かす: 動かしたぶんだけ値が変わる ──
    lo, hi, w = ui.ev("[+$('%s').min,+$('%s').max]" % (SID, SID)) + [b["r"] - b["l"] - 16]
    start = int(ui.ev("$('%s').value" % SID))
    tx, ty = thumb_x(ui, b), (b["t"] + b["b"]) / 2
    touch(ui, "touchStart", tx, ty)
    time.sleep(0.05)
    touch(ui, "touchMove", tx + 8, ty)
    time.sleep(0.1)
    first = int(ui.ev("$('%s').value" % SID))
    for k in range(1, 9):
        touch(ui, "touchMove", tx + 8 + 52 * k / 8, ty)
        time.sleep(0.016)
    touch(ui, "touchEnd")
    time.sleep(0.4)
    want = max(lo, min(hi, round(start + 60 / w * (hi - lo))))
    ui.check("つまみを押して右へ 8px: もう値が動く（%d → %d）" % (start, round(start + 8 / w * (hi - lo))),
             first, round(start + 8 / w * (hi - lo)))
    ui.check("つまみを押して右へ 60px: 値が 60px ぶん動く（%d → %d）・保存され・盤の数字の字の大きさ（--numF）が変わる" % (start, want),
             [int(ui.ev("$('%s').value" % SID)), ui.ev("G.devVars.%s.numF" % ("sizeC" if ui.viewport == "compact" else "sizeN")),
              ui.ev("getComputedStyle(document.documentElement).getPropertyValue('--numF').trim()")],
             [want, want, "%dpx" % want])
    # 線の左寄り（つまみから離れた所）から左へ: 押した所へ飛ばず、動かしたぶんだけ
    b = middle(ui)
    start = int(ui.ev("$('%s').value" % SID))
    gesture(ui, b["l"] + (b["r"] - b["l"]) * 0.2, (b["t"] + b["b"]) / 2, -40, 0)
    ui.check("線の左寄りから左へ 40px: 押した所へ飛ばず、40px ぶんだけ下がる（%d → %d）" % (start, round(start - 40 / w * (hi - lo))),
             int(ui.ev("$('%s').value" % SID)), max(lo, round(start - 40 / w * (hi - lo))))

    # ── マウス: 今までどおり押した所へ・横に動かせる ──
    b = middle(ui)
    y = (b["t"] + b["b"]) / 2
    at = lambda f: round(lo + (f * (b["r"] - b["l"]) - 8) / w * (hi - lo))
    mouse(ui, "mousePressed", b["l"] + (b["r"] - b["l"]) * 0.5, y)
    time.sleep(0.1)
    mid = int(ui.ev("$('%s').value" % SID))
    mouse(ui, "mouseMoved", b["l"] + (b["r"] - b["l"]) * 0.75, y)
    time.sleep(0.1)
    mouse(ui, "mouseReleased", b["l"] + (b["r"] - b["l"]) * 0.75, y)
    time.sleep(0.3)
    ui.check("マウス: 線の真ん中を押すとその位置（%d）・右へ動かすとその位置（%d）" % (at(0.5), at(0.75)),
             [mid, int(ui.ev("$('%s').value" % SID))], [at(0.5), at(0.75)])

    # ── スライダー以外は今までどおり ──
    sec = "#devbody h3.sec[data-sec='ten']"
    was = ui.ev("$('dv-tenScaleN').hidden")
    ui.ev("document.querySelector(\"%s\").scrollIntoView({block:'center'})" % sec)
    time.sleep(0.2)
    tap(ui, sec)
    ui.check("節の見出しを指で押すと、その節が折りたたまれる／開く", ui.ev("$('dv-tenScaleN').hidden"), not was)
    tap(ui, sec)
    ui.check("もう一度押すと戻る", ui.ev("$('dv-tenScaleN').hidden"), was)
    ui.ev("$('dv-btnRing').scrollIntoView({block:'center'})")
    time.sleep(0.2)
    tap(ui, "#dv-btnRing")
    ui.check("パネルの中のボタン（丸ボタンの輪）を指で押すと切り替わる", ui.ev("G.devVars.btnRing"), 1)
    tap(ui, "#dv-btnRing")
    tap(ui, "#dv-pos")
    ui.check("上へ: パネルが上に付く", ui.ev("$('devpanel').classList.contains('dvtop')"), True)
    tap(ui, "#dv-pos")
    ui.check("下へ: 戻る", ui.ev("$('devpanel').classList.contains('dvtop')"), False)
    tap(ui, "#dv-min")
    ui.check("たたむ: 見出しの帯だけになる", ui.ev("$('devpanel').classList.contains('min')"), True)
    # たたんだ帯は画面のいちばん下で、指で押すと広告の帯（#banner）に当たる（11.8 でも同じ。前からのことで 11.9 では変えていない）ので、開くのはクリックで
    ui.click("dv-min")
    ui.check("もう一度押すと開く（クリック）", ui.ev("$('devpanel').classList.contains('min')"), False)
    ui.check_no_errors("JS エラー 0")
