# -*- coding: utf-8 -*-
"""置いた記号をつまむと、元の位置にも枠が開き、元に戻せる（11.4。Web のデイリーは D1.8。GAME-SPEC 4-3）。

11.3 までは、置いた記号をつまむと、ほかの場所の枠だけが開き、元の位置には開かなかった。動かさずに離しても、距離の許容（40px）の中の
いちばん近い別の枠に吸い付き、置き直された（8 8 4 ! 2 の ! をつまんでそのまま離すと 8 8 ! 4 2）。11.4 から:
- つまんだ記号は式から抜け（幅 0）、抜けた式を基準に置ける場所の枠を開く（dragLive）。元の位置にも枠が開く（つまんだ記号のすぐ左の枠）。
  元の式と同じ列になる枠は、元の位置の 1 つだけ
- 元の位置の枠に離すと、式も手数も変わらない
- ほとんど動かさずに（つまんだ位置から 10px 未満 PICK_SLOP）離すと、元に戻る。つまむと記号が抜けて枠が開くので、指の下に別の枠が来ることがある
  （測った: 6 つの式の記号 39 個 × 2 画面のうち、押した点で離すと 3 回は別の枠・2 回はどこにも当たらなかった）
- ほかの所へ運ぶ・外す（10.5）は今までどおり
ここで見ること（演算子・!・( ・) 、式の両端、! と ) が並んだ所。マウスと CDP のタッチの両方）。
Web のデイリーは verify_daily.py のケース origin_zone が、同じ道具で見る。
"""
import time

from uiharness.cases.touch_cancel import touch, touch_off, touch_on

NAME = "つまむと元の位置にも枠が開く"

PLACE = r"""window.__place=function(s){clearAll();let i=0;
  for(const ch of s.replace(/\s+/g,'')){if(/[0-9]/.test(ch)){i++}else if(ch==='('){put('lp',i);i++}
    else if(ch===')'){put('rp',i);i++}else if(ch==='!'){put('!',i);i++}else{put(ch,i);i++}}
  render();moves=0;return __toks()};
window.__toks=()=>T().map(t=>t.t==='num'?'n':t.t==='op'?t.v:t.t==='fac'?'!':t.t==='lp'?'(':')').join('');"""
# [式, つまむ記号の位置（T() の番号）, 説明]
BOARDS = [("8+8-4*2", 3, "演算子 −（真ん中）"),
          ("884!2", 3, "! （4 の右）"),
          ("8842!", 4, "! （式の末尾）"),
          ("(88+4!2", 0, "( （式の先頭）"),
          ("((12!)!)!34", 1, "( （( が 2 つ並んだ 2 つ目）"),
          ("(12!)!34", 4, ") （! と ! にはさまれた所。! ) ! ）"),
          ("(8842)", 5, ") （式の末尾）")]
# 置いた記号をつまんで枠が開いた後: [元の位置の枠が開いているか, 元の式と同じ列になる枠の数, 開いた枠の数, つまんだ記号の幅]
OPENED = r"""(function(was){
  const live=[...document.querySelectorAll('#expr .zone.live')].map(z=>+z.dataset.p),id=drag&&drag.id;
  const orig=__toks(),saved=S.toks.slice();let same=0;
  for(const p of live){S.toks=saved.slice();const tk=S.toks.find(x=>x.id===id),k=tk.t==='op'?tk.v:tk.t==='fac'?'!':tk.t;
    const ins=was<p?p-1:p;dropTok(id);put(k,ins);if(__toks()===orig)same++}
  S.toks=saved;
  const el=document.querySelector('#expr [data-id="'+id+'"]');
  return [live.includes(was),same,live.length,el?Math.round(el.getBoundingClientRect().width):null]})(%d)"""


def center(ui, sel):
    return ui.ev("(()=>{const b=document.querySelector(%r).getBoundingClientRect();return [(b.left+b.right)/2,(b.top+b.bottom)/2]})()" % sel)


class Pointer:
    """マウスか CDP のタッチ。press / move / release"""
    def __init__(self, ui, kind):
        self.ui, self.kind = ui, kind

    def press(self, x, y):
        if self.kind == "mouse":
            self.ui.c.ws.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y, "button": "left", "buttons": 1, "clickCount": 1})
        else:
            touch(self.ui, "touchStart", x, y)
        self.x, self.y = x, y

    def move(self, x, y, n=6):
        for k in range(1, n + 1):
            xx, yy = self.x + (x - self.x) * k / n, self.y + (y - self.y) * k / n
            if self.kind == "mouse":
                self.ui.c.ws.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": xx, "y": yy, "button": "left", "buttons": 1})
            else:
                touch(self.ui, "touchMove", xx, yy)
            time.sleep(0.03)
        self.x, self.y = x, y

    def release(self):
        if self.kind == "mouse":
            self.ui.c.ws.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": self.x, "y": self.y, "button": "left", "buttons": 0, "clickCount": 1})
        else:
            touch(self.ui, "touchEnd")
        time.sleep(0.5)


