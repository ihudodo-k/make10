# -*- coding: utf-8 -*-
"""Play ストアの掲載情報の画像を作る（アイコン・フィーチャーグラフィック・スマホのスクリーンショット）。

    python store/make.py            # 全部を作り直す
    python store/make.py icon       # icon / feature / shots / android / listing で絞る

書くもの（store/ の中）
  icon-512.png              512×512・32 ビット。フィーチャーグラフィックの右の盤（金の 10・線・白の 1 2 3 4）を正方形にしたもの
  check/icon-48・96・192.png  ストアのアイコンを縮めた写し（小さく出たときに読めるかを見るため）
  feature-1024x500.png      1024×500。透明なし
  screenshots/<言語>/       1080×1920。透明なし。説明なしの本物の画面（言語は LANGS の 6 つ。画面はその言語で写す）
  captioned/<言語>/         1080×1920。透明なし。上に見出しと補足・下に本物の画面を角の丸い枠に縮めて置いたもの
  check/crop-*.png          アダプティブアイコンを、ランチャーの形（円・スクワークル・角丸・しずく）で切り抜いた写し

listing は書かずに確かめるだけ（store/listing/<言語>.md。Play ストアの掲載の文。人が書く）
  アプリ名が Solve10 で 30 字以内・短い説明 80 字以内・詳しい説明 4,000 字以内（Play Console の上限）・感嘆の ! と ¡ が無いこと。文字数を出す

android で書くもの（app/android/app/src/main/res/ の中。11.60）
  mipmap-*dpi/ic_launcher_foreground.png   アダプティブアイコンの前景（108dp。地なし。地は values/ic_launcher_background.xml の色）
  mipmap-*dpi/ic_launcher_monochrome.png   テーマのアイコン（Android 13〜）の単色の形（白。ランチャーが色を付ける）
  mipmap-*dpi/ic_launcher.png・ic_launcher_round.png   アダプティブアイコンの無い Android 7.x のアイコン（48dp。角丸の正方形と円）
  drawable-*dpi/splash_icon.png            起動画面の真ん中の絵（288dp。地なし。styles.xml の windowSplashScreenAnimatedIcon）

- スクリーンショットは**本物の画面**: `make10.py app` が作るアプリの中身（開発者の所を外したもの）を一時フォルダーに作って headless Chrome で開き、
  360×640 の 3 倍で写す。途中の画面は、本物のタッチ（CDP）で記号を運んでいる瞬間
- **遊んだ記録は見本**（下の SAVE・DAYS）。みんなの結果の数は Web のデイリーの見本 agg=demo と同じ。集計のサーバーへは送らない（uiharness/ui.py が止める）
- 時計（Date と performance.now）は止めて手で進め、乱数も使わないので、何度作っても同じ画像になる（Chrome の版が変わると、字の縁が少し変わることがある）
  ただし説明つきの画像は、1 枚ごとに 2 通りの絵のどちらかになることがある（2026-12-21 に見た。枠の下の端の約 28 行で、色の差は 5 まで。
  説明なしの画像は毎回同じ。元の道具でも起きていた。描画のスレッドを 1 本にしても、先に canvas で縮めても止まらなかった）
- 字: 数字は docs/fonts/oxanium/ の M10 Digits。Zen Kaku Gothic New は見出しの漢字がページの絞った字に無いので、
  make10.py fonts と同じ google/fonts のコミットの元の TTF（SHA-256 を確かめる。手元に無ければ取りに行く）を一時フォルダーに写して使う。
  見出しと補足は、Chrome が実際に使った字が Zen Kaku Gothic New と M10 Digits だけであることを確かめる（端末の字に落ちていない）
- 標準ライブラリと uiharness だけで動く。絵の元は art.html
"""
import base64
import json
import math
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
import make10                      # noqa: E402  （字の元の TTF を取る _zk_fetch だけを使う）

PORT, CHROME_PORT = 8841, 9441
LANGS = ("en", "ja", "es", "pt-BR", "de", "fr")   # 画面の言語（?lang=）と、フォルダーの名前
W, H, SCALE = 360, 640, 3          # 1080×1920（9:16）。ストアの小さな表示でも字が読める、いちばん詰まった形
KEEP = 0.10                        # フィーチャーグラフィックの端のこの割合には、大事なものを置かない

