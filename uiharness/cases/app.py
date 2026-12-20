# -*- coding: utf-8 -*-
"""アプリ（Capacitor）の中かの判定と、アプリの戻るボタン（11.48。APP-PLAN 4・6 章）。

- Web（window.Capacitor が無い）: IS_APP は偽・html に app が無い・戻るボタンをつながない・ブラウザーの「戻る」（goBack）は今までどおり
  （開発者パネルとギブアップの確認は閉じない）
- アプリ（Capacitor の偽物を読み込みの最初に入れる。isNativePlatform が真）: IS_APP は真・html に app・App の backButton を 1 回だけつなぐ。
  戻るボタンで: ヒントの確認を閉じる → 問題の画面からホーム・設定は入る前の画面・統計と遊び方は設定 → ホームで「もう一度タップでゲームを終了します」、
  もう一度で exitApp。ギブアップの確認と開発者パネルは閉じるだけ
- Capacitor の偽物が isNativePlatform で偽を返す（Web で Capacitor の JS だけを読んだとき）なら、アプリとみなさない
- 土台の設定（app/）: 縦向き固定・textZoom 100・振動の権限・WebView の中の名前 app.make10.app・状態バーの色・鍵を Git に入れない
- ホーム画面のアイコンと起動画面（11.60）: アダプティブアイコンの地 #121213・前景と単色（テーマのアイコン）・Android 7.x のアイコンが密度ごとの寸法の 32 ビット PNG・
  起動画面の地 #121213 と真ん中の絵・Capacitor の見本の splash.png が残らない・WebView の地 #121213（白く光らない）。Capacitor の部品は 8.4.3 以上（npm audit の critical）
- 開発者を外した組み立て（11.49。`python make10.py app --out 一時フォルダー`）: 印の所が外れ、HAS_DEV が false・開発者パネルと入る道と
  数字の太さの字（digits-wght）が無い・印の外に開発者の文が残らない。その組み立てを配って開き、JS エラー無しでホーム・問題を解く・
  ヒント・設定・遊び方・統計・本編の中のデイリー・戻るボタン（Capacitor の偽物）が動く・保存の dev が真でも開発者にならず、
  開発者の値も効かない・合い言葉の道も SKIP100 も無い（ふつうの「コードが違います」）・設定に開発者パネルの入口が無い
実機の動き（本物の戻るボタン・状態バー・終了）は人が確かめる（app/README.md）
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

from uiharness import cdp, ui as uilib

NAME = "アプリの中かの判定と戻るボタン"

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FAKE = ("window.__capL=[];window.__exit=0;window.Capacitor={isNativePlatform:()=>%s,getPlatform:()=>'android',"
        "Plugins:{App:{addListener:(n,f)=>{window.__capL.push([n,f]);return Promise.resolve({remove(){}})},exitApp:()=>{window.__exit++}}}};")
BACK = "window.__capL.find(x=>x[0]==='backButton')[1]()"
STATE = "[SCR,hcOpen(),$('gubox').classList.contains('show'),devOpen,window.__exit]"


APP_PORT = 8797   # 開発者を外した組み立てを配る（verify_ui.py の 8790 とは別）


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


def run(ui):
    # ── Web ──
    ui.open({"ci": 3, "cleared": 3, "dev": True})
    ui.check("Web: IS_APP は偽・html に app が無い・window.Capacitor が無い",
             ui.ev("[IS_APP,document.documentElement.classList.contains('app'),'Capacitor' in window]"), [False, False, False])
    ui.ev("go('home');devPanelShow(true);goBack()")
    ui.check("Web: ブラウザーの「戻る」（goBack）は今までどおり ―― ホームでは終了の確認のトーストで、開発者パネルは閉じない",
             ui.ev("[devOpen,$('toast').textContent===t('toast.exit_confirm')]"), [True, True])

    # ── アプリ ──
    for native in (True, False):
        sid = ui.c.on_new_document(FAKE % ("true" if native else "false"))
        try:
            ui.open({"ci": 3, "cleared": 3, "dev": True}, hconf=None)
            if not native:
                ui.check("Capacitor の JS があっても isNativePlatform が偽なら、アプリとみなさない（IS_APP 偽・app 無し・つながない）",
                         ui.ev("[IS_APP,document.documentElement.classList.contains('app'),window.__capL.length]"), [False, False, 0])
                continue
            ui.check("アプリ: IS_APP は真・html に app・App の backButton を 1 回だけつなぐ",
                     ui.ev("[IS_APP,document.documentElement.classList.contains('app'),window.__capL.map(x=>x[0])]"), [True, True, ["backButton"]])
            seq = []
            ui.ev("go('home');start('course')")
            ui.click("hint")
            time.sleep(0.2)
            seq.append(ui.ev(STATE))
            for _ in range(2):
                ui.ev(BACK)
                time.sleep(0.1)
                seq.append(ui.ev(STATE))
            ui.check("アプリの戻るボタン: ヒントの確認を閉じる（問題の画面のまま）→ もう一度でホーム",
                     [x[:2] for x in seq], [["play", True], ["play", False], ["home", False]])
            ui.ev("go('settings');go('stats')")
            seq = []
            for _ in range(2):
                ui.ev(BACK)
                seq.append(ui.ev("SCR"))
            ui.ev("go('home');start('course');go('settings')")
            ui.ev(BACK)
            seq.append(ui.ev("SCR"))
            ui.check("アプリの戻るボタン: 統計 → 設定 → 入る前の画面（ホーム）・問題の画面から入った設定 → 問題の画面", seq, ["settings", "home", "play"])
            ui.ev("go('home');dlyOpen()")
            time.sleep(0.2)
            ui.ev("$('dgiveup').click()")
            time.sleep(0.2)
            a = ui.ev(STATE)
            ui.ev(BACK)
            b = ui.ev(STATE)
            ui.check("アプリの戻るボタン: 本編の中のデイリーのギブアップの確認を閉じるだけ（問題の画面のまま・ギブアップしない）",
                     [a[:3], b[:3], ui.ev("dayRecord()")], [["play", False, True], ["play", False, False], None])
            ui.ev("go('home');devPanelShow(true)")
            ui.ev(BACK)
            ui.check("アプリの戻るボタン: 開発者パネルを閉じるだけ（ホームのまま・終了の確認を出さない）", ui.ev(STATE)[::3], ["home", False])
            ui.ev("$('toast')&&$('toast').classList.remove('show')")
            ui.ev(BACK)
            first = [ui.ev("$('toast').textContent"), ui.ev("window.__exit")]
            ui.ev(BACK)
            ui.check("アプリの戻るボタン: ホームで 1 回目は「もう一度タップでゲームを終了します」、2.5 秒の中のもう一度で exitApp を 1 回",
                     [first, ui.ev("window.__exit")], [[ui.ev("t('toast.exit_confirm')"), 0], 1])
            ui.check_no_errors("アプリ: JS エラー 0")
        finally:
            ui.c.remove_on_new_document(sid)

    # ── 土台の設定（app/）──
    cfg = json.loads(read("app/capacitor.config.json"))
    man = read("app/android/app/src/main/AndroidManifest.xml")
    act = read("app/android/app/src/main/java/app/make10/MainActivity.java")
    strs = read("app/android/app/src/main/res/values/strings.xml")
    sty = read("app/android/app/src/main/res/values/styles.xml")
    ign = read(".gitignore")
    ui.check("土台: アプリの ID app.solve10（2026-12-18）・中身は www・WebView の中の名前 https://app.make10.app・状態バーの字は明るい（SystemBars DARK）",
             [cfg.get("appId"), cfg.get("webDir"), cfg.get("server", {}).get("androidScheme"), cfg.get("server", {}).get("hostname"),
              cfg.get("plugins", {}).get("SystemBars", {}).get("style")],
             ["app.solve10", "www", "https", "app.make10.app", "DARK"])
    # 2026-12-18: アプリの ID は app.solve10（Play Console のパッケージ名）。build.gradle の applicationId と strings.xml も合わせる。
    # namespace と Java の package（MainActivity の場所）は app.make10 のまま。WebView の中の名前 app.make10.app はサーバーの ALLOW_ORIGIN が受け付けるので替えない
    gra = read("app/android/app/build.gradle")
    ui.check("土台（2026-12-18）: applicationId・package_name・custom_url_scheme は app.solve10、namespace と MainActivity の package は app.make10 のまま",
             ['applicationId "app.solve10"' in gra, 'namespace = "app.make10"' in gra, "package app.make10;" in act,
              '<string name="package_name">app.solve10</string>' in strs, '<string name="custom_url_scheme">app.solve10</string>' in strs,
              '"app.make10"' in gra.replace('namespace = "app.make10"', "")],
             [True, True, True, True, True, False])
    # 11.56: 遊ぶ人に見える名前は Solve10（ホーム画面のアイコンの下の名前）。アプリの ID・WebView の中の名前は make10 のまま（上）
    ui.check("土台（11.56）: アプリの名前は Solve10（appName・app_name・title_activity_main）。パッケージの名前は 2026-12-18 から app.solve10",
             [cfg.get("appName"), '<string name="app_name">Solve10</string>' in strs,
              '<string name="title_activity_main">Solve10</string>' in strs, '<string name="package_name">app.solve10</string>' in strs],
             ["Solve10", True, True, True])
    ui.check("土台: 縦向き固定・振動の権限・textZoom 100・状態バーと下のバーと窓の地と起動画面の地（11.60）の色 #121213",
             ['android:screenOrientation="portrait"' in man, "android.permission.VIBRATE" in man, "setTextZoom(100)" in act,
              sty.count(">#FF121213<")], [True, True, True, 4])
    # 11.55: Android 15 から statusBarColor・navigationBarColor は効かず、帯の裏は窓の地（SystemBars が windowBackground の色で塗る）。
    # 3 つのボタンの帯の半透明の膜を外す。字と印は明るいまま
    ui.check("土台（11.55）: 窓の地 windowBackground が #121213・帯の膜を外す（enforceNavigationBarContrast・enforceStatusBarContrast が false）・帯の字と印は明るい・黒の地が残らない",
             ['name="android:windowBackground">#FF121213<' in sty, 'name="android:enforceNavigationBarContrast" tools:targetApi="29">false<' in sty,
              'name="android:enforceStatusBarContrast" tools:targetApi="29">false<' in sty, 'name="android:windowLightStatusBar">false<' in sty,
              'name="android:windowLightNavigationBar" tools:targetApi="27">false<' in sty, "@android:color/black" in sty], [True] * 5 + [False])
    icons(ui, cfg, sty)
    ui.check("土台: www/（生成物）と署名の鍵（*.jks・*.keystore・keystore.properties）を Git に入れない",
             [x in ign.split() for x in ("app/www/", "*.jks", "*.keystore", "keystore.properties")], [True] * 4)

    stripped(ui)


def png_size(rel):
    """(幅, 高さ, 色の型)。無ければ None"""
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        head = f.read(26)
    return (int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big"), head[25]) if head[:8] == b"\x89PNG\r\n\x1a\n" else "not png"


def icons(ui, cfg, sty):
    """ホーム画面のアイコンと起動画面（11.60）。絵は store/make.py android が作る（盤が安全な範囲の円の中かは、そちらが画素で見る）"""
    res = "app/android/app/src/main/res/"
    dens = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}
    got, want = [], []
    for name, d in dens.items():
        for file, dp in (("mipmap-%s/ic_launcher_foreground.png", 108), ("mipmap-%s/ic_launcher_monochrome.png", 108),
                         ("mipmap-%s/ic_launcher.png", 48), ("mipmap-%s/ic_launcher_round.png", 48), ("drawable-%s/splash_icon.png", 288)):
            n = round(dp * d)
            got.append((file % name, png_size(res + file % name)))
            want.append((file % name, (n, n, 6)))
    ui.check("アイコン（11.60）: 前景・単色・7.x のアイコン（角丸と円）・起動画面の絵が、密度ごとの寸法の 32 ビット PNG", got, want)
    adaptive = [read(res + "mipmap-anydpi-v26/%s.xml" % f) for f in ("ic_launcher", "ic_launcher_round")]
    ui.check("アイコン（11.60）: アダプティブアイコン（ふつうと丸）の地は色 #121213・前景・単色（テーマのアイコン）",
             ['<color name="ic_launcher_background">#121213</color>' in read(res + "values/ic_launcher_background.xml")]
             + [all(x in a for x in ('<background android:drawable="@color/ic_launcher_background"/>',
                                     '<foreground android:drawable="@mipmap/ic_launcher_foreground"/>',
                                     '<monochrome android:drawable="@mipmap/ic_launcher_monochrome"/>')) for a in adaptive], [True] * 3)
    left = sorted(os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, "/") for dp, _, fs in os.walk(os.path.join(ROOT, res)) for f in fs
                  if f.startswith("splash.") or (f.startswith("ic_launcher") and f.endswith(".xml") and "anydpi" not in dp and "values" not in dp))
    launch = sty.split('name="AppTheme.NoActionBarLaunch"', 1)[1].split("</style>", 1)[0]
    ui.check("起動画面（11.60）: 地 #121213 と真ん中の絵（splash_icon）・後の型は AppTheme.NoActionBar・帯の字と印は明るい・"
             "Capacitor の見本（白い地の splash.png・使わない見本のアイコンの部品）が残らない・WebView の地 #121213",
             ['name="windowSplashScreenBackground">#FF121213<' in launch, 'name="windowSplashScreenAnimatedIcon">@drawable/splash_icon<' in launch,
              'name="postSplashScreenTheme">@style/AppTheme.NoActionBar<' in launch, 'name="android:windowLightStatusBar">false<' in launch,
              'name="android:windowLightNavigationBar" tools:targetApi="27">false<' in launch, "@drawable/splash<" in sty, left, cfg.get("backgroundColor")],
             [True] * 5 + [False, [], "#121213"])
    deps = json.loads(read("app/package.json"))
    cap = {k: v for k, v in {**deps["dependencies"], **deps["devDependencies"]}.items() if k in ("@capacitor/android", "@capacitor/core", "@capacitor/cli")}
    ver = lambda v: tuple(int(x) for x in v.split("."))
    ui.check("Capacitor の部品（11.60）: android・core・cli が同じ版で、8.4.3 以上の 8.x（npm audit の critical GHSA-rvm3-566m-v7fv）・lock も同じ版",
             [len(cap), len(set(cap.values())), all((8, 4, 3) <= ver(v) < (9,) for v in cap.values()),
              [json.loads(read("app/package-lock.json"))["packages"]["node_modules/" + k]["version"] for k in sorted(cap)]],
             [3, 1, True, [cap[k] for k in sorted(cap)]])


def stripped(ui):
    """開発者を外した組み立て（11.49）"""
    tmp = tempfile.mkdtemp(prefix="make10-app-")
    srv = None
    try:
        r = subprocess.run([sys.executable, "-E", "make10.py", "app", "--out", tmp], cwd=ROOT, capture_output=True)
        out = r.stdout.decode("cp932", "replace")
        ui.check("外した組み立て: python make10.py app --out が通り、開発者の所を 11 か所外す（11.50 から進捗のリセットも）", [r.returncode, "11 か所外した" in out], [0, True])
        html = open(os.path.join(tmp, "index.html"), encoding="utf-8").read()
        src = read("docs/index.html")
        ui.check("外した組み立て: 印が残らない・HAS_DEV は false・開発者パネル・入口・合い言葉の道・SKIP100・寸法のスライダーの手当てが無い",
                 [[m for m in ("/*DEV{*/", "/*}DEV*/", "<!--DEV{-->", "<!--}DEV-->") if m in html],
                  html.count("const HAS_DEV=false;"), "const HAS_DEV=true;" in html,
                  [w for w in ('id="devpanel"', 'id="dv-open', 'id="dv-', "devKey", "devOn(", "SKIP100", "renderDevPanel", "#devpanel{") if w in html]],
                 [[], 1, False, []])
        ui.check("外した組み立て: Web のページ（docs/）には印と HAS_DEV=true があり、外した組み立ては元より小さい",
                 [src.count("/*DEV{*/") + src.count("<!--DEV{-->"), "const HAS_DEV=true;" in src, len(html) < len(src)], [11, True, True])
        ui.check("外した組み立て: 写すのは 7 つ（数字の太さを動かすときだけの digits-wght.woff2 は写さない）",
                 sorted(os.path.relpath(os.path.join(d, f), tmp).replace(os.sep, "/") for d, _, fs in os.walk(tmp) for f in fs),
                 sorted(["index.html", "fonts/oxanium/digits.woff2", "fonts/oxanium/OFL.txt", "fonts/zenkaku/OFL.txt",
                         "fonts/zenkaku/zk-400.woff2", "fonts/zenkaku/zk-500.woff2", "fonts/zenkaku/zk-700.woff2"]))
        srv = cdp.serve(tmp, APP_PORT)
        a = uilib.UI(ui.c, "http://127.0.0.1:%d/index.html" % APP_PORT, ui.results, ui.viewport)
        a.case = ui.case
        a.open({"ci": 3, "cleared": 120, "dev": True, "devGate": 1, "devVars": {"tenScaleN": 7, "tenScaleC": 7, "dur": 999}})   # 10 の倍率は 11.52 から形で 2 つ
        ui.check("外した組み立て: 保存の dev が真でも開発者にならない・開発者の値は効かない・パネルも入口も無い・版は同じ",
                 a.ev("[HAS_DEV,G.dev,G.devVars.tenScaleN,getComputedStyle(document.documentElement).getPropertyValue('--tenScale').trim(),"
                      "!!document.getElementById('devpanel'),!!document.getElementById('dv-open-row'),APP_VERSION]"),
                 [False, False, 7, "3.5" if ui.viewport == "compact" else "3", False, False, ui.ev("APP_VERSION")])
        a.ev("devKey=()=>%s" % json.dumps(uilib.DEV_TEST_HASH))
        got = []
        for w in (uilib.DEV_TEST_KEY, "skip100"):
            a.ev("go('home');$('codein').placeholder=t('home.code_placeholder');$('codein').value=%s;$('codego').click()" % json.dumps(w))
            time.sleep(0.3)
            got.append(a.ev("[G.dev,G.ci,$('codein').placeholder===t('home.code_bad')]"))
        ui.check("外した組み立て: 合い言葉の道も SKIP100 も無い（ふつうの「コードが違います」・進みは変わらない）",
                 got, [[False, 3, True], [False, 3, True]])
        for _ in range(9):
            a.ev("document.querySelector('#home .title').click()")
        ui.check("外した組み立て: 題を押しても開発者にならない", a.ev("G.dev"), False)
        a.ev("go('home');start('course')")
        time.sleep(0.3)
        a.click("hint")
        lv = a.ev("hintLv")
        a.solve()
        ui.check("外した組み立て: クラシックの問題を開き、ヒントを開いて、解ける（1 問進む）",
                 [lv, a.ev("solved"), a.ev("G.cleared")], [1, True, 121])
        seen = []
        for scr in ("settings", "help", "stats", "licenses"):
            a.ev("go(%s)" % json.dumps(scr))
            time.sleep(0.15)
            seen.append(a.ev("SCR"))
        ui.check("外した組み立て: 設定・遊び方・統計・ライセンス（11.55）が開く", seen, ["settings", "help", "stats", "licenses"])
        a.ev("go('home');dlyOpen()")
        time.sleep(0.3)
        ui.check("外した組み立て: 本編の中のデイリーが開く", a.ev("[SCR,MODE]"), ["play", "daily"])
        a.ev("go('home')")
        a.check_no_errors("外した組み立て: JS エラー 0（Web）")
        sid = ui.c.on_new_document(FAKE % "true")
        try:
            a.open({"ci": 3, "cleared": 3}, hconf=None)
            a.ev("go('home');start('course')")
            a.click("hint")
            time.sleep(0.2)
            seq = [a.ev("[SCR,hcOpen()]")]
            for _ in range(2):
                a.ev(BACK)
                time.sleep(0.1)
                seq.append(a.ev("[SCR,hcOpen()]"))
            a.ev("$('toast')&&$('toast').classList.remove('show')")
            a.ev(BACK)
            a.ev(BACK)
            ui.check("外した組み立て（アプリ）: 戻るボタンでヒントの確認を閉じる → ホーム → 2 回で終了",
                     [seq, a.ev("window.__exit")], [[["play", True], ["play", False], ["home", False]], 1])
            a.check_no_errors("外した組み立て（アプリ）: JS エラー 0")
        finally:
            ui.c.remove_on_new_document(sid)
    finally:
        if srv:
            srv.shutdown()
            srv.server_close()
        shutil.rmtree(tmp, ignore_errors=True)
