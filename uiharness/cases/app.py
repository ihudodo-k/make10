# -*- coding: utf-8 -*-
"""アプリ（Capacitor）の中かの判定と、アプリの戻るボタン（11.48。APP-PLAN 4・6 章）。

- Web（window.Capacitor が無い）: IS_APP は偽・html に app が無い・戻るボタンをつながない・ブラウザーの「戻る」（goBack）は今までどおり
  （開発者パネルとギブアップの確認は閉じない）
- アプリ（Capacitor の偽物を読み込みの最初に入れる。isNativePlatform が真）: IS_APP は真・html に app・App の backButton を 1 回だけつなぐ。
  戻るボタンで: ヒントの確認を閉じる → 問題の画面からホーム・設定は入る前の画面・統計と遊び方は設定 → ホームで「もう一度タップでゲームを終了します」、
  もう一度で exitApp。ギブアップの確認と開発者パネルは閉じるだけ
- Capacitor の偽物が isNativePlatform で偽を返す（Web で Capacitor の JS だけを読んだとき）なら、アプリとみなさない
- 土台の設定（app/）: 縦向き固定・textZoom 100・振動の権限・WebView の中の名前 app.make10.app・状態バーの色・鍵を Git に入れない
実機の動き（本物の戻るボタン・状態バー・終了）は人が確かめる（app/README.md）
"""
import json
import os
import time

NAME = "アプリの中かの判定と戻るボタン"

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FAKE = ("window.__capL=[];window.__exit=0;window.Capacitor={isNativePlatform:()=>%s,getPlatform:()=>'android',"
        "Plugins:{App:{addListener:(n,f)=>{window.__capL.push([n,f]);return Promise.resolve({remove(){}})},exitApp:()=>{window.__exit++}}}};")
BACK = "window.__capL.find(x=>x[0]==='backButton')[1]()"
STATE = "[SCR,hcOpen(),$('gubox').classList.contains('show'),devOpen,window.__exit]"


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
    sty = read("app/android/app/src/main/res/values/styles.xml")
    ign = read(".gitignore")
    ui.check("土台: アプリの ID app.make10・中身は www・WebView の中の名前 https://app.make10.app・状態バーの字は明るい（SystemBars DARK）",
             [cfg.get("appId"), cfg.get("webDir"), cfg.get("server", {}).get("androidScheme"), cfg.get("server", {}).get("hostname"),
              cfg.get("plugins", {}).get("SystemBars", {}).get("style")],
             ["app.make10", "www", "https", "app.make10.app", "DARK"])
    ui.check("土台: 縦向き固定・振動の権限・textZoom 100・状態バーと下のバーの色 #121213",
             ['android:screenOrientation="portrait"' in man, "android.permission.VIBRATE" in man, "setTextZoom(100)" in act,
              sty.count(">#121213<")], [True, True, True, 2])
    ui.check("土台: www/（生成物）と署名の鍵（*.jks・*.keystore・keystore.properties）を Git に入れない",
             [x in ign.split() for x in ("app/www/", "*.jks", "*.keystore", "keystore.properties")], [True] * 4)
