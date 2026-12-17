# -*- coding: utf-8 -*-
"""2 つ目の ! は括弧で囲んで置き、「( A! )!」のどちらかの ! を外すと括弧も外す（D1.39・本編 11.57。GAME-SPEC 4-2）。
本編のケース cases/fac_wrap.py の run_body() を、Web のデイリーの開き方で回す（本編と Web で同じ決まり・同じ確かめ）。
"""
from uiharness import daily_ui as dui
from uiharness.cases import fac_wrap as base

NAME = base.NAME


def run(ui):
    start, rows = dui.page_data()
    ui.open(date=start.isoformat())
    base.run_body(ui)
