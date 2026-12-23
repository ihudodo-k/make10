# -*- coding: utf-8 -*-
"""共有の URL の問題コード ?c= と、アプリの中の共有（11.53。GAME-SPEC 5-5・APP-PLAN 4 章）。

?c=（Web もアプリも同じページ）:
- 正しいコードなら、共有コードの入れ物（#codein → #codego）に入れたときと同じく、その問題を開く。開いた後の状態・保存・
  解いた後の記録への効き方が入れ物の道と同じ
- 読んだ後は URL から ?c= を消す（?lang= ほかは残す）。再読み込みでも、戻るでも、同じ問題が開き直さない
- 正しくないコード・空・64 字を超える値は黙って無視し、ホームのまま（入れ物の「コードが違います」も、トーストも出さない）。
  64 字ちょうどは読む（入れ物の maxlength と同じ）
- 開発者の合い言葉を ?c= に入れても、ハッシュを計算しない（crypto.subtle.digest が 1 回も呼ばれない）・開発者にならない。
  開発者でも SKIP100 は効かない
- ?lang= と一緒でも動く（前でも後でも）

アプリの中の共有（Capacitor の偽物。isNativePlatform が真）。先に自作の部品 ShareSheet（11.61）、無い・失敗したら Capacitor の Share の部品、それも駄目ならコピー:
- 共有ボタンで部品を呼ぶ（本文と ?c= の付いた URL を改行でつないだ 1 つの文・題 Solve10）。navigator.share は使わない
- 共有の画面を閉じた（ShareSheet は {shared:false}・Share の部品は「Share canceled」で断るか、名前が空の成功）ときは、コピーもトーストもせず、次の部品にも進まない
- どちらの部品も無い・ほかの理由で失敗したときだけ、今までのコピー（同じ文）とトースト「共有の文面をコピーしました」
本編の中のデイリーの共有（D1.37。Web のデイリーと同じ doShare()）も、アプリの中では同じ分かれ道:
- 上のバーの共有で部品を呼ぶ（共有文と URL を改行でつないだ 1 つの文）。navigator.share もコピーも使わない。選んだときだけ共有 1 回に数える
- 閉じたときはコピーもトーストもせず、数えない・知らせの箱もそのまま（11.61・D1.41）
- 部品が失敗した・部品が無いときだけ、今までのコピーとトースト「コピーしました」
Web の共有（navigator.share・コピー）はケース share_copy、Web のデイリーの共有は verify_daily.py の hint が見る
"""
import json
import time
import urllib.parse

from uiharness import ui as uilib

NAME = "共有の URL の ?c= とアプリの中の共有"

SAVE = {"ci": 0, "cleared": 0, "hintStock": 10}
PICK = "codeOf(COURSE[7])"          # 今の問題（クラシックの 1 問目）ではない問題
# 開いた後の状態: [画面, モード, 開いた問題のコード, 進み, 累計, 統計の数, 解いた問題の数, 保存の中身]
OPENED = "[SCR,MODE,cur?codeOf(cur):null,G.ci,G.cleared,G.stats.n,G.seen.length,localStorage.getItem(SAVE_KEY)]"
# 解いた後の記録（保存の中身から、時刻の入る履歴と統計の秒を除いたもの）
SOLVED = ("(()=>{const s=JSON.parse(localStorage.getItem(SAVE_KEY));delete s.hist;if(s.stats)delete s.stats.sec;"
          "return [G.ci,G.cleared,G.stats.n,G.seen.slice(),G.hist.length,JSON.stringify(s)]})()")
# crypto.subtle.digest の呼ばれた回数を数える（合い言葉のハッシュを計算したかどうか）
DIGEST = ("window.__DIG=0;try{const s=crypto.subtle,d=s.digest.bind(s);"
          "s.digest=(...a)=>{window.__DIG++;return d(...a)}}catch(e){}")
# アプリの偽物。Share の動きは window.__SHM（ok / empty / cancel / busy / fail）で決め、呼ばれた中身を __CAPSHARE に溜める。
# share=0 なら Share の部品が無い（isPluginAvailable も偽）。
# 自作の部品 ShareSheet の動きは window.__SSM（ok / closed / fail）で、呼ばれた中身は __SHEET。sheet=0 なら無い
FAKE = ("window.__capL=[];window.__CAPSHARE=[];window.__SHM='ok';"
        "window.Capacitor={isNativePlatform:()=>true,getPlatform:()=>'android',"
        "isPluginAvailable:n=>Object.prototype.hasOwnProperty.call(window.Capacitor.Plugins,n),"
        "Plugins:{App:{addListener:(n,f)=>{window.__capL.push([n,f]);return Promise.resolve({remove(){}})},exitApp:()=>{}}}};"
        "if(%(share)s)window.Capacitor.Plugins.Share={share:async o=>{window.__CAPSHARE.push(o);"
        "if(window.__SHM==='cancel')throw new Error('Share canceled');"
        "if(window.__SHM==='busy')throw new Error(\"Can't share while sharing is in progress\");"
        "if(window.__SHM==='fail')throw new Error('Activity not found');"
        "return {activityType:window.__SHM==='empty'?'':'com.example.app'}}};"
        "window.__SHEET=[];window.__SSM='ok';"
        "if(%(sheet)s)window.Capacitor.Plugins.ShareSheet={share:async o=>{window.__SHEET.push(o);"
        "if(window.__SSM==='fail')throw new Error('Cannot open the share sheet');"
        "return {shared:window.__SSM==='ok'}}};")
