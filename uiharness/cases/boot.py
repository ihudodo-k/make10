# -*- coding: utf-8 -*-
"""起動と 5 画面の巡回。左上＝戻る／右上＝設定の出し分け（GAME-SPEC 5-0）も見る。"""

import json
import time

NAME = "起動と画面の巡回"


def run(ui):
    ui.open()                                   # 保存データ無しで起動
    ui.check_no_errors("起動で JS エラーが出ない")
    ui.check("ホームで始まる", ui.ev("SCR"), "home")
    ui.check("本編の件数がホームに出る", ui.text("cnum"), "0 / 1000 問")
    ui.check("進捗 0%", ui.text("cpct"), "0.0%")
    ui.check("ホームに NaN / undefined が出ない",
             ui.ev("/NaN|undefined/.test($('home').textContent)"), False)
    # ── 左上・右上の出し分け ───────────────────────────────
    ui.check("ホーム: 左上の戻るは出ない", ui.visible("navback"), False)
    ui.check("ホーム: 右上の三本線が出る", ui.visible("gear"), True)
    ui.click("gear")
    ui.check("設定が開く", ui.ev("SCR"), "settings")
    ui.check("設定: 左上に戻るが出る", ui.visible("navback"), True)
    ui.check("設定: 右上は空", ui.visible("gear"), False)
    ui.check("バージョン表示", ui.text("appver"),
             "バージョン " + ui.ev("APP_VERSION") + "（試作）")
    # ── 設定 → 遊び方 → 戻る → 統計 → 戻る → 戻る ─────────
    ui.ev("go('help')")
    ui.check("遊び方が開く", ui.ev("SCR"), "help")
    ui.check("遊び方: 左上に戻るが出る", ui.visible("navback"), True)
    ui.click("navback")
    ui.check("遊び方から戻ると設定", ui.ev("SCR"), "settings")
    ui.ev("go('stats')")
    ui.check("統計が開く", ui.ev("SCR"), "stats")
    ui.check("統計に NaN が出ない",
             ui.ev("/NaN/.test($('stats').textContent)"), False)
    ui.check("履歴が空なら案内が出る",
             ui.ev("$('stathist').textContent.indexOf('まだありません')>=0"), True)
    ui.click("navback")
    ui.check("統計から戻ると設定", ui.ev("SCR"), "settings")
    ui.click("navback")
    ui.check("設定から戻るとホーム", ui.ev("SCR"), "home")
    # ── 問題画面のナビ ────────────────────────────────────
    ui.ev("start('course')")
    ui.check("本編が始まる", ui.ev("SCR"), "play")
    ui.check("問題画面: 左上の戻るは出ない", ui.visible("navback"), False)
    ui.check("問題画面: 右上の三本線（#gear）は出ない", ui.visible("gear"), False)
    ui.check("問題画面: ヘッダの #back が出る", ui.visible("back"), True)
    ui.check("問題画面: ヘッダの #menu が出る", ui.visible("menu"), True)
    ui.check("問題画面はスクロールしない", ui.scrolls(), False)
    # 6.5: 何も置いていないときの案内文「演算子を式の中へ」は出さない（#eq も #sub も空）
    ui.check("問題画面: 読み出し行は空（案内文を出さない）",
             [ui.text("eq"), ui.text("sub")], ["", ""])
    ui.check("問題画面: 「演算子を式の中へ」がどこにも見えない",
             ui.ev("$('play').innerText.includes('演算子を式の中へ')"), False)
    ui.check("トレイの見出しは今のまま", ui.text("trayhead"), "つまんで式の中へ")
    ui.ev("G.easy=true; render()")
    ui.check("途中の値を表示する設定でも #sub に案内文を出さない", ui.text("sub"), "")
    ui.ev("G.easy=false; render()")
    # 設定へ出入りしても問題が保たれる（3.1 の回帰）
    code = ui.ev("codeOf(cur)")
    ui.click("menu")
    ui.check("問題画面から設定へ", ui.ev("SCR"), "settings")
    ui.click("navback")
    ui.check("設定から戻ると問題画面", ui.ev("SCR"), "play")
    ui.check("問題が変わっていない", ui.ev("codeOf(cur)"), code)
    ui.check("問題画面はスクロールしない（戻った後）", ui.scrolls(), False)
    ui.click("back")
    ui.check("#back でホームへ", ui.ev("SCR"), "home")
    ui.check_no_errors("巡回のあとも JS エラー 0")
    home_total(ui)


# ホームの主役の数字のかたまり（7.4。7.3 までは本編カード）と各行の位置・大きさ
# （累計点数を消してもレイアウトが崩れない）
HOME_RECTS = ("(()=>{const r=q=>document.querySelector(q).getBoundingClientRect(),"
              "f=v=>Math.round(v*10)/10,c=r('#ctot');"
              "return ['#home .hero','#cnum','#m-course','#m-chal','#m-free'].map(q=>{const b=r(q);"
              "return [b.left,b.top,b.width,b.height].map(f).join()}).concat([[c.top,c.height].map(f).join()])"
              ".join('|')})()")


