# -*- coding: utf-8 -*-
"""Play ストアの掲載情報の画像を作る（アイコン・フィーチャーグラフィック・スマホのスクリーンショット）。

    python store/make.py            # 全部を作り直す
    python store/make.py icon       # icon / feature / shots で絞る

書くもの（store/ の中）
  icon-512.png              512×512。サイトのアイコン（DAILY-SPEC 2 章）と同じ絵
  feature-1024x500.png      1024×500。透明なし
  screenshots/en/・ja/      1080×1920。透明なし

- スクリーンショットは**本物の画面**: `make10.py app` が作るアプリの中身（開発者の所を外したもの）を一時フォルダーに作って headless Chrome で開き、
  360×640 の 3 倍で写す。画像に文字や飾りは足さない。途中の画面は、本物のタッチ（CDP）で記号を運んでいる瞬間
- **遊んだ記録は見本**（下の SAVE・DAYS）。みんなの結果の数は Web のデイリーの見本 agg=demo と同じ。集計のサーバーへは送らない（uiharness/ui.py が止める）
- 時計（Date と performance.now）は止めて手で進め、乱数も使わないので、何度作っても同じ画像になる（Chrome の版が変わると、字の縁が少し変わることがある）
- 標準ライブラリと uiharness だけで動く。絵の元は art.html
"""
import base64
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from uiharness import cdp          # noqa: E402
from uiharness.ui import UI        # noqa: E402

PORT, CHROME_PORT = 8841, 9441
LANGS = ("en", "ja")
W, H, SCALE = 360, 640, 3          # 1080×1920（9:16）。ストアの小さな表示でも字が読める、いちばん詰まった形
KEEP = 0.10                        # フィーチャーグラフィックの端のこの割合には、大事なものを置かない

# 時刻を止める。window.__adv(ミリ秒) で進める。時刻は端末の時間帯で 2026-11-23 20:00（デイリー #29）
DAILY_NO = 29
CLOCK = """
(function(){
  const D=Date,base=new D(2026,10,23,20,0,0).getTime();let off=0;
  class FD extends D{constructor(...a){if(a.length)super(...a);else super(base+off)}static now(){return base+off}}
  window.Date=FD;
  performance.now=()=>1000+off;
  window.__adv=ms=>{off+=ms};
})();
"""
# 見本の記録。クラシックを 106 問・フリープレイ 13 問・挑戦 12 問解いた人（合わせて 131 問）。
# 難易度ごとの数・履歴は、ゲームの問題データから数えて食い違わないようにする。秒は問題の難しさから決めた見本
COURSE_DONE, FREE_DONE, CHAL_DONE = 106, 13, 12
SAVE = """(()=>{const pick=(a,n,k)=>Array.from({length:n},(_,i)=>a[(i*k+7)%%a.length]);
  const done=[...COURSE.slice(0,%(c)d).map(p=>[p,"course"])];
  pick(FREE.filter(p=>!COURSE.includes(p)),%(f)d,977).forEach((p,i)=>done.splice(20+i*7,0,[p,"free"]));
  const ch=pick(CHAL,%(h)d,97);ch.forEach((p,i)=>done.splice(done.length-i*2,0,[p,"chal"]));
  const band={},hist=[];let sec=0;
  done.forEach(([p,m],i)=>{const s=14+p.d*4+(i*37)%%41,b=p.d<=8?"3-8":p.d<=13?"9-13":p.d<=16?"14-16":"17+";
    band[b]=(band[b]||0)+1;sec+=s;hist.unshift({c:codeOf(p),d:p.d,s,m})});
  const hints={};done.forEach(([p],i)=>{if(i%%17===9)hints[codeOf(p)]=1+i%%2});
  return {ci:%(c)d,cleared:done.length,hintStock:12,seen:done.map(([p])=>codeOf(p)),chalDone:ch.map(codeOf),chalShown:ch.map(codeOf),chalRem:0,freeChal:[],
    swap:{},hints,hist:hist.slice(0,100),stats:{n:done.length,sec,band}}})()""" % {"c": COURSE_DONE, "f": FREE_DONE, "h": CHAL_DONE}
