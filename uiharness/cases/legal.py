# -*- coding: utf-8 -*-
"""設定のプライバシーポリシーとライセンス（11.55。GAME-SPEC 5-0・APP-PLAN 5 章）。

- 設定の「その他」の節の終わり（統計の下・版の表示の上）に 2 行: プライバシーポリシー・ライセンス。6 つの言語の文（辞書と I18N-GLOSSARY の一覧どおり）
- プライバシーポリシー:
  - Web: https://make10.app/privacy/ を新しいタブで開く（window.open の _blank・noopener）。このページは移らない
  - アプリ（Capacitor の偽物）: AppLauncher の部品の openUrl で開く（端末のブラウザー）。window.open も appNav（ページを移す）も使わない。
    部品が開けなかった（completed が偽）・失敗した・部品が無いときだけ appNav（Capacitor 本体が外のホストへの移動を端末のブラウザーへ渡す）
- ライセンス: シート #licenses。Oxanium と Zen Kaku Gothic New の著作権の表示と OFL の全文（docs/fonts の OFL.txt と同じ文）・
  Capacitor の表示（app/package.json の @capacitor の部品の名前が全部ある・MIT の文）。見出しと説明は辞書から。
  APK に入るほかの部品（AndroidX・Apache Cordova・Kotlin・Guava・JSpecify）の名前の一覧と Apache License 2.0 の全文（条文のハッシュが同じ）。
  左上の ‹ と、アプリの戻るボタンで設定へ戻る。文が読めないときは「文を読み込めませんでした」
- 金・赤を使わない・面と枠で囲まない
- 360×640・320×568 で、6 つの言語のどれでも設定の 2 行の名前が右端の印に重ならず、ライセンスのシートが横にはみ出さず、
  ページは縦にもスクロールせず（シートの中だけ）
実機の動き（本物の外のブラウザー）は人が確かめる（app/README.md）
"""
import hashlib
import json
import os
import time

NAME = "設定のプライバシーポリシーとライセンス"

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LANGS = ["ja", "en", "es", "pt-BR", "de", "fr"]
# 辞書の文（I18N-GLOSSARY 3 章の一覧と同じ）
WANT = {
    "ja": ["プライバシーポリシー", "ライセンス", "ライセンス", "フォント", "ソフトウェア"],
    "en": ["Privacy policy", "Licenses", "Licenses", "Fonts", "Software"],
    "es": ["Política de privacidad", "Licencias", "Licencias", "Fuentes", "Software"],
    "pt-BR": ["Política de privacidade", "Licenças", "Licenças", "Fontes", "Software"],
    "de": ["Datenschutzerklärung", "Lizenzen", "Lizenzen", "Schriften", "Software"],
    "fr": ["Politique de confidentialité", "Licences", "Licences", "Polices", "Logiciels"],
}
INTRO = {
    "ja": "Solve10 で使用しているフォントとソフトウェアのライセンス",
    "en": "Licenses for the fonts and software used in Solve10",
    "es": "Licencias de las fuentes y el software que usa Solve10",
    "pt-BR": "Licenças das fontes e do software usados no Solve10",
    "de": "Lizenzen der in Solve10 verwendeten Schriften und Software",
    "fr": "Licences des polices et logiciels utilisés dans Solve10",
}
TEXTS = ("[$('go-privacy').textContent,$('go-licenses').textContent,document.querySelector('#licenses h2').textContent,"
         "...[...document.querySelectorAll('#licenses h3')].map(e=>e.textContent)]")
URL = "https://make10.app/privacy/"
# アプリの偽物。AppLauncher の動きは window.__ALM（ok / no / fail）で決め、呼ばれた中身を __ALOPEN に溜める。launcher=0 なら部品が無い
FAKE = ("window.__capL=[];window.__ALOPEN=[];window.__ALM='ok';"
        "window.Capacitor={isNativePlatform:()=>true,getPlatform:()=>'android',"
        "isPluginAvailable:n=>Object.prototype.hasOwnProperty.call(window.Capacitor.Plugins,n),"
        "Plugins:{App:{addListener:(n,f)=>{window.__capL.push([n,f]);return Promise.resolve({remove(){}})},exitApp:()=>{}}}};"
        "if(%(launcher)s)window.Capacitor.Plugins.AppLauncher={openUrl:async o=>{window.__ALOPEN.push(o);"
        "if(window.__ALM==='fail')throw new Error('Activity not found');return {completed:window.__ALM!=='no'}}};")