def home_total(ui):
    """ホームの累計（6.6）: 累計点数は出さない。クリア数は残す。
    8.7 で点数を消した。古い保存データ（best・scoreOn 入り）を読んでもエラーにならず、
    次の保存で best・scoreOn が消える（GAME-SPEC 9 章）"""
    ui.open({"ci": 0, "cleared": 0})
    off = ui.ev(HOME_RECTS)
    code = ui.ev("codeOf(COURSE[0])")
    ui.open({"ci": 0, "cleared": 5, "scoreOn": True, "best": {code: 1234}})
    ui.check_no_errors("古い保存データ（best・scoreOn 入り）を読んでも JS エラー 0")
    ui.check("ホームの累計はクリア数だけ", ui.text("ctot"), "累計 5 問")
    ui.check("ホームに累計点数が出ない",
             ui.ev(r"/\d[\d,]* 点/.test($('home').innerText)"), False)
    ui.check("累計は 1 行のまま・主役の数字のかたまりとモードの行の位置と大きさが古い保存データの無いときと同じ",
             ui.ev(HOME_RECTS), off)
    ui.check("ホームはスクロールしない（横）",
             ui.ev("$('home').scrollWidth<=$('home').clientWidth"), True)
    ui.check("古い保存データの best・scoreOn は G に読み込まない（8.7）",
             ui.ev("['best' in G,'scoreOn' in G]"), [False, False])
    ui.check("点数の関数が無い（calcScore・totalScore・stars・SC・parSec・parWaste）",
             ui.ev("['calcScore','totalScore','stars','SC','parSec','parWaste']"
                   ".filter(n=>{try{return typeof eval(n)!=='undefined'}catch(e){return false}})"), [])
    ui.ev("start('course'); loadPuzzle(COURSE[1])")
    ui.solve()
    ui.ev("go('home')")
    ui.check("解いたあと、保存データ（localStorage）に best・scoreOn が無い",
             ui.ev("(()=>{const s=JSON.parse(localStorage.getItem(%r));"
                   "return ['best' in s,'scoreOn' in s,s.cleared]})()" % "make10.progress.v4"),
             [False, False, 6])
    ui.check("解いたあともホームの累計はクリア数だけ", ui.text("ctot"), "累計 6 問")
    ui.check_no_errors("ホームの累計で JS エラー 0")
    stats_scores(ui)


# 統計画面: [上の 6 項目の名前, 6 項目の高さ, 履歴の各行の高さ, 履歴の右端の文字]
# 上の 6 項目は 7.4 で「名前 …… 値」の行 .kv から、2 列 × 3 段の .stat（大きい数字＋小さい名前）になった
STATS_ROWS = ("(()=>{const f=v=>Math.round(v*10)/10,"
              "kv=[...$('statlist').querySelectorAll('.stat')],h=[...$('stathist').querySelectorAll('.toggle')];"
              "return [kv.map(e=>e.querySelector('.sk').textContent),kv.map(e=>f(e.getBoundingClientRect().height)),"
              "h.map(e=>f(e.getBoundingClientRect().height)),h.map(e=>e.children.length>1?e.lastElementChild.textContent:'')]})()")


def stats_scores(ui):
    """統計画面（6.6。GAME-SPEC 9-2）: 星・累計スコア・履歴の「N 点」を出さない。
    8.7 で点数を消した。古い保存データ（best・scoreOn・履歴の p と st 入り）を読んでも、
    ほかの記録（進行・クリア数・履歴の c/d/s/m・統計の時間）は 1 つも変わらず、
    次の保存で点数の項目だけが消える"""
    code = ui.ev("codeOf(COURSE[0])")
    code2 = ui.ev("codeOf(COURSE[1])")
    hist = [{"c": code, "d": 3, "s": 12, "m": "course"},
            {"c": code2, "d": 4, "s": 40, "m": "chal"}]
    stats = {"n": 2, "sec": 52, "best": 12, "band": {"3-8": 2}}
    base = {"ci": 2, "cleared": 2, "hist": hist, "stats": stats,
            "seen": [code, code2], "hints": {code: 2}, "hintStock": 7}
    ui.open(base)
    ui.ev("go('stats')")
    new = ui.ev(STATS_ROWS)
    old_hist = [dict(hist[0], p=75, st=3), dict(hist[1], p=60, st=1)]
    ui.open(dict(base, hist=old_hist, best={code: 75, code2: 60}, scoreOn=True))
    ui.check_no_errors("古い保存データ（best・scoreOn・履歴の p/st 入り）を読んでも JS エラー 0")
    ui.ev("go('stats')")
    old = ui.ev(STATS_ROWS)
    ui.check("統計: 一覧に「累計スコア」の行が無い",
             "累計スコア" in old[0] or "累計スコア" in ui.ev("$('stats').innerText"), False)
    ui.check("統計: 上の項目は古い保存データの無いときと同じ 5 つ（9.8 で「いちばん速かった」を消した）", [old[0], len(old[0])], [new[0], 5])
    ui.check("統計: 上の 5 項目の高さが同じ", old[1], new[1])
    ui.check("統計: 画面のどこにも星（★☆）が無い", ui.ev("/[★☆]/.test($('stats').innerText)"), False)
    ui.check("統計: 履歴の右端に何も出さない（子は左の 1 つだけ）", old[3], ["", ""])
    ui.check("統計: 履歴のどこにも点数（「N 点」）が出ない",
             ui.ev(r"/\d+ 点/.test($('stathist').innerText)"), False)
    ui.check("統計: 履歴の左の並び（番号・難易度・秒）は今までどおり",
             ui.ev("[...$('stathist').querySelectorAll('.toggle')].map(e=>e.textContent)"),
             [ui.ev("COURSE[0].id") + "　難易度 3・12秒", ui.ev("COURSE[1].id") + "　難易度 4・40秒"])
    ui.check("統計: 履歴の各行が横にはみ出さない",
             ui.ev("[...$('stathist').querySelectorAll('.toggle')].every(e=>e.scrollWidth<=e.clientWidth)"),
             True)
    ui.check("統計: 履歴の行の高さが同じ", old[2], new[2])
    ui.check("統計: 横にはみ出さない",
             ui.ev("$('stats').scrollWidth<=$('stats').clientWidth"), True)
    ui.check("読み込み: 履歴の p・st は読み捨て、c/d/s/m はそのまま（8.7）",
             ui.ev("G.hist"), hist)
    ui.check("読み込み: ほかの記録は変わらない（進行・クリア数・統計（9.8 で best だけ読み捨て）・解いた問題・ヒント）",
             ui.ev("[G.ci,G.cleared,G.stats,G.seen,G.hints,G.hintStock]"),
             [2, 2, {k: v for k, v in stats.items() if k != "best"}, [code, code2], {code: 2}, 7])
    ui.check("読み込み: best・scoreOn は G に無い", ui.ev("['best' in G,'scoreOn' in G]"), [False, False])
    ui.ev("start('course'); loadPuzzle(COURSE[2])")
    ui.solve()
    ui.ev("go('stats')")
    ui.check("統計: 解いたあとも星は出ない", ui.ev("/[★☆]/.test($('stats').innerText)"), False)
    saved = ui.ev("JSON.parse(localStorage.getItem(%r))" % "make10.progress.v4")
    ui.check("保存: best・scoreOn を書かない", ["best" in saved, "scoreOn" in saved], [False, False])
    ui.check("保存: 履歴のどの行にも p・st が無い（新しい行の形は c/d/s/m）",
             [sorted(h.keys()) for h in saved["hist"]], [["c", "d", "m", "s"]] * 3)
    ui.check("保存: 古い履歴の 2 行は c/d/s/m がそのまま残る", saved["hist"][1:], hist)
    ui.check("保存: 新しい行は今解いた問題", [saved["hist"][0]["c"], saved["hist"][0]["m"]],
             [ui.ev("codeOf(COURSE[2])"), "course"])
    ui.check("保存: 統計とクリア数は 1 問ぶん進む",
             [saved["stats"]["n"], saved["cleared"], saved["hintStock"], saved["hints"]],
             [3, 3, 7, {code: 2}])
    ui.check_no_errors("統計画面で JS エラー 0")
    home_layout(ui)
    stats_grid(ui)


