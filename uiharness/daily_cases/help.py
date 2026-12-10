# -*- coding: utf-8 -*-
"""遊び方（D0.5。DAILY-SPEC 13-10・16-4）。

- 上のバー左の「?」から開く。× か Esc で閉じる。盤の上に重ねるカード（ポップアップ。D0.26。形と閉じ方はケース popup）
- 自動では出さない（D0.25。初めて来た人にも・保存できない環境でも）。保存データに help の印は無い
- 時間は、初めて来た人も、問題の画面が見えた時から数える。遊び方を読んでいる間も止めない
"""
import datetime
import time

from uiharness import daily_ui as dui
from uiharness.cases import help as H

NAME = "遊び方"

TZ = "Asia/Tokyo"
LINES = {
    "ja": ["4 つの数字を順番どおりに全部使って 10 を作る",
           "記号を数字のあいだへドラッグして置く\n（設定でタップ配置にもできる）",
           "括弧の中から先に計算。10 になれば正解",
           "グレーの括弧は、計算に効いていない括弧",   # D1.28
           "0 ^ 0 = 1",
           "0! = 1",
           "ヒント：共有して獲得。1 日 2 回まで",
           "ギブアップ：解答例を表示",
           "毎日 0 時に更新（端末時刻）"],
    "en": ["Make 10 using all four numbers in order",
           "Drag a symbol between the numbers\n(or turn on Tap to place in Settings)",
           "Parentheses first. Make 10 and it's solved",
           "Gray parentheses have no effect",   # D1.28
           "0 ^ 0 = 1",
           "0! = 1",
           "Hint · Share to get one. Up to 2 a day",
           "Give up · Shows a solution",
           "New puzzle every day at midnight (your local time)"],
}
# 太字は名前と決まりの要だけ（D1.4。0 ^ 0 と 0! の行は式だけで、式は太字の書体）
BOLD = {"ja": ["累乗", "^ は右から計算", "階乗", "ヒント", "ギブアップ"],
        "en": ["Power", "^ goes right to left", "Factorial", "Hint", "Give up"]}   # 頭の 3 つは「^ とは」「! とは」の説明の中（D1.18）
# 式（<code>）。textContent なので 3⁴ は「34」と読める。^ の行の次に 0 ^ 0 の行、! の行の次に 0! の行（D0.27）
# D1.18 で「^ は累乗」「! は階乗」の 2 行を消し、「^ とは」「! とは」の説明（4 つずつ）を足した
CODES = ["2 ^ 3 = 2 × 2 × 2 = 8", "5 ^ 2 = 5 × 5 = 25", "2 ^ 3 ^ 2 = 2 ^ 9 = 512", "0 ^ 0 = 1",
         "3! = 3 × 2 × 1 = 6", "4! = 4 × 3 × 2 × 1 = 24", "0! = 1", "0 ^ 0 = 1", "0! = 1"]
# 説明の中を除いた文（閉じているときに見えている文）
PS = "[...document.querySelectorAll('#dhelpbody p:not(.hlink)')].filter(e=>!e.closest('.hmpanel')).map(e=>e.textContent.trim())"
# 3⁴ の 4（<sup>。D1.4）: [字, 式の字に対する大きさ, その行の高さが 0 ^ 0 の行と同じか, 行の上に収まるか, 中心が式の字の中心より 2px 以上上か]
SUP = ("(function(){const s=document.querySelector('%s code sup'),c=s.parentElement,p=c.closest('p'),"
       "z=[...document.querySelectorAll('%s p')].find(e=>e.textContent.trim()==='0 ^ 0 = 1'),"
       "sr=s.getBoundingClientRect(),cr=c.getBoundingClientRect(),pr=p.getBoundingClientRect();"
       "return [s.textContent,Math.round(parseFloat(getComputedStyle(s).fontSize)/parseFloat(getComputedStyle(c).fontSize)*100)/100,"
       "Math.abs(pr.height-z.getBoundingClientRect().height)<0.5,sr.top>=pr.top,(sr.top+sr.bottom)/2<(cr.top+cr.bottom)/2-2]})()")
