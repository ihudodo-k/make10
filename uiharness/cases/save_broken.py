# -*- coding: utf-8 -*-
"""壊れた保存（11.24。最終テスト S-2・B-1・B-2。GAME-SPEC 9-1）。

11.23 までの load() は全体が try 1 つで、入口（ci が数）が外れると何も読まず、壊れたコード（数・配列）で decode() が
例外を出すと、そこから後の項目を読まなかった。それを次の保存が既定の G で上書きして、記録が消えていた。
11.24 から項目ごとに確かめて、壊れた項目だけを既定に戻す。読めなかった保存と、既定に戻した項目があった保存は、
元の文字のまま make10.progress.v4.broken に退避してから、次の保存で上書きする。
ここでは主な壊れ方だけを見る（24 項目 × 15 通りの全部は qa/storage_fuzz.py）。
"""
import json
import time

NAME = "壊れた保存"

SAVE_KEY = "make10.progress.v4"
BROKEN = SAVE_KEY + ".broken"
G_SNAP = ("JSON.stringify({ci:G.ci,cleared:G.cleared,seen:G.seen,chalDone:G.chalDone,chalShown:G.chalShown,chalRem:G.chalRem,"
          "hints:G.hints,hintStock:G.hintStock,dRew:G.dRew,hist:G.hist,stats:G.stats,swap:G.swap,freeChal:G.freeChal})")
STORED = "localStorage.getItem(%s)"


def base_save(ui):
    c = ui.ev("({c:COURSE.slice(0,30).map(codeOf),h:CHAL.slice(0,5).map(codeOf),f:FREE.slice(0,6).map(codeOf)})")
    return {"ci": 27, "cleared": 31, "easy": True, "stats": {"n": 31, "sec": 700, "band": {"3-8": 31}},
            "hist": [{"c": x, "d": 4, "s": 20 + i, "m": "course"} for i, x in enumerate(c["c"][:8])],
            "seen": c["c"] + c["f"][:1], "swap": {"3": c["f"][2]}, "chalDone": c["h"][:2], "chalShown": c["h"][:4],
            "freeChal": [c["h"][0]], "chalRem": 1, "hints": {c["c"][0]: 2, c["c"][1]: 3}, "hintStock": 57, "dRew": 2,
            "lang": "auto"}


# (壊す項目, 値, その項目の読んだ後の値の期待)。ほかの項目は元のまま読まれること。
# dRew は既定の null のあと、ホームを描くとき（dlyReward()）に今の達成（記録が無いので 0）が入る
BREAKS = [
    ("ci", None, ("ci", 0)), ("ci", "x", ("ci", 0)),
    ("swap", {"3": 5}, ("swap", {})), ("chalDone", [5, [1]], ("chalDone", [])),
    ("chalShown", [[1]], ("chalShown", [])), ("hist", [None], ("hist", [])),
    ("hintStock", "x", ("hintStock", 10)), ("hints", {"a": "x"}, ("hints", {})),
    ("dRew", -1, ("dRew", 0)), ("stats", [1], ("stats", {"n": 0, "sec": 0, "band": {}})),
]