# テーマ変数を解決した色
V = ("(n=>{const e=document.createElement('i');e.style.color='var('+n+')';"
     "document.body.appendChild(e);const c=getComputedStyle(e).color;e.remove();return c})")
NONE = "rgba(0, 0, 0, 0)"
# ホームのモード 4 行（8.9 でデイリーを足した）: [幅, 高さ, 画面の中央か, › が行の右端にあるか, 地, 下の線の色が --edge か, アイコンが無いか]
MODE_ROWS = ("(()=>{const f=v=>Math.round(v*10)/10;return ['m-course','m-free','m-chal','m-daily'].map(id=>{const e=$(id),"
             "r=e.getBoundingClientRect(),c=getComputedStyle(e),ch=e.querySelector('.chev').getBoundingClientRect();"
             "return [f(r.width),f(r.height),Math.abs((r.left+r.right)/2-innerWidth/2)<0.6,"
             "r.right-ch.right>=0&&r.right-ch.right<=6,c.backgroundColor,c.borderBottomColor===%s('--edge'),"
             "!e.querySelector('.ic,.mi')]})})()" % V)
# はみ出し: [ホームが横にあふれない, 縦にもあふれない（スクロールしない）, 画面の幅を超える要素の数]
HOME_FIT = ("(()=>{const h=$('home');return [h.scrollWidth<=h.clientWidth,h.scrollHeight<=h.clientHeight,"
            "[...h.querySelectorAll('*')].filter(e=>{const r=e.getBoundingClientRect();"
            "return r.width>0&&(r.left<-0.5||r.right>innerWidth+0.5)}).length]})()")


