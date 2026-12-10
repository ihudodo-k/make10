# -*- coding: utf-8 -*-
"""遊び方（9.5。Web のデイリーの遊び方を手本に作り直した。10.6 で文を短い言い切りに替え、行を減らした。GAME-SPEC 7-4）。

9.5 まではケース look の中にあった（9.6 で分けた。1 ファイル 1 主題）:
  - 並びと文・見本の盤 2 組（Web のデイリーと同じ部品。盤の実物と同じ見た目・同じ動き）・式・アイコン
  - 金は見本の「10」だけ・動きを減らす設定・はみ出し（日本語・英語・360×640 も）
  - 節の見出しの様式（9.7 で 13px・700・副次色）
  - 名前と説明の行の区切り（11.0。日本語は全部「：」、英語は全部「 · 」。9.7〜10.9 はモードの行だけ「・・・」「 — 」だった）。
    計算のきまりの行（名前＋式の見本）は対象の外
  - 題の行（9.6）: シートを下へ動かしても、題の行（＜ と 題）が上に残り、＜ が本文に重ならない。
    本文は題の行の下地の下をくぐる。同じ作りの統計のシートも見る（題の行の決まり .sheet h2 は 4 枚のシートで共通）
Web と同じ文と部品がそろっていることは verify_daily.py のケース sync が照合する。
"""
import json
import time

NAME = "遊び方"

# テーマ変数を解決した色
V = ("(n=>{const e=document.createElement('i');e.style.color='var('+n+')';"
     "document.body.appendChild(e);const c=getComputedStyle(e).color;e.remove();return c})")


# ── 遊び方（9.5。10.6 で、短い言い切りと体言止めの文に替え、行を減らした。GAME-SPEC 7-4）──
HELP_LINES = {
    "ja": [["P", "4 つの数字を順番どおりに全部使って 10 を作る"],
           ["H3", "計算のきまり"],
           ["P", "^ は右から計算　2 ^ 3 ^ 2 = 2 ^ ( 3 ^ 2 )"],
           ["P", "0 ^ 0 = 1"], ["P", "0! = 1"],
           ["P", "階乗は 12! まで。13! 以上は使用不可"], ["P", "0 での割り算は不可"],
           ["H3", "操作"],
           ["P", "置く：記号を式の中へドラッグ"], ["P", "外す：置いた記号を式の外へドラッグ"],
           ["P", "タップで置く：記号をタップして選び、置き場所をタップ。置いた記号はタップで外す"],
           ["H3", "ヒント"],
           ["P", "3 段階。1 段階開くごとに 1 つ使用"], ["P", "3 段階目の式をタップで、全解答を表示"],
           ["P", "挑戦モードで 2 問解くごとに 1 つ獲得"],
           ["H3", "モード"],
           ["P", "クラシック：進むほど高難度"], ["P", "フリープレイ：まだ解いていない問題を優先して出題"],
           ["P", "挑戦モード：クラシックとフリープレイで 100 問解くと解放"], ["P", "デイリー：1 日 1 問"],
           ["H3", "統計"],
           ["P", "平均時間：直近 30 問の、解くまでにかかった時間の平均"],
           ["P", "ヒント使用回数：これまでに開いたヒントの数。デイリーは除く"],
           ["P", "難易度別クリア数：難易度ごとの解いた回数"],
           ["P", "最近解いた問題：新しい順に 30 件。タップで、もう一度挑戦"],
           ["H3", "デイリー"],
           ["P", "1 日 1 問"], ["P", "ヒント：共有して獲得。1 日 2 回まで"], ["P", "ギブアップ：解答例を表示"], ["P", "3 日連続ごとに、クラシックのヒントを獲得。3 日で 1 つ、6 日で 2 つと増え、最大 5 つ。解かなかった日やギブアップで 1 つに戻る"],
           ["P", "毎日 0 時に更新（端末時刻）"],
           ["H3", "共有コード"],
           ["P", "問題ごとに設定された 5 文字のコード"], ["P", "共有：問題の画面の右上から、コードを送信"],
           ["P", "コピー：問題の画面の上のコードをタップ"], ["P", "ひらく：問題コードをホームの欄に入れて「ひらく」"]],
    "en": [["P", "Make 10 using all four numbers in order"],
           ["H3", "Rules"],
           ["P", "^ goes right to left · 2 ^ 3 ^ 2 = 2 ^ ( 3 ^ 2 )"],
           ["P", "0 ^ 0 = 1"], ["P", "0! = 1"],
           ["P", "Factorials up to 12!. 13! and above not allowed"], ["P", "Division by 0 not allowed"],
           ["H3", "Controls"],
           ["P", "Place · Drag a symbol into the expression"], ["P", "Remove · Drag a placed symbol out of the expression"],
           ["P", "Tap to place · Tap a symbol, then tap a spot. Tap a placed symbol to remove it"],
           ["H3", "Hints"],
           ["P", "3 steps. Each new step uses one hint"], ["P", "In step 3, tap the expression to show all solutions"],
           ["P", "Get one for every 2 Challenge puzzles solved"],
           ["H3", "Modes"],
           ["P", "Classic · Harder as you go"], ["P", "Free Play · Unsolved puzzles first"],
           ["P", "Challenge · Unlocks after 100 solves in Classic and Free Play"], ["P", "Daily · One puzzle a day"],
           ["H3", "Stats"],
           ["P", "Avg. time · Average solve time of your last 30 puzzles"],
           ["P", "Hints used · Total hints opened, not counting Daily"],
           ["P", "Clears by difficulty · Solves per difficulty"],
           ["P", "Recently solved · Your last 30, newest first. Tap one to try again"],
           ["H3", "Daily"],
           ["P", "One puzzle a day"], ["P", "Hint · Share to get one. Up to 2 a day"], ["P", "Give up · Shows a solution"], ["P", "Get Classic hints for every 3-day streak: 1 at 3 days, 2 at 6 days, up to 5. A missed day or a give-up resets it to 1"],
           ["P", "New puzzle every day at midnight (your local time)"],
           ["H3", "Share codes"],
           ["P", "Every puzzle has its own 5-character code"],
           ["P", "Share · Send the code from the top right of the puzzle screen"],
           ["P", "Copy · Tap the code at the top of the puzzle screen"],
           ["P", "Open · Enter a code on Home and tap Open"]],
}
# 太字（10.6）: 各行の「：」（英語は「 · 」）の前の名前・モードの名前・決まりの要。11.18 から、頭の 3 つは「^ とは」「! とは」の説明の中
HELP_BOLD = {"ja": ["累乗", "^ は右から計算", "階乗", "^ は右から計算", "階乗は 12! まで", "置く", "外す", "タップで置く",
                    "クラシック", "フリープレイ", "挑戦モード", "デイリー", "平均時間", "ヒント使用回数", "難易度別クリア数", "最近解いた問題",
                    "ヒント", "ギブアップ", "共有", "コピー", "ひらく"],
             "en": ["Power", "^ goes right to left", "Factorial", "^ goes right to left", "Factorials up to 12!", "Place", "Remove", "Tap to place",
                    "Classic", "Free Play", "Challenge", "Daily", "Avg. time", "Hints used", "Clears by difficulty", "Recently solved",
                    "Hint", "Give up", "Share", "Copy", "Open"]}
