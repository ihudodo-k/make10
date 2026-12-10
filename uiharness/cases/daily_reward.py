# -*- coding: utf-8 -*-
"""デイリーを 3 日連続で解くと、ヒントが増える（10.8。試作。11.39 から、区間の m 回目の到達で min(m, 5) 個。DREW_V2_FROM より前の日の到達は 1 つ。GAME-SPEC 5-4・21 章。DAILY-SPEC 21 章）。

- 達成 = デイリーの記録の、解いた日が続いた区間ごとの「長さ ÷ 3（切り捨て）」の合計（今日までの日だけ）
- 本編は G.dRew（もう渡した数）との差だけを渡す。ホームを描くとき・本編の中のデイリーで解いたとき
- Web のデイリーで解いた日も同じ記録（make10.daily.v1）なので数える（ここでは記録を仕込んで、Web が書いた形を作る）
- 古い保存データ（dRew が無い）は、最初に数えたときの達成から始める（それより前の分は渡さない）
- 「進捗をリセット」は dRew を戻さない（デイリーの記録が残るので、戻すと二度渡す）
- 知らせはトースト「ヒント +1」だけ（前の区間の分を後から渡すときも同じ文）。結果の画面の一言の案（DREW_NOTE）は使わないので消した
端末の時計は ui.open(now=…)（#1 は 2026-10-26（月））。
"""
import datetime
import time

NAME = "デイリーの連続でヒント"

START = datetime.date(2026, 10, 26)
SAVED = "JSON.parse(localStorage.getItem('make10.progress.v4')||'null')"


def day_ms(no, h=12):
    d = START + datetime.timedelta(days=no - 1)
    return int(time.mktime((d.year, d.month, d.day, h, 0, 0, 0, 0, -1)) * 1000)


def daily(res):
    """res: {番号: "s" か "g"} → デイリーの保存"""
    return {"v": 1, "cur": None,
            "days": {str(k): ({"r": "s", "t": 60 + k, "h": 0, "sh": 0} if r == "s" else {"r": "g", "t": None, "h": 0, "sh": 0})
                     for k, r in res.items()}}


BASE = {"ci": 3, "cleared": 3, "hintStock": 50, "dRew": 0}
STATE = "[G.hintStock,G.dRew]"


# 起動の途中（最初のホーム）に出た知らせは、ハーネスの記録（__TOASTS）が入る前なので、画面のトーストから読む
SHOWN = "(()=>{const t=$('toast');return t&&t.classList.contains('show')?[t.textContent]:[]})()"


def solve_today(ui):
    """ホームからデイリーに入って解き、知らせが出るまで待つ"""
    ui.click("m-daily")
    ui.solve(wait=1.4)