def home_layout(ui):
    """ホームの組み立て（7.4。GAME-SPEC 7 章。Figma「13 余白（改）」の 02b）。
    囲まない・進んだ問題数が主役・モードは細い線で区切った 4 行（8.9 でデイリーを足し、低い画面の行を 52 → 48px。
    9.4 で共有コードの注記を消し、52px と上の余白 104 / 56px に戻した）。
    大きさは仕様の値を直に書く"""
    N = ui.viewport == "normal"
    hero_px, line_w, row_w, row_h = (104, 180, 264, 64) if N else (80, 150, 228, 52)
    ui.open({"ci": 137, "cleared": 162})
    ui.check("ホーム: 題名は小さく中央（15px）",
             ui.ev("(()=>{const t=document.querySelector('#home .title'),c=getComputedStyle(t),r=document.createRange();"
                   "r.selectNodeContents(t);const b=r.getBoundingClientRect();"
                   "return [c.fontSize,Math.abs((b.left+b.right-15*0.14)/2-innerWidth/2)<1]})()"), ["15px", True])
    ui.check("ホーム: 題名とページの題は Solve10（11.56。名前は訳さない）",
             [ui.ev("document.querySelector('#home .title').textContent"), ui.ev("document.title")], ["Solve10", "Solve10"])
    ui.check("ホーム: 主役は進んだ問題数（大きい数字）・その下に分母",
             [ui.text("chero"), ui.text("cden"), ui.text("cnum"),
              ui.ev("getComputedStyle($('chero')).fontSize"),
              ui.ev("$('cden').getBoundingClientRect().top>=$('chero').getBoundingClientRect().bottom-1")],
             ["137", " / 1000 問", "137 / 1000 問", "%dpx" % hero_px, True])
    ui.check("ホーム: いちばん大きい字は主役の数字（数字が主役）",
             ui.ev("(()=>{let m=0,id='';for(const e of $('home').querySelectorAll('*')){if(!e.offsetWidth||e.children.length&&e.id!=='chero')continue;"
                   "const f=parseFloat(getComputedStyle(e).fontSize);if(f>m){m=f;id=e.id}}return id})()"), "chero")
    time.sleep(0.6)                          # 線の幅の遷移（.bar i の width .4s）が終わるのを待つ
    ui.check("ホーム: 進捗は細い線（幅と高さ）・画面の中央・進んだぶんだけ金",
             ui.ev("(()=>{const b=document.querySelector('.hero .bar').getBoundingClientRect(),i=$('cbar').getBoundingClientRect();"
                   "return [Math.round(b.width),Math.round(b.height),Math.abs((b.left+b.right)/2-innerWidth/2)<0.6,"
                   "Math.round(i.width/b.width*1000)/10,getComputedStyle($('cbar')).backgroundColor===%s('--gold')]})()" % V),
             [line_w, 2, True, 13.7, True])
    ui.check("ホーム: その下に「クラシック N%　累計 N 問」（9.4）", ui.ev("$('cpct').parentElement.textContent"), "クラシック 13.7%　累計 162 問")
    ui.check("ホーム: カード・アイコンは無い（鍵・星・トロフィーの定義も消した）",
             ui.ev("[!!document.querySelector('#home .card'),!!document.querySelector('#home .mi,#home .ic'),"
                   "typeof ICON_LOCK,typeof ICON_STAR,typeof ICON_TROPHY]"),
             [False, False, "undefined", "undefined", "undefined"])
    row = [row_w, row_h, True, True, NONE, True, True]
    ui.check("ホーム: モード 4 行は同じ幅と高さ・中央・右端に ›・面なし・下に細い線・アイコンなし",
             ui.ev(MODE_ROWS), [row, row, row, row])
    ui.check("ホーム: 4 行の上にも線が 1 本（行の幅と同じ）・行は上からクラシック・フリープレイ・挑戦・デイリー",
             ui.ev("(()=>{const m=document.querySelector('.modes'),c=getComputedStyle(m);"
                   "return [c.borderTopWidth,c.borderTopColor===%s('--edge'),Math.round(m.getBoundingClientRect().width),"
                   "[...m.querySelectorAll('.mt')].map(e=>e.textContent)]})()" % V),
             ["1px", True, row_w, ["クラシック", "フリープレイ", "挑戦", "デイリー"]])
    ui.check("ホーム: 挑戦の値は名前の下の小さい字（副次色）・ほかの行には値を出さない",
             ui.ev("(()=>{const v=$('m-chal-v'),t=$('m-chal').querySelector('.mt'),c=getComputedStyle(v);"
                   "return [v.textContent,v.getBoundingClientRect().top>=t.getBoundingClientRect().bottom-1,c.fontSize,"
                   "c.color===%s('--dim'),document.querySelectorAll('#m-course .mv,#m-free .mv').length]})()" % V),
             ["0 / %d" % ui.ev("CHAL.length"), True, "11.5px", True, 0])
    ui.check("ホーム: 共有コードの欄は下線だけ・「ひらく」は文字だけ（面と枠なし）",
             ui.ev("(()=>{const i=getComputedStyle($('codein')),b=getComputedStyle($('codego')),s=getComputedStyle(document.querySelector('.share'));"
                   "return [i.backgroundColor,i.borderTopWidth,i.borderBottomWidth,b.backgroundColor,b.borderTopWidth,"
                   "s.borderBottomWidth,s.borderBottomColor===%s('--edge'),$('codego').textContent]})()" % V),
             [NONE, "0px", "0px", NONE, "0px", "1px", True, "ひらく"])
    ui.check("ホーム: はみ出さない（横・縦）・画面の幅を超える要素が無い", ui.ev(HOME_FIT), [True, True, 0])
    ui.check("ホーム: 共有コードの欄の下に注記は無い（9.4。説明は遊び方へ移した）・モードの上の余白（11.51 から空白 .hg-modes の高さ）",
             ui.ev("[!!document.querySelector('.sharenote'),'home.code_note' in STR,$('home').lastElementChild===document.querySelector('.share'),"
                   "Math.round(document.querySelector('.hg-modes').getBoundingClientRect().height)+'px']"),
             [False, False, True, "104px" if N else "56px"])
    # ロック中（クリア 100 問未満）: 薄くせず、無効の色
    ui.open({"ci": 0, "cleared": 0})
    ui.check("ホーム（0 問）: 主役は 0・金の線は出さない",
             [ui.text("chero"), ui.text("cnum"), ui.ev("$('cbar').getBoundingClientRect().width")], ["0", "0 / 1000 問", 0])
    ui.check("ホーム: ロック中の挑戦は薄くしない（不透明度 1）・名前と › は無効の色・値は副次色",
             ui.ev("(()=>{const e=$('m-chal'),t=getComputedStyle(e.querySelector('.mt')),c=getComputedStyle(e.querySelector('.chev')),"
                   "v=getComputedStyle($('m-chal-v'));return [e.classList.contains('lock'),getComputedStyle(e).opacity,"
                   "t.color===%s('--slate'),c.color===%s('--slate'),$('m-chal-v').textContent,v.color===%s('--dim')]})()" % (V, V, V)),
             [True, "1", True, True, "あと 100 問", True])
    ui.check("ホーム: ロック中でも行の大きさ・位置は同じ形", ui.ev(MODE_ROWS), [row, row, row, row])
    ui.click("m-chal")
    ui.check("ホーム: ロック中の挑戦は押しても始まらない", ui.ev("SCR"), "home")
    # 10.1: ロック中に押すと、解放までの残り（CHAL_AT − 累計）をトーストで出す。ホームのトーストは画面の下の決まりの位置。
    # 行の数はちょうど 2 行（10.2。10.1 は箱の幅が画面の半分までしか広がらず、4 行に割れていた）
    LOCK_TOAST = ("(()=>{const e=$('toast');if(!e)return null;const r=e.getBoundingClientRect(),c=getComputedStyle(e);"
                  "return [e.textContent,c.opacity!=='0'&&c.display!=='none',r.left>=0&&r.right<=innerWidth,"
                  "(()=>{const g=document.createRange();g.selectNodeContents(e);return new Set([...g.getClientRects()].map(q=>Math.round(q.top))).size===2})(),"
                  "c.whiteSpace]})()")
    time.sleep(0.2)
    ui.check("ホーム（0 問）: ロック中の挑戦を押すと、あと 100 問のトーストを 1 回出す（10.1）",
             [ui.toasts(), ui.ev(LOCK_TOAST)],
             [["あと 100 問解くと解放されます\n（クラシック・フリープレイ）"],
              ["あと 100 問解くと解放されます\n（クラシック・フリープレイ）", True, True, True, "pre-line"]])
    for lang, cl, want in [("ja", 99, "あと 1 問解くと解放されます\n（クラシック・フリープレイ）"),
                           ("en", 99, "Solve 1 more puzzle to unlock\n(Classic or Free Play)"),
                           ("en", 37, "Solve 63 more puzzles to unlock\n(Classic or Free Play)")]:
        ui.open({"ci": 0, "cleared": cl}, lang=lang)
        ui.click("m-chal")
        time.sleep(0.2)
        ui.check("ホーム（%s・%d 問）: ロック中のトーストの数は CHAL_AT − 累計・2 行で画面に収まる・始まらない" % (lang, cl),
                 [ui.toasts(), ui.ev(LOCK_TOAST), ui.ev("SCR")], [[want], [want, True, True, True, "pre-line"], "home"])
    # ほかのトーストは今までどおり 1 行（lines の印が残らない）
    ui.ev("toast(t('toast.exit_app'))")   # 11.50 まではリセットのトースト（その文は辞書から消した）
    ui.check("ホーム: ほかのトーストは 1 行のまま（lines が外れる）",
             ui.ev("[$('toast').classList.contains('lines'),getComputedStyle($('toast')).whiteSpace]"), [False, "nowrap"])
    # 開発者モードの解放は変えない: 合い言葉で解放すると、押せば挑戦が始まり、ロックのトーストは出ない（11.49 から、合い言葉はケースだけの文字列。ui.enter_dev()）
    ui.open({"ci": 0, "cleared": 5})
    ui.enter_dev()
    ui.click("m-chal")
    ui.check("ホーム: 開発者モードで解放した挑戦は押すと始まり、ロックのトーストを出さない",
             [ui.ev("SCR"), ui.ev("MODE"), [m for m in ui.toasts() if "解放" in m]], ["play", "chal", []])
    ui.open({"ci": 0, "cleared": 0})
    ui.check("ホーム（0 問）: はみ出さない", ui.ev(HOME_FIT), [True, True, 0])
    # 割合の書き方（11.62・11.63）: de・fr・pt-BR は小数点がコンマで、de・fr は % の前に折り返さない空白
    for lg, want in (("en", "10.6%"), ("es", "10.6%"), ("pt-BR", "10,6%"), ("de", "10,6\u00a0%"), ("fr", "10,6\u00a0%")):
        ui.open({"ci": 106, "cleared": 106}, lang=lg)
        ui.check("ホームの割合（%s）" % lg, ui.text("cpct"), want)
    # 全部解いた後（4 桁の 1000・挑戦も全問クリア）
    ui.open({"ci": 1000, "cleared": 1040})
    ui.ev("G.chalDone=CHAL.map(codeOf);G.chalShown=G.chalDone.slice();renderHome()")
    time.sleep(0.6)
    ui.check("ホーム（全部解いた後）: 主役は 1000・線は端まで金・挑戦は「全問クリア」",
             [ui.text("chero"), ui.text("cnum"), ui.text("cpct"),
              ui.ev("Math.round($('cbar').getBoundingClientRect().width)"), ui.text("m-chal-v"),
              ui.ev("$('m-chal').classList.contains('lock')")],
             ["1000", "1000 / 1000 問", "100.0%", line_w, "全問クリア", False])
    ui.check("ホーム（全部解いた後）: 4 桁でも数字が 1 行で画面に収まる・はみ出さない",
             [ui.ev("(()=>{const r=document.createRange();r.selectNodeContents($('chero'));const b=r.getBoundingClientRect();"
                    "return b.left>=12&&b.right<=innerWidth-12&&b.height<%d})()" % (hero_px * 1.5)), ui.ev(HOME_FIT)],
             [True, [True, True, 0]])
    ui.check("ホーム（全部解いた後）: 行の形は同じ", ui.ev(MODE_ROWS), [row, row, row, row])
    ui.click("m-course")
    ui.check("ホーム: 本編の行を押すと問題画面へ", ui.ev("SCR"), "play")
    ui.check_no_errors("ホームの組み立てで JS エラー 0")