# 見本の 2 組 [手順の番号, 図の名前, 説明]（Web と同じ文）と、操作の節の最後の赤い括弧の見本（10.7。本編だけ。手順の番号は無い）
HELP_FIGS = {"ja": [["1", "見本: 8 7 5 2 の、8 と 7 のあいだに − を置く", "記号を数字のあいだへドラッグして置く\n（設定でタップ配置にもできる）"],
                    ["2", "見本: ( 8 − 7 ) × 5 × 2 は、括弧の中から計算して 10。正解", "括弧の中から先に計算。10 になれば正解"]],
             "en": [["1", "Example: placing − between 8 and 7 in 8 7 5 2", "Drag a symbol between the numbers\n(or turn on Tap to place in Settings)"],
                    ["2", "Example: ( 8 − 7 ) × 5 × 2 is calculated from the parentheses and makes 10. Solved",
                     "Parentheses first. Make 10 and it's solved"],
                    [None, "Example: in ( 8 − 7 × 5 × 2, the ( is red because it has no )", "A red parenthesis has no match"]]}
HELP_FIGS["ja"].append([None, "見本: ( 8 − 7 × 5 × 2 の ( が赤い。対応する ) が無い", "赤い括弧は対応が取れていない"])
# グレーの括弧の見本（11.32）: 赤い括弧の見本のすぐ後。説明の文は Web のデイリーと同じ（daily.help_dead_paren）
HELP_FIGS["ja"].append([None, "見本: 8 − ( 7 × 5 ) × 2 の ( と ) がグレー。外しても計算は同じ", "グレーの括弧は、計算に効いていない括弧"])
HELP_FIGS["en"].append([None, "Example: in 8 − ( 7 × 5 ) × 2, the ( and ) are gray because the calculation is the same without them",
                        "Gray parentheses have no effect"])
# 6 つの言語のグレーの括弧の説明（11.32・D1.28。本編と Web で同じ文）
DEAD_CAP = {"ja": "グレーの括弧は、計算に効いていない括弧", "en": "Gray parentheses have no effect",
            "es": "Los paréntesis grises no cambian nada", "pt-BR": "Parênteses cinza não fazem diferença",
            "de": "Graue Klammern ändern nichts", "fr": "Les parenthèses grises ne changent rien"}
# 赤い括弧の見本（10.7）の位置: 操作の節の最後の文（タップで置く）のすぐ後で、次はヒントの節の見出し
RED_FIG_POS = ("(()=>{const f=document.querySelector('#help .hdpar').closest('.hfig'),p=f.previousElementSibling,n=f.nextElementSibling;"
               "return [p.getAttribute('data-i18n-html'),n.tagName+':'+n.getAttribute('data-i18n')]})()")
# 3⁴ の 4（<sup>。10.6）: [字, 式の字に対する大きさ, その行の高さが 0 ^ 0 の行と同じか, 行の上に収まるか, 中心が式の字の中心より 2px 以上上か]
SUP = ("(function(){const s=document.querySelector('#help code sup'),c=s.parentElement,p=c.closest('p'),"
       "z=[...document.querySelectorAll('#help p')].find(e=>e.textContent.trim()==='0 ^ 0 = 1'),"
       "sr=s.getBoundingClientRect(),cr=c.getBoundingClientRect(),pr=p.getBoundingClientRect();"
       "return [s.textContent,Math.round(parseFloat(getComputedStyle(s).fontSize)/parseFloat(getComputedStyle(c).fontSize)*100)/100,"
       "Math.abs(pr.height-z.getBoundingClientRect().height)<0.5,sr.top>=pr.top,(sr.top+sr.bottom)/2<(cr.top+cr.bottom)/2-2]})()")
SUP_WANT = ["4", 0.62, True, True, True]
# 文の中の数と、コードの値（10.6）。文がコードとずれたらここで止まる
NUMS = ("[AVG_RECENT,CHAL_AT,CHAL_REWARD_N,codeOf(COURSE[0]).length,"
        "fct(R(12n))!==null&&fct(R(13n))===null,(()=>{const o=shareCount,u=hintUsed;shareCount=9;hintUsed=0;"
        "const n=hintLeft();shareCount=o;hintUsed=u;return n})()]")
NUMS_WANT = [30, 100, 2, 5, True, 2]
# 名前と説明の行の区切り（11.0）: 計算のきまりの節（名前＋式の見本）を除き、行の頭が太字の名前の行を集めて
# [節のキー, 太字の名前, 太字のすぐ後の 3 文字] を返す。見本の盤（div）の説明と、アイコンの行の span の中も見る
SEP_ROWS = ("(()=>{const out=[];let sec=null;for(const e of $('help').children){"
            "if(e.tagName==='H3'){sec=e.getAttribute('data-i18n');continue}"
            "if(e.tagName!=='P'||sec==='help.sec_rules')continue;"
            "const b=e.querySelector('b');if(!b)continue;"
            "const host=b.parentElement;if(host.firstChild!==b||(host!==e&&!(e.classList.contains('hico')&&host.parentElement===e)))continue;"
            "const n=b.nextSibling;out.push([sec,b.textContent,n&&n.nodeType===3?n.textContent.slice(0,3):null])}"
            "return out})()")
# 名前と説明の行の数（11.0）: 操作 3・モード 4・統計 4・デイリー 2（ヒント・ギブアップ）・共有コード 3
SEP_N = 16
# 遊び方の並び: 見出し（H3）と文（P。見本の説明は .hfig の中なので入らない）
HELP_SEQ = "[...$('help').children].filter(e=>e.tagName==='P'||e.tagName==='H3').map(e=>[e.tagName,e.textContent.trim()])"
HD = "document.getAnimations().filter(a=>(a.animationName||'').startsWith('hd-'))"
# 見本の部品の見た目を、盤の実物と比べる（Web のケース help と同じ比べ方。色・太さ・線は同じ、大きさは盤の寸法 × 倍率 --dk）
HELP_LOOK = r"""(function(){
  const q=s=>document.querySelector(s), cs=e=>getComputedStyle(e), bad=[];
  const dk=parseFloat(cs(q('#help .hdemo')).getPropertyValue('--dk'));
  const same=(name,a,b,props)=>{if(!a||!b){bad.push(name+': 要素が無い');return}
    for(const p of props)if(cs(a)[p]!==cs(b)[p])bad.push(name+'.'+p+': 盤 '+cs(a)[p]+' / 見本 '+cs(b)[p])};
  const ratio=(name,a,b,props,k)=>{if(!a||!b)return;
    for(const p of props){const x=parseFloat(cs(a)[p]),y=parseFloat(cs(b)[p]);
      if(!(x>0)||Math.abs(y-x*k)>0.06)bad.push(name+'.'+p+': 盤 '+x+' × '+k+' / 見本 '+y)}};
  const d=q('#help .hd2');
  same('数字',q('#expr .num'),d.querySelector('.dnum'),['color','fontWeight','fontVariantNumeric']);
  ratio('数字',q('#expr .num'),d.querySelector('.dnum'),['fontSize','width','height','marginLeft'],dk);
  same('演算',q('#expr .tok.op'),d.querySelector('.dtok.op'),['color','fontWeight']);
  ratio('演算',q('#expr .tok.op'),d.querySelector('.dtok.op'),['fontSize','width','height'],dk);
  same('括弧',q('#expr .tok.lp'),d.querySelector('.dtok.par'),['color','fontWeight']);
  ratio('括弧',q('#expr .tok.lp'),d.querySelector('.dtok.par'),['fontSize','width','height'],dk);
  const line=['borderTopColor','borderTopStyle','borderTopWidth','backgroundColor'];
  same('枠',q('#expr .zone.live:not(.hot)'),q('#help .hd1 .dzone'),line);
  same('吸着した枠',q('#expr .zone.hot'),q('#help .hd1 .dhot'),line);
  same('トレイの記号',q('#tray .chip:not(.off)'),q('#help .hd1 .dchip'),['color','fontWeight']);
  ratio('トレイの記号',q('#tray .chip:not(.off)'),q('#help .hd1 .dchip'),['fontSize'],dk);
  same('トレイの線',q('#tray'),q('#help .hd1 .dtray'),['borderTopColor','borderTopStyle','borderTopWidth']);
  same('10',q('#eq.hit'),d.querySelector('.deq'),['color','fontWeight','fontVariantNumeric']);
  same('運んでいる記号',q('#ghost'),q('#help .hd1 .dghost'),['color','fontWeight']);
  ratio('運んでいる記号',q('#ghost'),q('#help .hd1 .dghost'),['fontSize'],dk);
  return {bad,dk}})()"""