# APK に入るほかの部品（gradlew :app:dependencies --configuration releaseRuntimeClasspath。11.55）の見出しと、名前の一覧に必ずあるもの
APACHE_GROUPS = ["AndroidX", "Apache Cordova", "Kotlin", "Guava", "Error Prone, J2ObjC, JSR 305", "JSpecify"]
APACHE_MUST = ["androidx.core:core", "androidx.appcompat:appcompat", "androidx.webkit:webkit", "androidx.activity:activity",
               "androidx.coordinatorlayout:coordinatorlayout", "androidx.core:core-splashscreen", "org.apache.cordova:framework",
               "org.jetbrains.kotlin:kotlin-stdlib", "org.jetbrains.kotlinx:kotlinx-coroutines-core", "com.google.guava:listenablefuture",
               "org.jspecify:jspecify"]
# Apache License 2.0 の文（"Apache License" の行から "END OF TERMS AND CONDITIONS" まで。前後の改行を除く）の SHA-256。
# AndroidX の部品の META-INF の LICENSE.txt と同じで、条文は https://www.apache.org/licenses/LICENSE-2.0.txt と同じ
APACHE_SHA = "59899c6091b540582ed617e8eeaac4919dc985ccfc35459ee9752b699be5205b"
BACK = "window.__capL.find(x=>x[0]==='backButton')[1]()"
# window.open と、ページを移す appNav() を記録だけのものに
STUB = "window.__WOPEN=[];window.open=(...a)=>{window.__WOPEN.push(a);return null};window.__NAV=[];appNav=u=>{window.__NAV.push(u)};"
# [横にはみ出す要素, シートが横に動く, ページが縦に動く, シートの中が縦に動く]
FIT = r"""(()=>{const s=$('licenses'),W=innerWidth,bad=[];
for(const e of s.querySelectorAll('*')){const r=e.getBoundingClientRect();if(r.width&&(r.right>W+0.5||r.left<-0.5))bad.push(e.id||e.tagName)}
return [bad,s.scrollWidth>s.clientWidth+1,document.documentElement.scrollHeight>innerHeight+1,s.scrollHeight>s.clientHeight]})()"""
# 設定の 2 行: 名前の右端が印の左端より左・名前が 1 行
ROWS = r"""['go-privacy','go-licenses'].map(id=>{const b=$(id),a=b.querySelector('span'),c=b.querySelector('svg'),
r=document.createRange();r.selectNodeContents(a);const rs=r.getClientRects();
return [id,a.getBoundingClientRect().right<=c.getBoundingClientRect().left+0.5,rs.length===1,c.getBoundingClientRect().right<=innerWidth]})"""
# #licenses と設定の 2 行の中で、金・赤を使う所・面か枠のある所
COLORS = r"""(()=>{const V=n=>{const e=document.createElement('i');e.style.color='var('+n+')';document.body.appendChild(e);const c=getComputedStyle(e).color;e.remove();return c};
const g=V('--gold'),r=V('--coral'),out=[];
for(const e of [...document.querySelectorAll('#licenses,#licenses *,#go-privacy,#go-privacy *,#go-licenses,#go-licenses *')]){const c=getComputedStyle(e),n=e.id||e.tagName;
for(const v of [c.color,c.backgroundColor,c.borderTopColor,c.stroke])if(v===g||v===r)out.push(n+':金か赤');
if(e.closest('#licenses')){if(c.backgroundColor!=='rgba(0, 0, 0, 0)'&&e.id!=='licenses'&&e.tagName!=='H2')out.push(n+':面');
for(const k of ['Top','Right','Bottom','Left'])if(parseFloat(c['border'+k+'Width'])>0&&c['border'+k+'Color']!=='rgba(0, 0, 0, 0)')out.push(n+':枠')}}
return out})()"""


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read().replace("\r\n", "\n").strip()


def wait_loaded(ui):
    for _ in range(60):
        if ui.ev("[...document.querySelectorAll('#licenses pre.lic[data-src]')].every(e=>e.dataset.ok||e.hasAttribute('data-i18n'))"):
            return
        time.sleep(0.05)