# 統計の上の 5 項目（9.8。7.4〜9.7 は 6 項目）: [名前, 数字, 単位] と位置 [左, 上]
STAT_ITEMS = ("(()=>{const f=v=>Math.round(v*10)/10;return [...$('statlist').querySelectorAll('.stat')].map(e=>{"
              "const b=e.querySelector('.sv b'),n=e.querySelector('.sv .none'),u=e.querySelector('.sv .su'),r=e.getBoundingClientRect();"
              "return [e.querySelector('.sk').textContent,b?b.textContent:(n?n.textContent:null),u?u.textContent:'',f(r.left),f(r.top)]})})()")


def stats_grid(ui):
    """統計の上の 5 項目（7.4。9.8 で「いちばん速かった」を消した。GAME-SPEC 9-2）。2 列 × 3 段の「大きい数字＋小さい名前」（最後の段は左だけ）。
    記録が無いときは数字の場所に「—」を副次色で出す（文言は足さない）"""
    N = ui.viewport == "normal"
    num_px, pitch = (26, 76) if N else (22, 66)
    code = ui.ev("codeOf(COURSE[0])")
    ui.open({"ci": 137, "cleared": 162, "hintStock": 87, "seen": [code], "hints": {code: 3, "ZZZZZ": 2},
             "stats": {"n": 162, "sec": 6480, "best": 9, "band": {"3-8": 61, "9-13": 78, "14-16": 15, "17+": 8}},
             # 新しい 30 件は 25〜54 秒（平均 39.5 → 40）、それより古い 5 件は 900 秒（数えない）
             "hist": [{"c": code, "d": 3, "s": 25 + i, "m": "course"} for i in range(30)]
             + [{"c": code, "d": 3, "s": 900, "m": "free"} for _ in range(5)]})
    ui.ev("go('stats')")
    it = ui.ev(STAT_ITEMS)
    chal = "0 / %d" % ui.ev("CHAL.length")
    ui.check("統計: 上の 5 項目の名前・数字・単位（平均時間は直近 30 問。9.8）",
             [x[:3] for x in it],
             [["解いた問題", "1", "問"], ["クラシック", "137 / 1000", "問"],
              ["平均時間", "40", "秒"],
              ["挑戦モード", chal, "問"], ["ヒント使用回数", "5", "回"]])
    ui.check("統計: 2 列 × 3 段（左の列・右の列の左端がそれぞれ揃い、段の間隔が一定。最後の段は左だけ）",
             [len(it), it[0][3] == it[2][3] == it[4][3], it[1][3] == it[3][3], it[1][3] > it[0][3],
              it[0][4] == it[1][4], it[2][4] == it[3][4],
              round(it[2][4] - it[0][4], 1), round(it[4][4] - it[2][4], 1)],
             [5, True, True, True, True, True, pitch, pitch])
    ui.check("統計: 数字は大きく・単位は小さい副次色・名前は小さい副次色で数字の下",
             ui.ev("(()=>{const e=$('statlist').querySelector('.stat'),b=e.querySelector('.sv b'),u=e.querySelector('.su'),k=e.querySelector('.sk'),"
                   "cb=getComputedStyle(b),cu=getComputedStyle(u),ck=getComputedStyle(k);"
                   "return [cb.fontSize,cb.color===%s('--paper'),cu.fontSize,cu.color===%s('--dim'),ck.fontSize,ck.color===%s('--dim'),"
                   "k.getBoundingClientRect().top>=b.getBoundingClientRect().bottom-1]})()" % (V, V, V)),
             ["%dpx" % num_px, True, "12px", True, "11.5px", True, True])
    ui.check("統計: 左の列の左端は下の節の行の文字と揃う・面と枠は見えない・節の見出しは 12px",
             ui.ev("(()=>{const r=document.createRange();r.selectNodeContents($('statlist').querySelector('.sv b'));"
                   "const a=r.getBoundingClientRect().left;r.selectNodeContents(document.querySelector('#statbars .row span'));"
                   "const g=getComputedStyle($('statlist'));"
                   "return [Math.abs(a-r.getBoundingClientRect().left)<0.6,g.backgroundColor,g.borderTopColor,"
                   "getComputedStyle(document.querySelector('#stats h3')).fontSize]})()"), [True, NONE, NONE, "12px"])
    FIT = ("(()=>{const s=$('stats'),cells=[...$('statlist').querySelectorAll('.stat')];"
           "return [s.scrollWidth<=s.clientWidth,cells.every(e=>e.scrollWidth<=e.clientWidth),"
           "cells.every(e=>{const sv=e.querySelector('.sv').getBoundingClientRect(),c=e.getBoundingClientRect();"
           "const last=e.querySelector('.sv').lastElementChild.getBoundingClientRect();return last.right<=c.right+0.5&&sv.height<%d}),"
           "cells.every(e=>e.querySelector('.sk').getBoundingClientRect().height<20)]})()" % (num_px * 2))
    ui.check("統計: はみ出し・折り返しが無い（画面・各項目・数字と単位・名前）", ui.ev(FIT), [True, True, True, True])
    # いちばん長い値（本編 1000 / 1000・挑戦 全問・ヒント 4 桁）でも収まる
    ui.ev("G.ci=1000;G.chalDone=CHAL.map(codeOf);G.hints=Object.fromEntries(Array.from({length:3333},(_,i)=>['k'+i,3]));"
          "G.seen=[...INDEX.values()].map(codeOf);renderStats()")
    ui.check("統計: いちばん長い値（1000 / 1000・挑戦の全問・5 桁の問題数・ヒント使用回数 9999）でもはみ出し・折り返しが無い",
             [ui.ev(FIT), ui.ev("$('statlist').querySelector('.sv b').textContent.length")], [[True, True, True, True], 5])
    # 記録が無いとき
    ui.open({"ci": 0, "cleared": 0})
    ui.ev("go('stats')")
    it0 = ui.ev(STAT_ITEMS)
    ui.check("統計（記録なし）: 平均時間は数字の場所に「—」・単位を出さない・ほかは 0 と初期値",
             [x[:3] for x in it0],
             [["解いた問題", "0", "問"], ["クラシック", "0 / 1000", "問"],
              ["平均時間", "—", ""],
              ["挑戦モード", chal, "問"], ["ヒント使用回数", "0", "回"]])
    ui.check("統計（記録なし）: 「—」は副次色・数字と同じ大きさ・位置は記録があるときと同じ",
             [ui.ev("(()=>{const n=[...$('statlist').querySelectorAll('.none')];return [n.length,"
                    "n.every(e=>getComputedStyle(e).color===%s('--dim')),getComputedStyle(n[0]).fontSize]})()" % V),
              [x[3:] for x in it0] == [x[3:] for x in it]],
             [[1, True, "%dpx" % num_px], True])
    ui.check("統計（記録なし）: 文言は足していない（上の節の文字は名前・数字・単位・「—」だけ）",
             ui.ev(r"$('statlist').innerText.replace(/\s+/g,'')"),
             "0問解いた問題0/1000問クラシック—平均時間%s問挑戦モード0回ヒント使用回数"
             % chal.replace(" ", ""))
    ui.check_no_errors("統計の 2 列で JS エラー 0")
    stats_recent(ui)
    stats_labels(ui)
    seen_unbounded(ui)


