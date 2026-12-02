# -*- coding: utf-8 -*-
"""正解の「10」を上下にずらすスライダー（11.7。開発者パネルの「正解の表示」の節。値を決めるための一時的な仕掛け。DESIGN.md 3-1-6）。

- 値は devVars.tenYN（normal）・tenYC（compact）の px（下が正。-20〜40。既定 0）。今の画面のモードの方を動かす
- 開発者のときだけ body.tenY を付け、.eq.hit に translateY(--tenY) を倍率の前に足す（transform なので、ほかの要素は動かない）
ここで見ること:
- 0 なら、開発者でないときと同じ位置
- スライダーで 10 だけがその px だけ動き、「正解」・読み出し行・式・トレイ・上のバーは 1px も動かない。倍率を変えても、ずれは同じ px
- 今のモードの値だけを動かす（もう片方は変わらない）・書き出しの 1 行に入る・保存と読み直し・「既定値に戻す」で 0
- 開発者でないと、保存に値があっても効かない
"""
import time

NAME = "正解の 10 を上下にずらす（開発者パネル）"

RECTS = ("(()=>{const r=s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();"
         "return [Math.round(b.left*10)/10,Math.round(b.top*10)/10,Math.round(b.width*10)/10,Math.round(b.height*10)/10]};"
         "return {eq:r('#eq'),sub:r('#sub'),readout:r('#play .readout'),expr:r('#expr'),tray:r('#tray'),top:r('#play .top')}})()")
MODE = "(matchMedia(COMPACT_MQ).matches?'compact':'normal')"


def slide(ui, k, v):
    ui.ev("(()=>{const e=$('dv-%s');e.value=%s;e.dispatchEvent(new Event('input',{bubbles:true}))})()" % (k, v))
    time.sleep(0.15)


def solved(ui, save):
    ui.open(save)
    ui.ev("go('home');start('course')")      # クラシックの 1 問目（どの開き方でも同じ問題・同じ式）
    ui.solve(wait=0.9)
    ui.ev("if(typeof hideWin==='function')hideWin()")
    time.sleep(0.4)
    return ui.ev(RECTS)


def run(ui):
    mode = "compact" if ui.viewport == "compact" else "normal"
    slot = "tenYC" if mode == "compact" else "tenYN"
    other = "tenYN" if mode == "compact" else "tenYC"
    base = solved(ui, {"ci": 0, "cleared": 0})
    ui.check("開発者でない: 10 は正解の色で、上下のずれの印（body.tenY）は無い",
             [ui.ev("$('eq').className"), ui.ev("document.body.classList.contains('tenY')")], ["eq hit", False])

    # ── 開発者・0 なら同じ位置 ──
    got = solved(ui, {"ci": 0, "cleared": 0, "dev": True})
    ui.check("開発者・ずれ 0（既定）: 10 も「正解」もほかも、開発者でないときと同じ位置", got, base)
    ui.ev("devPanelShow(true)")
    ui.check("パネル: スライダーは -20〜40px・1px 刻み・今の値 0・今のモードの名前",
             [ui.ev("[$('dv-tenY').min,$('dv-tenY').max,$('dv-tenY').step,$('dv-tenY').value]"), ui.text("dv-tenY-v"), ui.text("dv-tenY-m")],
             [["-20", "40", "1", "0"], "0px", mode])

    # ── 動かす: 10 だけがその px 動く ──
    for d in (12, -8, 40):
        slide(ui, "tenY", d)
        r = ui.ev(RECTS)
        ui.check("ずれ %+dpx: 10 だけが %+dpx 動き（左右と大きさは同じ）、「正解」・読み出し行・式・トレイ・上のバーは動かない" % (d, d),
                 [round(r["eq"][1] - base["eq"][1], 1), r["eq"][0] == base["eq"][0], r["eq"][2:] == base["eq"][2:],
                  {k: r[k] for k in ("sub", "readout", "expr", "tray", "top")}],
                 [d, True, True, {k: base[k] for k in ("sub", "readout", "expr", "tray", "top")}])
    # 倍率と合わせて: 倍率を変えても、ずれは同じ px（拡大されない）
    slide(ui, "tenScale", 2.2)
    slide(ui, "tenY", 0)
    z = ui.ev(RECTS)["eq"]
    slide(ui, "tenY", 20)
    t = ui.ev(RECTS)["eq"]
    ui.check("倍率 2.2 でも、ずれ 20px は 20px（倍率の後にずらす）・大きさは倍率どおり",
             [round(t[1] - z[1], 1), round(z[3] / base["eq"][3], 2) > 1.15], [20, True])
    slide(ui, "tenScale", 1.8)
    slide(ui, "tenY", 12)
    ui.check("今のモード（%s）の値だけを動かす・もう片方は変わらない・保存される" % mode,
             [ui.ev("G.devVars.%s" % slot), ui.ev("G.devVars.%s===undefined" % other),
              ui.ev("JSON.parse(localStorage.getItem('make10.progress.v4')).devVars.%s" % slot)], [12, True, 12])
    ui.check("書き出しの 1 行（#dv-copyline）に tenYN・tenYC が入る",
             [("%s:12" % slot) in ui.ev("$('dv-copyline').value"), ("%s:0" % other) in ui.ev("$('dv-copyline').value")], [True, True])

    # 読み直しても同じ・「既定値に戻す」で 0
    got = solved(ui, {"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, slot: 12}})
    ui.check("保存に %s:12 があれば、読み直しても 10 は 12px 下" % slot, round(got["eq"][1] - base["eq"][1], 1), 12)
    ui.ev("$('dv-reset').click()")
    time.sleep(0.2)
    ui.check("枠・吸着の「既定値に戻す」で 0 に戻る（10 は元の位置）",
             [ui.ev("G.devVars.%s===undefined" % slot), round(ui.ev(RECTS)["eq"][1] - base["eq"][1], 1)], [True, 0])

    # 開発者でないと効かない・壊れた値は 0
    got = solved(ui, {"ci": 0, "cleared": 0, "dev": False, "devVars": {"tenYN": 30, "tenYC": 30}})
    ui.check("開発者でない: 保存に値があっても効かない（10 は元の位置・印も無い）",
             [got, ui.ev("document.body.classList.contains('tenY')")], [base, False])
    got = solved(ui, {"ci": 0, "cleared": 0, "dev": True, "devVars": {"tenYN": "x", "tenYC": None}})
    ui.check("壊れた値（文字・null）は拾わず 0", [got["eq"], ui.ev("[G.devVars.tenYN,G.devVars.tenYC]")], [base["eq"], [None, None]])
    ui.check_no_errors("JS エラー 0")
