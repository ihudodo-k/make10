# -*- coding: utf-8 -*-
"""階乗の寸法と、置いた階乗のつまめる範囲（D1.6。本編 11.2 と同じ文。DAILY-SPEC 18-3・GAME-SPEC 4-5）。

TOKEN_METRICS と facPick() は本編と 1 文字も同じ文（ケース sync が照合する）。ここでは、動かしたときに同じになることを見る:
- 両方のモードで、! の箱・字・つまめる範囲が新しい値（compact fac 18・facF 36・facHit 3／normal fac 20・facF 41・facHit 3）。
  ! 以外の寸法は D1.5 と 1px も変わらない
- 式の横の 1 列（! の左右 12px）を 1px ごとに本物のマウスで押し、つまんだ記号が決め方どおり
- 同じ Chrome・同じ画面の大きさで本編（docs/index.html）を開き、同じ盤で同じ 1 列を押して、! の左端からの位置ごとに
  つまんだ記号がデイリーと同じ
道具（押し方・決め方の期待）は、本編のケース fac_size のものを使う。
"""
from uiharness import daily_ui as dui
from uiharness.cases.fac_size import MODE, SETUP, check_metrics, expected, probe

NAME = "階乗の寸法とつまめる範囲（本編と同じ判定）"


def run(ui):
    start, _rows = dui.page_data()
    ui.open(date=start.isoformat())
    mode = ui.ev(MODE)
    ui.ev(SETUP)
    check_metrics(ui, mode, "デイリー ")
    d = probe(ui)
    got = [r[3] for r in d["rows"]]
    ui.check("デイリー %s: 式の横の 1 列を 1px ごとに押すと、決め方どおりにつまむ（範囲 3px）" % mode, got, expected(d))
    ui.check("デイリー %s: 範囲は実際に広がっている" % mode,
             got.count("!") - [r[1] for r in d["rows"]].count("!") >= 2, True)
    ui.check_no_errors("デイリーで JS エラー 0")

    # 本編を同じ Chrome・同じ大きさで開き、同じ盤で同じ 1 列を押す
    main = ui.base.replace("/daily/index.html", "/index.html")
    ui.c.goto(main + "?lang=ja")
    ui.ev("localStorage.removeItem('make10.progress.v4');go('home');start('free')")
    ui.check("本編も %s" % mode, ui.ev(MODE), mode)
    m = probe(ui)
    ui.check("本編とデイリーで、! の箱の幅とつまめる範囲が同じ",
             [round(m["fac"][1] - m["fac"][0], 2), round(m["hit"], 2)], [round(d["fac"][1] - d["fac"][0], 2), round(d["hit"], 2)])
    ui.check("本編とデイリーで、! の左端からの位置ごとに、つまむ記号が同じ（%d 点）" % len(d["rows"]),
             [[r[0], r[3]] for r in m["rows"]], [[r[0], r[3]] for r in d["rows"]])