# 統計の上の 5 項目の文字（名前と数字と単位）と、画面に NaN・undefined・Infinity・null が出ていないか
STAT_TEXT = ("(()=>[[...$('statlist').querySelectorAll('.stat')].map(e=>e.querySelector('.sk').textContent+'='+"
             "e.querySelector('.sv').textContent),/NaN|undefined|Infinity|null/.test($('stats').innerText),"
             "/NaN|undefined|Infinity|null/.test($('statlist').innerText)])()")


def stats_recent(ui):
    """平均時間は直近 30 問（9.8。GAME-SPEC 9-2）。「いちばん速かった」を消し、記録 best も書かない・読み捨てる。
    古い保存データ・履歴 0 件・1 件・30 件に満たない・壊れた行でも、NaN などが出ない"""
    code = ui.ev("codeOf(COURSE[0])")
    row = lambda s, m="course": {"c": code, "d": 3, "s": s, "m": m}
    cases = [
        ("履歴 0 件", [], "—"),
        ("履歴 1 件", [row(42)], "42秒"),
        ("履歴 3 件（30 件に満たなければ、ある分の平均。10・20・31 → 20.3）", [row(10), row(20), row(31)], "20秒"),
        ("モードは分けない（クラシック・フリー・挑戦・共有の 4 件。10・20・30・40 → 25）",
         [row(10), row(20, "free"), row(30, "chal"), row(40, "share")], "25秒"),
        # 行そのものが null の履歴は、履歴の一覧（9.8 より前からのコード）が読めずに止まるので入れない（ゲームは書かない形）
        ("秒の壊れた行（秒が無い・文字・負）は数えない（30 と 50 → 40）",
         [{"c": code, "d": 3, "m": "course"}, row("abc"), row(-5), row(30), row(50)], "40秒"),
        ("秒の壊れた行だけ", [{"c": code, "d": 3, "m": "course"}, row("abc")], "—"),
    ]
    for name, hist, want in cases:
        # 秒の壊れた行は、下の履歴の一覧（9.8 より前からのコード）が秒をそのまま出すので、上の 5 項目だけを見る
        part = "壊れた" in name
        ui.open({"ci": 3, "cleared": 3, "hist": hist, "stats": {"n": 9, "sec": 999, "best": 1, "band": {}}})
        ui.ev("go('stats')")
        got = ui.ev(STAT_TEXT)
        ui.check("統計（%s）: 平均時間（直近 30 問）の値・NaN などが出ない（%s）" % (name, "上の 5 項目" if part else "画面全体"),
                 [[x for x in got[0] if x.startswith("平均時間")], got[2] if part else got[1], len(got[0])],
                 [["平均時間=" + want], False, 5])
    ui.check_no_errors("統計の平均時間で JS エラー 0")
    # 英語の名前
    ui.open({"ci": 3, "cleared": 3, "hist": [row(42)]}, lang="en")
    ui.ev("go('stats')")
    ui.check("統計（英語）: 平均時間の名前と値・「Fastest」が無い",
             [[x for x in ui.ev(STAT_TEXT)[0] if x.startswith("Avg")], "Fastest" in ui.ev("$('stats').innerText")],
             [["Avg. time=42s"], False])
    # 古い保存データ（best 入り）: 読み捨てて、次の保存で消える。ほかの記録は変わらない
    old = {"n": 4, "sec": 100, "best": 7, "band": {"3-8": 4}}
    ui.open({"ci": 3, "cleared": 3, "hist": [row(20), row(30)], "stats": old})
    ui.check("読み込み: 統計の best は読み捨てる（9.8）・ほかの統計の記録はそのまま",
             ui.ev("G.stats"), {"n": 4, "sec": 100, "band": {"3-8": 4}})
    ui.ev("go('stats')")
    ui.check("統計（古い保存データ）: 「いちばん速かった」が無く、平均時間は履歴の 2 件から（25 秒）",
             [ui.ev("$('stats').innerText.includes('いちばん速かった')"),
              [x for x in ui.ev(STAT_TEXT)[0] if x.startswith("平均時間")]],
             [False, ["平均時間=25秒"]])
    ui.ev("start('course')")
    ui.solve()
    time.sleep(0.3)                     # save() は 150ms 後に書く
    saved = json.loads(ui.ev("localStorage.getItem(%s)" % json.dumps("make10.progress.v4")))
    ui.check("保存: 解いたあとも、統計に best を書かない・n と sec は今までどおり数える（9.8）",
             ["best" in saved["stats"], saved["stats"]["n"], saved["stats"]["sec"] > 100], [False, 5, True])
    # 履歴 31 件以上: 新しい方から 30 件だけ。31 件目（いちばん古い 1 件）は数えない
    hist = [row(10) for _ in range(30)] + [row(9999)]
    ui.open({"ci": 3, "cleared": 3, "hist": hist})
    ui.ev("go('stats')")
    ui.check("統計（履歴 31 件）: 平均は新しい方から 30 件（31 件目の 9999 秒は数えない）",
             [x for x in ui.ev(STAT_TEXT)[0] if x.startswith("平均時間")], ["平均時間=10秒"])
    ui.ev("go('home');start('course')")
    ui.solve()
    ui.ev("go('home');go('stats')")
    ui.check("統計: 解くと、平均時間はその場で新しい 30 件から数え直す（いちばん新しい行が先頭に入る）",
             ui.ev("[G.hist.length,recentAvg()===Math.round(G.hist.slice(0,30).reduce((a,h)=>a+h.s,0)/30)]"), [32, True])
    ui.check_no_errors("統計の平均時間（古い保存データ）で JS エラー 0")