def check_all(ui, kinds=("mouse", "touch"), where=""):
    ui.ev(PLACE)
    for kind in kinds:
        if kind == "touch":
            touch_on(ui)
        try:
            for board, idx, label in BOARDS:
                lab = "%s%s・%s: %s" % (where, "マウス" if kind == "mouse" else "タッチ", board, label)
                sel = None

                def setup():
                    ui.ev("__place(%r)" % board)
                    time.sleep(0.55)                          # 縮小が動き終わるのを待つ
                    tid = ui.ev("T()[%d].id" % idx)
                    return "#expr [data-id='%d']" % tid
                # ── つまむと、元の位置の枠が開く（元の式と同じ列になる枠は 1 つだけ）・つまんだ記号は抜ける ──
                sel = setup()
                orig = ui.ev("__toks()")
                p = Pointer(ui, kind)
                x, y = center(ui, sel)
                p.press(x, y)
                p.move(x + 1, y, 1)
                time.sleep(0.5)
                got = ui.ev(OPENED % idx)
                # ── 元の位置の枠へ: いったん 40px 離れてから（ほとんど動かさずに離す決まりに当たらないように）戻って離す ──
                p.move(x + 40, y)
                time.sleep(0.1)
                oz = center(ui, "#expr .zone.live[data-p='%d']" % idx) if got[0] else None
                if oz:
                    # 指は枠の中心より 12px 下（ゴーストは指の 32px 上に出る。compact の − は字が細く、指が枠の中心だと字が式の行の上に
                    # 出て「外す」になる ―― 10.5 からの決まりで、この版の変更ではない）
                    p.move(oz[0], oz[1] + 12)
                    time.sleep(0.15)
                    hot = ui.ev("(()=>{const h=document.querySelector('#expr .zone.hot');return h?+h.dataset.p:null})()")
                    p.release()
                else:
                    hot = None
                    p.release()
                ui.check("%s: つまむと、元の位置の枠が開き（元の式になる枠はそれ 1 つ）、つまんだ記号は抜ける（幅 0）" % lab,
                         [got[0], got[1], got[2] >= 1, got[3]], [True, 1, True, 0])
                ui.check("%s: 元の位置の枠に吸い付いて離すと、式も手数も変わらない" % lab,
                         [hot, ui.ev("__toks()"), ui.ev("moves")], [idx, orig, 0])
                # ── 動かさずに離す（少し揺れても）──
                for jig in (0, 6):
                    sel = setup()
                    x, y = center(ui, sel)
                    p.press(x, y)
                    if jig:
                        p.move(x + jig, y - jig / 2, 3)
                    time.sleep(0.5)
                    p.release()
                    ui.check("%s: 動かさずに離す（%s）と、元のまま・手数も変わらない" % (lab, "少し揺らして %dpx" % jig if jig else "そのまま"),
                             [ui.ev("__toks()"), ui.ev("moves"), ui.ev("!!drag"), ui.ev("document.querySelectorAll('#expr .zone.live,#expr .lift').length")],
                             [orig, 0, False, 0])
                # ── ほかの所へ運ぶ（元の位置でない、いちばん左の開いた枠）──
                sel = setup()
                x, y = center(ui, sel)
                p.press(x, y)
                p.move(x + 1, y, 1)
                time.sleep(0.5)
                to = ui.ev("(()=>{const z=[...document.querySelectorAll('#expr .zone.live')].filter(z=>+z.dataset.p!==%d)[0];"
                           "if(!z)return null;const b=z.getBoundingClientRect();return [(b.left+b.right)/2,(b.top+b.bottom)/2,+z.dataset.p]})()" % idx)
                if to:
                    want = ui.ev("(()=>{const s=S.toks.slice(),id=drag.id,tk=T().find(x=>x.id===id),k=tk.t==='op'?tk.v:tk.t==='fac'?'!':tk.t,"
                                 "p=%d,ins=%d<p?p-1:p;dropTok(id);put(k,ins);dropFacRun();const r=__toks();S.toks=s;return r})()" % (to[2], idx))
                    p.move(to[0], to[1] + 12)
                    time.sleep(0.15)
                    p.release()
                    ui.check("%s: ほかの枠（%d）へ運ぶと、そこへ動き、手数 1（今までどおり）" % (lab, to[2]),
                             [ui.ev("__toks()"), ui.ev("moves")], [want, 1])
                else:
                    p.release()
                # ── 外へ出して外す（10.5）──
                sel = setup()
                n0 = ui.ev("T().length")
                x, y = center(ui, sel)
                p.press(x, y)
                p.move(x, y - 170, 10)
                time.sleep(0.15)
                p.release()
                ui.check("%s: 式の外へ出して離すと外れる・手数は数えない（今までどおり）" % lab,
                         [ui.ev("T().length") < n0, ui.ev("moves"), ui.ev("document.querySelectorAll('#expr .lift,#expr .zone.live').length")],
                         [True, 0, 0])
        finally:
            if kind == "touch":
                touch_off(ui)


def run(ui):
    ui.open({"ci": 0, "cleared": 0})
    ui.ev("go('home');start('free')")
    check_all(ui)
    # タップ配置は変わらない: 記号を選ぶと、今の式の livePositions() の枠が開く（元の位置の考えは無い）・置いた記号のタップで外れる
    ui.ev("G.tap=true;tapMode=true;__place('884!2');held='rp';render()")
    ui.check("タップ配置: ) を選ぶと、今の式の livePositions() どおりに枠が開く（変わらない）",
             ui.ev("[[...document.querySelectorAll('#expr .zone.live')].map(z=>+z.dataset.p),[...livePositions('rp')]]"),
             ui.ev("[[...livePositions('rp')],[...livePositions('rp')]]"))
    ui.ev("held=null;render()")
    x, y = center(ui, "#expr .tok.fac")
    ui.c.ws.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y, "button": "left", "buttons": 1, "clickCount": 1})
    ui.c.ws.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y, "button": "left", "buttons": 0, "clickCount": 1})
    time.sleep(0.3)
    ui.check("タップ配置: 置いた ! をタップすると外れる（変わらない）", ui.ev("__toks()"), "nnnn")
    ui.ev("G.tap=false;tapMode=false;held=null")
    ui.check_no_errors("JS エラー 0")