# ── アイコンの盤 ───────────────────────────────────────────────
# 盤の色のある所（外形の対角線）を、アダプティブアイコンの 108dp の層の中で 62dp にする（安全な範囲は真ん中の直径 66dp の円）。
# ストアのアイコンは、ランチャーに見える真ん中の 72dp を 512px にしたものと同じ割合
ICON_DIAG, SAFE, VISIBLE, LAYER = 62, 66, 72, 108
# 盤の形（art.html の .board の変数）。フィーチャーグラフィックは lw .025・la 50%・nu 1・ng .4・太さ 480 のまま。
# アイコンは 48px に縮めると線が消え（0.25px）、1 2 3 4 が細くにじんだので（2026-12-21 に 48・96・192 の写しで見た）、
# 線を 4 倍の太さで 80% の白に・数字を 1.25 倍・間を .3 に詰め・数字の太さを 600（同じ Oxanium の可変の字）にした。金の 10 は 480 のまま
ICON = {"lw": .1, "la": "80%", "nu": 1.25, "ng": .3, "nwt": 600}
SHRINK = (48, 96, 192)
DENSITY = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}
RES = "app/android/app/src/main/res"
SPLASH, SPLASH_SAFE = 288, 192     # 起動画面の絵（地なし）は 288dp で、大事な所は真ん中の直径 192dp の円に（Android 12 の決まり）
CROPS = ("circle", "squircle", "rounded", "teardrop")

# ── 説明つきのスクリーンショット ─────────────────────────────────────
# en と ja の文はユーザーが決めた（2026-12-21）。変えない。es・pt-BR・de・fr は en を訳したもの（2026-12-21。I18N-GLOSSARY の言葉・呼びかけ方。
# モードの名前と「10 を作る」の言い方（Haz 10・Faça 10・Bilde 10・Fais 10）はアプリの遊び方の訳と同じ。数の 1000 はアプリのホームの「/ 1000」と同じく区切りなし）。
# 金は GOLD の画面の見出しの「10」だけ（02 は画面の中の 10 が金なので見出しは白）
SYMBOLS = "+ \u2212 \u00d7 \u00f7 ^ ! ( )"
CAPTIONS = {
    "01-solving": {"en": ("Four digits. Make 10.", ""), "ja": ("4つの数字で、10を作る", ""),
                   "es": ("Cuatro números. Haz 10.", ""), "pt-BR": ("Quatro números. Faça 10.", ""),
                   "de": ("Vier Zahlen. Bilde 10.", ""), "fr": ("Quatre nombres. Fais 10.", "")},
    "02-solved": {"en": ("Exactly 10. Solved.", ""), "ja": ("ちょうど10で、正解", ""),
                  "es": ("Exactamente 10. Resuelto.", ""), "pt-BR": ("Exatamente 10. Resolvido.", ""),
                  "de": ("Genau 10. Gelöst.", ""), "fr": ("Exactement 10. Résolu.", "")},
    "03-daily": {"en": ("A new puzzle every day", "Same puzzle for everyone"), "ja": ("毎日1問", "みんなと同じ問題"),
                 "es": ("Un acertijo nuevo cada día", "El mismo acertijo para todos"),
                 "pt-BR": ("Um enigma novo todo dia", "O mesmo enigma para todos"),
                 "de": ("Jeden Tag ein neues Rätsel", "Dasselbe Rätsel für alle"),
                 "fr": ("Une énigme chaque jour", "La même énigme pour tous")},
    "04-home": {"en": ("1,000 Classic puzzles", "Plus Free Play and Challenge"), "ja": ("クラシック1000問", "フリープレイと挑戦も"),
                "es": ("1000 acertijos en Clásico", "Y también Juego libre y Desafío"),
                "pt-BR": ("1000 enigmas no Clássico", "E também Jogo livre e Desafio"),
                "de": ("1000 Rätsel in Klassisch", "Dazu Freies Spiel und Herausforderung"),
                "fr": ("1000 énigmes en Classique", "Et aussi Jeu libre et Défi")},
    "05-help": {"en": (SYMBOLS, "Simple rules, deep puzzles"),
                "ja": ("\uff0b \u2212 \u00d7 \u00f7 ^ ! ( )", "決まりは少なく、奥は深い"),
                "es": (SYMBOLS, "Reglas sencillas, acertijos profundos"), "pt-BR": (SYMBOLS, "Regras simples, enigmas profundos"),
                "de": (SYMBOLS, "Einfache Regeln, knifflige Rätsel"), "fr": (SYMBOLS, "Règles simples, énigmes profondes")},
    "06-stats": {"en": ("Watch your progress", ""), "ja": ("積み重ねが見える", ""),
                 "es": ("Sigue tu progreso", ""), "pt-BR": ("Acompanhe seu progresso", ""),
                 "de": ("Verfolge deinen Fortschritt", ""), "fr": ("Suis tes progrès", "")},
}
GOLD = {"01-solving"}
FACTORIAL = {"05-help"}            # この見出しの ! は階乗の記号。ほかの文に ! は使わない
CAP_MARGIN, H1_MAX, H2_MAX = 72, 84, 40   # 見出しと補足の左右の余白（px）と、字の大きさの上限。言語ごとに 6 枚で同じ大きさにする
                                          # （いちばん長い文が余白の内側に収まる大きさ。上限より大きくはしない）
