# -*- coding: utf-8 -*-
"""4 つの言語の画面（11.28。GAME-SPEC 13-9）。スペイン語 es・ポルトガル語（ブラジル）pt-BR・ドイツ語 de・フランス語 fr。

英語の画面（ケース en）と同じ見方を、4 つの言語で回す:
  1. 画面を巡っても、日本語の文字が出ない（例外は言語の行と言語の一覧）
  2. 文字のはみ出しが無い。上のバー（いちばん長い問題番号）・読み出し行・トースト・入力欄の薄い字・統計・設定・ホームは個別にも測る
  3. 遊び方:「^ とは」「! とは」を開いて、式が折り返さず、はみ出さない
  4. ヒントのラベル: コロンなし・中身との間は 6px。縮小の計算が持つ幅（HINT_TEXT.labelEm・SOL_LABEL_EM）が実際の文字の幅と合う
  5. 日付（Intl.DateTimeFormat）と単数・複数（Intl.PluralRules）の形
  6. 共有の文（この問題を共有）

画面の大きさは normal 430×900・compact 360×690 に加えて、compact の回で 360×640 と 320×568 も見る。
"""
import json
import re
import time

from uiharness.cases import en as EN

NAME = "4 つの言語の画面"
LANGS4 = ["es", "pt-BR", "de", "fr"]


# 枠の中の字が枠からはみ出していない（overflow が visible で切れなくても、scrollWidth が clientWidth より大きくない）。
# 字を持つ・見えているブロックの箱だけ。画面の読み上げ用に見えなくしている文（.btnlabel）は除く（2026-12-08）
FIT = r"""((root)=>{const out=[];for(const e of (root||document.body).querySelectorAll('*')){
  if(e.closest('.btnlabel,.hide,[hidden],svg'))continue;
  if(![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))continue;
  const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden')continue;
  if(e.clientWidth>2&&e.scrollWidth>e.clientWidth+1)out.push(e.textContent.trim().slice(0,30)+' '+e.scrollWidth+'>'+e.clientWidth)}
  return out})(%s)"""


