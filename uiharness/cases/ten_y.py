# -*- coding: utf-8 -*-
"""正解の「10」を上下にずらすスライダー（11.7。開発者パネルの「正解の表示」の節。値を決めるための一時的な仕掛け。DESIGN.md 3-1-6）。

- 値は devVars.tenYN（normal）・tenYC（compact）の px（下が正。-20〜240（11.8。11.7 は 40 まで）。既定 0）。今の画面のモードの方を動かす
- 開発者のときだけ body.tenY を付け、.eq.hit に translateY(--tenY) を倍率の前に足す。11.8 から下の「正解」（.sub.ok）にも同じ translateY を付ける
  （transform なので、ほかの要素は動かない）
ここで見ること:
- 0 なら、開発者でないときと同じ位置
- スライダーで 10 と「正解」が同じ px だけ動き、読み出し行・式・トレイ・上のバーは 1px も動かない。倍率を変えても、ずれは同じ px
- 正解していないとき（「正解」の場所に注意の文が出ているとき）は、注意の文は動かない
- 新しい上限（240px）まで動かせる・古い保存データの値（-20〜40）はそのまま効く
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
    ui.check("パネル: スライダーは -20〜240px・1px 刻み・今の値 0・今のモードの名前",
             [ui.ev("[$('dv-tenY').min,$('dv-tenY').max,$('dv-tenY').step,$('dv-tenY').value]"), ui.text("dv-tenY-v"), ui.text("dv-tenY-m")],
             [["-20", "240", "1", "0"], "0px", mode])

    # ── 動かす: 10 と「正解」が同じ px 動く ──
    for d in (12, -8, 40, 240, -20):
        slide(ui, "tenY", d)
        r = ui.ev(RECTS)
        ui.check("ずれ %+dpx: 10 と「正解」が %+dpx 動き（左右と大きさは同じ）、読み出し行・式・トレイ・上のバーは動かない" % (d, d),
                 [ui.ev("+$('dv-tenY').value"), round(r["eq"][1] - base["eq"][1], 1), round(r["sub"][1] - base["sub"][1], 1),
                  r["eq"][0] == base["eq"][0], r["eq"][2:] == base["eq"][2:], r["sub"][0] == base["sub"][0], r["sub"][2:] == base["sub"][2:],
                  {k: r[k] for k in ("readout", "expr", "tray", "top")}],
                 [d, d, d, True, True, True, True, {k: base[k] for k in ("readout", "expr", "tray", "top")}])
    # 倍率と合わせて: 倍率を変えても、ずれは同じ px（拡大されない）
    slide(ui, "tenScale", 2.2)
    slide(ui, "tenY", 0)
    z = ui.ev(RECTS)["eq"]
    slide(ui, "tenY", 20)
    t = ui.ev(RECTS)["eq"]
    ui.check("倍率 2.2 でも、ずれ 20px は 20px（倍率の後にずらす）・大きさは倍率どおり",
             [round(t[1] - z[1], 1), round(z[3] / base["eq"][3], 2) > 1.15], [20, True])
    ui.check("倍率 2.2 でも、「正解」のずれは 20px", round(ui.ev(RECTS)["sub"][1] - base["sub"][1], 1), 20)
    slide(ui, "tenScale", 1.8)

    # 正解していないとき: 「正解」の場所の注意の文（括弧が合わない）は動かない。開発者でないときと同じ位置
    ui.ev("put('lp',0);render()")
    time.sleep(0.2)
    warn_dev = ui.ev(RECTS)
    ui.check("正解していない（注意の文）: 文は「正解」ではなく注意の色", ui.ev("$('sub').className"), "sub warn")
    slide(ui, "tenY", 12)
    ui.check("今のモード（%s）の値だけを動かす・もう片方は変わらない・保存される" % mode,
             [ui.ev("G.devVars.%s" % slot), ui.ev("G.devVars.%s===undefined" % other),
              ui.ev("JSON.parse(localStorage.getItem('make10.progress.v4')).devVars.%s" % slot)], [12, True, 12])
    ui.check("書き出しの 1 行（#dv-copyline）に tenYN・tenYC が入る",
             [("%s:12" % slot) in ui.ev("$('dv-copyline').value"), ("%s:0" % other) in ui.ev("$('dv-copyline').value")], [True, True])

    # 開発者でないときの同じ注意の文と、位置が同じ（ずれ 30px が残っていても動かない）
    slide(ui, "tenY", 30)
    warn_dev30 = ui.ev(RECTS)
    solved(ui, {"ci": 0, "cleared": 0})
    ui.ev("put('lp',0);render()")
    time.sleep(0.2)
    warn_base = ui.ev(RECTS)
    ui.check("正解していない（注意の文）: ずれ 0 でも 30px でも、注意の文・10 の場所・式・トレイは開発者でないときと同じ位置",
             [warn_dev, warn_dev30], [warn_base, warn_base])

    # 読み直しても同じ・「既定値に戻す」で 0
    got = solved(ui, {"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, slot: 12}})
    ui.check("保存に %s:12 があれば、読み直しても 10 と「正解」は 12px 下" % slot,
             [round(got["eq"][1] - base["eq"][1], 1), round(got["sub"][1] - base["sub"][1], 1)], [12, 12])
    for old in (40, -20):
        got = solved(ui, {"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, slot: old}})
        ui.check("古い保存データの値 %s:%d（11.7 の範囲）はそのまま効く" % (slot, old),
                 [round(got["eq"][1] - base["eq"][1], 1), round(got["sub"][1] - base["sub"][1], 1)], [old, old])
    got = solved(ui, {"ci": 0, "cleared": 0, "dev": True, "devVars": {"dur": 300, slot: 12}})
    ui.ev("$('dv-reset').click()")
    time.sleep(0.2)
    ui.check("枠・吸着の「既定値に戻す」で 0 に戻る（10 も「正解」も元の位置）",
             [ui.ev("G.devVars.%s===undefined" % slot), round(ui.ev(RECTS)["eq"][1] - base["eq"][1], 1),
              round(ui.ev(RECTS)["sub"][1] - base["sub"][1], 1)], [True, 0, 0])

    # 開発者でないと効かない・壊れた値は 0
    got = solved(ui, {"ci": 0, "cleared": 0, "dev": False, "devVars": {"tenYN": 30, "tenYC": 30}})
    ui.check("開発者でない: 保存に値があっても効かない（10 は元の位置・印も無い）",
             [got, ui.ev("document.body.classList.contains('tenY')")], [base, False])
    got = solved(ui, {"ci": 0, "cleared": 0, "dev": True, "devVars": {"tenYN": "x", "tenYC": None}})
    ui.check("壊れた値（文字・null）は拾わず 0", [got["eq"], ui.ev("[G.devVars.tenYN,G.devVars.tenYC]")], [base["eq"], [None, None]])
    ui.check_no_errors("JS エラー 0")