# Web の共有とクリップボードを記録だけのものに（アプリの中では navigator.share を使わないことを見る）
STUB = ("window.__CLIP=[];window.__SHARE=[];"
        "Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>{__CLIP.push(t)}},configurable:true});"
        "Object.defineProperty(navigator,'share',{value:async d=>{__SHARE.push(d)},configurable:true});"
        "window.__TOASTS.length=0;")


def url_state(ui):
    """[location.search, URL に c= が残っていない]"""
    return ui.ev("[location.search,!/[?&]c=/.test(location.href)]")


def run(ui):
    ui.open(SAVE)
    code = ui.ev(PICK)
    # ── 入れ物の道（比べる元）──
    ui.ev("$('codein').value=%s;$('codego').click()" % json.dumps(code))
    time.sleep(0.2)
    via_box = ui.ev(OPENED)
    ui.check("比べる元: 共有コードの入れ物で開くと、その問題（MODE share）", via_box[:3], ["play", "share", code])
    ui.solve()
    solved_box = ui.ev(SOLVED)

    # ── 正しいコード ──
    ui.open(SAVE, query="c=" + code)
    via_url = ui.ev(OPENED)
    ui.check("?c= に正しいコード: その問題が開く（入れ物と同じ画面・モード・問題）", via_url[:3], ["play", "share", code])
    ui.check("?c= に正しいコード: 開いた後の進み・累計・統計・解いた問題・保存の中身が入れ物の道と同じ", via_url[3:], via_box[3:])
    ui.check("?c= は読んだ後に URL から消え、?lang= は残る", url_state(ui), ["?lang=ja", True])
    ui.solve()
    ui.check("?c= で開いた問題を解いた後の記録（保存の中身）が、入れ物の道と同じ", ui.ev(SOLVED), solved_box)
    ui.check_no_errors("?c= で開いて解く: JS エラー 0")
    ui.open(SAVE, query="c=" + code.lower())
    ui.check("?c= は入れ物と同じく小文字でも開く", ui.ev("[SCR,codeOf(cur)]"), ["play", code])
    # 再読み込み（保存の種まきは開くたびに同じ）・戻る
    ui.open(SAVE, query="c=" + code)
    ui.c.goto(ui.ev("location.href"))
    ui.check("再読み込みしても同じ問題は開き直さない（ホーム・URL に c= が無い）", [ui.ev("SCR"), url_state(ui)], ["home", ["?lang=ja", True]])
    ui.open(SAVE, query="c=" + code)
    ui.ev("history.back()")
    time.sleep(0.4)
    ui.check("戻るでも ?c= の付いた URL には戻らない（ホームへ・URL に c= が無い）", [ui.ev("SCR"), url_state(ui)], ["home", ["?lang=ja", True]])

    # ── 正しくないもの: 黙ってホーム ──
    ph = None
    for label, q in [("間違ったコード", "c=ZZZZZ"), ("1 字違い", "c=" + code[:4] + ("A" if code[4] != "A" else "B")),
                     ("空", "c="), ("値の無い c", "c"), ("長すぎ（65 字）", "c=" + code + "-" * 60),
                     ("ふつうでない文字", "c=" + urllib.parse.quote("<script>"))]:
        ui.open(SAVE, query=q)
        if ph is None:
            ph = ui.ev("t('home.code_placeholder')")
        ui.check("?c= に%s: 黙ってホーム（入れ物に「コードが違います」を出さない・トースト無し・URL から消える）" % label,
                 [ui.ev("SCR"), ui.ev("$('codein').placeholder"), ui.ev("$('codein').value"), ui.toasts(), url_state(ui)],
                 ["home", ph, "", [], ["?lang=ja", True]])
    ui.check_no_errors("正しくない ?c=: JS エラー 0")
    ui.open(SAVE, query="c=" + code + "-" * 59)
    ui.check("64 字ちょうど（コードと 59 字の -）は読む（入れ物の maxlength と同じ）", ui.ev("[SCR,codeOf(cur),String(location.search)]"), ["play", code, "?lang=ja"])

    # ── 開発者の合い言葉は ?c= から入れない ──
    sid = ui.c.on_new_document(DIGEST)
    try:
        ui.open(SAVE)
        ui.check("比べる元: ?c= 無しで開くと、起動ではハッシュを計算しない", ui.ev("window.__DIG"), 0)
        for label, key in [("ケースだけの合い言葉", uilib.DEV_TEST_KEY), ("前後に空白", " " + uilib.DEV_TEST_KEY + " ")]:
            ui.open(SAVE, query="c=" + urllib.parse.quote(key))
            ui.check("?c= に%s: ハッシュを計算しない・開発者にならない・ホームのまま・URL から消える" % label,
                     [ui.ev("window.__DIG"), ui.ev("G.dev"), ui.ev("SCR"), url_state(ui)], [0, False, "home", ["?lang=ja", True]])
        # 入れ物の道ならハッシュを計算する（数え方が効いていることの確かめ）
        ui.enter_dev()
        ui.check("比べる元: 入れ物に入れればハッシュを計算して開発者になる", [ui.ev("window.__DIG>0"), ui.ev("G.dev")], [True, True])
    finally:
        ui.c.remove_on_new_document(sid)
    ui.open({**SAVE, "dev": True}, query="c=SKIP100")
    ui.check("開発者でも ?c=SKIP100 は効かない（進み・累計が変わらない・ホームのまま）", ui.ev("[G.dev,G.ci,G.cleared,SCR]"), [True, 0, 0, "home"])

    # ── ?lang= と一緒 ──
    ui.open(SAVE, lang="en", query="c=" + code)
    ui.check("?lang=en&c=: 英語で、その問題が開く・?lang=en は残る", [ui.ev("LANG"), ui.ev("[SCR,codeOf(cur)]"), url_state(ui)],
             ["en", ["play", code], ["?lang=en", True]])
    ui.open(SAVE, lang=None, query="c=" + code + "&lang=en")
    ui.check("?c=…&lang=en（c が前）: 英語で、その問題が開く・?lang=en は残る", [ui.ev("LANG"), ui.ev("[SCR,codeOf(cur)]"), url_state(ui)],
             ["en", ["play", code], ["?lang=en", True]])

    # ── アプリの中の共有 ──
    for has in (True, False):
        sid = ui.c.on_new_document(FAKE % {"share": "true" if has else "false", "sheet": "false"})
        try:
            ui.open(SAVE)
            ui.ev("start('course')")
            c0 = ui.ev("codeOf(cur)")
            text = "Solve10 のこの問題、解ける？ コード " + c0 + "\nhttps://make10.app/?c=" + c0
            ui.ev(STUB)
            if has:
                ui.check("アプリ: IS_APP は真", ui.ev("IS_APP"), True)
                ui.click("share")
                time.sleep(0.2)
                ui.check("アプリ: 共有ボタンで Share の部品を呼ぶ（本文と ?c= の URL を改行でつなぐ・題 Solve10）・navigator.share は使わない",
                         [ui.ev("__CAPSHARE"), ui.ev("__SHARE")], [[{"title": "Solve10", "text": text, "dialogTitle": "Solve10"}], []])
                ui.check("アプリ: 共有できたらコピーもトーストもしない", [ui.ev("__CLIP"), ui.toasts()], [[], []])
                ui.ev("__SHM='cancel'")
                ui.click("share")
                time.sleep(0.2)
                ui.check("アプリ: 共有の画面を閉じた（Share canceled）ときは何もしない（コピー・トースト無し）",
                         [len(ui.ev("__CAPSHARE")), ui.ev("__CLIP"), ui.toasts()], [2, [], []])
                ui.ev("__SHM='fail'")
                ui.click("share")
                time.sleep(0.2)
                ui.check("アプリ: 部品が失敗したら、同じ文をコピーしてトースト",
                         [len(ui.ev("__CAPSHARE")), ui.ev("__CLIP"), ui.toasts()], [3, [text], ["共有の文面をコピーしました"]])
            else:
                ui.click("share")
                time.sleep(0.2)
                ui.check("アプリ: Share の部品が無ければ、同じ文をコピーしてトースト（navigator.share は使わない）",
                         [ui.ev("__CLIP"), ui.toasts(), ui.ev("__SHARE")], [[text], ["共有の文面をコピーしました"], []])
            ui.check_no_errors("アプリの共有: JS エラー 0")
        finally:
            ui.c.remove_on_new_document(sid)

    # ── アプリの中: 自作の部品 ShareSheet が先（11.61）──
    sid = ui.c.on_new_document(FAKE % {"share": "true", "sheet": "true"})
    try:
        ui.open(SAVE)
        ui.ev("start('course')")
        c0 = ui.ev("codeOf(cur)")
        text = "Solve10 のこの問題、解ける？ コード " + c0 + "\nhttps://make10.app/?c=" + c0
        one = {"title": "Solve10", "text": text, "dialogTitle": "Solve10"}
        ui.ev(STUB)
        # (ShareSheet, Share, ShareSheet を呼んだ回数, Share を呼んだ回数, コピー)
        for sm, cm, n_sheet, n_cap, copied in (("ok", "ok", 1, 0, False), ("closed", "ok", 1, 0, False),
                                               ("fail", "ok", 1, 1, False), ("fail", "cancel", 1, 1, False),
                                               ("fail", "empty", 1, 1, False), ("fail", "fail", 1, 1, True)):
            ui.ev("__SHEET.length=0;__CAPSHARE.length=0;__CLIP.length=0;__TOASTS.length=0;__SSM='%s';__SHM='%s'" % (sm, cm))
            ui.click("share")
            time.sleep(0.2)
            ui.check("アプリの問題の共有（ShareSheet %s・Share %s）: 呼ぶ順と文・コピーは両方が失敗したときだけ" % (sm, cm),
                     [ui.ev("__SHEET"), ui.ev("__CAPSHARE"), ui.ev("__SHARE"), ui.ev("__CLIP"), ui.toasts()],
                     [[one] * n_sheet, [one] * n_cap, [], [text] if copied else [], ["共有の文面をコピーしました"] if copied else []])
        ui.check_no_errors("アプリの ShareSheet: JS エラー 0")
    finally:
        ui.c.remove_on_new_document(sid)

    # ── アプリの中の、本編の中のデイリーの共有（D1.37。数え方は 11.61・D1.41）──
    now = int(time.mktime((2026, 11, 25, 12, 0, 0, 0, 0, -1)) * 1000)   # 起点日から 31 日目（ケース daily と同じ）
    prog = {"ci": 137, "cleared": 162, "hintStock": 57}
    LOCK = "[hintShown,$('hintbox').classList.contains('show')]"
    # (ShareSheet の動き。None は無い, Share の動き。None は無い, 数えるか, コピーするか)
    for sheet, cap, counted, copied in (("ok", "ok", True, False), ("closed", "ok", False, False),
                                        ("fail", "ok", True, False), ("fail", "cancel", False, False), ("fail", None, True, True),
                                        (None, "ok", True, False), (None, "empty", False, False), (None, "cancel", False, False),
                                        (None, "busy", False, False), (None, "fail", True, True), (None, None, True, True)):
        mode = "ShareSheet %s・Share %s" % (sheet or "無し", cap or "無し")
        sid = ui.c.on_new_document(FAKE % {"share": "true" if cap else "false", "sheet": "true" if sheet else "false"})
        try:
            ui.open(prog, now=now)
            ui.click("m-daily")
            ui.ev(STUB + "__SSM='%s';__SHM='%s'" % (sheet or "ok", cap or "ok"))
            pz = ui.ev("DAILY_DAYS[30]")
            text = "Solve10 DAILY #31\n%s\nこの 4 つの数字で 10 を作れる？\nhttps://make10.app/daily/" % " ".join(pz["id"])
            one = {"title": "Solve10", "text": text, "dialogTitle": "Solve10"}
            ui.check("アプリのデイリー（%s）: IS_APP は真・本編の中のデイリーを開いている" % mode, ui.ev("[IS_APP,MODE,shareCount]"), [True, "daily", 0])
            ui.click("share")
            time.sleep(0.3)
            want_cap = [one] if cap and (sheet is None or sheet == "fail") else []
            ui.check("アプリのデイリー（%s）: 上のバーの共有 → %s・%s・navigator.share は使わない"
                     % (mode, "1 回に数える" if counted else "数えない", "コピーして「コピーしました」" if copied else "コピーもトーストも無い"),
                     [ui.ev("__SHEET"), ui.ev("__CAPSHARE"), ui.ev("__SHARE"), ui.ev("__CLIP"), ui.toasts(), ui.ev("shareCount"), ui.text("hintstock")],
                     [[one] if sheet else [], want_cap, [], [text] if copied else [], ["コピーしました"] if copied else [],
                      1 if counted else 0, "1" if counted else ""])
            if not counted:
                ui.click("hint")
                time.sleep(0.2)
                ui.check("アプリのデイリー（%s）: 知らせの箱が出る" % mode, ui.ev(LOCK), ["lock", True])
                ui.click("hint-share")
                time.sleep(0.3)
                ui.check("アプリのデイリー（%s）: 知らせの箱から共有して閉じただけ: 数えない・箱はそのまま・コピーもトーストも無い" % mode,
                         [ui.ev(LOCK), ui.ev("shareCount"), ui.ev("hintUsed"), ui.ev("__CLIP"), ui.toasts()], [["lock", True], 0, 0, [], []])
            ui.check_no_errors("アプリのデイリーの共有（%s）: JS エラー 0" % mode)
        finally:
            ui.c.remove_on_new_document(sid)