# デイリーは #22 から毎日解いている人（今日を解くと連続 8 日）
DAYS = {"v": 1, "days": {str(n): {"r": "s", "t": 40 + n * 13 % 97, "h": 0, "sh": 0, "sent": 1, "ok": 1} for n in range(22, DAILY_NO)}, "cur": None}
AGG = {"status": 200, "body": {"n": DAILY_NO, "s": 412, "g": 96, "s0": 268, "b": [38, 121, 147, 82, 24]}}


def png_info(data):
    """(幅, 高さ, 深さ, 色の型)。色の型 2 = 透明なし・6 = 透明あり（32 ビット）"""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("PNG でない")
    return struct.unpack(">IIBB", data[16:26])


def write(rel, data, want, limit):
    got = png_info(data)
    if got != want or len(data) > limit:
        raise SystemExit("%s が決まりと違う: %s・%d バイト（決まり %s・%d バイトまで）" % (rel, got, len(data), want, limit))
    path = os.path.join(HERE, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    print("  %-34s %d×%d  %s バイト" % (rel, got[0], got[1], format(len(data), ",")))


def wait(ch, expr, what, timeout=15):
    end = time.time() + timeout
    while time.time() < end:
        if ch.ev(expr):
            return
        time.sleep(0.05)
    raise SystemExit("待っても来ない: %s" % what)


def screenshot(ch):
    return base64.b64decode(ch.ws.call("Page.captureScreenshot", {"format": "png"})["data"])


def settled(ch):
    """動きが終わって、続けて 3 回同じ絵になったら返す"""
    last, same, end = None, 0, time.time() + 20
    while time.time() < end:
        now = screenshot(ch)
        same = same + 1 if now == last else 0
        if same >= 2:
            return now
        last = now
        time.sleep(0.2)
    raise SystemExit("画面の動きが止まらない")


def size(ch, w, h, scale, mobile):
    ch.ws.call("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": scale, "mobile": mobile})


# ── アイコンとフィーチャーグラフィック ─────────────────────────────────
def art(ch, url, what):
    size(ch, 1024, 500, 1, False)
    ch.goto(url + "art.html", ready="complete|undefined")
    wait(ch, "window.__ready!=='wait'", "字")
    if ch.ev("window.__ready") != "ok":
        raise SystemExit("字が読めない")
    if "icon" in what:
        data = base64.b64decode(ch.ev("icon(512,0.62)").split(",", 1)[1])
        write("icon-512.png", data, (512, 512, 8, 6), 1024 * 1024)
    if "feature" in what:
        ch.ev("document.getElementById('feature').hidden=false")
        box = ch.ev("[...document.querySelectorAll('[data-keep]')].map(e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]})")
        for l, t, r, b in box:
            if l < 1024 * KEEP or r > 1024 * (1 - KEEP) or t < 500 * KEEP or b > 500 * (1 - KEEP):
                raise SystemExit("端の %d%% に大事なものがある: %s" % (KEEP * 100, box))
        write("feature-1024x500.png", settled(ch), (1024, 500, 8, 2), 15 * 1024 * 1024)


# ── スクリーンショット ──────────────────────────────────────────
PLACE = r"""(s=>{let i=0;for(const c of s.replace(/\s+/g,'')){if(!/[0-9]/.test(c))put(c==='('?'lp':c===')'?'rp':c,i);i++}render()})(%s)"""


