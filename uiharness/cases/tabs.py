# -*- coding: utf-8 -*-
"""本編を 2 つのタブで開く（11.25。最終テスト S-1。GAME-SPEC 9-1-3）。

11.24 までは、後から書いたタブの G で保存が丸ごと上書きされ、もう片方で進めた分が消えていた
（B で 20 問進めて A に戻って 1 問解くと、進みが 1 に戻った）。11.25 から、ほかのタブが保存したとき（storage）と、
見える状態に戻ったとき（visibilitychange）に保存を読み直して G を合わせる。足し合わせはしない。
2 枚目のタブは同じ Chrome（同じ localStorage）に本物のタブとして開くので、storage イベントは本物が届く。
"""
import json
import time

from uiharness import cdp, ui as uilib

NAME = "2 つのタブ"

SAVED = "JSON.parse(localStorage.getItem('make10.progress.v4')||'null')"
VIS = ("(s=>{Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>s});"
       "document.dispatchEvent(new Event('visibilitychange'))})(%s)")


class Tab:
    """同じ Chrome の 2 枚目のタブ（本物のタブ。CDP の Target.createTarget）"""

    def __init__(self, ui, url):
        self.ui = ui
        r = ui.c.ws.call("Target.createTarget", {"url": "about:blank"})
        self.tid = r["targetId"]
        port = ui.c.ws.sock.getpeername()[1]
        self.ws = cdp.WS("ws://127.0.0.1:%d/devtools/page/%s" % (port, self.tid))
        self.ws.call("Runtime.enable")
        self.ws.call("Page.enable")
        self.ws.call("Network.enable")
        self.ws.call("Network.setCacheDisabled", {"cacheDisabled": True})
        self.goto(url)

    def ev(self, expr):
        r = self.ws.call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "userGesture": True})
        if "exceptionDetails" in r:
            raise RuntimeError("2 枚目のタブで JS 例外: " + json.dumps(r["exceptionDetails"], ensure_ascii=False)[:300])
        return r["result"].get("value")

    def goto(self, url, ready="complete|string"):
        self.ws.call("Page.navigate", {"url": url})
        for _ in range(200):
            try:
                if self.ev("document.readyState+'|'+(typeof APP_VERSION)") == ready:
                    break
            except Exception:                                # noqa: BLE001
                pass
            time.sleep(0.1)
        self.ev("window.__ERRS=[];addEventListener('error',e=>__ERRS.push(String(e.message)));window.__TOASTS=[];")
        if ready == "complete|string":
            self.ev(uilib.SOLVE)
            self.ev("G.hconf=false")

    def front(self):
        """このタブを前に出す（後ろのタブはタイマーが間引かれ、150ms 後の保存が遅れるため。前後の入れ替えで visibilitychange も本物が出る）"""
        self.ws.call("Page.bringToFront")
        time.sleep(0.3)

    def close(self):
        try:
            self.ui.c.ws.call("Target.closeTarget", {"targetId": self.tid})
        except Exception:                                    # noqa: BLE001
            pass


def front_a(ui):
    ui.c.ws.call("Page.bringToFront")
    time.sleep(0.3)


def solve_n(t, n):
    """クラシックを n 問、解いて「つぎへ」（t を前に出してから）"""
    t.front()
    t.ev("go('home');start('course')")
    for _ in range(n):
        t.ev("__solve()")
        time.sleep(0.45)
        t.ev("advance()")
    time.sleep(0.3)


