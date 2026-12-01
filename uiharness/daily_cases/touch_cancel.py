# -*- coding: utf-8 -*-
"""タッチの取り消し（pointercancel）でドラッグを戻す（D1.7。本編 11.3 と同じ文。DAILY-SPEC 18-3）。

本編のケース touch_cancel と同じ道具で、デイリーの盤を見る:
- 数字の上（置いた ! のつまめる範囲）から始めたタッチで pointercancel が出ない・動かして離せば今までどおり運べる・外せる
- ドラッグ中に取り消しが来たら、式も手数も変わらず、枠・ゴースト・lift・吸着が消える（置いた ! ・トレイの ! ・置いた + ・置いた ( ）
- ドラッグが終わると、document に onUp / onCancel / onMove が残らない
- タップ配置の動きは変わらない・式の行は touch-action:none
"""
from uiharness import daily_ui as dui
from uiharness.cases.touch_cancel import check_all, touch_off, touch_on

NAME = "タッチの取り消しでドラッグを戻す（本編と同じ）"


def run(ui):
    start, _rows = dui.page_data()
    ui.open(date=start.isoformat())
    touch_on(ui)
    try:
        check_all(ui, "デイリー ")
        ui.check("デイリー: 式の行は touch-action:none・body は manipulation のまま",
                 ui.ev("[getComputedStyle($('exprwrap')).touchAction,getComputedStyle(document.body).touchAction]"),
                 ["none", "manipulation"])
    finally:
        touch_off(ui)
    ui.check_no_errors("デイリーで JS エラー 0")
