# -*- coding: utf-8 -*-
"""言語（D0.5。DAILY-SPEC 16 章）。

- 辞書: すべてのキーに両方の言語・置き換えの印が同じ・複数形の形・英語の文に全角の空白も日本語も無い・
  使われているキーと辞書のキーの過不足が無い（使われているキーは、ページのソースを読んで数える）
- 言語の決め方: `?lang=`・端末の言語・`<html lang>`・ページの題名
- 日付の形: 日本語は「#23　10月7日（水）」、英語は「#23 · Wed, Oct 7」（端末が en-GB でも並びが変わらない）
- 画面: 両方の言語で、主な状態を巡って、はみ出しと折り返しが無いこと。英語では日本語の文字が出ないこと
- 英語のヒントの文と共有文は、列の全問について、Python の側で別に組んだものと突き合わせる
"""
import datetime
import json
import re
import time

from uiharness import daily_ui as dui

NAME = "言語（日本語と英語）"

TZ = "Asia/Tokyo"
GLYPH = {"+": "+", "-": "−", "*": "×", "/": "÷", "^": "^", "!": "!"}
JP = re.compile(r"[　-ヿ㐀-鿿＀-￯]")      # かな・漢字・全角の記号と空白
MARK = re.compile(r"\{(\w+)\}")
# 英語でも日本語の字を持つキー（D0.36。言語の行の見出し「言語 / Language」と、値の「日本語」。本編 7.7 と同じ例外）
JP_OK = {"daily.set_lang", "daily.lang_ja"}
TAG = re.compile(r"<[a-z]")

# 見えている文字と名前（aria-label / title）を集め、はみ出しと折り返しを見る
AUDIT = r"""(function(){
  const app=document.getElementById('app'), A=app.getBoundingClientRect();
  const vis=e=>{for(let x=e;x&&x.nodeType===1;x=x.parentElement){const s=getComputedStyle(x);
    if(s.display==='none'||s.visibility==='hidden')return false}return e.getClientRects().length>0};
  const out={texts:[],labels:[],over:[],wrap:[]};
  const toast=document.querySelector('#toast.show');
  for(const root of [app,toast].filter(Boolean)){
    const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
    for(let n=w.nextNode();n;n=w.nextNode()){
      const s=n.nodeValue.trim(), e=n.parentElement;
      if(!s||!vis(e))continue;
      const r=document.createRange();r.selectNodeContents(n);const b=r.getBoundingClientRect();
      if(!b.width)continue;
      // 設定の言語の行（D0.36）の「言語 / Language」と「日本語」は、どの言語でもその字で出す（本編 7.7 と同じ例外）
      if(!e.closest('#t-lang'))out.texts.push(s);
      if(e.closest('.btnlabel'))continue;                 // 読み上げ専用（1px に切ってある）
      if(b.left<A.left-0.5||b.right>A.right+0.5)out.over.push('画面の外: '+s);
      const btn=e.closest('button');
      if(btn){const q=btn.getBoundingClientRect();
        if(b.left<q.left-0.5||b.right>q.right+0.5)out.over.push('ボタンの外: '+s)}
    }
    for(const e of root.querySelectorAll('[aria-label],[title]'))
      if(vis(e))out.labels.push(e.getAttribute('aria-label')||e.getAttribute('title'));
  }
  // 中身が箱より広くなっていないこと
  for(const sel of ['#dinfo','#banline','.sub','.hintrow .hbody','.rcol','.rshare','.applink','#gu-text',
                    '#toast.show','#dhelpbody','#dhelpbody p','.stat','#dver','#dtest','.dsheet h2','#nopuzzle',
                    '#dsetsheet .toggle'])
    for(const e of document.querySelectorAll(sel))
      if(vis(e)&&e.scrollWidth>e.clientWidth+1)out.over.push('箱より広い: '+sel+' '+e.textContent.trim().slice(0,30));
  // 1 行のはずの所が折り返していないこと（中の文字の上端から下端までが、いちばん大きい字の 1.9 倍以内）
  for(const sel of ['#dinfo','#banline','.sub','#hintbox .hbin','#solbox .hbin','.rcol .rn','.rcol .rv','.rshare',
                    '.applink','#gu-text','#toast.show','.stat .sk','.stat .sv','#dver','#dtest','.dsheet h2',
                    '#dhelpbody code','#nopuzzle','#dsetsheet .toggle>span:first-child'])
    for(const e of document.querySelectorAll(sel)){
      if(!vis(e)||!e.textContent.trim())continue;
      const r=document.createRange();r.selectNodeContents(e);
      const rs=[...r.getClientRects()].filter(x=>x.width>0);if(!rs.length)continue;
      const span=Math.max(...rs.map(x=>x.bottom))-Math.min(...rs.map(x=>x.top));
      const f=Math.max(...[e,...e.querySelectorAll('*')].map(x=>parseFloat(getComputedStyle(x).fontSize)));
      if(span>f*1.9)out.wrap.push(sel+' '+e.textContent.trim().slice(0,30));
    }
  out.scroll=document.documentElement.scrollWidth>innerWidth+1;
  return out})()"""