def run(ui):
    ui.open({"ci": 3, "cleared": 3})
    ui.click("gear")
    ui.check("設定の「その他」の行の並び: 言語・遊び方・統計・プライバシーポリシー・（広告のプライバシーの選択。11.59）・ライセンス（版の表示はその下）",
             ui.ev("[...document.querySelectorAll('#settings .group')].at(-1).querySelectorAll(':scope>.toggle').length&&"
                   "[...[...document.querySelectorAll('#settings .group')].at(-1).querySelectorAll(':scope>.toggle')].map(e=>e.id)"),
             ["t-lang", "go-help", "go-stats", "go-privacy", "go-adprivacy", "go-licenses"])
    ui.check("Web: 広告のプライバシーの選択（#go-adprivacy）は隠れている（11.59。アプリの中で要るときだけ出す）",
             ui.ev("[$('go-adprivacy').classList.contains('hide'),$('go-adprivacy').offsetHeight]"), [True, 0])
    ui.check("版の表示は 2 行より下",
             ui.ev("$('appver').getBoundingClientRect().top>=$('go-licenses').getBoundingClientRect().bottom"), True)
    ui.check("2 行が見える", [ui.visible("go-privacy"), ui.visible("go-licenses")], [True, True])

    # ── 6 つの言語の文 ──
    for lg in LANGS:
        ui.open({"ci": 3, "cleared": 3}, lang=lg)
        ui.ev("go('settings')")
        ui.check("%s: 2 行・ライセンスの題・節見出しの文" % lg, ui.ev(TEXTS), WANT[lg])
        ui.check("%s: ライセンスの説明の文（11.62）" % lg, ui.ev("document.querySelector('#licenses p').textContent"), INTRO[lg])

    # ── Web: 新しいタブ ──
    ui.open({"ci": 3, "cleared": 3})
    ui.ev("go('settings');" + STUB)
    href = ui.ev("location.href")
    ui.click("go-privacy")
    time.sleep(0.1)
    ui.check("Web: プライバシーポリシーは新しいタブ（window.open の _blank・noopener）。このページは移らず、設定のまま",
             [ui.ev("window.__WOPEN"), ui.ev("window.__NAV"), ui.ev("location.href") == href, ui.ev("SCR")],
             [[[URL, "_blank", "noopener"]], [], True, "settings"])

    # ── ライセンスのシート ──
    ui.click("go-licenses")
    wait_loaded(ui)
    ui.check("ライセンス: シートが開く・左上に ‹・右上は空", [ui.ev("SCR"), ui.visible("navback"), ui.visible("gear")], ["licenses", True, False])
    ox, zk = read("docs/fonts/oxanium/OFL.txt"), read("docs/fonts/zenkaku/OFL.txt")
    ui.check("ライセンス: Oxanium の文が docs/fonts/oxanium/OFL.txt と同じ（著作権の表示から OFL の全文まで）",
             ui.ev("$('lic-oxanium').textContent") == ox, True)
    ui.check("ライセンス: Zen Kaku Gothic New の文が docs/fonts/zenkaku/OFL.txt と同じ",
             ui.ev("$('lic-zenkaku').textContent") == zk, True)
    ui.check("ライセンス: 2 つの字の著作権の表示と OFL の始まりと終わり",
             ui.ev("(()=>{const a=$('lic-oxanium').textContent,b=$('lic-zenkaku').textContent;"
                   "return [a.startsWith('Copyright 2019 The Oxanium Project Authors'),b.startsWith('Copyright 2022 The Zen Kaku Gothic Project Authors'),"
                   "[a,b].every(x=>x.includes('SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007')&&x.includes('PREAMBLE')&&x.includes('DEFINITIONS')&&x.includes('TERMINATION')&&x.includes('DISCLAIMER')"
                   "&&x.trim().endsWith('OTHER DEALINGS IN THE FONT SOFTWARE.'))]})()"), [True, True, True])
    ui.check("ライセンス: 字の名前の見出し", ui.ev("[...document.querySelectorAll('#licenses h4')].map(e=>e.textContent)"),
             ["Oxanium", "Zen Kaku Gothic New", "Capacitor", "AdMob plugin", "Google Mobile Ads SDK, User Messaging Platform, Google Play services",
              "AndroidX, Kotlin, Apache Cordova, Guava, JSpecify, Error Prone, J2ObjC, JSR 305"])
    # 広告の部品（11.59）: app/package.json の @capacitor-community の部品と、その中の MIT の部品・Google の SDK
    adm, ggl = ui.ev("[$('lic-admob').textContent,$('lic-google').textContent]")
    comm = sorted(k for k in json.load(open(os.path.join(ROOT, "app", "package.json"), encoding="utf-8"))["dependencies"] if k.startswith("@capacitor-community/"))
    ui.check("ライセンス: 広告の部品（app/package.json の @capacitor-community の部品・画面の部品・checker-qual）の名前と著作権の表示と MIT の文",
             [[d for d in comm if d not in adm], "Copyright (c) 2021 Capacitor Community" in adm, "io.github.webview-native-ui:engine" in adm,
              "Copyright (c) 2026 Masahiko Sakakibara" in adm, "org.checkerframework:checker-qual" in adm, "MIT License" in adm, adm.rstrip().endswith("SOFTWARE.")],
             [[], True, True, True, True, True, True])
    ui.check("ライセンス: Google の SDK（広告・UMP・Play services）の名前と、Android Software Development Kit License の名前と場所",
             [all(m in ggl for m in ("com.google.android.gms:play-services-ads\n", "com.google.android.ump:user-messaging-platform", "com.google.android.gms:play-services-basement")),
              "Android Software Development Kit License" in ggl, "https://developer.android.com/studio/terms" in ggl], [True, True, True])
    deps = sorted(k for k in json.load(open(os.path.join(ROOT, "app", "package.json"), encoding="utf-8"))["dependencies"] if k.startswith("@capacitor/"))
    cap = ui.ev("$('lic-capacitor').textContent")
    ui.check("ライセンス: Capacitor の表示に、アプリに入る @capacitor の部品（app/package.json の dependencies）の名前が全部ある",
             [d for d in deps if d not in cap], [])
    ui.check("ライセンス: Capacitor の著作権の表示（Drifty Co.・Ionic）と MIT の文",
             [("Copyright (c) 2017-present Drifty Co." in cap), ("Copyright 2020-present Ionic" in cap), ("MIT License" in cap),
              ("Permission is hereby granted, free of charge" in cap), cap.rstrip().endswith("SOFTWARE.")], [True] * 5)
    apa = ui.ev("$('lic-apache').textContent")
    head, sep, lic = apa.partition("\n\n                                 Apache License")
    lic = (sep + lic).strip("\n")
    lines = head.split("\n")
    ui.check("ライセンス: ほかの部品の名前の一覧が Apache License 2.0 の文より前にあり、見出しの並びが " + "・".join(APACHE_GROUPS),
             [bool(sep), [l for l in lines if l and ":" not in l]], [True, APACHE_GROUPS])
    ui.check("ライセンス: ほかの部品の名前（AndroidX・Cordova・Kotlin・Guava・JSpecify の主なもの）が一覧にある",
             [m for m in APACHE_MUST if m not in lines], [])
    ui.check("ライセンス: 一覧の名前は group:artifact の形（版の番号を付けない）・同じ名前が 2 度出ない",
             [[l for l in lines if ":" in l and l.count(":") != 1], len([l for l in lines if ":" in l]) == len({l for l in lines if ":" in l})],
             [[], True])
    ui.check("ライセンス: Apache License 2.0 の全文（始まり・終わり・条文のハッシュ）",
             [lic.lstrip().startswith("Apache License\n"), "Version 2.0, January 2004" in lic, "TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION" in lic,
              lic.rstrip().endswith("END OF TERMS AND CONDITIONS"), hashlib.sha256(lic.encode("utf-8")).hexdigest()],
             [True, True, True, True, APACHE_SHA])
    ui.check("ライセンス: 金・赤を使わない・面と枠で囲まない（設定の 2 行も）", ui.ev(COLORS), [])
    ui.click("navback")
    ui.check("ライセンス: 左上の ‹ で設定へ戻る", ui.ev("SCR"), "settings")
    ui.ev("go('licenses')")
    ui.check("ライセンス: 2 回目は読み直さない（入った文のまま）", ui.ev("$('lic-oxanium').textContent") == ox, True)

    ui.check_no_errors("Web: JS エラー 0")

    # 文が読めないとき（言語を設定で替えるので ?lang= を付けずに開く。端末の言語は日本語）
    ui.open({"ci": 3, "cleared": 3}, lang=None, nav="ja")
    ui.ev("{const e=$('lic-zenkaku');e.dataset.src='fonts/zenkaku/none.txt';go('licenses')}")
    wait_loaded(ui)
    ui.check("ライセンス: 文が読めないときは「文を読み込めませんでした」・読めたほうはそのまま",
             [ui.ev("$('lic-zenkaku').textContent"), ui.ev("$('lic-oxanium').textContent") == ox], ["文を読み込めませんでした", True])
    ui.ev("go('settings')")
    ui.pick_lang("en")
    ui.check("ライセンス: 言語を替えると、読めなかった文も引き直す（シートを開き直す前に）・読めた文は替わらない",
             [ui.ev("LANG"), ui.ev("$('lic-zenkaku').textContent"), ui.ev("$('lic-oxanium').textContent") == ox],
             ["en", "Could not load the text", True])

    # ── アプリ ──
    for launcher in (True, False):
        sid = ui.c.on_new_document(FAKE % {"launcher": "1" if launcher else "0"})
        try:
            ui.open({"ci": 3, "cleared": 3})
            ui.ev("go('settings');" + STUB)
            href = ui.ev("location.href")
            if launcher:
                for mode, nav in (("ok", []), ("no", [URL]), ("fail", [URL])):
                    ui.ev("window.__ALM=%s;window.__ALOPEN=[];window.__WOPEN=[];window.__NAV=[]" % json.dumps(mode))
                    ui.click("go-privacy")
                    time.sleep(0.15)
                    ui.check("アプリ（部品が%s）: AppLauncher.openUrl を 1 回・window.open を使わない・ページを移すのは%s" % (
                                 {"ok": "開けた", "no": "開けなかった", "fail": "失敗した"}[mode], "開けなかったときだけ" if nav else "しない"),
                             [ui.ev("window.__ALOPEN"), ui.ev("window.__WOPEN"), ui.ev("window.__NAV"), ui.ev("location.href") == href, ui.ev("SCR")],
                             [[{"url": URL}], [], nav, True, "settings"])
            else:
                ui.click("go-privacy")
                time.sleep(0.15)
                ui.check("アプリ（AppLauncher の部品が無い）: window.open を使わず、appNav（Capacitor 本体が端末のブラウザーへ渡す）",
                         [ui.ev("window.__WOPEN"), ui.ev("window.__NAV"), ui.ev("SCR")], [[], [URL], "settings"])
            ui.click("go-licenses")
            ui.ev(BACK)
            ui.check("アプリ: ライセンスから戻るボタンで設定へ", ui.ev("SCR"), "settings")
            ui.check_no_errors("アプリ: JS エラー 0")
        finally:
            ui.c.remove_on_new_document(sid)

    # ── 小さな画面 ──
    if ui.viewport != "normal":
        return
    try:
        for w, h in ((360, 640), (320, 568)):
            ui.c.metrics(w, h)
            for lg in LANGS:
                ui.open({"ci": 3, "cleared": 3}, lang=lg)
                ui.ev("go('settings')")
                time.sleep(0.1)
                ui.check("%d×%d %s: 設定の 2 行の名前が 1 行で、右端の印に重ならない" % (w, h, lg), ui.ev(ROWS),
                         [["go-privacy", True, True, True], ["go-licenses", True, True, True]])
                ui.ev("go('licenses')")
                wait_loaded(ui)
                ui.check("%d×%d %s: ライセンスが横にはみ出さない・ページは縦に動かず、シートの中だけ動く" % (w, h, lg), ui.ev(FIT),
                         [[], False, False, True])
                ui.ev("$('licenses').scrollTop=1e6")
                time.sleep(0.05)
                ui.check("%d×%d %s: いちばん下まで動かしても、題の行（‹ と題）が上に残る" % (w, h, lg),
                         ui.ev("Math.round(document.querySelector('#licenses h2').getBoundingClientRect().top-$('licenses').getBoundingClientRect().top)"), 0)
        ui.check_no_errors("小さな画面: JS エラー 0")
    finally:
        ui.c.metrics(430, 900)