def stats_labels(ui):
    """統計の画面の名前に括弧が無い（9.9。「解いた問題（ユニーク）」「平均時間（直近 30 問）」から括弧を外した）。
    節の見出しは「難易度別クリア数」。履歴の行（禁止の印つきの問題を含む）も含めて、画面のどこにも括弧が無い"""
    want = {"ja": [["解いた問題", "クラシック", "平均時間", "挑戦モード", "ヒント使用回数"], ["難易度別クリア数", "最近解いた問題"]],
            "en": [["Puzzles solved", "Classic", "Avg. time", "Challenge", "Hints used"],
                   ["Clears by difficulty", "Recently solved"]]}
    for lang in ("ja", "en"):
        ui.open({"ci": 3, "cleared": 3}, lang=lang)
        hist = ui.ev("[COURSE.find(p=>p.rc!=='N'),COURSE[0],CHAL[0]].map((p,i)=>({c:codeOf(p),d:p.d,s:30+i,m:['course','free','chal'][i]}))")
        ui.open({"ci": 3, "cleared": 3, "hist": hist,
                 "stats": {"n": 3, "sec": 93, "band": {"3-8": 2, "17+": 1}}}, lang=lang)
        ui.ev("go('stats')")
        ui.check("統計（%s）: 上の 5 項目と節の見出しの名前（括弧なし。9.9）" % lang,
                 ui.ev("[[...$('statlist').querySelectorAll('.sk')].map(e=>e.textContent),"
                       "[...document.querySelectorAll('#stats h3')].map(e=>e.textContent)]"), want[lang])
        ui.check("統計（%s）: 画面のどこにも括弧が無い（履歴に禁止の印つきの行がある）" % lang,
                 ui.ev("[$('stathist').querySelectorAll('.toggle').length,"
                       "/[(){}\\[\\]（）［］「」]/.test($('stats').innerText),$('stats').innerText.includes(%s)]"
                       % json.dumps({"ja": "禁止", "en": "No "}[lang])),
                 [3, False, True])
    ui.check_no_errors("統計の名前で JS エラー 0")