STUB = r"""(function(clip){
  Object.defineProperty(navigator,"share",{value:undefined,configurable:true});
  Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:function(s){
    return clip?Promise.resolve():Promise.reject(new Error("no clipboard"))}}});
})(%s)"""
BOX = "(function(){const b=document.getElementById('hintbox');return b.classList.contains('show')?b.textContent:null})()"


# 「結果を共有」を 6 つの言語で: [言語, 行の数, 168px 以上, 画面に収まる, 左右の中央]（11.62・D1.42）
RSHARE = r"""(()=>{const e=document.getElementById('rshare'),x=e.querySelector('[data-i18n]'),was=x.textContent,out=[];
for(const l of ['ja','en','es','pt-BR','de','fr']){x.textContent=STR_DAILY[l]['daily.share_result'];const r=document.createRange();r.selectNodeContents(x);
const b=e.getBoundingClientRect();out.push([l,new Set([...r.getClientRects()].map(x=>Math.round(x.top))).size,b.width>=167.5,b.left>=0&&b.right<=innerWidth,Math.abs((b.left+b.right)/2-innerWidth/2)<0.6])}
x.textContent=was;return out})()"""
RSHARE_OK = [[lg, 1, True, True, True] for lg in ("ja", "en", "es", "pt-BR", "de", "fr")]


def kinds(sol):
    out = []
    for c in sol:
        if c in "+-*/^!" and c not in out:
            out.append(c)
    return out


def hint_text_en(sol, n):
    """n 回目のヒントに見える文字（英語。16-4）。ラベル Uses と記号の間は CSS の余白なので、文字としては続く"""
    k = kinds(sol)
    if n == 1:
        return "Uses" + GLYPH[k[0]]
    paren = "with ( )" if "(" in sol else "no ( )"
    head = "Uses%s %s" % (GLYPH[k[0]], GLYPH[k[1]]) if len(k) > 1 else "No other operations"
    return head + " · " + paren


def forms(v):
    """辞書の値の文（複数形の形なら、その全部）"""
    return list(v.values()) if isinstance(v, dict) else [v]


# 枠の中の字が枠からはみ出していない（overflow が visible で切れなくても、scrollWidth が clientWidth より大きくない）。
# 字を持つ・見えているブロックの箱だけ。画面の読み上げ用に見えなくしている文（.btnlabel）は除く（2026-12-08）
FIT = r"""((root)=>{const out=[];for(const e of (root||document.body).querySelectorAll('*')){
  if(e.closest('.btnlabel,.hide,[hidden],svg'))continue;
  if(![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))continue;
  const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden')continue;
  if(e.clientWidth>2&&e.scrollWidth>e.clientWidth+1)out.push(e.textContent.trim().slice(0,30)+' '+e.scrollWidth+'>'+e.clientWidth)}
  return out})(%s)"""