# 遊び方のシートの中で、横にはみ出す要素・はみ出す段落・折り返した式・横の動き・画面全体の縦の動き
HELP_FIT = ("(()=>{const h=$('help'),hb=h.getBoundingClientRect(),bad=[];"
            "for(const e of h.querySelectorAll('*')){const r=e.getBoundingClientRect();if(!r.width)continue;"
            "if(r.left<hb.left-0.5||r.right>hb.right+0.5)bad.push(e.className||e.tagName)}"
            "for(const p of h.querySelectorAll('p'))if(p.scrollWidth>p.clientWidth+1)bad.push('p:'+p.textContent.slice(0,12));"
            "return [bad,[...h.querySelectorAll('code')].filter(c=>!c.closest('[hidden]')&&c.getClientRects().length!==1).map(c=>c.textContent),"
            "h.scrollWidth>h.clientWidth,document.documentElement.scrollWidth>innerWidth,"
            "document.documentElement.scrollHeight>innerHeight+1]})()")


# 手順の番号と、見本のいちばん上の行（1 は式の行・2 は「10」の行）の、縦の真ん中の差（px）と、動きの間に番号・見本・説明の上端が動いた幅（11.42・D1.32）
STEP_MID = r"""((root)=>[...document.querySelectorAll(root+' .hfig')].filter(f=>f.querySelector('.hstep')).map(f=>{const r=e=>e.getBoundingClientRect(),
s=r(f.querySelector('.hstep')),row=r(f.querySelector('.deq')||f.querySelector('.dexpr'));return +Math.abs((s.top+s.height/2)-(row.top+row.height/2)).toFixed(2)}))"""
STEP_TOPS = r"""((root)=>[...document.querySelectorAll(root+' .hfig')].filter(f=>f.querySelector('.hstep')).flatMap(f=>['.hstep','.hdemo','.dexpr','.hcap'].map(q=>f.querySelector(q).getBoundingClientRect().top)))"""


def step_checks(ui, root, tag):
    """番号が行の真ん中（差 0.5px 以内）・見本が動いている 2.4 秒の間、番号・見本・説明の上端が 0.5px も動かない"""
    ui.check("%s: 手順の番号は、見本のいちばん上の行（1 は式・2 は 10）の縦の真ん中（差 0.5px 以内）" % tag,
             [d <= 0.5 for d in ui.ev(STEP_MID + "('%s')" % root)], [True, True])
    lo = hi = ui.ev(STEP_TOPS + "('%s')" % root)
    for _ in range(12):
        time.sleep(0.2)
        v = ui.ev(STEP_TOPS + "('%s')" % root)
        lo, hi = [min(a, b) for a, b in zip(lo, v)], [max(a, b) for a, b in zip(hi, v)]
    ui.check("%s: 見本が動いている間（2.4 秒）、番号・見本・式の行・説明の上端は動かない（0.5px 以内）" % tag,
             max(b - a for a, b in zip(lo, hi)) <= 0.5, True)