CAP_FONTS = ("Zen Kaku Gothic New", "M10 Digits")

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


def write(rel, data, want, limit=8 * 1024 * 1024):
    """rel はリポジトリの一番上からの場所"""
    got = png_info(data)
    if got != want or len(data) > limit:
        raise SystemExit("%s が決まりと違う: %s・%d バイト（決まり %s・%d バイトまで）" % (rel, got, len(data), want, limit))
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    print("  %-46s %d×%d  %s バイト" % (rel, got[0], got[1], format(len(data), ",")))


def durl(data):
    return "data:image/png;base64," + base64.b64encode(data).decode()


def undurl(u):
    return base64.b64decode(u.split(",", 1)[1])


def aev(ch, expr):
    """Promise を待つ ev"""
    r = ch.ws.call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
    if "exceptionDetails" in r:
        raise SystemExit("JS 例外: %s  式: %s" % (json.dumps(r["exceptionDetails"], ensure_ascii=False)[:400], expr[:100]))
    return r["result"].get("value")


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


def transparent(ch, on):
    """写すときの地を透明にする（アイコンの層）。切ると窓の既定の白に戻る"""
    ch.ws.call("Emulation.setDefaultBackgroundColorOverride", {"color": {"r": 0, "g": 0, "b": 0, "a": 0}} if on else {})


def open_art(ch, url):
    size(ch, 1024, 500, 1, False)
    ch.goto(url + "art.html", ready="complete|undefined")
    wait(ch, "window.__ready!=='wait'", "字")
    if ch.ev("window.__ready") != "ok":
        raise SystemExit("字が読めない")