def run(ui):
    url = ui.url
    ui.open({"ci": 0, "cleared": 0, "hintStock": 100})
    b = Tab(ui, url + "?lang=ja")
    try:
        # ── 報告の再現の形: B で 20 問進めて、A に戻って 1 問解く ───────
        front_a(ui)
        ui.ev("go('home')")
        solve_n(b, 20)
        front_a(ui)
        ui.check("B で 20 問進めると、A（ホーム）も storage で読み直して 20 になる・ホームの累計も 20",
                 [ui.ev("[G.ci,G.cleared,G.seen.length]"), ui.text("ctot")], [[20, 20, 20], "累計 20 問"])
        ui.ev("go('home');start('course')")
        ui.check("A でクラシックを開くと 21 問目", ui.ev("codeOf(cur)===codeOf(COURSE[20])"), True)
        ui.solve()
        ui.ev("advance()")
        time.sleep(0.4)
        ui.check("A で 1 問解くと、進みが 21・累計 21（保存も）・ヒントの残数は増えない（100）",
                 [ui.ev("[G.ci,G.cleared,G.hintStock]"), ui.ev("(s=>[s.ci,s.cleared,s.hintStock])(%s)" % SAVED)],
                 [[21, 21, 100], [21, 21, 100]])
        time.sleep(0.3)
        b.front()
        ui.check("B も A の 1 問を読み直す（21）", b.ev("[G.ci,G.cleared]"), [21, 21])
        front_a(ui)
        # ── A が問題を解いている途中に、B が先へ進めた ─────────────
        ui.ev("go('home');start('course')")
        ui.ev("put('+',1);render()")
        t0 = ui.ev("t0")
        k = ui.ev("G.ci")
        solve_n(b, 3)
        front_a(ui)
        ui.check("A が問題の途中でも、B の 3 問を読み直す（ci %d → %d）・置いた記号・経過時間・問題はそのまま" % (k, k + 3),
                 [ui.ev("G.ci"), ui.ev("T().filter(x=>x.t==='op').map(x=>x.v)"), ui.ev("t0") == t0,
                  ui.ev("codeOf(cur)===codeOf(COURSE[%d])" % k)], [k + 3, ["+"], True, True])
        ui.ev("clearAll()")
        ui.solve()
        ui.ev("advance()")
        time.sleep(0.4)
        ui.check("A がその問題（B も解いた）を解いて「つぎへ」: 進みは B の位置のまま（飛ばさない）・次は %d 問目・累計は増えない" % (k + 4),
                 [ui.ev("G.ci"), ui.ev("codeOf(cur)===codeOf(COURSE[%d])" % (k + 3)), ui.ev("G.cleared")], [k + 3, True, k + 3])
        # ── 自分の書きかけを捨てない ─────────────────────────────
        ui.ev("G.hintStock=77;save()")
        b.ev("G.hintStock=55")      # B の G だけを変える（書かない。B は後ろ）
        ui.ev(VIS % "'visible'")
        ui.check("A に書きかけ（150ms 待ち）があるときに読み直しが来たら、読み直さずに先に書く（77 が保存に残る）",
                 [ui.ev("G.hintStock"), ui.ev("%s.hintStock" % SAVED), ui.ev("saveT")], [77, 77, 0])
        time.sleep(0.3)
        ui.check("B はその書き込みを読み直す（77）", b.ev("G.hintStock"), 77)
        front_a(ui)
        # ── 隠れるときは、待っている保存をすぐ書く ────────────────
        ui.ev("G.hintStock=66;save()")
        ui.ev(VIS % "'hidden'")
        ui.check("隠れるとき（hidden）は、待っている保存をすぐ書く", [ui.ev("%s.hintStock" % SAVED), ui.ev("saveT")], [66, 0])
        ui.ev(VIS % "'visible'")
        # ── 見える状態に戻ったときの読み直し（storage が届かなかった分）──
        ui.ev("(s=>{s.hintStock=44;localStorage.setItem(SAVE_KEY,JSON.stringify(s))})(%s)" % SAVED)   # A 自身の書き込みは A に storage を出さない
        ui.check("storage が届かない書き込みは、見える状態に戻るまで読まない", ui.ev("G.hintStock"), 66)
        ui.ev("go('home')")
        ui.ev(VIS % "'visible'")
        ui.check("見える状態に戻ると読み直す（44）", ui.ev("G.hintStock"), 44)
        # ── 片方でリセットすると、もう片方も合う ─────────────────
        b.front()
        b.ev("go('settings');document.getElementById('reset').click();document.getElementById('reset').click()")
        time.sleep(0.6)
        front_a(ui)
        ui.check("B でリセットすると、A も読み直して 0（進み・累計・解いた問題・ヒントの残数 10。11.39 から HINT_START）・ホームの累計も 0",
                 [ui.ev("[G.ci,G.cleared,G.seen.length,G.hintStock,HINT_START]"), ui.text("ctot")], [[0, 0, 0, 10, 10], "累計 0 問"])
        # ── 設定と言語も合う ─────────────────────────────────
        b.front()
        b.ev("go('settings');document.getElementById('t-tap').click();document.getElementById('t-lang').click();document.getElementById('t-lang-en').click()")
        time.sleep(0.5)
        front_a(ui)
        # A は ?lang=ja で開いているので、表示の言語は URL が決める（7.6）。合うのは G の値
        ui.check("B でタップ配置と言語（English）を変えると、A の G も合う（tapMode も）",
                 ui.ev("[G.tap,tapMode,G.lang]"), [True, True, "en"])
        b.front()
        b.ev("G.lang='ja';G.tap=false;save()")
        time.sleep(0.5)
        front_a(ui)
        # ── 本編の中のデイリー ─────────────────────────────────
        ui.ev("go('home');document.getElementById('m-daily').click()")
        time.sleep(0.3)
        no = ui.ev("PUZZLE&&PUZZLE.no")
        playing0 = ui.ev("playing()")
        b.front()
        b.goto(url.rsplit("/", 1)[0] + "/daily/index.html", ready="complete|undefined")
        b.ev("(s=>{clearAll();let i=0;for(const ch of s.replace(/\\s+/g,'')){if(/[0-9]/.test(ch)){i++}else if(ch==='('){put('lp',i);i++}"
             "else if(ch===')'){put('rp',i);i++}else if(ch==='!'){put('!',i);i++}else{put(ch,i);i++}}render()})(PUZZLE.sol)")
        time.sleep(1.8)
        front_a(ui)
        ui.check("本編の中でデイリーを遊んでいる間に、Web のデイリー（別のタブ）がその日を解くと、本編も結果の画面になる",
                 [playing0, ui.ev("[playing(),!!dayRecord(),PUZZLE.no]")], [True, [False, True, no]])
        ui.check("2 枚目のタブで JS エラー 0", b.ev("__ERRS"), [])
    finally:
        b.close()
    ui.check_no_errors("2 つのタブで JS エラー 0")