def seen_unbounded(ui):
    """解いた問題（G.seen）に上限が無い（10.0。9.9 までは 5000 件で古い方から捨てていた）。
    5000 件を超える保存データで、解くと「解いた問題」が増え続け、保存と読み直しで件数が変わらない。
    捨てられた問題を解き直しても、初めて解いた扱いにならない（ホームの累計が二重に増えない）"""
    c0, c1 = ui.ev("[codeOf(COURSE[0]),codeOf(COURSE[1])]")
    others = ui.ev("[...INDEX.values()].map(codeOf).filter(c=>c!==%s&&c!==%s).slice(0,5000)" % (json.dumps(c0), json.dumps(c1)))
    seen = [c1] + others                     # 5001 件。いちばん古いのが本編 2 問目
    ui.open({"ci": 0, "cleared": 5001, "seen": seen})
    ui.check("読み込み: 5000 件を超える seen をそのまま読む（5001 件）", ui.ev("G.seen.length"), 5001)
    ui.ev("start('course')")
    ui.solve()
    ui.ev("advance()")                       # 「つぎへ」（本編の位置を 2 問目へ。保存もする）
    time.sleep(0.3)                          # save() は 150ms 後に書く
    ui.ev("go('stats')")
    ui.check("解く（本編 1 問目）: 解いた問題は 5002 に増え、いちばん古い 1 件も残る・累計も 5002（10.0）",
             ui.ev("[G.seen.length,G.seen[0]===%s,$('statlist').querySelector('.sv b').textContent,G.cleared]" % json.dumps(c1)),
             [5002, True, "5002", 5002])
    saved = json.loads(ui.ev("localStorage.getItem(%s)" % json.dumps("make10.progress.v4")))
    ui.check("保存: seen は 5002 件のまま書く（捨てない）", [len(saved["seen"]), saved["seen"][0], saved["seen"][-1]], [5002, c1, c0])
    ui.open(saved)
    ui.ev("go('stats')")
    ui.check("読み直し: 件数と中身が変わらない・統計の「解いた問題」も 5002",
             [ui.ev("G.seen.length"), ui.ev("JSON.stringify(G.seen)") == json.dumps(saved["seen"], separators=(",", ":")),
              ui.ev("$('statlist').querySelector('.sv b').textContent")], [5002, True, "5002"])
    # いちばん古い 1 件（本編 2 問目）を解き直す。9.9 までは上限で捨てられていて、初めて解いた扱いになり累計が増えていた
    ui.ev("go('home');start('course')")
    ui.check("本編 2 問目へ進んでいる", ui.ev("codeOf(cur)"), c1)
    ui.solve()
    ui.check("解き直し（前から seen にある問題）: 解いた問題も累計も増えない（5002 のまま）",
             ui.ev("[G.seen.length,G.cleared,G.seen.filter(c=>c===%s).length]" % json.dumps(c1)), [5002, 5002, 1])
    ui.check_no_errors("5000 件を超える seen で JS エラー 0")