def sheet(ui):
    """遊び方（9.5）。並び・文・見本の盤（Web と同じ部品・同じ動き・盤と同じ見た目）・アイコン・はみ出し"""
    for lang in ("ja", "en"):
        ui.open(lang=lang)
        ui.ev("go('help')")
        time.sleep(0.3)
        ui.check("遊び方（%s）: 見出しと、節の見出し・文の並び（9.5）" % lang,
                 [ui.ev("document.querySelector('#help h2').textContent"), ui.ev(HELP_SEQ)],
                 [{"ja": "遊び方", "en": "How to play"}[lang], HELP_LINES[lang]])
        if lang == "ja":
            VP = ui.ev("[innerWidth,innerHeight]")
            for w, h in ((430, 900), (360, 690), (360, 640), (320, 568)):
                ui.c.metrics(w, h)
                time.sleep(0.2)
                step_checks(ui, "#help", "遊び方（%d×%d）" % (w, h))
            ui.c.metrics(*VP)
            time.sleep(0.2)
        ui.check("遊び方（%s）: 見本は 2 組で、最初の文のすぐ後。手順の番号・図の名前・説明（Web と同じ文）" % lang,
                 [ui.ev("[...document.querySelectorAll('#help .hfig')].map(f=>[f.querySelector('.hstep')?.textContent??null,"
                        "f.querySelector('.hdemo').getAttribute('aria-label'),f.querySelector('.hcap').textContent])"),
                  ui.ev("[1,2,3].map(i=>$('help').children[i].tagName+'.'+$('help').children[i].className).join('|')")],
                 [HELP_FIGS[lang], "P.|DIV.hfig|DIV.hfig"])
        ui.check("遊び方（%s）: 赤い括弧の見本は操作の節の最後の文のすぐ後（10.7）で、その次がグレーの括弧の見本・その次はヒントの節（11.32）" % lang,
                 [ui.ev(RED_FIG_POS),
                  ui.ev("(()=>{const f=document.querySelector('#help .hddead').closest('.hfig'),p=f.previousElementSibling,n=f.nextElementSibling;"
                        "return [!!p.querySelector('.hdpar'),n.tagName+':'+n.getAttribute('data-i18n')]})()")],
                 [["help.c_tap_html", "DIV:null"], [True, "H3:help.sec_hint"]])
        rows = ui.ev(SEP_ROWS)
        sep = {"ja": "：", "en": " · "}[lang]
        bad = [r for r in rows
               if not (r[2] or "").startswith(sep) or (lang == "en" and (r[2] or "")[3:4] == " ")]
        ui.check("遊び方（%s）: 名前と説明の行（計算のきまりを除く）は %d 行で、区切りはどれも「%s」（11.0。・・・ や — が残っていたら赤）"
                 % (lang, SEP_N, sep), [len(rows), bad], [SEP_N, []])
        ui.check("遊び方（%s）: 遊び方の文に「・・・」「—」が無い（11.0）" % lang,
                 ui.ev("(()=>{const x=$('help').textContent;return [x.includes('・・・'),x.includes('—')]})()"), [False, False])
        ui.check("遊び方（%s）: 太字は、名前・モードの名前・決まりの要だけ（10.6）" % lang,
                 ui.ev("[...document.querySelectorAll('#help p b')].map(e=>e.textContent)"), HELP_BOLD[lang])
        ui.check("遊び方（%s）: 3⁴ の見本（<sup>）は 11.18 で「^ は累乗」の行と一緒に無くなった" % lang,
                 ui.ev("document.querySelectorAll('#help sup').length"), 0)
        ui.check("遊び方（%s）: 手順 1 の説明は、文の区切りで改行して、ちょうど 2 行" % lang,
                 ui.ev("(function(){const p=document.querySelector('#help .hd1').parentElement.querySelector('.hcap');"
                       "return [getComputedStyle(p).whiteSpace,Math.round(p.getBoundingClientRect().height/parseFloat(getComputedStyle(p).lineHeight))]})()"),
                 ["pre-line", 2])
        ui.check("遊び方（%s）: 見本に「正解」の文字は無い（11.17。盤の実物に合わせた）" % lang,
                 ui.ev("[!!document.querySelector('#help .hd2 .dsub'),document.querySelector('#help .hd2').textContent.includes(%s)]" % ('"正解"' if lang == "ja" else '"Solved"')),
                 [False, False])
        # はみ出し: 今の画面と、compact のときは 360×640 も。いちばん下へ送った後も見る
        for size in ([None] if ui.viewport == "normal" else [None, (360, 640)]):
            if size:
                ui.c.metrics(*size)
            try:
                if size:
                    ui.open(lang=lang)
                    ui.ev("go('help')")
                    time.sleep(0.3)
                a = ui.ev(HELP_FIT)
                ui.ev("$('help').scrollTop=99999")
                b = ui.ev(HELP_FIT)
                ui.ev("$('help').scrollTop=0")
                ui.check("遊び方（%s%s）: 横にはみ出さない・式は折り返さない・画面は縦に動かない（シートの中だけ動く）"
                         % (lang, "・360×640" if size else ""), [a, b], [[[], [], False, False, False]] * 2)
            finally:
                if size:
                    ui.c.metrics(360, 690)
    ui.open()
    ui.ev("go('help')")
    ui.check("式（「^ とは」の 4 つ・「! とは」の 3 つ（11.19 で 10! を消した）・^ は右から・0 ^ 0・0!。11.18）",
             ui.ev("[...document.querySelectorAll('#help code')].map(e=>e.textContent)"),
             ["2 ^ 3 = 2 × 2 × 2 = 8", "5 ^ 2 = 5 × 5 = 25", "2 ^ 3 ^ 2 = 2 ^ 9 = 512", "0 ^ 0 = 1",
              "3! = 3 × 2 × 1 = 6", "4! = 4 × 3 × 2 × 1 = 24", "0! = 1",
              "2 ^ 3 ^ 2 = 2 ^ ( 3 ^ 2 )", "0 ^ 0 = 1", "0! = 1"])
    ui.check("式は本文と同じ書体の太字で、折り返さない（Web と同じ）",
             ui.ev("(function(){const c=getComputedStyle(document.querySelector('#help code')),p=getComputedStyle(document.querySelector('#help p'));"
                   "return [c.whiteSpace,c.fontWeight,c.fontFamily===p.fontFamily]})()"), ["nowrap", "700", True])
    ui.check("文は 13px・行間 1.75・明るさ 85%（Web の遊び方と同じ）・段落の間は 6px",
             ui.ev("(function(){const s=getComputedStyle(document.querySelector('#help p'));"
                   "return [s.fontSize,Math.round(parseFloat(s.lineHeight)*100)/100,s.opacity,s.marginBottom]})()"),
             ["13px", 22.75, "0.85", "6px"])
    ui.check("アイコン付きの行は 3 つ（デイリーのヒント・ギブアップ・共有。10.6）で、絵柄は本物のボタンと同じ",
             ui.ev("[[...document.querySelectorAll('#help p.hico')].map(p=>p.querySelector('.hi').id),"
                   "[['hi-hint','hint'],['hi-giveup','dgiveup'],['hi-share','share']]"
                   ".map(([a,b])=>$(a).innerHTML===$(b).querySelector('svg').outerHTML)]"),
             [["hi-hint", "hi-giveup", "hi-share"], [True] * 3])
    ui.check("図の中身は読み上げから隠してある・見本は触れない（pointer-events:none）",
             ui.ev("[[...document.querySelectorAll('#help .hdemo')].every(d=>d.getAttribute('role')==='img'&&[...d.children].every(c=>c.getAttribute('aria-hidden')==='true')),"
                   "getComputedStyle(document.querySelector('#help .hdemo')).pointerEvents]"), [True, "none"])
    ui.check("見本に見えている文字（置いた後の 8 − 7 5 2 とトレイの 8 つ／10・( 8 − 7 ) × 5 × 2。11.17 で「正解」を外した）",
             ui.ev("[[...document.querySelectorAll('#help .hd1 .dexpr .dnum,#help .hd1 .dexpr .dtok')].map(e=>e.textContent).join(' '),"
                   "[...document.querySelectorAll('#help .hd1 .dchip')].map(e=>e.textContent).join(' '),"
                   "[...document.querySelectorAll('#help .hd2 .deq,#help .hd2 .dsub')].map(e=>e.textContent).join(' '),"
                   "[...document.querySelectorAll('#help .hd2 .dexpr>*')].map(e=>e.textContent).join(' '),"
                   "[...document.querySelectorAll('#help .hdpar .dexpr>*')].map(e=>e.textContent).join(' '),"
                   "[...document.querySelectorAll('#help .hddead .dexpr>*')].map(e=>e.textContent).join(' ')]"),
             ["8 − 7 5 2", "+ − × ÷ ^ ! ( )", "10", "( 8 − 7 ) × 5 × 2", "( 8 − 7 × 5 × 2", "8 − ( 7 × 5 ) × 2"])
    ui.check("開いている間: 見本の動きは 12 個。どれも 5 秒で繰り返し、動かすのは transform と opacity だけ",
             ui.ev("(function(){const a=" + HD + ";const keys=new Set();"
                   "a.forEach(x=>x.effect.getKeyframes().forEach(k=>Object.keys(k).forEach(p=>keys.add(p))));"
                   "['offset','computedOffset','easing','composite'].forEach(p=>keys.delete(p));"
                   "return [a.length,a.every(x=>x.playState==='running'),"
                   "a.every(x=>x.effect.getTiming().duration===5000&&x.effect.getTiming().iterations===Infinity),[...keys].sort()]})()"),
             [12, True, True, ["opacity", "transform"]])
    pos = ("(function(){const c=s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]};"
           "const o=s=>+getComputedStyle(document.querySelector(s)).opacity;"
           "const g=c('#help .hd1 .dghost'),z=c('#help .hd1 .ds1');"
           "return {slot:Math.hypot(g[0]-z[0],g[1]-z[1]),ghost:o('#help .hd1 .dghost'),hot:o('#help .hd1 .dhot'),tok:o('#help .hd1 .ds1 .dtok')}})()")
    ui.ev(HD + ".forEach(a=>{a.pause();a.currentTime=2200})")
    f = ui.ev(pos)
    ui.check("動きの途中（2.2 秒）: 運ぶ記号が 8 と 7 のあいだの枠に重なり、その枠が明るい",
             [f["slot"] < 1.5, f["ghost"], f["hot"], f["tok"]], [True, 1, 1, 0])
    ui.ev("go('settings')")
    ui.check("遊び方を閉じると、見本の動きは止まる（動いているものが 0 個）", ui.ev(HD + ".length"), 0)
    # 見本の見た目は、盤の実物と同じ（盤を解いた形にして、枠を開き、1 つを吸着の見た目にしてから比べる）
    # 本編 11 問目（4205）の解答例は ( 4 - 2 + 0 ) * 5 で、括弧・演算・数字がそろう。枠の色は遷移するので、待ってから比べる
    ui.open({"ci": 10})
    ui.ev("start('course')")
    ui.solve(wait=0.8)
    ui.ev("showZones('!');document.querySelector('#expr .zone.live').classList.add('hot');ghost.style.display='block'")
    ui.ev("$('help').classList.remove('hide')")
    time.sleep(0.6)
    look = ui.ev(HELP_LOOK)
    ui.ev("$('help').classList.add('hide');ghost.style.display='none'")
    ui.check("比べる相手がある（盤に括弧と演算がある）",
             ui.ev("document.querySelectorAll('#expr .tok.lp').length>0&&document.querySelectorAll('#expr .tok.op').length>0"), True)
    ui.check("見本の数字・演算・括弧・枠・吸着した枠・トレイ・「10」・「正解」・運ぶ記号は、盤の実物と同じ見た目（大きさは × 0.55）",
             [look["bad"], look["dk"]], [[], 0.55])
    ui.check("遊び方の中で金を使っているのは、見本の「10」だけ（正解の「10」の見本。Web の遊び方と同じ）",
             ui.ev("(()=>{const g=%s('--gold');return [...document.querySelectorAll('#help *')].filter(e=>getComputedStyle(e).color===g"
                   "&&getComputedStyle(e.parentElement).color!==g).map(e=>e.className+':'+e.textContent)})()" % V), ["deq:10"])
    ui.check("遊び方の中で赤を使っているのは、赤い括弧の見本の「(」だけ（10.7。文字・地・枠のどれも）",
             ui.ev("(()=>{const r=%s('--coral'),o=[];for(const e of document.querySelectorAll('#help *')){const c=getComputedStyle(e);"
                   "if(c.color===r&&getComputedStyle(e.parentElement).color!==r)o.push(e.className+':'+e.textContent);"
                   "if(c.backgroundColor===r||['Top','Right','Bottom','Left'].some(s=>c['border'+s+'Color']===r&&parseFloat(c['border'+s+'Width'])>0))o.push(e.className+':面か枠')}"
                   "return o})()" % V), ["dtok par dlone:("])
    ui.check("赤い括弧の見本: 数字・演算・括弧は、ほかの見本と同じ見た目（色は括弧だけ違う）・動きは無い",
             ui.ev("(()=>{const cs=e=>getComputedStyle(e),k=['color','fontWeight','fontSize','width','height'],"
                   "a=document.querySelector('#help .hd2'),b=document.querySelector('#help .hdpar'),bad=[];"
                   "for(const s of ['.dnum','.dtok.op'])for(const p of k)if(cs(a.querySelector(s))[p]!==cs(b.querySelector(s))[p])bad.push(s+'.'+p);"
                   "for(const p of ['fontWeight','fontSize','width','height'])if(cs(a.querySelector('.dtok.par'))[p]!==cs(b.querySelector('.dlone'))[p])bad.push('(.'+p);"
                   "return [bad,b.getAnimations({subtree:true}).length]})()"), [[], 0])
    ui.check("グレーの括弧の見本（11.32）: グレーなのは ( と ) の 2 つだけで、盤の計算に効いていない括弧（.tok.dead）と同じ色と薄さ・ほかは赤い括弧の見本と同じ見た目・動きは無い",
             ui.ev("(()=>{const cs=e=>getComputedStyle(e),b=document.querySelector('#help .hddead'),a=document.querySelector('#help .hdpar'),"
                   "d=[...b.querySelectorAll('.ddead')],t=document.createElement('span');t.className='tok lp dead';t.textContent='(';$('expr').append(t);"
                   "const w=[cs(t).color,cs(t).opacity];t.remove();const bad=[];"
                   "for(const s of ['.dnum','.dtok.op'])for(const p of ['color','fontWeight','fontSize','width','height'])if(cs(a.querySelector(s))[p]!==cs(b.querySelector(s))[p])bad.push(s+'.'+p);"
                   "return [d.map(e=>e.textContent).join(''),d.every(e=>cs(e).color===w[0]&&cs(e).opacity===w[1]),w[1],bad,b.getAnimations({subtree:true}).length]})()"),
             ["()", True, "0.45", [], 0])
    ui.open()
    ui.ev("go('home');start('free')")
    ui.check("グレーの括弧の見本の式（8 − ( 7 × 5 ) × 2）は、盤でも ( と ) がグレーになる式（ゲームの deadParens で確かめる）",
             ui.ev("(()=>{let id=0;const tk=[...'8-(7*5)*2'].map(ch=>({id:++id,...(/[0-9]/.test(ch)?{t:'num',v:+ch}:ch==='('?{t:'lp'}:ch===')'?{t:'rp'}:{t:'op',v:ch})}));"
                   "const tt=T(),old=tt.splice(0);tt.push(...tk);const d=[...deadParens(parse(tk))].map(i=>tk[i-1].t);tt.splice(0,tt.length,...old);return d})()"),
             ["lp", "rp"])
    # 動きを減らす設定: 動かさず、置いた後の形で止まっている
    ui.c.ws.call("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-reduced-motion", "value": "reduce"}]})
    try:
        ui.open()
        ui.ev("go('help')")
        time.sleep(0.3)
        ui.check("動きを減らす設定: 見本は動かず、置いた後の形（記号は置かれ、枠と運ぶ記号は見えない）",
                 [ui.ev(HD + ".length"),
                  ui.ev("(function(){const o=s=>+getComputedStyle(document.querySelector(s)).opacity;"
                        "return [o('#help .hd1 .ds1 .dtok'),o('#help .hd1 .dzone'),o('#help .hd1 .dhot'),o('#help .hd1 .dghost')]})()")],
                 [0, [1, 0, 0, 0]])
    finally:
        ui.c.ws.call("Emulation.setEmulatedMedia", {"features": []})
    ui.check_no_errors("遊び方で JS エラー 0")