def run(ui):
    ui.open({"ci": 0, "cleared": 0})
    base = base_save(ui)
    ui.open(base)
    want = json.loads(ui.ev(G_SNAP))
    ui.check("正しい保存: 全部読まれる・退避しない", [want["ci"], want["hintStock"], len(want["seen"]), ui.ev(STORED % json.dumps(BROKEN))],
             [27, 57, 31, None])
    # 古い版の保存（項目が無い）は壊れたとはみなさない
    ui.open({"ci": 3, "cleared": 3})
    ui.check("古い版の保存（項目が無い）: 既定で始め、退避しない", [ui.ev("[G.ci,G.hintStock,G.chalRem,G.dRew]"), ui.ev(STORED % json.dumps(BROKEN))],
             [[3, 10, 0, 0], None])
    # ── 項目ごとに壊す ─────────────────────────────────────
    for f, v, (k, exp) in BREAKS:
        s = dict(base)
        s[f] = v
        raw = json.dumps(s, ensure_ascii=False)
        ui.open(raw)
        got = json.loads(ui.ev(G_SNAP))
        others = {x: got[x] for x in want if x != f and got[x] != want[x]}
        ui.check("%s が %s: その項目だけ既定（%s）・ほかの項目は全部読む・元の文字を退避" % (f, json.dumps(v), json.dumps(exp, ensure_ascii=False)),
                 [got[k], others, ui.ev(STORED % json.dumps(BROKEN)) == raw], [exp, {}, True])
        # 1 問解く（保存が書かれる）。壊していない項目が保存にも残る
        ui.ev("go('home');start('course')")
        ui.solve()
        time.sleep(0.3)
        st = json.loads(ui.ev(STORED % json.dumps(SAVE_KEY)))
        kept = [x for x in ("chalDone", "chalShown", "chalRem", "hints", "hintStock", "dRew", "swap", "freeChal") if x != f and st[x] != want[x]]
        grew = all([st["ci"] >= want["ci"] or f == "ci", set(want["seen"]) <= set(st["seen"]), st["stats"]["n"] >= want["stats"]["n"] or f == "stats"])
        ui.check("%s が %s: 1 問解いた後の保存にも、ほかの項目が残る・退避はそのまま" % (f, json.dumps(v)),
                 [kept, grew, ui.ev(STORED % json.dumps(BROKEN)) == raw], [[], True, True])
    # ── 保存全体が読めない ─────────────────────────────────
    for label, raw in [("途中で切れた JSON", json.dumps(base)[:200]), ("配列", "[1,2]"), ("文字", '"abc"')]:
        ui.open(raw)
        ui.check("%s: 既定で開き、ホームが出る・元の文字を退避" % label,
                 [ui.ev("[G.ci,G.hintStock]"), ui.visible("m-course"), ui.ev(STORED % json.dumps(BROKEN)) == raw], [[0, 10], True, True])
        ui.ev("go('home');start('course')")
        ui.solve()
        time.sleep(0.3)
        ui.check("%s: 次の保存で上書きしても、退避は元の文字のまま" % label,
                 [json.loads(ui.ev(STORED % json.dumps(SAVE_KEY)))["ci"] >= 0, ui.ev(STORED % json.dumps(BROKEN)) == raw], [True, True])
    # ── decode は文字でない値で例外を出さない ───────────────
    ui.check("decode / byCode: 数・配列・オブジェクト・真偽は null（例外を出さない）",
             ui.ev("[5,[1],{},true].map(x=>[decode(x),byCode(x)])"), [[None, None]] * 4)
    # ── 統計の履歴の壊れた行（B-1）───────────────────────────
    code = base["hist"][0]["c"]
    ui.open(dict(base, hist=[None, 5, "x", {"c": 5}, {"c": code, "d": "<b>x</b>", "s": 2}, {"c": code, "d": 4, "s": 21, "m": "course"}]))
    ui.ev("go('stats')")
    time.sleep(0.2)
    ui.check("統計の履歴: オブジェクトでない行・c が文字でない行・d と s が数でない行は除き、残りの 1 行だけ出る",
             [ui.ev("G.hist.length"), ui.ev("$('stathist').children.length"), ui.ev("$('stathist').querySelectorAll('b').length")], [1, 1, 0])
    # ── localStorage が使えない環境でのリセット（B-2）──────────
    sid = ui.c.on_new_document("try{Object.defineProperty(window,'localStorage',{configurable:true,get(){throw new DOMException('denied','SecurityError')}})}catch(e){}")
    try:
        ui.open(None)
        ui.ev("G.ci=12;G.cleared=12;G.seen=COURSE.slice(0,12).map(codeOf);G.hintStock=3;go('settings')")
        ui.reset_progress()   # 11.50 から開発者パネルのボタン
        time.sleep(0.3)
        ui.check("localStorage が使えなくても、リセットは画面の上で済む（累計 0・解いた問題 0・ヒント 10）・JS エラー 0",
                 [ui.ev("[G.ci,G.cleared,G.seen.length,G.hintStock]"), ui.errors()], [[0, 0, 0, 10], []])
    finally:
        ui.c.remove_on_new_document(sid)
    # ── 開発者パネルの表示 ─────────────────────────────────
    ui.open(dict(base, dev=True, devGate=1, ci="x"))   # devGate（11.49）が無いと ui.open() が足し、字数が変わる
    ui.ev("devPanelShow(true);renderDevMeasured()")
    n = len(json.dumps(dict(base, dev=True, devGate=1, ci="x"), ensure_ascii=False))
    ui.check("開発者パネル: 退避があれば「あり（字数）」", ui.text("dv-broken-v"), "あり（%s 字）" % format(n, ","))
    ui.open(dict(base, dev=True))
    ui.ev("devPanelShow(true);renderDevMeasured()")
    ui.check("開発者パネル: 退避が無ければ「なし」", ui.text("dv-broken-v"), "なし")
    ui.ev("devPanelShow(false)")
    ui.check_no_errors("壊れた保存で JS エラー 0")