def run(ui):
    start, rows = dui.page_data()
    day = lambda n: start + datetime.timedelta(days=n - 1)          # noqa: E731
    iso = lambda n: day(n).isoformat()                              # noqa: E731

    def at(n, hour=10):
        d = day(n)
        tz = datetime.timezone(datetime.timedelta(hours=9))
        return int(datetime.datetime(d.year, d.month, d.day, hour, tzinfo=tz).timestamp() * 1000)

    def click(el_id, wait=0.25):
        ui.ev("document.getElementById(%r).click()" % el_id)
        time.sleep(wait)

    # ══ 辞書 ══
    ui.open(date=iso(1))
    for name in ("STR_DAILY", "STR_CORE"):
        d = ui.ev("JSON.parse(JSON.stringify(%s))" % name)
        ja, en = d["ja"], d["en"]
        ui.check("%s: 日本語と英語が同じキーを持つ" % name,
                 [sorted(set(ja) - set(en)), sorted(set(en) - set(ja))], [[], []])
        both = [k for k in ja if k in en]
        ui.check("%s: 置き換えの印が、日本語と英語で同じ" % name,
                 [k for k in both if sorted(set(MARK.findall(" ".join(forms(ja[k]))))) !=
                  sorted(set(MARK.findall(" ".join(forms(en[k])))))], [])
        ui.check("%s: 複数形の文は、日本語が other、英語が one と other" % name,
                 [k for k in both if isinstance(ja[k], dict) != isinstance(en[k], dict) or
                  (isinstance(ja[k], dict) and (sorted(ja[k]) != ["other"] or sorted(en[k]) != ["one", "other"]))], [])
        ui.check("%s: 英語の文に、全角の空白も日本語の文字も無い" % name,
                 [k for k in en if k not in JP_OK and any(JP.search(x) for x in forms(en[k]))], [])
        ui.check("%s: _html で終わるキーだけがタグを含む" % name,
                 [k for k in both for x in forms(ja[k]) + forms(en[k]) if bool(TAG.search(x)) != k.endswith("_html")], [])
        # 4 つの言語（D1.24）: 英語と同じ決まり
        for lg in ("es", "pt-BR", "de", "fr"):
            o = d.get(lg, {})
            ui.check("%s（%s）: 日本語と同じキー・同じ印・複数形は one と other・タグ・全角の空白と日本語の字が無い" % (name, lg),
                     [sorted(set(ja) - set(o)), sorted(set(o) - set(ja)),
                      [k for k in ja if k in o and sorted(set(MARK.findall(" ".join(forms(ja[k]))))) !=
                       sorted(set(MARK.findall(" ".join(forms(o[k])))))],
                      [k for k in ja if k in o and isinstance(ja[k], dict) and
                       (not isinstance(o[k], dict) or sorted(o[k]) != ["one", "other"])],
                      [k for k in o for x in forms(o[k]) if bool(TAG.search(x)) != k.endswith("_html")],
                      [k for k in o if k not in JP_OK and any(JP.search(x) for x in forms(o[k]))]],
                     [[], [], [], [], [], []])
            ui.check("%s（%s）: 感嘆の ! と ¡ が無い（階乗の ! は別）" % (name, lg),
                     [k for k in o for x in forms(o[k]) if re.search(r"[！¡]|[A-Za-zÀ-ÖØ-öø-ÿŒœ]!", re.sub(r"<[^>]*>", " ", x))], [])
            if name == "STR_DAILY":
                # 共有の文（X などに貼る）: 1 行目は名前と番号（どの言語でも同じ）・いちばん長い値を入れて URL を足しても 280 字（X の数え方。⏱ は 2）以内・
                # 行の数は日本語と同じ・{digits} の行は英語と同じ
                keys5 = ["daily.share_before", "daily.share_after", "daily.share_after_rank", "daily.share_giveup", "daily.share_giveup_rate"]
                full = lambda x: (x.replace("{no}", "99999").replace("{digits}", "9 9 9 9").replace("{time}", "59:59:59")      # noqa: E731
                                  .replace("{pct}", "100") + chr(10) + "https://make10.app/daily/")
                xlen = lambda x: len(x) + x.count("⏱")                                                                    # noqa: E731
                ui.check("共有の文（%s）: 1 行目は Solve10 DAILY #{no}・行の数は日本語と同じ・2 行目は英語と同じ・URL を足して 280 字以内" % lg,
                         [[o[k].split(chr(10))[0] for k in keys5], [len(o[k].split(chr(10))) - len(ja[k].split(chr(10))) for k in keys5],
                          [o[k].split(chr(10))[1] == en[k].split(chr(10))[1] for k in keys5], [xlen(full(o[k])) <= 280 for k in keys5]],
                         [["Solve10 DAILY #{no}"] * 5, [0] * 5, [True] * 5, [True] * 5])
        if name == "STR_DAILY":
            ui.check("デイリーの辞書のキーは daily. で始まる", [k for k in ja if not k.startswith("daily.")], [])
            # 使われているキーは、ソースを読んで数える（辞書の塊の外に書いてある "daily.…"）
            src = dui.read(dui.DAILY_HTML)
            a = src.index("const STR_DAILY=")
            b = src.index("}};", a)
            used = set(re.findall(r'"(daily\.[a-z0-9_]+)"', src[:a] + src[b:]))
            ui.check("使われているキーが辞書にあり、辞書のキーがすべて使われている",
                     [sorted(used - set(ja)), sorted(set(ja) - used)], [[], []])
            ui.check("英語のラベルにコロンを付けない（ヒント・全解答）",
                     [k for k in ("daily.hint_label_ops", "daily.sols_other") if re.search("[:：]", en[k])], [])
            ui.check("英語の画面の文の区切りは「 · 」（ヒントの 2 つの間・上のバー）",
                     [en["daily.hint_sep"], " · " in en["daily.top_date_html"]], [" · ", True])
            share_keys = ["daily.share_after", "daily.share_after_rank", "daily.share_before",
                          "daily.share_giveup", "daily.share_giveup_rate"]
            ui.check("共有文のキーは 5 つで、日本語と英語で同じ。どの文も 1 行目は名前と番号（D0.21）",
                     [sorted(k for k in en if k.startswith("daily.share_") and k != "daily.share_result"),
                      [d[k].split("\n")[0] for d in (ja, en) for k in share_keys]],
                     [share_keys, ["Solve10 DAILY #{no}"] * 10])
            ui.check("英語のヒントの回数は単位を出さない。日数は day / days",
                     [en["daily.unit_times"], en["daily.unit_day"]],
                     [{"one": "", "other": ""}, {"one": "day", "other": "days"}])

    # ══ 言語の決め方 ══
    state = "[document.documentElement.lang,document.title,dinfo.textContent,dver.textContent.replace(/[0-9.]+$/,'')]"
    ja_want = ["ja", "Solve10 デイリー", dui.top_text(3, day(3)), "デイリー "]
    en_want = ["en", "Solve10 Daily", dui.top_text(3, day(3), "en"), "Daily "]
    for lang, nav, extra, want, what in [
            ("ja", "en-US", "", ja_want, "?lang=ja は、端末が英語でも日本語"),
            ("en", "ja-JP", "", en_want, "?lang=en は、端末が日本語でも英語"),
            (None, "ja-JP", "", ja_want, "端末が ja-JP なら日本語"),
            (None, "JA", "", ja_want, "端末が JA（大文字）でも日本語"),
            (None, "en-US", "", en_want, "端末が en-US なら英語"),
            (None, "en-GB", "", en_want, "端末が en-GB でも、日付の並びは同じ（Wed, Jan 7）"),
            (None, "zh-CN", "", en_want, "端末が辞書に無い言語（zh-CN）なら英語"),
            (None, "", "", en_want, "端末の言語が空なら英語"),
            (None, "ja-JP", "&lang=xx", ja_want, "?lang= の知らない値は無視する")]:
        ui.open(date=iso(3), lang=lang, nav=nav, extra=extra)
        ui.check("言語の決め方: " + what, ui.ev(state), want)
    # 6 つの言語（D1.23）: 端末の言語の頭で当てる（es-* は es、pt-* は pt-BR、de-* は de、fr-* は fr）。並び（navigator.languages）の先頭から探す
    got = []
    for nav in ["es", "es-MX", "es-ES", "pt-BR", "pt-PT", "pt", "de-DE", "de-AT", "de-CH", "fr-FR", "fr-CA",
                ["zh-CN", "de-DE", "en-US"], ["ko", "fr-BE", "ja"], ["zh-TW", "ko-KR"], ["ja-JP", "fr-FR"]]:
        ui.open(date=iso(3), lang=None, nav=nav)
        got.append(ui.ev("document.documentElement.lang"))
    ui.check("言語の決め方（D1.23）: 端末の言語の頭で 6 つの言語に当て、並びの先頭から探す（無ければ英語）", got,
             ["es", "es", "es", "pt-BR", "pt-BR", "pt-BR", "de", "de", "de", "fr", "fr", "de", "fr", "en", "ja"])
    got = []
    for q in ["es", "pt-BR", "pt-br", "pt", "de", "fr", "FR", "es-MX", "xx", "p"]:
        ui.open(date=iso(3), lang=q, nav="ja-JP")
        got.append(ui.ev("[document.documentElement.lang,LANG]"))
    ui.check("?lang= でも 6 つの言語を選べる（大文字・小文字と、地域の付いた札も当てる。知らない値は無視）", got,
             [["es", "es"], ["pt-BR", "pt-BR"], ["pt-BR", "pt-BR"], ["pt-BR", "pt-BR"], ["de", "de"], ["fr", "fr"], ["fr", "fr"],
              ["es", "es"], ["ja", "ja"], ["ja", "ja"]])
    # ══ 設定の言語の行（D0.36）══
    def at(n, hour=10):
        d = day(n)
        tz = datetime.timezone(datetime.timedelta(hours=9))
        return int(datetime.datetime(d.year, d.month, d.day, hour, tzinfo=tz).timestamp() * 1000)

    ROW = ("[DATA.set.lang,document.documentElement.lang,document.getElementById('t-lang-v').textContent,"
           "document.getElementById('dset-title').textContent,dinfo.textContent]")
    saved_lang = lambda: (ui.saved(raw=True) or {}).get("set", {}).get("lang")      # noqa: E731
    top_ja, top_en = dui.top_text(3, day(3)), dui.top_text(3, day(3), "en")
    ui.open(now=at(3), tz=TZ, lang=None, nav="ja-JP")
    ui.ev("dset.click()")
    ui.check("言語の行: 見出しは「言語 / Language」。既定は自動で、端末が日本語なら「自動（日本語）」",
             [ui.ev("document.querySelector('#t-lang>span').textContent"), ui.ev(ROW)],
             ["言語 / Language", ["auto", "ja", "自動（日本語）", "設定", top_ja]])
    ui.check("言語の行を押すと、すぐ下に一覧が開く（自動と 6 つの言語。名前はその言語自身の言葉・選んでいる行に印）。もう一度押すと閉じる",
             [ui.ev("document.getElementById('t-lang-list').hidden"), ui.ev("(()=>{document.getElementById('t-lang').click();"
                    "const l=document.getElementById('t-lang-list');return [l.hidden,document.getElementById('t-lang').getAttribute('aria-expanded'),"
                    "[...l.children].map(b=>b.dataset.lang+':'+b.textContent+':'+(b.querySelector('svg')?1:0))]})()"),
              ui.ev("(()=>{document.getElementById('t-lang').click();return document.getElementById('t-lang-list').hidden})()")],
             [True, [False, "true", ["auto:自動（日本語）:1", "ja:日本語:0", "en:English:0", "es:Español:0",
                                     "pt-BR:Português (Brasil):0", "de:Deutsch:0", "fr:Français:0"]], True])
    ui.pick_lang("ja")
    ui.check("選ぶと一覧が閉じる", [ui.ev("document.getElementById('t-lang-list').hidden"),
                                  ui.ev("document.getElementById('t-lang').getAttribute('aria-expanded')")], [True, "false"])
    ui.check("「日本語」を選ぶと日本語になり、保存する", [ui.ev(ROW), saved_lang()], [["ja", "ja", "日本語", "設定", top_ja], "ja"])
    ui.pick_lang("en")
    ui.check("「English」を選ぶと、その場で画面が英語になり（設定の見出し・上のバー・<html lang>）、保存する",
             [ui.ev(ROW), saved_lang(), ui.ev("document.querySelector('#t-lang>span').textContent")],
             [["en", "en", "English", "Settings", top_en], "en", "言語 / Language"])
    ui.pick_lang("auto")
    ui.check("「自動」を選ぶと自動に戻る", [ui.ev(ROW), saved_lang()], [["auto", "ja", "自動（日本語）", "設定", top_ja], "auto"])
    ui.open(now=at(3), tz=TZ, lang=None, nav="en-US")
    ui.ev("dset.click()")
    ui.check("端末が英語なら、自動は「Auto (English)」", ui.ev(ROW), ["auto", "en", "Auto (English)", "Settings", top_en])
    ui.pick_lang("ja")
    ui.check("端末が英語でも「日本語」を選ぶと日本語", ui.ev(ROW), ["ja", "ja", "日本語", "設定", top_ja])
    ui.open(now=at(3), tz=TZ, lang=None, nav="en-US", store="keep")
    ui.check("開き直しても、保存した言語（端末より優先）", [ui.ev("document.documentElement.lang"), ui.text("dinfo")], ["ja", top_ja])
    ui.open(now=at(3), tz=TZ, lang="en", nav="ja-JP", store="keep")
    ui.check("?lang= は保存した言語より優先し、保存した値は書き換えない",
             [ui.ev("document.documentElement.lang"), ui.ev("DATA.set.lang"), saved_lang()], ["en", "ja", "ja"])
    ui.open(date=iso(3), lang=None, nav="ja-JP")
    ui.ev("dset.click()")
    ui.pick_lang("en")
    ui.check("?date= では、切り替えはその場で効くが、保存しない",
             [ui.ev("document.documentElement.lang"), ui.ev("localStorage.getItem('make10.daily.v1')")], ["en", None])
    # 後から書いた文も引き直す: 制約のある日の 1 行・読み出し行・結果の並び
    con3 = next(r for r in rows if r["rc"] != "N")
    ui.open(now=at(con3["no"]), tz=TZ, lang=None, nav="ja-JP")
    ui.solve(con3["sol"], wait=0.9)
    ui.ev("dset.click()")
    ui.pick_lang("en")
    ui.check("解いた後に英語へ切り替えると、制約の 1 行・結果の単位も英語になる（10 の下の文は D1.17 から空）",
             [ui.text("banline") == ui.ev("STR_CORE.en['read.banned'].replace('{op}',GLYPH[conOf(PUZZLE).op])"),
              ui.text("sub") == "", ui.text("eq"),
              [x for x in (ui.text("banline"), ui.text("sub"), ui.text("r-streak-u"), ui.text("dinfo")) if JP.search(x)]],
             [True, True, "10", []])
    ui.check_no_errors("言語の行で JS エラー 0")

    # ══ 日付の形（7 つの曜日と、月をまたぐ日・列の最後）══
    nos = sorted(set([1, 2, 3, 4, 5, 6, 7, 28, 60, 150, 240, 331, 700, len(rows)]))
    for lang in ("ja", "en"):
        got = []
        for n in nos:
            ui.open(date=iso(n), lang=lang)
            got.append(ui.text("dinfo"))
        ui.check("日付の形（%s）: %s" % (lang, dui.top_text(nos[2], day(nos[2]), lang)),
                 got, [dui.top_text(n, day(n), lang) for n in nos])
    ui.check("確かめた日に、7 つの曜日と 4 つ以上の月が入っている",
             [len({day(n).weekday() for n in nos}), len({day(n).month for n in nos}) >= 4], [7, True])

    # ══ 英語のヒントの文と共有文（全問）══
    ui.open(date=iso(1), lang="en")
    got = ui.ev("(function(){const d=document.createElement('div');return DAILY_DAYS.map(p=>[1,2].map(n=>{"
                "d.innerHTML=hintHtml(p,n);return d.textContent}))})()")
    bad = [(r["no"], g) for r, g in zip(rows, got) if g != [hint_text_en(r["sol"], 1), hint_text_en(r["sol"], 2)]]
    ui.check("英語・全 %d 問: ヒントの文（1 回目・2 回目）が、解答例から組んだ文と同じ" % len(rows), bad[:3], [])
    AGG = {"s": 412, "g": 96, "s0": 268, "b": [38, 121, 147, 82, 24]}
    texts = ui.ev("DAILY_DAYS.map(p=>{const s={r:'s',t:102,h:2,sh:3},g={r:'g',t:null,h:1,sh:1},a=Object.assign({n:p.no},%s);"
                  "return [shareTextOf(p),shareTextOf(p,s),shareTextOf(p,g),shareTextOf(p,s,a),shareTextOf(p,g,a)]})" % json.dumps(AGG))
    bad = []
    for r, t5 in zip(rows, texts):
        want = [dui.share_text(r, lang="en"), dui.share_text(r, "s", 102, lang="en"), dui.share_text(r, "g", lang="en"),
                dui.share_text(r, "s", 102, AGG, lang="en"), dui.share_text(r, "g", agg=AGG, lang="en")]
        if t5 != want or any(dui.share_leak(r, t) for t in t5):
            bad.append((r["no"], t5))
    ui.check("英語・全 %d 問: 共有文 5 通りが決まった文で、4 つの数字が入り、答え・演算の記号・括弧が入らない" % len(rows), bad[:3], [])
    d1 = " ".join(rows[0]["id"])
    ui.check("英語の例（#1）: 5 通りの文",
             texts[0],
             ["Solve10 DAILY #1\n%s\nCan you make 10 with these four digits?" % d1,
              "Solve10 DAILY #1\n%s → 10  ⏱ 1:42\nHow fast are you?" % d1,
              "Solve10 DAILY #1\n%s → 10\nI gave up…\nCan you?" % d1,
              "Solve10 DAILY #1\n%s → 10  ⏱ 1:42\nFaster than 25%% of solvers\nHow fast are you?" % d1,
              "Solve10 DAILY #1\n%s → 10\nI gave up… (81%% solved it)\nCan you?" % d1])
    ui.check("英語の共有文に、日本語の文字が無い", [t for t in texts[0] if re.search(r"[　-ヿ㐀-鿿＀-￯]", t)], [])

    # ══ 両方の言語で、主な状態を巡る（はみ出し・折り返し。英語では日本語の文字が出ない）══
    con = next(r for r in rows if r["rc"] != "N")                                 # 制約がある日
    two = next(r for r in rows if len(kinds(r["sol"])) >= 2 and "(" in r["sol"] and len(r["sols"]) >= 3)
    nop = next(r for r in rows if len(kinds(r["sol"])) >= 2 and "(" not in r["sol"])
    one = next(r for r in rows if len(kinds(r["sol"])) == 1)
    longest = max(rows, key=lambda r: max(len(s) for s in r["sols"]))        # いちばん長い式を持つ日
    seen = {}

    def audit(lang, name):
        a = ui.ev(AUDIT)
        seen.setdefault(lang, []).append((name, a))
        return a

    def hint_state(lang, row, n, name):
        ui.open(date=iso(row["no"]), lang=lang)
        ui.ev("shareCount=2;" + "useHint();" * n)
        time.sleep(0.15)
        audit(lang, name)
        return ui.ev(BOX)

    for lang in ("ja", "en"):
        ui.open(date=iso(con["no"]), lang=lang)
        audit(lang, "問題画面（制約がある日）")
        ui.ev("put('lp',0);put('+',2);put('+',4);put('+',6);render()")
        audit(lang, "括弧の注意")
        ui.ev("clearAll()")
        click("hint")
        audit(lang, "ヒントをもらう前の知らせ")
        click("hint-close")
        click("dgiveup")
        audit(lang, "ギブアップの確認")
        h1 = hint_state(lang, two, 1, "ヒント 1 回目")
        h2 = hint_state(lang, two, 2, "ヒント 2 回目（括弧を使う）")
        h3 = hint_state(lang, nop, 2, "ヒント 2 回目（括弧を使わない）")
        h4 = hint_state(lang, one, 2, "ヒント 2 回目（演算が 1 種類だけ）")
        if lang == "en":
            ui.check("英語: 箱に出るヒントの文",
                     [h1, h2, h3, h4],
                     [hint_text_en(two["sol"], 1), hint_text_en(two["sol"], 2),
                      hint_text_en(nop["sol"], 2), hint_text_en(one["sol"], 2)])
            ui.open(date=iso(two["no"]), lang="en")
            ui.ev("shareCount=2;useHint();useHint()")
            ui.check("英語: 太字は、記号（<code>）と with（<b>）。ラベルと記号の間は余白 6px、with の前には余白を足さない",
                     ui.ev("(function(){const h=document.querySelector('#hintbox .hbin'),c=h.querySelector('code'),"
                           "b=h.querySelector('b');return [c.textContent,b.textContent,getComputedStyle(c).marginLeft,"
                           "getComputedStyle(c).fontWeight,getComputedStyle(b).marginLeft,getComputedStyle(b).fontWeight]})()"),
                     ["%s %s" % (GLYPH[kinds(two["sol"])[0]], GLYPH[kinds(two["sol"])[1]]), "with",
                      "6px", "700", "0px", "700"])
        else:
            ui.open(date=iso(two["no"]), lang="ja")
            ui.ev("shareCount=2;useHint()")
            ui.check("日本語: ラベルと記号の間に余白を足さない（全角の「：」が空きを持つ）",
                     ui.ev("getComputedStyle(document.querySelector('#hintbox .hbin code')).marginLeft"), "0px")
        # ギブアップの後（ほかの解き方）。いちばん長い式まで送る
        ui.open(date=iso(longest["no"]), lang=lang)
        click("dgiveup")
        click("gu-yes", 0.5)
        audit(lang, "ギブアップの後")
        # 縮小の計算が持つラベルの幅（SOL_LABEL_EM）が、実際の幅を下回らないこと（下回ると、縮め足りずにはみ出す）。
        # 今の列には、この箱で縮める日が無いので、画面のはみ出しでは拾えない。幅を直に比べる
        ui.check("%s: 全解答のラベル「%s」の見積もりの幅は、実際の幅以上（+10px まで）" % (
                     lang, "別解：" if lang == "ja" else "Other solutions"),
                 ui.ev("(function(){const n=document.querySelector('#solbox .hbin').firstChild,r=document.createRange();"
                       "r.selectNodeContents(n);const w=r.getBoundingClientRect().width,"
                       "e=SOL_LABEL_EM.other[LANG]*HINT_ROW.font;return e>=w-0.1&&e<=w+10})()"), True)
        others = longest["sols"][1:]
        at_long = max(range(len(others)), key=lambda i: len(others[i])) if others else 0
        ui.ev("solAt=%d;drawSols()" % at_long)
        audit(lang, "ギブアップの後（いちばん長い式）")
        # 解いた後・統計・遊び方・トースト
        ui.open(date=iso(two["no"]), lang=lang)
        ui.solve(two["sol"])
        audit(lang, "解いた後")
        if lang == "en":
            ui.check("英語: 解いた後の 3 列（時間・ヒント・連続日数）と、共有ボタン・導線・全解答のラベル・10 の下は空（D1.17）",
                     ui.ev("[...document.querySelectorAll('.rcol .rn')].map(e=>e.textContent)"
                           ".concat([rshare.textContent.trim(),document.querySelector('.applink').textContent.trim(),"
                           "document.querySelector('#solbox .hbin').firstChild.nodeValue,sub.textContent])"),
                     ["Time", "Hints", "Streak", "Share result", "Want more puzzles? Play Solve10", "Solution", ""])
            ui.check("英語: ヒントの回数は数字だけ（単位の箱は出さず、数字は列の中央）。日数は 1 day",
                     ui.ev("(function(){const u=document.getElementById('r-hints-u'),b=document.getElementById('r-hints')"
                           ".getBoundingClientRect(),c=u.closest('.rcol').getBoundingClientRect();"
                           "return [u.textContent,getComputedStyle(u).display,"
                           "Math.abs((b.left+b.right)/2-(c.left+c.right)/2)<0.6,"
                           "document.getElementById('r-streak').textContent+' '+document.getElementById('r-streak-u').textContent]})()"),
                     ["", "none", True, "1 day"])
        if lang == "ja":
            for size in ((360, 640), (320, 568)):
                ui.c.metrics(*size)
                time.sleep(0.3)
                ui.check("「結果を共有」が 6 つの言語で 1 行・画面に収まり左右の中央（%d×%d。D1.42）" % size, ui.ev(RSHARE), RSHARE_OK)
            ui.c.metrics(*{"normal": (430, 900), "compact": (360, 690), "small": (360, 640)}[ui.viewport])
            time.sleep(0.3)
        ui.ev(STUB % "true")
        click("rshare", 0.35)
        audit(lang, "トースト（コピーしました）")
        ui.ev(STUB % "false")
        time.sleep(1.8)
        click("rshare", 0.35)
        audit(lang, "トースト（コピーできません）")
        time.sleep(1.8)
        click("dstats")
        audit(lang, "統計")
        click("dstats-close")
        click("dhelp")
        audit(lang, "遊び方")
        click("dhelp-close")
        click("dset")
        audit(lang, "設定")
        click("dset-close")
        ui.open(date=(start - datetime.timedelta(days=1)).isoformat(), lang=lang)
        audit(lang, "問題がありません")
        ui.check("%s: 主な状態を巡って、JS エラーも、辞書に無いキーの警告も無い" % lang, ui.errors(), [])

    for lang in ("ja", "en"):
        ui.check("%s: 巡った状態は 17" % lang, len(seen[lang]), 17)
        ui.check("%s: 文字が画面・ボタン・箱からはみ出さない" % lang,
                 [(n, a["over"]) for n, a in seen[lang] if a["over"] or a["scroll"]], [])
        ui.check("%s: 1 行のはずの所が折り返さない" % lang,
                 [(n, a["wrap"]) for n, a in seen[lang] if a["wrap"]], [])
    ui.check("en: 見えている文字とボタンの名前に、日本語の文字が無い",
             [(n, [x for x in a["texts"] + a["labels"] if JP.search(x)]) for n, a in seen["en"]
              if any(JP.search(x) for x in a["texts"] + a["labels"])], [])
    # 確かめが空振りしていないこと（集めた文字に、その状態の文が入っている）
    texts = {n: a["texts"] + a["labels"] for n, a in seen["en"]}
    ui.check("en: 集めた文字に、その状態の文が入っている",
             ["Give up?" in texts["ギブアップの確認"], "Gave up" in texts["ギブアップの後"],
              "Other solutions" in texts["ギブアップの後"], "Copied" in texts["トースト（コピーしました）"],
              "Couldn't copy" in texts["トースト（コピーできません）"], "Max streak" in texts["統計"],
              "How to play" in texts["遊び方"], "No puzzle today" in texts["問題がありません"],
              "Share with a friend to unlock a hint" in texts["ヒントをもらう前の知らせ"],
              "Parentheses don't match" in texts["括弧の注意"],
              "Test mode (not saved)" in texts["問題画面（制約がある日）"],
              any("isn't allowed" in x for x in texts["問題画面（制約がある日）"]),
              "How to play" in texts["問題画面（制約がある日）"]],        # 「?」の名前
             [True] * 13)

    # ══ 統計の単位（英語の単数・複数）══
    rec = {"r": "s", "t": 60, "h": 0, "sh": 0, "e": rows[0]["sol"]}
    ui.open(now=at(3), tz=TZ, lang="en", store={"v": 1, "cur": None, "days": {"1": rec, "2": rec}})
    click("dstats")
    ui.check("英語: 統計の単位は 2 days（解いた日数・連続日数・最長）",
             ui.ev("[...document.querySelectorAll('#statlist .stat .sv')].map(e=>e.textContent)"),
             ["2days", "2days", "2days"])
    ui.open(now=at(2), tz=TZ, lang="en", store={"v": 1, "cur": None, "days": {"1": rec}})
    click("dstats")
    ui.check("英語: 1 のときは 1 day",
             ui.ev("[...document.querySelectorAll('#statlist .stat .sv')].map(e=>e.textContent)"),
             ["1day", "1day", "1day"])
    ui.open(now=at(2), tz=TZ, lang="en")
    click("dstats")
    ui.check("英語: 0 のときは 0 days",
             ui.ev("[...document.querySelectorAll('#statlist .stat .sv')].map(e=>e.textContent)").__getitem__(0), "0days")

    # ══ 6 つの言語: みんなの結果（見本の数字）・結果・設定の字が枠からはみ出さない（2026-12-08。見出しの枠は 68px）══
    for lg in ("ja", "en", "es", "pt-BR", "de", "fr"):
        ui.open(date=start.isoformat(), lang=lg, extra="&agg=demo")
        ui.solve(rows[0]["sol"], wait=0.9)
        ui.check("%s: みんなの結果が数字の形で出て、見出しは 2 つ" % lg,
                 ui.ev("document.querySelectorAll('#aggbox .ac span').length"), 2)
        ui.check("%s: みんなの結果と解いた後の画面の字が、枠からはみ出さない" % lg, ui.ev(FIT % "null"), [])
        ui.check("%s: みんなの結果の 2 つの見出しが、横に重ならない" % lg, ui.ev(
            "(()=>{const [a,b]=[...document.querySelectorAll('#aggbox .ac span')].map(e=>{const r=document.createRange();"
            "r.selectNodeContents(e);return r.getBoundingClientRect()});return a.right<=b.left})()"), True)
        click("dset")
        ui.check("%s: 設定の字が枠からはみ出さない" % lg, ui.ev(FIT % "document.getElementById('dsetsheet')"), [])
    ui.check_no_errors()
