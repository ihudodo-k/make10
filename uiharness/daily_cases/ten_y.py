# -*- coding: utf-8 -*-
"""正解の「10」の位置と大きさ（D1.11。本編 11.10 と同じ決め方。DAILY-SPEC 13-5・DESIGN.md 3-1-6）。

- 10 の見えている字の縦の中心を、上の段の字の下端（#dinfo。番号と日付）と、式の字の上端のちょうど真ん中に置く（tenPlace()。本編と同じ文）
- 倍率は画面の形で分ける（D1.36。本編 11.52 と同じ）: ゆったりした形は 3.0（DEV_DEFAULT.tenScaleN）・詰めた形（max-height:700px）は 3.5（tenScaleC。D1.20 で 2.8 から上げた）。10 の下の「正解」は D1.17 で出さなくなった（字が無いことも見る）
- 結果の画面では計算しない（--roShift で読み出し行を式の上へ寄せる。D1.17 から、10 の箱の下端が式の上端から 40px・低い画面 32px）。解いた直後の位置から、下へだけ動いて結果の画面の位置へ寄る
測り方は本編のケース ten_y と同じ（画面の写真の画素。ゲームのコードを通さない）。見る画面は 430×900・360×690・360×640
"""
import datetime
import time

from uiharness import daily_ui as dui
from uiharness.cases import ten_y as T

NAME = "正解の 10 の位置と大きさ"


def run(ui):
    start, rows = dui.page_data()
    day = lambda n: (start + datetime.timedelta(days=n - 1)).isoformat()      # noqa: E731
    ui.check("倍率の既定は、ゆったりした形 3.0・詰めた形 3.5（DEV_DEFAULT.tenScaleN・tenScaleC。本編と同じ。D1.36）",
             ui.ev("[DEV_DEFAULT.tenScaleN,DEV_DEFAULT.tenScaleC]") if ui.ev("typeof DEV_DEFAULT") == "object" else None, [3, 3.5])
    longest = max(rows, key=lambda r: len(r["sol"]))
    for label, r, narrow in (("1 問目", rows[0], False), ("解答例がいちばん長い日（#%d）・幅 280px（式が縮む）" % longest["no"], longest, True)):
        if narrow:
            ui.resize(280, ui.ev("innerHeight"))
        ui.open(date=day(r["no"]))
        time.sleep(0.3)
        before = ui.ev(T.BOXES)
        ui.ev("showResult=()=>{}")                     # 結果の画面になる前で止めて測る
        ui.solve(r["sol"], wait=0.9)
        want = 3.5 if ui.ev("matchMedia(COMPACT_MQ).matches") else 3
        ui.check("%s: 正解していて、10 は倍率 %s（この画面の形の既定）" % (label, want),
                 [ui.ev("$('eq').className"), round(ui.ev("new DOMMatrix(getComputedStyle($('eq')).transform).a"), 3)], ["eq hit", want])
        T.check_place(ui, label)
        ui.check("%s: 上の段・読み出し行・式の場所は、解く前と 1px も変わらない" % label,
                 {k: v for k, v in ui.ev(T.BOXES).items() if k in ("top", "readout", "field", "exprwrap")},
                 {k: v for k, v in before.items() if k in ("top", "readout", "field", "exprwrap")})
    ui.check("解答例がいちばん長い日・幅 280px: 式は縮んでいる", ui.ev("curExprScale<1"), True)
    ui.restore()

    # 結果の画面: ずれ 0・下へだけ動いて寄る
    ui.open(date=day(rows[0]["no"]))
    time.sleep(0.3)
    ui.ev(T.TRACE)
    ui.solve(rows[0]["sol"], wait=2.0)
    T.check_result(ui, "結果の画面")
    # 盤を組み直す結果の画面（開き直したとき・ギブアップの後と同じ showResult(true)）: ずれ 0
    ui.ev("showResult(true)")
    time.sleep(0.5)
    ui.check("盤を組み直した結果の画面: ずれ 0",
             [ui.ev("$('play').classList.contains('done')"), ui.ev("document.documentElement.style.getPropertyValue('--tenY')")],
             [True, "0.00px"])
    ui.check_no_errors("JS エラー 0")