SUP_WANT = ["4", 0.62, True, True, True]
# 手順 1 の説明の行の数（文の区切りの改行で必ず 2 行にし、それ以外では折り返さない ―― D0.27）
PLACE_LINES = ("(function(){const p=document.querySelector('#dhelpbody .hd1').parentElement.querySelector('.hcap');"
               "return [getComputedStyle(p).whiteSpace,Math.round(p.getBoundingClientRect().height/parseFloat(getComputedStyle(p).lineHeight))]})()")
# 見本の図の名前（読み上げ用。D0.16）
ALTS = {"ja": ["見本: 8 7 5 2 の、8 と 7 のあいだに − を置く", "見本: ( 8 − 7 ) × 5 × 2 は、括弧の中から計算して 10。正解"],
        "en": ["Example: placing − between 8 and 7 in 8 7 5 2",
               "Example: ( 8 − 7 ) × 5 × 2 is calculated from the parentheses and makes 10. Solved"]}
# 見本の動き（名前が hd- で始まる CSS のアニメーション）
HD = "document.getAnimations().filter(a=>(a.animationName||'').startsWith('hd-'))"
FREEZE = HD + ".forEach(a=>{a.pause();a.currentTime=%d})"
# 見本の部品の見た目を、盤の実物と比べる（色・太さ・線は同じ。大きさは盤の寸法 × 倍率 --dk）。食い違った項目の名前を返す
LOOK = r"""(function(){
  const q=s=>document.querySelector(s), cs=e=>getComputedStyle(e), bad=[];
  const dk=parseFloat(cs(q('.hdemo')).getPropertyValue('--dk'));
  const same=(name,a,b,props)=>{if(!a||!b){bad.push(name+': 要素が無い');return}
    for(const p of props)if(cs(a)[p]!==cs(b)[p])bad.push(name+'.'+p+': 盤 '+cs(a)[p]+' / 見本 '+cs(b)[p])};
  const ratio=(name,a,b,props,k)=>{if(!a||!b)return;
    for(const p of props){const x=parseFloat(cs(a)[p]),y=parseFloat(cs(b)[p]);
      if(!(x>0)||Math.abs(y-x*k)>0.06)bad.push(name+'.'+p+': 盤 '+x+' × '+k+' / 見本 '+y)}};
  const d=q('#dhelpbody .hd2');
  same('数字',q('#expr .num'),d.querySelector('.dnum'),['color','fontWeight','fontVariantNumeric']);
  ratio('数字',q('#expr .num'),d.querySelector('.dnum'),['fontSize','width','height','marginLeft'],dk);
  same('演算',q('#expr .tok.op'),d.querySelector('.dtok.op'),['color','fontWeight']);
  ratio('演算',q('#expr .tok.op'),d.querySelector('.dtok.op'),['fontSize','width','height'],dk);
  same('括弧',q('#expr .tok.lp'),d.querySelector('.dtok.par'),['color','fontWeight']);
  ratio('括弧',q('#expr .tok.lp'),d.querySelector('.dtok.par'),['fontSize','width','height'],dk);
  const line=['borderTopColor','borderTopStyle','borderTopWidth','backgroundColor'];
  same('枠',q('#expr .zone.live:not(.hot)'),q('.hd1 .dzone'),line);
  same('吸着した枠',q('#expr .zone.hot'),q('.hd1 .dhot'),line);
  same('トレイの記号',q('#tray .chip:not(.off)'),q('.hd1 .dchip'),['color','fontWeight']);
  ratio('トレイの記号',q('#tray .chip:not(.off)'),q('.hd1 .dchip'),['fontSize'],dk);
  same('トレイの線',q('#tray'),q('.hd1 .dtray'),['borderTopColor','borderTopStyle','borderTopWidth']);
  same('10',q('#eq.hit'),d.querySelector('.deq'),['color','fontWeight','fontVariantNumeric']);
  same('運んでいる記号',q('#ghost'),q('.hd1 .dghost'),['color','fontWeight']);
  ratio('運んでいる記号',q('#ghost'),q('.hd1 .dghost'),['fontSize'],dk);
  return {bad,dk,gold:cs(d.querySelector('.deq')).color}})()"""
SHOWN = "(s=>!s.classList.contains('hide')&&!s.classList.contains('closing'))(document.getElementById('dhelpsheet'))"
ESC = "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}))"
RECT = ("(function(){const r=document.getElementById(%r).getBoundingClientRect();"
        "return [r.left,r.top,r.width,r.height].map(Math.round)})()")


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