# ── 「^ とは」「! とは」（11.18・D1.18。本編と Web で同じ部品。Web のケース help もこの関数を使う）──
# 11.19・D1.19: 大きめのボタン（設定の行と同じ形）を横に 2 つ並べ、説明はボタンの段の下に開く（^ が先）。! とは は 4 行
# 押すとその場で下に説明が開き、もう一度押すと閉じる。両方を同時に開いてよい。別の画面へは移らない
MORE_TEXT = {
    "ja": {"btn": ["^ とは", "! とは"],
           "pow": ["累乗：同じ数を複数回かける計算。^ の右の数が、かける回数", "2 ^ 3 = 2 × 2 × 2 = 8", "5 ^ 2 = 5 × 5 = 25",
                   "^ は右から計算　2 ^ 3 ^ 2 = 2 ^ 9 = 512", "このゲームでは 0 ^ 0 = 1"],
           "fac": ["階乗：その数から 1 まで、順にかける計算", "3! = 3 × 2 × 1 = 6", "4! = 4 × 3 × 2 × 1 = 24", "0! = 1"]},
    "en": {"btn": ["What is ^", "What is !"],
           "pow": ["Power · Multiplying the same number again and again. The number after ^ is how many times",
                   "2 ^ 3 = 2 × 2 × 2 = 8", "5 ^ 2 = 5 × 5 = 25", "^ goes right to left · 2 ^ 3 ^ 2 = 2 ^ 9 = 512", "In this game, 0 ^ 0 = 1"],
           "fac": ["Factorial · Multiplying every number from it down to 1", "3! = 3 × 2 × 1 = 6", "4! = 4 × 3 × 2 × 1 = 24", "0! = 1"]},
}
# 開き具合: [ボタンの aria-expanded 2 つ, 説明が見えているか 2 つ, › の回転（度） 2 つ]
MORE_STATE = ("(r=>{const b=[...r.querySelectorAll('.hmbtn')],p=b.map(x=>document.getElementById(x.getAttribute('aria-controls')));"
              "const deg=x=>{const m=new DOMMatrix(getComputedStyle(x.querySelector('.chev')).transform);return Math.round(Math.atan2(m.b,m.a)*180/Math.PI)};"
              "return [b.map(x=>x.getAttribute('aria-expanded')),p.map(x=>!x.hidden&&x.getBoundingClientRect().height>0),b.map(deg)]})(document.querySelector(%s))")


