# -*- coding: utf-8 -*-
"""最終テストの小さな直し（D1.22。本編 11.26 と同じ直し。本編のケースは verify_ui.py の qa_fixes）。

C-1 hideZones() は、問題を開く前（S が無い）に呼ばれても何もしない（本編と 1 文字も同じ文）
C-2 開発者の値は開発者のときだけ（Web には開発者パネルが無いので、いつも既定。G に devVars が紛れ込んでも効かない）
C-3 集計の返事の数どうしが合わない（ヒントなし > 解いた数・帯の和 ≠ 解いた数）ときは使わない（集計が無いときと同じ）
C-4 文字を大きくする設定（1.3 倍）で、全解答の箱の式と k/N が重ならない
"""
import datetime
import json
import time

from uiharness import daily_ui as dui

NAME = "最終テストの小さな直し"

FONT = ("((k)=>{const L=[...document.querySelectorAll('*')].map(e=>[e,parseFloat(getComputedStyle(e).fontSize)]);"
        "for(const [e,f] of L)e.style.setProperty('font-size',(f*k)+'px','important')})(%s)")
BOX = ("(()=>{const b=document.querySelector('#sol-next.hbody.two');if(!b||!b.offsetParent)return null;"
       "const R=e=>e.getBoundingClientRect(),r=R(b.closest('.hintrow')),c=R(b.querySelector('code')),h=R(b.querySelector('.hbin')),s=R(b.querySelector('.hsub'));"
       "const q=x=>Math.round(x*10)/10;return {row:q(r.height),hbinMid:q(h.top+h.height/2-r.top),subBottom:q(r.bottom-s.bottom),gap:q(s.top-c.bottom)}})()")
TZ = "Asia/Tokyo"


def run(ui):
    start, rows = dui.page_data()
    day = (start + datetime.timedelta(days=0)).isoformat()
    # ── C-1 ─────────────────────────────────────────────
    ui.open(date=(start - datetime.timedelta(days=3)).isoformat())   # 起点日より前（問題がありません。S が無い）
    ui.check("C-1: 問題が無い日に hideZones() を呼んでも何もしない（JS エラー 0）",
             [ui.ev("S===null||S===undefined"), (ui.ev("hideZones()"), ui.errors())[1]], [True, []])
    # ── C-2 ─────────────────────────────────────────────
    ui.open(date=day)
    ui.ev("window.__VIB=[];Object.defineProperty(navigator,'vibrate',{value:x=>{__VIB.push(x);return true},configurable:true})")
    ui.ev("G.devVars={vibPick:99,zoneMin:5,delta:60}")
    ui.check("C-2: G に開発者の値が紛れ込んでも、開発者でなければ既定（振動 16ms）",
             ui.ev("buzz('vibPick');__VIB.slice(-1)[0]"), 16)
    ui.ev("delete G.devVars")
    # ── C-3 ─────────────────────────────────────────────
    ok = {"n": 5, "s": 40, "g": 3, "s0": 12, "b": [10, 10, 10, 10, 0]}
    ui.check("C-3: 集計の返事は、数どうしが合うときだけ使う（合う・ヒントなし > 解いた数・帯の和 ≠ 解いた数・ヒントなし = 解いた数・全部 0）",
             ui.ev("[%s].map(j=>aggOk(j,5))" % ",".join(json.dumps(x) for x in (
                 ok, dict(ok, s0=41), dict(ok, b=[10, 10, 10, 10, 1]), dict(ok, s0=40), {"n": 5, "s": 0, "g": 0, "s0": 0, "b": [0, 0, 0, 0, 0]}))),
             [True, False, False, True, True])
    # 本物の返事の形で: 合わない返事は、集計が無いときと同じ（みんなの結果を出さない）
    t0 = int(datetime.datetime(start.year, start.month, start.day, 12, tzinfo=datetime.timezone(datetime.timedelta(hours=9))).timestamp() * 1000)
    ui.open(now=t0, tz=TZ, perf=True, api={"mode": "ok", "agg": {"s": 40, "g": 3, "s0": 41, "b": [10, 10, 10, 10, 0]}})
    ui.solve(rows[0]["sol"], wait=1.6)
    ui.check("C-3: 合わない返事（ヒントなし 41 > 解いた数 40）は使わない（みんなの結果が出ない）",
             [ui.ev("aggData"), ui.ev("document.getElementById('aggbox').classList.contains('hide')")], [None, True])
    # ── C-4 ─────────────────────────────────────────────
    ui.open(date=day)
    ui.solve(rows[0]["sol"], wait=1.6)
    b1 = ui.ev(BOX)
    ui.check("C-4: 1 倍では今までと同じ（行 48px・式は行の真ん中・k/N の下端は行の下端から 1px・重ならない）",
             [b1["row"], abs(b1["hbinMid"] - 24) <= 0.1, abs(b1["subBottom"] - 1) <= 0.1, b1["gap"] >= 0], [48, True, True, True])
    ui.ev(FONT % 1.3)
    time.sleep(0.2)
    b2 = ui.ev(BOX)
    ui.check("C-4: 字 1.3 倍で、式と k/N が重ならない（箱が伸びる）・k/N の下端は行の下端から 1px",
             [b2["gap"] >= 0, b2["row"] > 48, abs(b2["subBottom"] - 1) <= 0.1], [True, True, True])
    ui.check_no_errors("小さな直しで JS エラー 0")