def run(ui):
    start, rows = dui.page_data()
    day = lambda n: start + datetime.timedelta(days=n - 1)          # noqa: E731
    no = 4
    # D0.26〜D1.3 は、幅 360 では遊び方がカードに収まらず、カードの中が縦に動いた。D1.4 で文が短くなり、どの画面でも収まる
    low = False

    def at(n, hour=10):
        d = day(n)
        tz = datetime.timezone(datetime.timedelta(hours=9))
        return int(datetime.datetime(d.year, d.month, d.day, hour, tzinfo=tz).timestamp() * 1000)

    def click(el_id, wait=0.2):
        ui.ev("document.getElementById(%r).click()" % el_id)
        time.sleep(wait)
        for _ in range(30):              # 開いた後にフォントが届くと行が折り返す。届いてから測る（D0.27）
            if ui.ev("document.fonts.status") == "loaded":
                break
            time.sleep(0.1)

    # ══ 初めて来た人: 自動では出ない。時間は、開いた時から数える（D0.25）══
    ui.open(now=at(no), tz=TZ, perf=True)
    ui.check("初回: 遊び方は自動で出ない（盤が見えていて、押せる）",
             [ui.ev(SHOWN), ui.ev("(function(){const r=expr.getBoundingClientRect();"
                                  "return !!document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2).closest('#exprwrap')})()")],
             [False, True])
    ui.check("初回から時間を数える: 開いた時が「最初に見た時刻」。保存データに help の印は無い", ui.saved(raw=True),
             {"v": 1, "days": {}, "cur": {"no": no, "start": at(no), "h": 0, "sh": 0}, "set": {"easy": 0, "tap": 0, "dark": 0, "sfx": 1, "sfxVol": 80, "fx": 1, "lang": "auto"}})
    ui.check("ページの保存データの形に help が無い", ui.ev("Object.keys(DATA).sort().join(' ')"), "cur days set v")
    click("dhelp")
    ui.check("「?」を押すと出る", ui.ev(SHOWN), True)
    ui.check("見出しと、9 の文（最初の 1 行・見本の説明 2 つ・グレーの括弧（D1.28）・0 ^ 0・0!・ヒント・ギブアップ・毎日 0 時。D1.4 で言い切りの形に。D1.18 で ^ と ! の行を消した）",
             [ui.ev("document.querySelector('#dhelpsheet h2').textContent"), ui.ev(PS)],
             ["遊び方", LINES["ja"]])
    ui.check("太字と式（「^ とは」「! とは」の説明の 8 つと、0 ^ 0 = 1・0! = 1。D1.18）",
             [ui.ev("[...document.querySelectorAll('#dhelpbody b')].map(e=>e.textContent)"),
              ui.ev("[...document.querySelectorAll('#dhelpbody code')].map(e=>e.textContent)")],
             [BOLD["ja"], CODES])
    ui.check("3⁴ の見本（<sup>）は D1.18 で「^ は累乗」の行と一緒に無くなった", ui.ev("document.querySelectorAll('#dhelpbody sup').length"), 0)
    ui.check("手順 1 の説明は、文の区切りで改行して、ちょうど 2 行（画面の幅で折り返し位置が変わらない）",
             ui.ev(PLACE_LINES), ["pre-line", 2])
    # ── 見本の盤（D0.16）──
    step_checks(ui, "#dhelpbody", "遊び方")
    ui.check("見本は 2 組。手順の番号 1・2 と、図（role=img と名前）と、説明の文",
             ui.ev("[...document.querySelectorAll('#dhelpbody .hfig')].map(f=>[f.querySelector('.hstep').textContent,"
                   "f.querySelector('.hdemo').getAttribute('role'),f.querySelector('.hdemo').getAttribute('aria-label'),"
                   "f.querySelector('.hcap').textContent])"),
             [["1", "img", ALTS["ja"][0], LINES["ja"][1]], ["2", "img", ALTS["ja"][1], LINES["ja"][2]]])
    ui.check("図の中身は、読み上げから隠してある（図の名前の文だけが読まれる）",
             ui.ev("[...document.querySelectorAll('#dhelpbody .hdemo')].every(d=>[...d.children].every(c=>c.getAttribute('aria-hidden')==='true'))"), True)
    ui.check("見本に見えている文字（置いた後の 8 − 7 5 2 とトレイの 8 つ／10・( 8 − 7 ) × 5 × 2。D1.17 で「正解」を外した）",
             ui.ev("[[...document.querySelectorAll('.hd1 .dexpr .dnum,.hd1 .dexpr .dtok')].map(e=>e.textContent).join(' '),"
                   "[...document.querySelectorAll('.hd1 .dchip')].map(e=>e.textContent).join(' '),"
                   "[...document.querySelectorAll('.hd2 .deq,.hd2 .dsub')].map(e=>e.textContent).join(' '),"
                   "[...document.querySelectorAll('.hd2 .dexpr>*')].map(e=>e.textContent).join(' ')]"),
             ["8 − 7 5 2", "+ − × ÷ ^ ! ( )", "10", "( 8 − 7 ) × 5 × 2"])
    ui.check("見本は触れない: 押す場所に見本の部品が当たらず、押しても盤は変わらない",
             ui.ev("(function(){const before=JSON.stringify(S.toks);let hit=0;"
                   "for(const e of document.querySelectorAll('#dhelpbody .dchip,#dhelpbody .dnum,#dhelpbody .dzone')){"
                   "const r=e.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2,t=document.elementFromPoint(x,y);"
                   "if(t&&t.closest('.hdemo'))hit++;"
                   "for(const k of ['pointerdown','pointerup','click'])(t||document.body).dispatchEvent(new MouseEvent(k,{bubbles:true,clientX:x,clientY:y}))}"
                   "return [hit,JSON.stringify(S.toks)===before,held,getComputedStyle(document.querySelector('.hdemo')).pointerEvents]})()"),
             [0, True, None, "none"])
    ui.check("ヒントとギブアップの行のアイコンは、本物のボタンの絵柄と同じ",
             ui.ev("(function(){const d=(a,b)=>document.querySelector(a).innerHTML===document.querySelector(b).innerHTML;"
                   "return [d('#hi-hint svg','#hint svg'),d('#hi-giveup svg','#dgiveup svg')]})()"), [True, True])
    # 動き: シートが開いている間だけ動く。動かすのは transform と opacity だけ
    ui.check("開いている間: 見本の動きは 12 個。どれも 5 秒で繰り返し、動かすのは transform と opacity だけ",
             ui.ev("(function(){const a=" + HD + ";const keys=new Set();"
                   "a.forEach(x=>x.effect.getKeyframes().forEach(k=>Object.keys(k).forEach(p=>keys.add(p))));"
                   "['offset','computedOffset','easing','composite'].forEach(p=>keys.delete(p));"
                   "return [a.length,a.every(x=>x.playState==='running'),"
                   "a.every(x=>x.effect.getTiming().duration===5000&&x.effect.getTiming().iterations===Infinity),[...keys].sort()]})()"),
             [12, True, True, ["opacity", "transform"]])
    pos = ("(function(){const c=s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]};"
           "const o=s=>+getComputedStyle(document.querySelector(s)).opacity;"
           "const g=c('.hd1 .dghost'),a=c('.hd1 .dpick'),z=c('.hd1 .ds1');"
           "return {chip:Math.hypot(g[0]-a[0],g[1]-a[1]),slot:Math.hypot(g[0]-z[0],g[1]-z[1]),"
           "ghost:o('.hd1 .dghost'),zone:o('.hd1 .dzone'),hot:o('.hd1 .dhot'),tok:o('.hd1 .ds1 .dtok'),pick:o('.hd1 .dpick'),"
           "w:document.querySelector('.hd1 .dexpr').getBoundingClientRect().width}})()")
    ui.ev(FREEZE % 700)
    f1 = ui.ev(pos)
    ui.ev(FREEZE % 2200)
    f3 = ui.ev(pos)
    ui.ev(FREEZE % 3000)
    f4 = ui.ev(pos)
    ui.check("動きの途中（0.7 秒）: 運ぶ記号がトレイの「−」の上に出て、トレイの「−」は薄くなり、まだ置かれていない",
             [f1["chip"] < 1.5, f1["ghost"], f1["pick"] < 0.5, f1["tok"]], [True, 1, True, 0])
    ui.check("動きの途中（2.2 秒）: 運ぶ記号が 8 と 7 のあいだの枠に重なり、枠が開いて、その枠だけ明るい",
             [f3["slot"] < 1.5, f3["ghost"], f3["zone"], f3["hot"], f3["tok"]], [True, 1, 1, 1, 0])
    ui.check("置いた後（3 秒）: 記号が置かれ、枠と運ぶ記号は消えている。トレイの「−」は元の濃さ",
             [f4["tok"], f4["zone"], f4["hot"], f4["ghost"], f4["pick"]], [1, 0, 0, 0, 1])
    ui.check("動いている間、並びの幅は変わらない", [abs(f1["w"] - f4["w"]) < 0.01, abs(f3["w"] - f4["w"]) < 0.01], [True, True])
    ui.check("キーボードの一覧は、まだ無い。リンクはプライバシーポリシーの 1 つだけで、いちばん下",
             ui.ev("[document.querySelectorAll('#dhelpbody h3').length,"
                   "[...document.querySelectorAll('#dhelpbody a')].map(a=>a.id).join(' '),"
                   "dhelpbody.lastElementChild.contains(dprivacy)]"), [0, "dprivacy", True])
    ui.check("遊び方は、盤の上に重なるカード（幕は画面いっぱい。式の場所を指すと、幕かカードに当たる）",
             [ui.ev(RECT % "dhelpsheet"),
              ui.ev("(function(){const r=expr.getBoundingClientRect();"
                    "return !!document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2).closest('#dhelpsheet')})()")],
             [[0, 0, ui.size[0], ui.size[1]], True])
    ui.check("行はカードの中に収まり、横にはみ出さず、式は折り返さない。どの画面でも中を縦に動かさない（D1.4）",
             ui.ev("(function(){const b=dhelpbody,a=document.querySelector('#dhelpsheet .dcard').getBoundingClientRect();"
                   "const ps=[...b.querySelectorAll('p')].filter(p=>!p.closest('[hidden]')),cs=[...b.querySelectorAll('code')];"
                   "return [ps.every(p=>{const r=p.getBoundingClientRect();return r.left>=a.left&&r.right<=a.right"
                   "&&p.scrollWidth<=p.clientWidth+1}),cs.filter(c=>!c.closest('[hidden]')).every(c=>c.getClientRects().length===1),"
                   "b.scrollHeight<=b.clientHeight+1]})()"),
             [True, True, not low])
    ui.check("文の大きさ・行間・明るさは本編の遊び方と同じ（13px・1.75・85%）",
             ui.ev("(function(){const s=getComputedStyle(document.querySelector('#dhelpbody p:not(.hlink)'));"
                   "return [s.fontSize,Math.round(parseFloat(s.lineHeight)*100)/100,s.opacity]})()"),
             ["13px", 22.75, "0.85"])
    ui.check("式は折り返さない指定（white-space:nowrap）で、太字",
             ui.ev("(function(){const s=getComputedStyle(document.querySelector('#dhelpbody code'));"
                   "return [s.whiteSpace,s.fontWeight]})()"), ["nowrap", "700"])
    # 読んでいる間も時間は止めない（D0.25）
    ui.tick(30000)
    ui.check("初回: 遊び方を読んでいる間も、時間を数えている（30 秒）",
             [ui.ev("Date.now()-startAt"), ui.saved(raw=True)["cur"]["start"]], [30000, at(no)])
    ui.visibility("hidden")
    ui.visibility("visible")
    ui.tick(5000)
    click("dhelp-close")
    ui.check("× で閉じる", ui.ev(SHOWN), False)
    ui.check("閉じたら、見本の動きは止まる（動いているものが 0 個）", ui.ev(HD + ".length"), 0)
    ui.tick(4000)
    ui.check("閉じても、最初に見た時刻は動かない（読んでいた 35 秒も入って 39 秒）",
             [ui.ev("startAt"), ui.saved(raw=True)["cur"], ui.ev("Date.now()-startAt")],
             [at(no), {"no": no, "start": at(no), "h": 0, "sh": 0}, 39000])

    # ══ 「?」から開く ══
    ui.check("「?」は上のバーの左端（統計と左右対称・同じ高さ・同じ大きさ）。絵柄は丸で囲んだ ?",
             ui.ev("(function(){const h=dhelp.getBoundingClientRect(),s=dstats.getBoundingClientRect(),"
                   "a=app.getBoundingClientRect();return [Math.round(h.left-a.left)===Math.round(a.right-s.right),"
                   "h.top===s.top,h.width===s.width,h.height===s.height,"
                   "dhelp.querySelectorAll('svg.ic circle').length,dhelp.querySelectorAll('svg.ic path').length]})()"),
             [True, True, True, True, 1, 2])
    ui.check("「?」の名前（title・aria-label）", ui.ev("[dhelp.title,dhelp.getAttribute('aria-label')]"), ["遊び方", "遊び方"])
    click("dhelp")
    ui.check("「?」を押すと出る。見本の動きも、また始まる", [ui.ev(SHOWN), ui.ev(HD + ".length")], [True, 12])
    ui.check("閉じるボタンはカードの右上（端から 7px）で、名前は「閉じる」",
             [ui.ev("(function(){const c=document.querySelector('#dhelpsheet .dcard').getBoundingClientRect(),"
                    "b=document.getElementById('dhelp-close').getBoundingClientRect();return [Math.round(c.right-b.right),Math.round(b.top-c.top)]})()"),
              ui.ev("document.getElementById('dhelp-close').getAttribute('aria-label')")], [[7, 7], "閉じる"])
    ui.tick(3000)
    ui.check("「?」から開いた遊び方では、時間は止めない（最初に見た時刻も動かない）",
             [ui.ev("Date.now()-startAt"), ui.saved(raw=True)["cur"]["start"]], [42000, at(no)])
    ui.ev(ESC)
    ui.check("Esc で閉じる。見本の動きも止まる", [ui.ev(SHOWN), ui.ev(HD + ".length")], [False, 0])
    click("dhelp")
    ui.check("遊び方を開いている間、統計と設定の × は見えない（押せるのは、遊び方の × だけ）",
             [ui.visible("dstats-close"), ui.visible("dset-close"), ui.visible("dhelp-close")], [False, False, True])
    ui.ev(ESC)

    # ══ 開き直しても・次の日も、自動では出ない ══
    ui.open(now=at(no, 12), tz=TZ, store="keep")
    ui.check("開き直す: 自動では出ない", ui.ev(SHOWN), False)
    click("dhelp")
    ui.check("開き直した後も「?」から見られる", ui.ev(SHOWN), True)
    click("dhelp-close")
    ui.open(now=at(no + 1), tz=TZ, store="keep")
    ui.check("次の日: 自動では出ない", ui.ev(SHOWN), False)

    # ══ 解いた後・ギブアップの後も「?」から見られる ══
    ui.open(now=at(no), tz=TZ)
    ui.solve(rows[no - 1]["sol"])
    ui.check("解いた後: 「?」は見えていて、押すと出る",
             [ui.visible("dhelp"), ui.ev("(document.getElementById('dhelp').click(),%s)" % SHOWN)], [True, True])

    # ══ ?date=（テスト表示）では自動で出さない ══
    ui.open(date=day(no).isoformat())
    ui.check("?date=: 自動では出ない。保存もしない", [ui.ev(SHOWN), ui.saved(raw=True)], [False, None])
    click("dhelp")
    ui.check("?date=: 「?」からは見られる", ui.ev(SHOWN), True)

    # ══ 保存できない環境でも、自動では出ない（D0.24 までは、印が残らないので開くたびに出ていた）══
    ui.open(now=at(no), tz=TZ, store="blocked")
    first = ui.ev(SHOWN)
    ui.open(now=at(no), tz=TZ, store="blocked")
    ui.check("保存できない環境: 何度開いても自動では出ない。時間は開いた時から数える",
             [first, ui.ev(SHOWN), ui.ev("startAt")], [False, False, at(no)])
    ui.check("保存できない環境: そのまま遊べる", ui.solve(rows[no - 1]["sol"]), "10|")
    ui.check_no_errors("保存できない環境で JS エラー 0")

    # ══ 問題が無い日は出さない（「?」も無い）══
    ui.open(now=at(0), tz=TZ)
    ui.check("問題が無い日: 遊び方を出さず、何も保存しない",
             [ui.visible("nopuzzle"), ui.ev(SHOWN), ui.visible("dhelp"), ui.saved(raw=True)],
             [True, False, False, None])

    # ══ 英語 ══
    ui.open(now=at(no), tz=TZ, lang="en")
    click("dhelp")
    ui.check("英語: 見出しと 11 の文（D1.28 でグレーの括弧の 1 行を足した）",
             [ui.ev("document.querySelector('#dhelpsheet h2').textContent"),
              ui.ev(PS),
              ui.ev("[...document.querySelectorAll('#dhelpbody b')].map(e=>e.textContent)"),
              ui.ev("[dhelp.title,document.getElementById('dhelp-close').getAttribute('aria-label')]")],
             ["How to play", LINES["en"], BOLD["en"], ["How to play", "Close"]])
    ui.check("英語: 式は 10 で、日本語と同じ",
             ui.ev("[...document.querySelectorAll('#dhelpbody code')].map(e=>e.textContent)"), CODES)
    ui.check("英語: 3⁴ の見本（<sup>）は無い（D1.18）", ui.ev("document.querySelectorAll('#dhelpbody sup').length"), 0)
    ui.check("英語: 手順 1 の説明は、文の区切りで改行して、ちょうど 2 行", ui.ev(PLACE_LINES), ["pre-line", 2])
    ui.check("英語: 行は横にはみ出さず、式は折り返さない。どの画面でも中を縦に動かさない（D1.4）",
             ui.ev("(function(){const b=dhelpbody,ps=[...b.querySelectorAll('p')].filter(p=>!p.closest('[hidden]'));"
                   "return [ps.every(p=>p.scrollWidth<=p.clientWidth+1),"
                   "[...b.querySelectorAll('code')].filter(c=>!c.closest('[hidden]')).every(c=>c.getClientRects().length===1),"
                   "b.scrollHeight<=b.clientHeight+1]})()"), [True, True, not low])
    ui.check("英語: 見本の図の名前と、手順の番号",
             ui.ev("[...document.querySelectorAll('#dhelpbody .hfig')].map(f=>[f.querySelector('.hstep').textContent,"
                   "f.querySelector('.hdemo').getAttribute('aria-label')])"), [["1", ALTS["en"][0]], ["2", ALTS["en"][1]]])
    ui.check("英語: 見本に「Solved」の文字は無い（D1.17。盤の実物に合わせた）", ui.ev("[!!document.querySelector('.hd2 .dsub'),document.querySelector('.hd2').textContent.includes('Solved')]"), [False, False])
    click("dhelp-close")

    # ══ 収まり: 日本語でも、縦にも横にも動かさずに収まる（文の所が中身より低くない）══
    ui.open(now=at(no), tz=TZ)
    click("dhelp")
    ui.check("日本語: 遊び方は、どの画面でも縦に動かさずに収まる（D1.4）。横にもはみ出さない",
             ui.ev("[dhelpbody.scrollHeight<=dhelpbody.clientHeight+1,document.documentElement.scrollWidth<=innerWidth,"
                   "[...dhelpbody.querySelectorAll('.hdemo')].every(d=>{const r=d.getBoundingClientRect(),b=dhelpbody.getBoundingClientRect();"
                   "return r.left>=b.left&&r.right<=b.right})]"), [not low, True, True])
    click("dhelp-close")

    # ══ 見本の見た目は、盤の実物と同じ（色・太さ・線）。大きさは盤の寸法 × 倍率 ══
    # 盤を解いた形にして（数字・演算・括弧・金の「10」・「正解」がそろう）、枠を開き、1 つを吸着の見た目にしてから比べる
    ui.open(date=day(1).isoformat())
    ui.solve(rows[0]["sol"], wait=0.8)
    ui.ev("showZones('!');document.querySelector('#expr .zone.live').classList.add('hot');"
          "ghost.style.display='block'")
    click("dhelp", 0.6)
    look = ui.ev(LOOK)
    ui.check("#1 の解答例は、括弧・演算・数字がそろう式（比べる相手がある）", rows[0]["sol"], "( 8 - 7 ) * 5 * 2")
    ui.check("見本の数字・演算・括弧・枠・吸着した枠・トレイ・「10」・「正解」・運ぶ記号は、盤の実物と同じ見た目",
             look["bad"], [])
    ui.check("見本の大きさの倍率と、金の色（盤の変数から取れている）", [look["dk"], look["gold"]], [0.55, "rgb(220, 189, 110)"])
    # 金を使うのは「10」だけ（1 章）。遊び方の中では、見本の「10」の 1 つだけ（play・result の金の確かめは、遊び方の外を見ている）
    # D1.29 から、数字の字は .ng で包む（横の倍率）。10 の中の .ng は 10 の色を受け継ぐだけなので、10 の一部として数えない
    ui.check("遊び方の中で金を使っているのは、見本の「10」だけ",
             ui.ev("[...document.querySelectorAll('#dhelpsheet *')].filter(e=>!e.matches('.deq>.ng')&&getComputedStyle(e).color===%r)"
                   ".map(e=>e.className+':'+e.textContent)" % look["gold"]), ["deq:10"])
    click("dhelp-close")

    # ══ 動きを減らす設定: 動かさず、置いた後の形で止まっている ══
    ui.media(reduce=True)
    try:
        ui.open(date=day(1).isoformat())
        click("dhelp", 0.4)
        ui.check("動きを減らす設定: 見本は動かない（動いているものが 0 個）", ui.ev("document.getAnimations().length"), 0)
        ui.check("動きを減らす設定: 置いた後の形で止まっている（記号は置かれ、枠と運ぶ記号は見えない）",
                 ui.ev("(function(){const o=s=>+getComputedStyle(document.querySelector(s)).opacity;"
                       "const x=s=>document.querySelector(s).getBoundingClientRect().left;"
                       "return [o('.hd1 .ds1 .dtok'),o('.hd1 .dzone'),o('.hd1 .dhot'),o('.hd1 .dghost'),o('.hd1 .dpick'),"
                       "x('.hd1 .dn0')<x('.hd1 .ds1')&&x('.hd1 .ds1')<x('.hd1 .dn1')]})()"), [1, 0, 0, 0, 1, True])
        ui.check("動きを減らす設定: 数字と記号のあいだに、空いた枠のぶんの隙間が残らない（8 − 7 と 5 2 が詰まる）",
                 ui.ev("(function(){const r=s=>document.querySelector(s).getBoundingClientRect();"
                       "const g=(a,b)=>Math.round((r(b).left-r(a).right)*10)/10;const m=2*parseFloat(getComputedStyle(document.querySelector('.hd1 .dn0')).marginLeft);"
                       "return [Math.abs(g('.hd1 .dn1','.hd1 .dn2')-m)<0.1,Math.abs(g('.hd1 .dn2','.hd1 .dn3')-m)<0.1]})()"), [True, True])
    finally:
        ui.media()
    # ══ 「^ とは」「! とは」（D1.18。本編 11.18 と同じ部品と確かめ）══
    def open_help(lang):
        ui.open(now=at(no), tz=TZ, lang=lang)
        click("dhelp")
    where = ("(()=>{const r=document.querySelector('#dhelpbody .hmore'),f=[...document.querySelectorAll('#dhelpbody .hfig')].pop(),"
             "p=r.nextElementSibling;return r.previousElementSibling===f&&p.getAttribute('data-i18n-html')==='daily.help_zero_pow_html'})()")
    H.more_checks(ui, "#dhelpbody", "#dhelpbody", open_help, where, SHOWN)
    H.more_fit(ui, "#dhelpbody", "#dhelpbody", open_help, "%dx%d" % tuple(ui.size))
    # ══ グレーの括弧の説明（D1.28。本編 11.32 と同じ文）: 手順 2 の説明のすぐ下に 1 行。見本の図は置かない ══
    for sz in (tuple(ui.size), (320, 568)):
        ui.resize(*sz)
        try:
            for lg, cap in H.DEAD_CAP.items():
                open_help(lg)
                ui.check("グレーの括弧の説明（%s・%dx%d）: 手順 2 の説明のすぐ下に「%s」・1 行・カードの中に収まる（横にはみ出さない）" % ((lg,) + sz + (cap,)),
                         ui.ev("(()=>{const e=document.querySelector('#dhelpbody .hcdead'),f=e&&e.closest('.hfig'),b=dhelpbody.getBoundingClientRect();"
                               "if(!e)return null;const r=e.getBoundingClientRect(),lh=parseFloat(getComputedStyle(e).lineHeight);"
                               "return [e.textContent,f.querySelector('.hstep').textContent,e.previousElementSibling.getAttribute('data-i18n'),"
                               "Math.round(r.height/lh),r.left>=b.left&&r.right<=b.right,document.documentElement.scrollWidth<=innerWidth,"
                               "dhelpbody.querySelectorAll('.hfig').length]})()"),
                         [cap, "2", "daily.help_solve", 1, True, True, 2])
        finally:
            ui.restore()
    ui.check_no_errors()