def _press(ui, sel):
    """本物のマウスの入力（CDP）で、要素の中央を押して離す。押す前に見える所へ送る"""
    ui.c.ev("document.querySelector(%s).scrollIntoView({block:'center'})" % json.dumps(sel))
    time.sleep(0.15)
    x, y = ui.c.ev("(e=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})(document.querySelector(%s))" % json.dumps(sel))
    for t in ("mouseMoved", "mousePressed", "mouseReleased"):
        ui.c.ws.call("Input.dispatchMouseEvent", {"type": t, "x": x, "y": y, "button": "left", "clickCount": 1})
    time.sleep(0.35)          # › の回転（0.2 秒）が終わるのを待つ


def more_checks(ui, root, scroller, opener, where, on_screen):
    """root = 遊び方の中身（本編 #help・Web #dhelpbody）、scroller = 縦に動く箱、opener(lang) = 遊び方を開く、
    where = 計算のきまりの頭の位置の確かめ（JS。ボタンの入れ物 .hmore が来るべき所なら true）、on_screen = 遊び方のままか（JS）"""
    R = json.dumps(root)
    for lang in ("ja", "en"):
        opener(lang)
        T = MORE_TEXT[lang]
        ui.check("%s: 「^ は累乗」「! は階乗」の 2 行は無い（11.18 で消した。辞書のキーも無い）" % lang,
                 ui.ev("[[...document.querySelectorAll(%s+' > p, '+%s+' > p')].some(p=>/^\\^ (は累乗|is power)|^! (は階乗|is factorial)/.test(p.textContent.trim())),"
                       "['daily.help_pow_html','daily.help_fac_html'].some(k=>k in STR_CORE.ja||k in STR_CORE.en)]" % (R, R)), [False, False])
        ui.check("%s: ボタンは 2 つ（%s）で、計算のきまりの頭にある・説明は閉じている・› は右向き・並びはボタン → その説明（11.19）" % (lang, "・".join(T["btn"])),
                 [ui.ev("[...document.querySelectorAll(%s+' .hmbtn')].map(b=>[b.tagName,b.textContent.trim(),b.getAttribute('aria-controls')])" % R),
                  ui.ev(where), ui.ev(MORE_STATE % R),
                  ui.ev("[...document.querySelector(%s+' .hmore').children].map(e=>e.id)" % R)],
                 [[["BUTTON", T["btn"][0], "hmp-pow"], ["BUTTON", T["btn"][1], "hmp-fac"]], True,
                  [["false", "false"], [False, False], [0, 0]], ["hm-pow", "hmp-pow", "hm-fac", "hmp-fac"]])
        ui.check("%s: 説明の文（^ とは 5 行・! とは 4 行。11.19 で 10! の行と「12! まで」を消した）" % lang,
                 ui.ev("['hmp-pow','hmp-fac'].map(id=>[...document.getElementById(id).querySelectorAll('p')].map(p=>p.textContent.trim()))"),
                 [T["pow"], T["fac"]])
        # 押すと開き、もう一度押すと閉じる（本物のマウスの入力）。両方を同時に開ける・別の画面へは移らない
        seq = [("#hm-pow", [["true", "false"], [True, False], [90, 0]], "^ を押すと ^ だけ開き、› が下向き"),
               ("#hm-fac", [["true", "true"], [True, True], [90, 90]], "! も押すと両方が開いている"),
               ("#hm-pow", [["false", "true"], [False, True], [0, 90]], "^ をもう一度押すと ^ だけ閉じる"),
               ("#hm-fac", [["false", "false"], [False, False], [0, 0]], "! をもう一度押すと両方が閉じる")]
        for sel, want, label in seq:
            _press(ui, root + " " + sel)
            ui.check("%s: %s・遊び方のまま（別の画面へ移らない）" % (lang, label), [ui.ev(MORE_STATE % R), ui.ev(on_screen)], [want, True])
    ui.check("ボタンは押せると分かる大きめのボタン（11.19。設定の行と同じ形: 面 --panel・線 1px --edge・角丸 13px・13.5px・700・--paper）。"
             "高さ 48px 以上・2 つが横に並び、同じ幅で本文の幅いっぱい（間 10px）。› は --dim で 16px",
             ui.ev("(()=>{const bs=[...document.querySelectorAll(%s+' .hmbtn')],w=document.querySelector(%s+' .hmore').getBoundingClientRect().width;"
                   "return bs.map((b,i)=>{const c=getComputedStyle(b),r=b.getBoundingClientRect(),v=b.querySelector('.chev').getBoundingClientRect();"
                   "return [c.backgroundColor===%s('--panel'),['Top','Right','Bottom','Left'].map(s=>c['border'+s+'Width']).join(),c.borderTopColor===%s('--edge'),"
                   "c.borderRadius,c.fontSize,c.fontWeight,c.color===%s('--paper'),r.height>=48,Math.abs(r.width-(w-10)/2)<1,"
                   "Math.abs(r.top-bs[0].getBoundingClientRect().top)<0.5,getComputedStyle(b.querySelector('.chev')).color===%s('--dim'),Math.round(v.width)]})})()" % (R, R, V, V, V, V)),
             [[True, "1px,1px,1px,1px", True, "13px", "13.5px", "700", True, True, True, True, True, 16]] * 2)
    ui.ev("document.querySelectorAll(%s+' .hmbtn').forEach(b=>b.click())" % R)
    ui.check("開いた説明は、左の細い線 1 本（1px・--edge）だけで区切る（地は透明・ほかの枠なし）。文は遊び方の文と同じ（13px・行間 1.75・85%）",
             ui.ev("[...document.querySelectorAll(%s+' .hmpanel')].map(p=>{const c=getComputedStyle(p),q=getComputedStyle(p.querySelector('p')),"
                   "o=getComputedStyle(document.querySelector(%s+' > p'));"
                   "return [c.backgroundColor,c.borderLeftWidth,c.borderLeftColor===%s('--edge'),[c.borderTopWidth,c.borderRightWidth,c.borderBottomWidth].join(),"
                   "q.fontSize===o.fontSize&&q.lineHeight===o.lineHeight&&q.opacity===o.opacity]})" % (R, R, V)),
             [["rgba(0, 0, 0, 0)", "1px", True, "0px,0px,0px", True]] * 2)
    ui.check("説明の中に金も赤も無い",
             ui.ev("(()=>{const g=%s('--gold'),r=%s('--coral');return [...document.querySelectorAll(%s+' .hmore *')]"
                   ".filter(e=>{const c=getComputedStyle(e);return [c.color,c.backgroundColor,c.borderLeftColor].some(x=>x===g||x===r)}).length})()" % (V, V, R)), 0)
    for lang in ("ja", "en"):
        ui.check("辞書（%s）: 説明とボタンの文に、感嘆の「！」「!」（文字のすぐ後の !）と「です」「ます」が無い・タグは _html のキーだけ" % lang,
                 ui.ev("Object.entries(STR_CORE.%s).filter(([k])=>/^daily\\.help_(pow|fac)_(btn|d\\d_html)$/.test(k))"
                       ".filter(([k,v])=>/！|[A-Za-z\\u3040-\\u9fff]!|です|ます/.test(v.replace(/<[^>]+>/g,''))||(!k.endsWith('_html')&&/</.test(v))).map(([k])=>k)" % lang), [])


