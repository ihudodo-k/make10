# -*- coding: utf-8 -*-
"""置いた記号をつまむと、元の位置にも枠が開き、元に戻せる（D1.8。本編 11.4 と同じ文。DAILY-SPEC 18-3）。

本編のケース origin_zone と同じ道具で、デイリーの盤を見る（演算子・!・( ・) 、式の両端、! と ) が並んだ所。マウスと CDP のタッチ）:
- つまむと元の位置の枠が開く（元の式になる枠は 1 つだけ）・つまんだ記号は抜ける
- 元の位置の枠に離すと、式も手数も変わらない・動かさずに離すと元に戻る
- ほかの所へ運ぶ・外へ出して外すは今までどおり
"""
from uiharness import daily_ui as dui
from uiharness.cases.origin_zone import check_all

NAME = "つまむと元の位置にも枠が開く（本編と同じ）"


def run(ui):
    start, _rows = dui.page_data()
    ui.open(date=start.isoformat())
    check_all(ui, where="デイリー ")
    ui.check_no_errors("デイリーで JS エラー 0")