def touch(ch, kind, x=None, y=None):
    ch.ws.call("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if x is None else [{"x": x, "y": y, "id": 1}]})


def shots(ch, url):
    ui = UI(ch, url + "index.html", [], "store")
    size(ch, W, H, SCALE, True)
    ch.ws.call("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 1})
    ch.ws.call("Emulation.setScrollbarsHidden", {"hidden": True})      # 端末では動かしたときだけ出る
    ch.on_new_document(CLOCK)
    ui.open()
    save = ui.ev(SAVE)
    for lang in LANGS:
        def begin(daily=DAYS):
            ui.open(save, lang=lang, daily=daily, agg=AGG)
            ch.ev("document.fonts.ready.then(()=>{window.__fonts=1})")
            wait(ch, "window.__fonts===1", "字")

        def keep(name):
            data = settled(ch)
            bad = ui.ev("[HAS_DEV,G.dev,!!document.getElementById('devpanel'),LANG!==%s,document.documentElement.scrollWidth>innerWidth]" % json.dumps(lang))
            if any(bad) or ui.errors():
                raise SystemExit("%s/%s: 開発者・言語・はみ出し・JS エラー: %s %s" % (lang, name, bad, ui.errors()))
            write("screenshots/%s/%s.png" % (lang, name), data, (W * SCALE, H * SCALE, 8, 2), 8 * 1024 * 1024)

        # 1. 解いている途中: クラシック 107 問目 8 2 8 1。残りの + を、指で 8 と 1 の間へ運んでいる
        begin()
        ui.ev("start('course')")
        ui.ev(PLACE % json.dumps("8*(2/81)"))
        x, y = ui.ev("(()=>{const r=document.querySelector('.chip[data-op=\"+\"]').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
        touch(ch, "touchStart", x, y)
        for k in range(1, 13):                                         # 枠は運ぶ間に開いて動くので、行き先は毎回読み直す
            tx, ty = ui.ev("(()=>{const z=document.querySelector('#expr .zone[data-p=\"6\"]').getBoundingClientRect();return [z.left+z.width/2,z.top+z.height/2+GHOST_LIFT]})()")
            touch(ch, "touchMove", x + (tx - x) * k / 12, y + (ty - y) * k / 12)
            time.sleep(0.03)
        keep("01-solving")
        # 2. 正解: そのまま指を離す
        ui.ev("__adv(47000)")
        touch(ch, "touchEnd")
        wait(ch, "solved&&!$('wnext').classList.contains('hide')", "正解")
        keep("02-solved")
        # 3. デイリーを解いた後（みんなの結果）
        begin()
        ui.click("m-daily")
        ui.ev("__adv(72000)")
        ui.ev("__solve()")
        wait(ch, "!!dayRecord()&&!$('aggbox').classList.contains('hide')", "みんなの結果")
        wait(ch, "__TOASTS.length===0||!document.querySelector('.toast.on,.toast.show,#toast.on,#toast.show')", "知らせが消える")
        keep("03-daily")
        # 4. ホーム（デイリーを解いた日）
        done = dict(DAYS, days=dict(DAYS["days"], **{str(DAILY_NO): {"r": "s", "t": 72, "h": 0, "sh": 0, "sent": 1, "ok": 1}}))
        begin(done)
        keep("04-home")
        # 5. 遊び方。見本の盤は動き続けるので、記号を置くところで止める
        begin()
        ui.ev("go('help')")
        ui.ev("document.getAnimations().forEach(a=>{a.pause();a.currentTime=2200})")
        keep("05-help")
        # 6. 統計
        begin()
        ui.ev("go('stats')")
        keep("06-stats")


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(errors="backslashreplace")
    what = sys.argv[1:] or ["icon", "feature", "shots"]
    if set(what) - {"icon", "feature", "shots"}:
        raise SystemExit(__doc__)
    tmp = tempfile.mkdtemp(prefix="solve10-store-")
    www = os.path.join(tmp, "www")
    srv = ch = None
    try:
        subprocess.run([sys.executable, os.path.join(ROOT, "make10.py"), "app", "--out", www], check=True, stdout=subprocess.DEVNULL)
        shutil.copy(os.path.join(HERE, "art.html"), www)
        srv = cdp.serve(www, PORT)
        ch = cdp.Chrome(CHROME_PORT, os.path.join(tmp, "profile"))
        url = "http://127.0.0.1:%d/" % PORT
        if {"icon", "feature"} & set(what):
            art(ch, url, what)
        if "shots" in what:
            shots(ch, url)
    finally:
        if ch:
            ch.close()
        if srv:
            srv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