def more_fit(ui, root, scroller, opener, size):
    """両方を開いて、はみ出さない・式は折り返さない・それぞれの説明は 1 画面（縦に動く箱の見えている高さ）に収まる"""
    R, SC = json.dumps(root), json.dumps(scroller)
    for lang in ("ja", "en"):
        opener(lang)
        ui.ev("document.querySelectorAll(%s+' .hmbtn').forEach(b=>b.click())" % R)
        time.sleep(0.3)
        got = ui.ev("(()=>{const sc=document.querySelector(%s),sb=sc.getBoundingClientRect(),bad=[];"
                    "for(const e of document.querySelectorAll(%s+' .hmore, '+%s+' .hmore *')){const r=e.getBoundingClientRect();"
                    "if(r.width&&(r.left<sb.left-0.5||r.right>sb.right+0.5))bad.push(e.className||e.tagName)}"
                    "const wrap=[...document.querySelectorAll(%s+' .hmpanel code')].filter(c=>c.getClientRects().length!==1).map(c=>c.textContent);"
                    "const vis=sc.clientHeight,ps=[...document.querySelectorAll(%s+' .hmpanel')].map(p=>Math.round(p.getBoundingClientRect().height)),"
                    "row=document.querySelector(%s+' .hmore').getBoundingClientRect(),fac=document.getElementById('hmp-fac').getBoundingClientRect();"
                    "return {bad,wrap,vis,ps,both:Math.round(fac.bottom-row.top),sx:sc.scrollWidth>sc.clientWidth,dx:document.documentElement.scrollWidth>innerWidth}})()"
                    % (SC, R, R, R, R, R))
        ui.check("%s・%s: 両方を開いて、横にはみ出さない・式は折り返さない・横に動かない" % (lang, size),
                 [got["bad"], got["wrap"], got["sx"], got["dx"]], [[], [], False, False])
        ui.check("%s・%s: 説明は 1 つずつ 1 画面に収まる（^ %dpx・! %dpx。見えている高さ %dpx）・ボタンの行から 2 つの説明の終わりまで %dpx"
                 % (lang, size, got["ps"][0], got["ps"][1], got["vis"], got["both"]),
                 [p < got["vis"] for p in got["ps"]], [True, True])



def _open_help(ui):
    def f(lang):
        ui.open(lang=lang)
        ui.ev("go('help')")
        time.sleep(0.3)
    return f


def more(ui):
    """「^ とは」「! とは」（11.18）。ボタンの行は「計算のきまり」の見出しのすぐ後。開いても題の行は上に残る"""
    where = "document.querySelector('#help h3[data-i18n=\"help.sec_rules\"]').nextElementSibling.classList.contains('hmore')"
    more_checks(ui, "#help", "#help", _open_help(ui), where, "SCR==='help'&&!$('help').classList.contains('hide')")
    more_fit(ui, "#help", "#help", _open_help(ui), ui.viewport)
    if ui.viewport == "compact":
        ui.c.metrics(360, 640)
        try:
            more_fit(ui, "#help", "#help", _open_help(ui), "360×640")
            ui.ev("$('help').scrollTop=Math.round(document.getElementById('hmp-fac').offsetTop-60)")
            time.sleep(0.1)
            r = ui.ev(TITLE)
            ui.check("360×640: 両方を開いて送っても、題の行（‹ と題）は上に残り、‹ は本文に重ならない",
                     [r["top"], r["mid"], r["bg"], r["bad"], r["under"]], [0, True, True, [], True])
        finally:
            ui.c.metrics(360, 690)
    ui.check_no_errors("「^ とは」「! とは」で JS エラー 0")


# ── 題の行（9.6）。9.5 までは題が本文と一緒に流れて消え、#app に固定の ＜（#navback）だけが残って本文に重なっていた ──
# 今のシートで: 題の行の上端とシートの上端の差・＜ と題の行の中心の差・題の行の下地の色が地の色か・
# ＜ の四角と題の行の帯の上の点で、＜ の次にいちばん上にあるのが題の行か（本文が見えていないか）・本文が題の行の下に入っているか
TITLE = ("(()=>{const sc=$(SCR),h=sc.querySelector('h2'),hr=h.getBoundingClientRect(),sr=sc.getBoundingClientRect(),"
         "nb=$('navback'),nr=nb.getBoundingClientRect(),bad=[];const pts=[];"
         "for(const fx of [.1,.5,.9])for(const fy of [.1,.5,.9])pts.push([nr.left+nr.width*fx,nr.top+nr.height*fy]);"
         "for(const fx of [.3,.6,.95])pts.push([hr.left+hr.width*fx,hr.top+hr.height*.5]);"
         "for(const [x,y] of pts){const top=document.elementsFromPoint(x,y).find(e=>!nb.contains(e));"
         "if(!top||!h.contains(top))bad.push(Math.round(x)+','+Math.round(y)+':'+(top?(top.id||top.tagName+'.'+top.className):'なし'))}"
         "const under=[...sc.querySelectorAll('p,h3,.stat,.toggle,.hfig,.hmbtn')].some(e=>{const r=e.getBoundingClientRect();"
         "return r.height&&r.top<hr.bottom-1&&r.bottom>hr.top});"
         "return {top:Math.round(hr.top-sr.top),mid:Math.abs((nr.top+nr.bottom)/2-(hr.top+hr.bottom)/2)<1,"
         "bg:getComputedStyle(h).backgroundColor===%s('--ink'),bad,under,moves:sc.scrollHeight-sc.clientHeight}})()" % V)