def used_fonts(ch, selector):
    """Chrome がその要素の字に実際に使った字の名前（端末の字に落ちていないかを見る）"""
    ch.ws.call("DOM.enable")
    ch.ws.call("CSS.enable")
    root = ch.ws.call("DOM.getDocument", {"depth": 0})["root"]["nodeId"]
    node = ch.ws.call("DOM.querySelector", {"nodeId": root, "selector": selector})["nodeId"]
    fonts = ch.ws.call("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]
    return {f["familyName"]: f["glyphCount"] for f in fonts}


# ── アイコン ──────────────────────────────────────────────────
def shoot_layer(ch, n, o):
    size(ch, n, n, 1, False)
    ch.ev("layer(%s)" % json.dumps(o))
    return settled(ch)


def board_box(ch):
    """盤の色のある所の外形を、--u を 1 とした単位で返す（大きく 1 回写して測る）"""
    u, p, n = 200, 100, 1200
    b = aev(ch, "ink(%s)" % json.dumps(durl(shoot_layer(ch, n, dict(ICON, u=u, x=p, y=p)))))
    return [(b["x0"] - p) / u, (b["y0"] - p) / u, (b["x1"] - p) / u, (b["y1"] - p) / u]


def render(ch, box, n, diag, safe=None, **kw):
    """n×n に、盤の外形の対角線が diag px になるように真ん中に置いて写す。色のある所が真ん中から 1px 以内・半径 safe の円の中かを確かめる"""
    bx0, by0, bx1, by1 = box
    u = diag / math.hypot(bx1 - bx0, by1 - by0)
    o = dict(ICON, u=u, x=n / 2 - (bx0 + bx1) / 2 * u, y=n / 2 - (by0 + by1) / 2 * u)
    data = shoot_layer(ch, n, o)                     # 測るのは地なしで
    b = aev(ch, "ink(%s,%r,%r)" % (json.dumps(durl(data)), n / 2, n / 2))
    off = max(abs((b["x0"] + b["x1"]) / 2 - n / 2), abs((b["y0"] + b["y1"]) / 2 - n / 2))
    if off > 1 or b["far"] > (safe or diag / 2 + 2):
        raise SystemExit("盤が真ん中に無い・大きすぎる（%d px: ずれ %.1f・半径 %.1f）" % (n, off, b["far"]))
    if kw:
        data = shoot_layer(ch, n, dict(o, **kw))
    return data, b


def icon(ch, url):
    open_art(ch, url)
    transparent(ch, True)
    try:
        box = board_box(ch)
        data, b = render(ch, box, 512, 512 * ICON_DIAG / VISIBLE, safe=512 * SAFE / VISIBLE / 2, bg=True)
        data = undurl(aev(ch, "png(%s)" % json.dumps(durl(data))))
        write("store/icon-512.png", data, (512, 512, 8, 6), 1024 * 1024)
        for s in SHRINK:
            small = undurl(aev(ch, "png(%s,%d)" % (json.dumps(durl(data)), s)))
            write("store/check/icon-%d.png" % s, small, (s, s, 8, 6))
        print("  盤の外形 %d×%d px（512 の中）" % (b["x1"] - b["x0"], b["y1"] - b["y0"]))
    finally:
        transparent(ch, False)


def android(ch, url):
    """アプリのホーム画面のアイコンと起動画面の絵。前景は 108dp の層の真ん中、色のある所が直径 66dp の円の中（画素で確かめる）"""
    open_art(ch, url)
    transparent(ch, True)
    try:
        box = board_box(ch)
        for name, d in DENSITY.items():
            n = round(LAYER * d)
            fg, _ = render(ch, box, n, n * ICON_DIAG / LAYER, safe=n * SAFE / LAYER / 2)
            write("%s/mipmap-%s/ic_launcher_foreground.png" % (RES, name), undurl(aev(ch, "png(%s)" % json.dumps(durl(fg)))), (n, n, 8, 6))
            mono, _ = render(ch, box, n, n * ICON_DIAG / LAYER, safe=n * SAFE / LAYER / 2, mono=True)
            write("%s/mipmap-%s/ic_launcher_monochrome.png" % (RES, name), undurl(aev(ch, "png(%s)" % json.dumps(durl(mono)))), (n, n, 8, 6))
            s = round(48 * d)                                       # 7.x のアイコン。前景は縮めずに使える大きさで写し直す
            k = round(s * 44 / 48 / VISIBLE * LAYER)
            fk, _ = render(ch, box, k, k * ICON_DIAG / LAYER, safe=k * SAFE / LAYER / 2)
            for shape, file in (("square", "ic_launcher"), ("round", "ic_launcher_round")):
                write("%s/mipmap-%s/%s.png" % (RES, name, file), undurl(aev(ch, "legacy(%s,%s,%d)" % (json.dumps(durl(fk)), json.dumps(shape), s))), (s, s, 8, 6))
            n = round(SPLASH * d)
            sp, _ = render(ch, box, n, n * ICON_DIAG / LAYER, safe=n * SPLASH_SAFE / SPLASH / 2)
            write("%s/drawable-%s/splash_icon.png" % (RES, name), undurl(aev(ch, "png(%s)" % json.dumps(durl(sp)))), (n, n, 8, 6))
            if name == "xxxhdpi":
                for shape in CROPS:                                     # ランチャーの形で切り抜いた写し（見える 72dp を 288px に）
                    r = aev(ch, "crop(%s,%s,288)" % (json.dumps(durl(fg)), json.dumps(shape)))
                    if r["out"]:
                        raise SystemExit("前景が %s の形の外に出る: %d 点" % (shape, r["out"]))
                    write("store/check/crop-%s.png" % shape, undurl(r["png"]), (288, 288, 8, 6))
    finally:
        transparent(ch, False)


# ── フィーチャーグラフィック ───────────────────────────────────────
def feature(ch, url):
    open_art(ch, url)
    size(ch, 1024, 500, 1, False)
    ch.ev("show('feature')")
    box = ch.ev("[...document.querySelectorAll('[data-keep]')].map(e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]})")
    for l, t, r, b in box:
        if l < 1024 * KEEP or r > 1024 * (1 - KEEP) or t < 500 * KEEP or b > 500 * (1 - KEEP):
            raise SystemExit("端の %d%% に大事なものがある: %s" % (KEEP * 100, box))
    fonts = used_fonts(ch, "#name")
    if sorted(f.startswith(CAP_FONTS[0]) for f in fonts) != [False, True] or not all(f.startswith(CAP_FONTS) for f in fonts):
        raise SystemExit("名前の字が違う: %s" % fonts)
    write("store/feature-1024x500.png", settled(ch), (1024, 500, 8, 2), 15 * 1024 * 1024)


# ── スクリーンショット ──────────────────────────────────────────
PLACE = r"""(s=>{let i=0;for(const c of s.replace(/\s+/g,'')){if(!/[0-9]/.test(c))put(c==='('?'lp':c===')'?'rp':c,i);i++}render()})(%s)"""


def touch(ch, kind, x=None, y=None):
    ch.ws.call("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if x is None else [{"x": x, "y": y, "id": 1}]})


def shots(ch, url):
    """本物の画面を写す。説明なしの 12 枚を書き、{(言語, 名前): PNG} を返す"""
    raws = {}
    ui = UI(ch, url + "index.html", [], "store")
    size(ch, W, H, SCALE, True)
    ch.ws.call("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 1})
    ch.ws.call("Emulation.setScrollbarsHidden", {"hidden": True})      # 端末では動かしたときだけ出る
    clock = ch.on_new_document(CLOCK)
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
            write("store/screenshots/%s/%s.png" % (lang, name), data, (W * SCALE, H * SCALE, 8, 2))
            raws[lang, name] = data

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
    ch.remove_on_new_document(clock)
    ch.ws.call("Emulation.setTouchEmulationEnabled", {"enabled": False})
    return raws


def captions(ch, url, raws):
    """説明つきのスクリーンショット 12 枚。文が 1 行で収まり、端末の字に落ちていないことを 1 枚ずつ確かめる"""
    for name, by in CAPTIONS.items():
        for lang, (h1, h2) in by.items():
            text = h1 + h2
            if "\uff01" in text or "\u00a1" in text or ("!" in text and (name not in FACTORIAL or "!" in h2)):
                raise SystemExit("%s/%s: 感嘆の ! がある" % (lang, name))
    open_art(ch, url)
    size(ch, 1080, 1920, 1, False)
    for lang in LANGS:
        px, px2 = (min(top, math.floor(100 * (1080 - 2 * CAP_MARGIN) /
                                      max(ch.ev("capWidth(%s,%s)" % (json.dumps(i), json.dumps(CAPTIONS[n][lang][i - 1]))) for n in CAPTIONS)))
                   for i, top in ((1, H1_MAX), (2, H2_MAX)))
        print("  字 %s: 見出し %d px・補足 %d px" % (lang, px, px2))
        for name, by in CAPTIONS.items():
            h1, h2 = by[lang]
            aev(ch, "caption(%s,%s,%s,%d,%d,%s)" % (json.dumps(h1), json.dumps(h2), json.dumps(name in GOLD), px, px2, json.dumps(durl(raws[lang, name]))))
            ch.ev("document.fonts.ready")
            bad = ch.ev("capCheck(%d)" % CAP_MARGIN)
            for sel in ("#h1", "#h2") if h2 else ("#h1",):
                fonts = used_fonts(ch, sel)            # 名前は "Zen Kaku Gothic New Medium" のように太さが付くことがある
                if not all(f.startswith(CAP_FONTS) for f in fonts) or not any(f.startswith(CAP_FONTS[0]) for f in fonts):
                    bad.append("%s の字: %s" % (sel, fonts))
            if bad:
                raise SystemExit("%s/%s: 文が収まらない・字が違う: %s" % (lang, name, bad))
            write("store/captioned/%s/%s.png" % (lang, name), settled(ch), (1080, 1920, 8, 2))


# ── 掲載の文 ─────────────────────────────────────────────────
LIMITS = {"title": 30, "short": 80, "full": 4000}   # Play Console の上限（字）


def listing():
    """store/listing/<言語>.md を読んで確かめる。## title・## short・## full の下の文（前後の空白を除く）を数える"""
    import re
    for lang in LANGS:
        path = os.path.join(HERE, "listing", lang + ".md")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        parts = dict(re.findall(r"^## (\w+)\n(.*?)(?=^## |\Z)", text, re.M | re.S))
        if set(parts) != set(LIMITS):
            raise SystemExit("%s: 節が違う: %s" % (path, sorted(parts)))
        got = {k: v.strip() for k, v in parts.items()}
        bad = [k for k in LIMITS if not got[k] or len(got[k]) > LIMITS[k]]
        if got["title"] != "Solve10":
            bad.append("名前が Solve10 でない")
        # 感嘆: 文字のすぐ後の !・全角の！・¡（I18N-GLOSSARY 4 章。「! (factorials)」のような記号の ! は別）
        bang = re.findall(r"\w!|！|¡", got["short"] + got["full"])
        if bad or bang or any(ord(c) < 32 and c not in "\n" for c in text):
            raise SystemExit("%s: 決まりと違う: %s %s" % (lang, bad, bang))
        print("  %-6s アプリ名 %d・短い説明 %d・詳しい説明 %s 字" % (lang, len(got["title"]), len(got["short"]), format(len(got["full"]), ",")))


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(errors="backslashreplace")
    what = sys.argv[1:] or ["icon", "feature", "shots", "android", "listing"]
    if set(what) - {"icon", "feature", "shots", "android", "listing"}:
        raise SystemExit(__doc__)
    if "listing" in what:
        listing()
        what = [w for w in what if w != "listing"]
        if not what:
            return
    tmp = tempfile.mkdtemp(prefix="solve10-store-")
    www = os.path.join(tmp, "www")
    srv = ch = None
    try:
        subprocess.run([sys.executable, os.path.join(ROOT, "make10.py"), "app", "--out", www], check=True, stdout=subprocess.DEVNULL)
        shutil.copy(os.path.join(HERE, "art.html"), www)
        shutil.copy(os.path.join(ROOT, "docs", "fonts", "oxanium", "digits-wght.woff2"), os.path.join(www, "fonts", "oxanium"))
        os.makedirs(os.path.join(www, "fonts", "store"))
        for w in (500, 700):
            shutil.copy(make10._zk_fetch(*make10.ZK_SRC[w]), os.path.join(www, "fonts", "store", "zk-%d.ttf" % w))
        srv = cdp.serve(www, PORT)
        ch = cdp.Chrome(CHROME_PORT, os.path.join(tmp, "profile"))
        url = "http://127.0.0.1:%d/" % PORT
        if "icon" in what:
            icon(ch, url)
        if "android" in what:
            android(ch, url)
        if "feature" in what:
            feature(ch, url)
        if "shots" in what:
            captions(ch, url, shots(ch, url))
    finally:
        if ch:
            ch.close()
        if srv:
            srv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