def run(ui):
    sizes = [None] if ui.viewport == "normal" else [None, (360, 640), (320, 568)]
    for size in sizes:
        tag = "" if size is None else "（%d×%d）" % size
        if size:
            ui.c.metrics(*size)
        try:
            for lg in LANGS4:
                ja, over = EN.tour(ui, tag, lg)
                width = ui.ev("innerWidth")
                ui.check("%s: 画面を巡っても、日本語の文字が出ない%s" % (lg, tag), ja, [])
                ui.check("%s: 画面を巡っても、文字のはみ出しが無い%s" % (lg, tag), over, [])
                m = EN.measure(ui, width)
                n = ui.ev("CHAL.length")
                ui.check("%s: 上のバー: いちばん長い問題番号の行が 1 行で、左右のボタンに食い込まない%s" % (lg, tag),
                         m["top"], [ui.ev("t('play.mode_chal',{i:CHAL.length,total:CHAL.length})"), 1, 1, True, True, True, True, True])
                ui.check("%s: 読み出し行・トースト・入力欄・統計・設定・ホームが収まる%s" % (lg, tag),
                         [m["read"], m["toast"], m["ph"], m["stats"], m["settings"], m["home"]], [[]] * 6)
                ui.check_no_errors("%s: JS エラー 0%s" % (lg, tag))
        finally:
            if size:
                ui.c.metrics(360, 690)

    # ── 遊び方: 「^ とは」「! とは」を開いて、式が折り返さず、はみ出さない
    for size in sizes:
        tag = "" if size is None else "・%d×%d" % size
        if size:
            ui.c.metrics(*size)
        try:
            for lg in LANGS4:
                ui.open(lang=lg)
                ui.ev(EN.HELPERS)
                ui.ev("go('help')")
                ui.ev("document.querySelectorAll('#help .hmbtn').forEach(b=>b.click())")
                r = ui.ev(
                    "(()=>{const h=$('help'),hb=h.getBoundingClientRect(),cs=[...h.querySelectorAll('code')];"
                    "const wrap=cs.filter(c=>c.getClientRects().length!==1).map(c=>c.textContent),"
                    "out=cs.filter(c=>{const li=c.closest('li,p').getBoundingClientRect(),b=c.getBoundingClientRect();"
                    "return b.left<li.left-0.5||b.right>li.right+0.5||b.right>hb.right}).map(c=>c.textContent);"
                    "const bs=[...h.querySelectorAll('.hmbtn')].map(b=>{const x=__tx(b.firstElementChild||b);return x[2]});"
                    "const a=__over();h.scrollTop=9999;const b=__over();h.scrollTop=0;"
                    "return [cs.length,wrap,out,bs,a.concat(b),h.scrollWidth>h.clientWidth]})()")
                ui.check("遊び方（%s%s）: 「^ とは」「! とは」を開いて、式 10 こが折り返さずはみ出さない・ボタンの名前は 1 行・横に動かない"
                         % (lg, tag), r, [10, [], [], [1, 1], [], False])
        finally:
            if size:
                ui.c.metrics(360, 690)

    # ── ヒントのラベル: コロンなし・空き 6px・計算が持つ幅が実際の文字の幅と合う
    for lg in LANGS4:
        ui.open(lang=lg)
        ui.click("m-course")
        got = []
        for _ in range(3):
            ui.click("hint")
            got.append(ui.ev(
                "(()=>{const bin=document.querySelector('#hintbox .hbin'),c=bin.querySelector('code'),x=document.createRange();"
                "x.setStart(bin,0);x.setEndBefore(c);const t=x.getBoundingClientRect();"
                "return [bin.firstChild.textContent,Math.round((c.getBoundingClientRect().left-t.right)*100)/100,t.width]})()"))
        ui.check("ヒントのラベル（%s）: 段階 1〜3 の文字はコロンなし・空き 6px" % lg,
                 [[g[0] for g in got], [g[1] for g in got]],
                 [ui.ev("['hint.label_symbols','hint.label_shape','hint.label_example'].map(k=>t(k))"), [6, 6, 6]])
        ui.check("ヒント 3 のラベル（%s）: 計算が持つ幅は実際の文字の幅以上で差は 0.5px 未満" % lg,
                 ui.ev("(()=>{const have=HINT_TEXT.labelEm[LANG]*HINT_ROW.font,real=%s;return [have>=real,have-real<0.5,HINT_TEXT.labelGap[LANG]]})()"
                       % json.dumps(got[2][2])), [True, True, 6])
        ui.check("別解のラベル（%s）: 計算が持つ幅（SOL_LABEL_EM）は実際の文字の幅以上で差は 0.5px 未満" % lg, ui.ev(
            "(()=>{const s=document.createElement('span');s.style.cssText='position:absolute;visibility:hidden;white-space:nowrap;font-size:'+HINT_ROW.font+'px';"
            "s.textContent=t('daily.sols_other');document.querySelector('#hintbox .hbin').appendChild(s);const w=s.getBoundingClientRect().width;s.remove();"
            "const have=SOL_LABEL_EM.other[LANG]*HINT_ROW.font;return [have>=w,have-w<0.5]})()"), [True, True])
        # いちばん長い式の行（幅 360px では縮む）が 1 行に収まる
        ui.ev("MODE='share';loadPuzzle(INDEX.get('5333|M0'));go('play')")
        for _ in range(3):
            ui.click("hint")
        ui.ev("hintSolAt=43;showHint()")
        ui.check("ヒント 3（%s）: いちばん長い式の行が 1 行に収まり、箱は 58px" % lg, ui.ev(
            "(()=>{const b=document.querySelector('#hintbox .hbody'),i=b.querySelector('.hbin');"
            "return [b.scrollWidth<=b.clientWidth,i.getBoundingClientRect().width<=b.clientWidth,Math.round($('hintbox').getBoundingClientRect().height)]})()"),
            [True, True, 58])

    # ── 日付と単数・複数（Intl）
    want_dates = {"es": "lun, 7 dic", "pt-BR": "seg., 7 de dez.", "de": "Mo, 7. Dez.", "fr": "lun. 7 déc."}
    for lg in LANGS4:
        ui.open(lang=lg)
        r = ui.ev("(()=>{const x=new Date(2026,11,7);return [new Intl.DateTimeFormat(LANG,{weekday:'short'}).format(x),"
                  "new Intl.DateTimeFormat(LANG,DATE_FMT[LANG]).format(x),document.documentElement.lang]})()")
        ui.check("日付（%s）: 2026-12-07 の曜日と月日を、その言語の形で（Intl.DateTimeFormat）" % lg,
                 [", ".join(r[:2]) if lg != "fr" else " ".join(r[:2]), r[2]], [want_dates[lg], lg])
        ui.check("単数・複数（%s）: Intl.PluralRules で選ぶ（1 は単数。fr と pt-BR は 0 も単数）" % lg, ui.ev(
            "[0,1,2,5].map(n=>t('unit.times',{n})+'|'+t('daily.unit_day',{n})+'|'+t('daily.cal_solved',{n,time:'1:05'}))"),
            {"es": ["pistas|días|1:05 · 0 pistas", "pista|día|1:05 · 1 pista", "pistas|días|1:05 · 2 pistas", "pistas|días|1:05 · 5 pistas"],
             "pt-BR": ["dica|dia|1:05 · 0 dica", "dica|dia|1:05 · 1 dica", "dicas|dias|1:05 · 2 dicas", "dicas|dias|1:05 · 5 dicas"],
             "de": ["Tipps|Tage|1:05 · 0 Tipps", "Tipp|Tag|1:05 · 1 Tipp", "Tipps|Tage|1:05 · 2 Tipps", "Tipps|Tage|1:05 · 5 Tipps"],
             "fr": ["indice|jour|1:05 · 0 indice", "indice|jour|1:05 · 1 indice", "indices|jours|1:05 · 2 indices", "indices|jours|1:05 · 5 indices"]}[lg])
        ui.check("統計の単位（%s）: 問の単位は出さない（名前が数えるものを言う。11.28）・秒は s" % lg,
                 ui.ev("[t('unit.puzzle',{n:1}),t('unit.puzzle',{n:2}),t('unit.sec',{n:2})]"), ["", "", "s"])
    # ── 本編の中のデイリー: 上の段の日付が、その言語の形（Intl）で、日本語の字が無く、1 行
    for lg in LANGS4:
        ui.open(lang=lg)
        ui.click("m-daily")
        time.sleep(0.3)
        ui.ev(EN.HELPERS)
        r = ui.ev("(()=>{const v=dlyDateVars(TODAY),x=new Date(TODAY.y,TODAY.m-1,TODAY.d,12);"
                  "return [$('pday').textContent,v.wd===new Intl.DateTimeFormat(LANG,{weekday:'short'}).format(x),"
                  "v.md===new Intl.DateTimeFormat(LANG,DATE_FMT[LANG]).format(x),__tx($('pday'))[2]]})()")
        ui.check("本編の中のデイリー（%s）: 上の段の曜日と月日は Intl のその言語の形・日本語の字が無い・1 行" % lg,
                 [bool(re.search("[぀-ヿ㐀-鿿（）　]", r[0]))] + r[1:], [False, True, True, 1])

    # ── 6 つの言語: 本編の中のデイリーのみんなの結果・ホーム・設定・統計の字が枠からはみ出さない（2026-12-08）
    for lg in ["ja", "en"] + LANGS4:
        ui.open(lang=lg)
        ui.click("m-daily")
        time.sleep(0.3)
        ui.ev("__solve()")
        time.sleep(1.0)
        ui.ev("aggData={s:412,g:96,s0:268,b:[38,121,147,82,24]};drawAgg();dlyLayout()")
        ui.check("本編の中のデイリー（%s）: みんなの結果（数字の形）と解いた後の字が、枠からはみ出さない" % lg,
                 [ui.ev("document.querySelectorAll('#aggbox .ac span').length"), ui.ev(FIT % "null")], [2, []])
        for scr in ("home", "settings", "stats"):
            ui.ev("go(%s)" % json.dumps(scr))
            time.sleep(0.3)
            ui.check("%s（%s）: 字が枠からはみ出さない" % (scr, lg), ui.ev(FIT % "null"), [])

    # ── 統計の難易度別クリア数の名前（11.34）: 6 つの言語のどれでも EASY・NORMAL・HARD・CHALLENGE。名前と数が重ならず、行に収まる
    BAND = ["EASY", "NORMAL", "HARD", "CHALLENGE"]
    BARS = ("[...document.querySelectorAll('#statbars .row')].map(r=>{const a=r.querySelector('span'),b=r.querySelector('b'),"
            "ra=r.getBoundingClientRect(),x=a.getBoundingClientRect(),y=b.getBoundingClientRect();"
            "return [a.textContent,x.left>=ra.left-0.5&&y.right<=ra.right+0.5&&x.right<=y.left,a.scrollWidth<=a.clientWidth+1]})")
    for size in sizes:
        tag = "" if size is None else "・%d×%d" % size
        if size:
            ui.c.metrics(*size)
        try:
            for lg in ["ja", "en"] + LANGS4:
                ui.open(lang=lg)
                ui.ev("G.stats={n:99999,sec:999999,band:{'3-8':99999,'9-13':99999,'14-16':99999,'17+':99999}};go('stats')")
                time.sleep(0.3)
                ui.check("統計の難易度の名前（%s%s）: EASY・NORMAL・HARD・CHALLENGE（英語の大文字）。数（5 桁）と重ならず、行に収まる" % (lg, tag),
                         ui.ev(BARS), [[b, True, True] for b in BAND])
        finally:
            if size:
                ui.c.metrics(360, 690)
    ui.check("難易度の名前の辞書のキー（stats の band）は、どの言語にも無い",
             ui.ev("[STR_CORE,STR_APP].flatMap(o=>Object.values(o)).flatMap(d=>Object.keys(d)).filter(k=>/^stats\.band_/.test(k))"), [])

    # ── 共有の文（この問題を共有）
    for lg in LANGS4:
        ui.open(lang=lg)
        txt = ui.ev("t('share.text',{code:'WWHMT'})")
        ui.check("共有の文（%s）: コードが入り、1 行で、感嘆の ! と ¡ が無い" % lg,
                 ["WWHMT" in txt, "\n" in txt, "!" in txt or "¡" in txt], [True, False, False])
    ui.check_no_errors("JS エラー 0（4 つの言語）")