HIST = [{"c": "1234", "d": 3, "s": 20 + i, "m": "course"} for i in range(40)]
STATS_SAVE = {"ci": 137, "cleared": 162, "stats": {"n": 40, "sec": 1580, "best": 20, "band": {"3-8": 40}}, "hist": HIST}


def title_row(ui, size):
    where = ("%d×%d" % size) if size else ui.viewport
    for lang in ("ja", "en"):
        for scr, save in (("help", None), ("stats", STATS_SAVE)):
            ui.open(save, lang=lang)
            ui.ev("go('%s')" % scr)
            time.sleep(0.3)
            got = []
            for y in ("0", "Math.round(($(SCR).scrollHeight-$(SCR).clientHeight)/2)", "99999"):
                ui.ev("$(SCR).scrollTop=" + y)
                time.sleep(0.1)
                r = ui.ev(TITLE)
                got.append([r["top"], r["mid"], r["bg"], r["bad"], r["under"] or y == "0"])
                moves = r["moves"]
            name = {"help": "遊び方", "stats": "統計（履歴 40 件）"}[scr]
            ui.check("題の行（%s・%s・%s）: シートは縦に動く（確かめる意味がある）" % (name, lang, where), moves > 100, True)
            ui.check("題の行（%s・%s・%s）: 上・途中・下まで動かしても、題の行はシートの上に残り、＜ と並ぶ。"
                     "下地は地の色で、＜ の下にも題の行の帯にも本文が見えない。本文は題の行の下をくぐる（9.6）" % (name, lang, where),
                     got, [[0, True, True, [], True]] * 3)


def stats_section(ui):
    """遊び方の統計の節（9.9。10.6 で 3 行に）。モードの節のすぐ後。項目の名前は統計の画面と同じ文（辞書を引く）。
    文の中の数（30・100・2・5・12!・1 日 2 回）はコードの値と同じ。文がコードや統計の画面とずれたらここで止まる"""
    for lang in ("ja", "en"):
        ui.open(lang=lang)
        ui.ev("go('help')")
        got = ui.ev("(()=>{const h=[...document.querySelectorAll('#help h3')],i=h.findIndex(e=>e.textContent===t('help.sec_stats'));"
                    "const ps=[];let e=h[i]&&h[i].nextElementSibling;while(e&&e.tagName==='P'){ps.push(e);e=e.nextElementSibling}"
                    "return [h.map(e=>e.textContent),i>0&&h[i-1].textContent===t('help.sec_modes'),"
                    "ps.map(p=>(p.querySelector('b')||{}).textContent),"
                    "['stats.avg','stats.hints_used','stats.by_level','stats.recent'].map(k=>t(k)),ps.length]})()")
        ui.check("遊び方（%s）: 統計の節はモードの節のすぐ後・4 行（10.6 で 3 行。10.7 で使ったヒントを足した）" % lang,
                 [got[1], got[4]], [True, 4])
        ui.check("遊び方（%s）: 統計の節の各行の太字は、統計の画面の名前と同じ文（同じ並び）" % lang, got[2], got[3])
    ui.open()
    ui.check("遊び方の文の中の数は、コードの値と同じ（平均時間の 30・挑戦の解放 100・挑戦 2 問でヒント 1 つ・"
             "コード 5 文字・階乗は 12! まで・デイリーのヒントは 1 日 2 回まで）", ui.ev(NUMS), NUMS_WANT)
    # 最近解いた問題の一覧は 30 件まで（履歴は 100 件まで持つ）
    ui.open(STATS_SAVE)
    ui.ev("go('stats')")
    ui.check("統計: 最近解いた問題の一覧は 30 件（遊び方の文と同じ）", ui.ev("$('stathist').querySelectorAll('.toggle').length"), 30)


def dead_langs(ui):
    """グレーの括弧の説明（11.32）が 6 つの言語にあり、320×568 でも操作の節に収まる（横にはみ出さない・見本が画面の中）"""
    ui.c.metrics(320, 568)
    try:
        for lg, cap in DEAD_CAP.items():
            ui.open(lang=lg)
            ui.ev("go('help')")
            time.sleep(0.2)
            ui.check("遊び方（%s・320×568）: グレーの括弧の説明は「%s」・操作の節の中（ヒントの節の見出しより前）・横にはみ出さない" % (lg, cap),
                     ui.ev("(()=>{const f=document.querySelector('#help .hddead').closest('.hfig'),c=f.querySelector('.hcap'),d=f.querySelector('.hdemo'),"
                           "h=[...document.querySelectorAll('#help h3')].find(e=>e.getAttribute('data-i18n')==='help.sec_hint'),"
                           "r=c.getBoundingClientRect(),q=d.getBoundingClientRect(),hb=$('help').getBoundingClientRect();"
                           "return [c.textContent,!!(f.compareDocumentPosition(h)&Node.DOCUMENT_POSITION_FOLLOWING),c.scrollWidth<=c.clientWidth+1,"
                           "r.left>=hb.left&&r.right<=hb.right,q.left>=hb.left&&q.right<=hb.right,document.documentElement.scrollWidth<=innerWidth]})()"),
                     [cap, True, True, True, True, True])
    finally:
        ui.c.metrics(*((430, 900) if ui.viewport == "normal" else (360, 690)))


def run(ui):
    ui.open()
    ui.ev("go('help')")
    # 9.7: 12px・500 では薄すぎて読みにくかった。副次色のまま 13px・700・字間 4%（本文より控えめなのは色。--slate は使わない）
    ui.check("遊び方: 節の見出しは 13px・700・副次色（--slate ではない）・字間 4%（9.7）",
             ui.ev("(()=>{const c=getComputedStyle(document.querySelector('#help h3'));return [c.fontSize,c.fontWeight,"
                   "c.color===%s('--dim'),c.color===%s('--slate'),Math.round(parseFloat(c.letterSpacing)/13*100)]})()" % (V, V)),
             ["13px", "700", True, False, 4])
    ui.check("遊び方: 節の見出しはどれも同じ様式（7 つ。9.9 で統計を足した）",
             ui.ev("(()=>{const h=[...document.querySelectorAll('#help h3')];return [h.length,new Set(h.map(e=>{const c=getComputedStyle(e);"
                   "return c.fontSize+c.fontWeight+c.color+c.letterSpacing})).size]})()"), [7, 1])
    stats_section(ui)
    ui.ev("go('settings')")
    ui.check("設定と統計の節見出しは 12px・500 のまま（9.7 で変えたのは遊び方だけ）",
             ui.ev("['#settings h3','#stats h3'].map(s=>{const c=getComputedStyle(document.querySelector(s));return c.fontSize+'/'+c.fontWeight})"),
             ["12px/500", "12px/500"])
    sheet(ui)
    dead_langs(ui)
    more(ui)
    title_row(ui, None)
    if ui.viewport == "compact":
        for size in ((360, 640), (390, 844)):
            ui.c.metrics(*size)
            try:
                title_row(ui, size)
            finally:
                ui.c.metrics(360, 690)
    ui.check_no_errors("題の行で JS エラー 0")