def run(ui):
    # ── 本編の中で 1 日ずつ解く: 3 日目・6 日目で 1 つずつ ──────────
    save, store = dict(BASE), daily({})
    got = []
    for no in range(1, 8):
        ui.open(save, now=day_ms(no), daily=store)
        before = ui.ev(STATE)
        n0 = len(ui.toasts())
        solve_today(ui)
        got.append([no, ui.ev("dlyStreak(dlyToday().no)"), ui.ev(STATE), ui.toasts()[n0:]])
        ui.ev("save()")
        time.sleep(0.3)
        save = ui.ev(SAVED)
        store = ui.ev("JSON.parse(localStorage.getItem(DAILY_KEY))")
        if no == 1:
            ui.check("1 日目の前: ヒント 50・渡した数 0", before, [50, 0])
    T3 = T6 = "ヒント +1"
    ui.check("本編の中で 7 日続けて解く: 3 日目と 6 日目だけ 1 つずつ増え、そのときだけ知らせる（1・2・4・5・7 日目は増えない）",
             got, [[1, 1, [50, 0], []], [2, 2, [50, 0], []], [3, 3, [51, 1], [T3]], [4, 4, [51, 1], []],
                   [5, 5, [51, 1], []], [6, 6, [52, 2], [T6]], [7, 7, [52, 2], []]])
    # ホームを何度描いても二度渡さない・読み直しても同じ
    ui.open(save, now=day_ms(7), keep_daily=True)
    n0 = len(ui.toasts())
    for _ in range(5):
        ui.ev("renderHome()")
    ui.ev("go('help');go('home');applyLang(true)")
    ui.check("ホームを何度描いても・読み直しても、同じ達成を二度渡さない", [ui.ev(STATE), ui.toasts()[n0:]], [[52, 2], []])

    # ── 切れる: 2 日だけ・ギブアップで切れた後 ───────────────────
    ui.open(BASE, now=day_ms(2), daily=daily({1: "s", 2: "s"}))
    ui.check("2 日連続では増えない", [ui.ev(STATE), ui.ev("dlyRewardDue()")], [[50, 0], 0])
    ui.open(BASE, now=day_ms(5), daily=daily({1: "s", 2: "s", 3: "g", 4: "s", 5: "s"}))
    ui.check("2 日 → ギブアップ → 2 日（ギブアップの日で切れる）: 増えない", [ui.ev(STATE), ui.ev("dlyRewardDue()")], [[50, 0], 0])
    ui.open(BASE, now=day_ms(6), daily=daily({1: "s", 2: "s", 4: "s", 5: "s", 6: "s"}))
    ui.check("2 日 → 解かない日 → 3 日: 後の 3 日で 1 つだけ", ui.ev(STATE), [51, 1])
    # ギブアップの日は本編の中で選んでも同じ
    ui.open(BASE, now=day_ms(3), daily=daily({1: "s", 2: "s"}))
    ui.click("m-daily")
    ui.ev("dlyGiveUp()")
    time.sleep(1.2)
    ui.ev("go('home')")
    ui.check("2 日解いて 3 日目にギブアップ: 増えない", ui.ev(STATE), [50, 0])

    # ── Web のデイリーで解いた日（同じ記録）も数える ───────────────
    ui.open(BASE, now=day_ms(3), daily=daily({1: "s", 2: "s", 3: "s"}))
    ui.check("Web で 3 日解いた後に本編を開く: ホームで 1 つ渡して知らせる", [ui.ev(STATE), ui.ev(SHOWN)], [[51, 1], [T3]])
    ui.open(BASE, now=day_ms(9), daily=daily({k: "s" for k in range(1, 10)}))
    ui.check("Web で 9 日解いた後: 3 つまとめて渡す（知らせは 1 回）",
             [ui.ev(STATE), ui.ev(SHOWN)], [[53, 3], ["ヒント +3"]])
    ui.open(BASE, now=day_ms(5), daily=daily({1: "s", 2: "s", 3: "s", 5: "g"}))
    ui.check("前の区間の達成を後から渡すとき（今日の連続が 3 の倍数でない）も、同じ知らせ",
             [ui.ev(STATE), ui.ev(SHOWN)], [[51, 1], ["ヒント +1"]])
    ui.open(BASE, now=day_ms(2), daily=daily({k: "s" for k in range(1, 7)}))
    ui.check("今日より先の日（時計を戻した後の記録）は数えない", [ui.ev(STATE), ui.ev("dlyRewardDue()")], [[50, 0], 0])

    # ── 英語の知らせ ─────────────────────────────────────
    ui.open(BASE, now=day_ms(3), daily=daily({1: "s", 2: "s", 3: "s"}), lang="en")
    ui.check("英語の知らせ", ui.ev(SHOWN), ["Hint +1"])
    ui.check("英語の数で変わる形（まとめて渡すとき）", ui.ev("[t('toast.daily_reward',{n:1}),t('toast.daily_reward',{n:2})]"), ["Hint +1", "Hint +2"])

    # ── 進捗をリセット: 前に渡した分をもう一度渡さない ──────────────
    ui.open(BASE, now=day_ms(3), daily=daily({1: "s", 2: "s", 3: "s"}))
    ui.ev("go('settings')")
    ui.reset_progress()   # 11.50 から開発者パネルのボタン
    time.sleep(0.4)
    ui.ev("go('home')")
    ui.check("リセットの後: ヒントは初期値・渡した数は残り、ホームを描いても渡さない",
             [ui.ev(STATE), ui.ev("(s=>s.dRew)(%s)" % SAVED)], [[ui.ev("HINT_START"), 1], 1])
    save = ui.ev(SAVED)
    ui.open(save, now=day_ms(3), keep_daily=True)
    ui.check("リセットの後に読み直しても渡さない", [ui.ev(STATE), ui.ev(SHOWN)], [[ui.ev("HINT_START"), 1], []])
    ui.open(save, now=day_ms(6), daily=daily({k: "s" for k in range(1, 7)}))
    ui.check("リセットの後に 6 日目まで続けると、次の達成（6 日目）の 1 つだけ", ui.ev(STATE), [ui.ev("HINT_START") + 1, 2])

    # ── 古い保存データ（10.7 まで。dRew が無い）──────────────────
    for name, extra in (("dRew が無い", {}), ("dRew が文字", {"dRew": "x"}), ("dRew が負", {"dRew": -2})):
        old = {"ci": 3, "cleared": 3, "hintStock": 50}
        old.update(extra)
        ui.open(old, now=day_ms(4), daily=daily({1: "s", 2: "s", 3: "s", 4: "s"}))
        time.sleep(0.3)
        ui.check("古い保存データ（%s）: 今の達成（1）から始め、前の分は渡さない・知らせない・読み込みでは保存を書き換えない（9-1）" % name,
                 [ui.ev(STATE), ui.ev(SHOWN), ui.ev("(s=>s&&s.dRew)(%s)" % SAVED)], [[50, 1], [], extra.get("dRew")])
        ui.ev("save()")
        time.sleep(0.3)
        ui.check("古い保存データ（%s）: 次に保存すると dRew が入る" % name, ui.ev("(s=>s&&s.dRew)(%s)" % SAVED), 1)
    ui.open(None, now=day_ms(4), daily=daily({1: "s", 2: "s", 3: "s", 4: "s"}))
    ui.check("保存データが無い: 今の達成から始める（NaN が出ない）", ui.ev("[G.hintStock,G.dRew]"), [ui.ev("HINT_START"), 1])
    ui.open({"ci": 3, "cleared": 3, "hintStock": 50}, now=day_ms(4), daily="{broken")
    ui.check("デイリーの記録が壊れている: 0 から始める", ui.ev(STATE), [50, 0])
    ui.open({"ci": 3, "cleared": 3, "hintStock": 50}, now=day_ms(5), daily=daily({1: "s", 2: "s", 3: "s", 4: "s"}))
    ui.ev("save()")
    time.sleep(0.3)
    old = ui.ev(SAVED)
    ui.open(old, now=day_ms(6), daily=daily({1: "s", 2: "s", 3: "s", 4: "s", 5: "s", 6: "s"}))
    ui.check("古い保存データで始めた後: 次の達成（6 日目）で 1 つ増える", ui.ev(STATE), [51, 2])

    # ══ 11.39: 続くほど増える（区間の m 回目の到達で min(m, 5) 個）。DREW_V2_FROM の日から後に届いた分だけ ══
    F = ui.ev("DREW_V2_FROM")
    ui.check("最初のヒントの数は 10・最大は 5・新しい数え方を使い始める番号は整数", ui.ev("[HINT_START,DREW_MAX,Number.isInteger(DREW_V2_FROM)]"), [10, 5, True])
    # Web で 1 日ずつ解いた記録（F〜F+20 の 21 日）で、毎日本編を開く
    save, got = dict(BASE), []
    for i in range(21):
        no = F + i
        ui.open(save, now=day_ms(no), daily=daily({k: "s" for k in range(F, no + 1)}))
        got.append([i + 1, ui.ev("G.hintStock") - 50, ui.ev(SHOWN)])
        ui.ev("save()")
        time.sleep(0.2)
        save = ui.ev(SAVED)
    want = []
    for i in range(21):
        n = min((i + 1) // 3, 5) if (i + 1) % 3 == 0 else 0
        want.append([i + 1, (want[-1][1] if want else 0) + n, ["ヒント +%d" % n] if n else []])
    ui.check("21 日続けて解く（Web の記録・毎日開く）: 3・6・9・12・15・18・21 日目に 1・2・3・4・5・5・5 つ、そのときだけ「ヒント +N」",
             got, want)
    ui.check("21 日の合計は 25・渡した数 dRew も 25", [got[-1][1], save["dRew"]], [25, 25])
    # 区間が切れたら 1 つから（ギブアップ・解かない日）
    for name, cut in (("ギブアップ", {F + 6: "g"}), ("解かない日", {})):
        rec = {k: "s" for k in range(F, F + 6)}
        rec.update(cut)
        rec.update({k: "s" for k in range(F + 7, F + 13)})
        ui.open(BASE, now=day_ms(F + 12), daily=daily(rec))
        ui.check("6 日 →%s→ 6 日: 前の区間 1+2・後の区間も 3 日目 1・6 日目 2 から（合計 6）" % name,
                 [ui.ev("dlyRewardDue()"), ui.ev(STATE)], [6, [56, 6]])
    # 本編の中で解く: 6 日目は 2 つ・知らせは「ヒント +2」
    ui.open(BASE, now=day_ms(F + 5), daily=daily({k: "s" for k in range(F, F + 5)}))
    ui.ev("save()")
    time.sleep(0.2)
    ui.open(ui.ev(SAVED), now=day_ms(F + 5), keep_daily=True)
    before = ui.ev(STATE)
    n0 = len(ui.toasts())
    solve_today(ui)
    ui.check("本編の中で解いて 6 日目に届く: 2 つ増え、知らせは「ヒント +2」", [before, ui.ev(STATE), ui.toasts()[n0:]], [[51, 1], [53, 3], ["ヒント +2"]])
    # さかのぼって渡さない: DREW_V2_FROM より前に届いた分は 1 つずつ
    old = {k: "s" for k in range(F - 30, F)}            # F-30〜F-1 の 30 日（到達 10 回。前の数え方で 10）
    ui.open(dict(BASE, dRew=10), now=day_ms(F - 1), daily=daily(old))
    ui.check("前の日に届いた 10 回（30 日連続）: 1 つずつの 10 で、今の dRew 10 との差は無い（新しい数え方なら 40 だが、差の 30 を渡さない）",
             [ui.ev("dlyRewardDue()"), ui.ev(STATE), ui.ev(SHOWN)], [10, [50, 10], []])
    old2 = {**old, F: "s", F + 1: "s"}
    ui.open(dict(BASE, dRew=10), now=day_ms(F + 1), daily=daily(old2))
    ui.check("その区間が続いて F+1 日（まだ届かない）: 渡さない", [ui.ev("dlyRewardDue()"), ui.ev(STATE)], [10, [50, 10]])
    ui.open(dict(BASE, dRew=10), now=day_ms(F + 2), daily=daily({**old2, F + 2: "s"}))
    ui.check("F+2 日（区間の 11 回目の到達・新しい数え方）: 5 つ・「ヒント +5」", [ui.ev("dlyRewardDue()"), ui.ev(STATE), ui.ev(SHOWN)], [15, [55, 15], ["ヒント +5"]])
    ui.open(dict(BASE, dRew=1), now=day_ms(F + 2), daily=daily({k: "s" for k in range(F - 4, F + 3)}))
    ui.check("F-4〜F+2 の 7 日: 前の日の到達（F-2）は 1 つ・F+1 の 2 回目は 2 つ（合計 3。差の 2 だけ渡す）",
             [ui.ev("dlyRewardDue()"), ui.ev(STATE)], [3, [52, 3]])
    # 最初のヒントの数（11.39 から 10）。今の残数は変えない
    ui.open(None, now=day_ms(1))
    ui.check("新しく始めると、ヒントの残数 10", ui.ev("G.hintStock"), 10)
    ui.open({"ci": 3, "cleared": 3, "hintStock": 100, "dRew": 0}, now=day_ms(1))
    ui.check("今の保存の残数（100）は変わらない", ui.ev("G.hintStock"), 100)
    ui.ev("go('settings')")
    ui.reset_progress()   # 11.50 から開発者パネルのボタン
    time.sleep(0.4)
    ui.check("進捗をリセットすると 10", [ui.ev("G.hintStock"), ui.ev("(s=>s.hintStock)(%s)" % SAVED)], [10, 10])

    # ── 結果の画面の一言の案（10.8 の試作で作り、使わないので消した）──────
    ui.open(BASE, now=day_ms(2), daily=daily({1: "s"}))
    ui.click("m-daily")
    ui.solve(wait=1.4)
    ui.check("結果の画面に一言の要素は無い・3 列のまま", [ui.ev("$('r-note')===null"), ui.ev("document.querySelectorAll('#result .rcols>*').length")], [True, 3])
    ui.open(BASE)
    ui.check("決まりの数は 3（遊び方の文と同じ）・結果の一言の切り替え DREW_NOTE は無い", ui.ev("[DREW_EVERY,typeof DREW_NOTE]"), [3, "undefined"])
    ui.check_no_errors("デイリーの連続でヒントで JS エラー 0")
