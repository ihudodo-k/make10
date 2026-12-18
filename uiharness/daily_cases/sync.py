# -*- coding: utf-8 -*-
"""本編との同期の照合（DAILY-SPEC 2 章・11 章・18-3）。

デイリーは、本編の盤・辞書・CSS を 1 文字も変えずに複製している。本編を直したのにデイリーへ
反映し忘れた（またはデイリーの複製にうっかり手を入れた）ことを、ここで見つける。

- JS: デイリーの**トップレベルの文**のうち、本編に同じ名前（宣言の先頭の名前。宣言でない文は 1 行目）の
  ものがあれば、文字列が同じであること
- CSS: デイリーの規則のうち、本編に同じセレクタのものがあれば、中身が同じであること
- 手を入れたものは除外の一覧（`daily_ui.JS_EXCLUDE` / `CSS_EXCLUDE`）に載せる。一覧は DAILY-SPEC 18-3 と同じにする
- 複製するはずのもの（18-3 の一覧）が、そろっていること（名前を変えて照合から外れていないこと）

ソースの文字列だけを比べる（Chrome は使わない）。画面の大きさに依らないので 1 回だけ回る。
"""
from uiharness import daily_ui as dui

NAME = "本編との同期の照合"
STATIC = True

# 1 文字も変えずに複製するもの（DAILY-SPEC 18-3）。D0.13 で JS に足したものは無い（設定はデイリーだけの文）
REQUIRED_JS = """STR_CORE LANGS LANG_URL LANG PLURAL pickLang t applyI18n OPOF conOf MODE solved
gd R add ml isInt fct pwr TOKEN_METRICS COMPACT_MQ ZONE_BASE ZONE_MIN MET applyMetrics tokensWidth
GLYPH NEST TRAY S $ T canPut insSeq livePositions put dropTok match parse ev same deadParens segValues
curExprScale MIN_SCALE applyScale scaleFor fit zoneCalc devSnap layoutZones closeSet afterInsert afterRemove
captureCloseSet showZones hideZones DEV_CATCH DEV_SWAP buzz lastHot ghost gmove startDrag nearest nearZone
nearSwap tgt onMove onUp clearAll GHOST_LIFT inkCtx dragBox measureDrag offRow DEV_DEFAULT btnOf btnOff HINT_ROW HINT_GLYPH HINT_TEXT hintExprW
hintExprScale SHARE_BTN NEXT_BTN pretty ICON_HCLOSE ICON_SHARE toastT dropFacRun pressedBtn pressOff
NUM_FILE numFace numGlyphs RULE_GAP ruleLine facRe facPick endDrag onCancel dragLive PICK_SLOP SFX SFX_GAP SFX_PICK_QUIET SFX_BASE sfxKey SFX_TUNE SFX_BRIGHT_MAX sfxOut SFX_VOL_MAX SFX_LIM sfxLim sfxLimiter sfxUserVol sfxTune sfxCtx winFx sfxInit sfxVis sfxVoice sfxPlay sfx SW_ENGAGE swipeRange clearPress useHint pressHint tenCtx tenGlyph tenGlyphInk tenInk tenPlace helpMore IS_APP appShare doShare facWrapAt facWrap putShift facPair dropIds keptDays recOk""".split()
REQUIRED_JS_ANON = [
    '@document.body.appendChild(ghost);',
    '@$("tray").addEventListener("pointerdown",e=>{',
    '@$("expr").addEventListener("pointerdown",e=>{',
    # D1.6: 置いた階乗のつまめる範囲（facPick を capture で付ける 1 行）
    '@$("expr").addEventListener("pointerdown",facPick,true);',
    # D1.9: 効果音（最初に触れたときに AudioContext を作る・隠れたら止める）
    '@document.addEventListener("pointerdown",sfxInit,true);',
    '@document.addEventListener("visibilitychange",sfxVis);',
    '@document.addEventListener("click",e=>{',
    '@$("clear").onclick=clearPress;',   # 11.23・D1.21: 全部消すの効果音（clearPress）
    # D0.10: 押した瞬間の手応え
    '@document.addEventListener("pointerdown",e=>{',
    '@document.addEventListener("pointerup",pressOff,true);',
    '@document.addEventListener("pointercancel",pressOff,true);',
    # 11.18・D1.18: 遊び方の「^ とは」「! とは」
    '@document.querySelectorAll(".hmbtn").forEach(b=>b.addEventListener("click",()=>helpMore(b)));',
]
MEDIA = "@media (max-height:700px) || "
WIDE = "@media (min-width:720px) and (min-height:768px) || "      # パソコンの見出し（D0.17。デイリーだけ）
# 本編（アプリ）の中のデイリー（8.9）が、Web のデイリーから 1 文字も変えずに写した規則（DAILY-SPEC 21 章）
APP_DAILY_CSS = ["#dgiveup", "#play.dplay", "#play.done .bottom", "#play.done .readout", "#play.done .eq.hit",
                 "#play.done #expr,#play.locked #expr,#play.locked #tray", "#play.done #dgiveup",
                 ".eq.goal", ".eq.gaveup", "#result", ".rcols", ".rcol .rv", ".rcol .rv b", ".rcol .rv b.none",
                 ".rcol .rv .ru", ".rcol .rv .ru:empty", ".rcol .rn", "#solbox", "#solbox .hintrow",
                 MEDIA + ".rcol .rv", MEDIA + ".rcol .rv b",
                 # 9.0（カレンダー）
                 "#dcal", "#dcal .chead", "#dcal .chead b", "#dcal .chead button:disabled", "#dcal-grid", "#dcal-grid .dw",
                 "#dcal-grid .dc", "#dcal-grid .dc:active", "#dcal-grid .dc i", "#dcal-grid .dc.s i", "#dcal-grid .dc.g i",
                 "#dcal-grid .dc.n::after", "#dcal-grid .dc.x", "#dcal-grid .dc.today", "#dcal-grid .dc.sel",
                 "#dcal-grid .dc.today.sel", "#dcal-legend", "#dcal-legend span", "#dcal-legend i", "#dcal-legend i.s",
                 "#dcal-legend i.g", "#dcal-legend i.n", "#dcal-line", "#dcal-line b",
                 # 9.1（結果を共有）
                 ".rshare", ".rshare:active", ".rshare .ic",
                 # 9.2（みんなの結果）
                 "#aggbox", "#aggbox .at", "#aggbox .ap", "#aggbox .ar", "#aggbox .ac", "#aggbox .ac b", "#aggbox .ac span",
                 "#aggbox .ab", "#aggbox .bar", "#aggbox .bar i", "#aggbox .bar span", "#aggbox .bar.me i",
                 "#aggbox .bar.me span", "#aggbox.tight", "#aggbox.tight .at", "#aggbox.tight.pend",
                 "#aggbox.tight.pend .at", "#aggbox.tight.pend .ap", "#aggbox.tight .ar", "#aggbox.tight .ac b",
                 "#aggbox.tight .ac span,#aggbox.tight .bar span",
                 # 9.5（遊び方の見本の盤。.hd1 .dn3 は、止まっている形と動きの 2 つ）
                 ".hfig", ".hstep", ".hstep.hs10", ".hdemo", ".dexpr", ".dnum", ".dtok", ".dtok.op", ".dtok.par", ".dslot", ".dslot>*",
                 ".dzone", ".dhot", ".dtray", ".dchip", ".dghost", ".deq",
                 ".hd1 .dn0,.hd1 .dn1,.hd1 .ds1", ".hd1 .dn3", ".hd1 .dn0", ".hd1 .dn1", ".hd1 .dn2",
                 ".hd1 .ds1", ".hd1 .dzone", ".hd1 .dhot", ".hd1 .ds1 .dtok", ".hd1 .dghost", ".hd1 .dpick",
                 "@keyframes hd-n0", "@keyframes hd-n1", "@keyframes hd-n2", "@keyframes hd-n3", "@keyframes hd-s1",
                 "@keyframes hd-zone", "@keyframes hd-hot", "@keyframes hd-tok", "@keyframes hd-ghost", "@keyframes hd-pick",
                 # 11.18・D1.18（遊び方の「^ とは」「! とは」）
                 ".hmore", ".hmbtn", "#hm-pow", "#hm-fac", ".hmbtn:active", ".hmbtn .chev", '.hmbtn[aria-expanded="true"] .chev', ".hmpanel", ".hmpanel[hidden]",
                 ".hmpanel p:last-child"]
REQUIRED_CSS = [
    ":root", 'body[data-theme="ai"]', "*", "html,body", "body", "#bg", "@keyframes sweep", "#bg.flash",
    "#app", ".bottom", "button", "button:active", ".hide", ".ic", ".top", ".iconbtn", ".iconbtn:active",
    ".top .info", ".readout", ".eq", ".eq.idle", ".eq.hit", ".eq.miss", ".eq.ban", ".eq.part",
    ".sub", ".sub.warn", ".field",
    ".exprwrap", ".expr", ".num",
    # 11.38・D1.29: 数字の字（Oxanium）。@font-face は場所だけが違うので CSS_EXCLUDE に入れ、下で場所をそろえて照合する
    # 11.40・D1.30: ページの数字の全部が M10 Digits（body の font-family の先頭）。開発者の太さ（numvar）・倍率（numsc）・外すもの（共有コード・移行のコード・入力欄）
    "html.numvar .num,html.numvar .eq.hit,html.numvar .dnum,html.numvar .deq", "html.numsc .ng",
    "html #pcodev,html #mv-code,html #codein,html #mv-in,html input,html textarea",
    ".ruleline", ".ruleline.on", "@keyframes ruledraw", "@keyframes rulefade", ".tok", ".tok.op", ".tok.fac",
    ".tok.lp,.tok.rp", ".tok.lone", ".tok.dead", ".tok.lift", ".tok.swap", "@keyframes glow", ".tok.shine",
    ".zone", ".zone.snap", ".zone.live", ".zone.hot", ".tray", ".chip", ".chip:active", ".chip.sel",
    ".chip.off", ".chip .stock", "@keyframes shake", ".chip.shake", ".foot", "#ghost",
    # D0.3: 上のバーのボタン・確認と全解答の箱・統計の 2 列・導線の ›
    ".plainbtn", ".plainbtn:active", ".chev", ".top .info b", ".overlays", ".overlays>*",
    ".hintbox", ".hintbox.show", ".hintbox code", ".hintbox .hbin code", ".hintrow",
    ".hintrow .hbody", ".hintrow .hbody>.hbin", ".hintrow .hbody::-webkit-scrollbar",
    ".hintrow .hbody.two", ".hintrow .hsub", ".hintrow .hsub b", ".hintrow .hbody.tap",
    "#statlist", ".stat", ".stat .sv", ".stat .sv b,.stat .sv .none", ".stat .sv .none",
    ".stat .sv .su", ".stat .sk",
    MEDIA + ".stat", MEDIA + ".stat .sv b,.stat .sv .none",
    # D0.4: ヒントの丸ボタンの残り回数・共有ボタンの位置・箱の中のボタン・トースト
    ".btnlabel", "#share", "#hint", ".stocknum", "#hint::before", '#hint[aria-disabled="true"]',
    '#hint[aria-disabled="true"]:active', ".hintrow .hbtn", ".hintrow .hbtn .ic",
    ".hintrow .hbtn:active:not(:disabled)", ".hintrow .hbtn:disabled",
    "#toast", "#toast.show", "#toast.atfoot", "#toast.atfoot.show",
    # D0.10: 押した瞬間の手応え
    'button.pressed,[role="button"].pressed',
    # D0.13: 設定のスイッチの行（本編の設定の行）
    ".toggle", ".toggle:active", ".toggle span.sw", ".toggle span.sw::after", ".toggle.on span.sw",
    ".toggle.on span.sw::after", ".group .toggle:not(:last-child):not(:has(+ .langlist[hidden]:last-child))::after", ".toggle .tv",
    MEDIA + ".readout", MEDIA + ".eq", MEDIA + ".eq.idle", MEDIA + ".eq.part", MEDIA + ".chip",
    MEDIA + ".foot", MEDIA + ".top", MEDIA + ".field",
    "@media (prefers-reduced-motion:reduce) || *",
    # 設定の音量の行（11.30・D1.26）
    ".toggle.volrow", ".toggle.volrow:active", ".volrow input[type=range]", ".volrow input[type=range]:disabled"
]


# 本編（アプリ）の中のデイリーが、Web の辞書から同じ名前・同じ文で写したキー（9.5 で照合に入れた）。
# 本編の STR_APP の daily.… のキーは、Web の STR_DAILY に同じキーがあれば、日本語・英語とも同じ文であること（下の照合）。
# ここに挙げるのは、遊び方（9.5）で写したもの ―― 名前を変えて照合から外れていないことを見る
APP_DAILY_KEYS = ["daily.help_1", "daily.help_place", "daily.help_solve", "daily.help_demo1_alt", "daily.help_demo2_alt",
                  "daily.help_zero_pow_html", "daily.help_zero_fac_html",
                  # 「^ とは」「! とは」（11.18・D1.18。^ は累乗・! は階乗の 2 行は消した）
                  "daily.help_pow_btn", "daily.help_fac_btn"] + ["daily.help_pow_d%d_html" % i for i in range(1, 6)] + ["daily.help_fac_d%d_html" % i for i in range(1, 5)] + [
                  "daily.help_hint_html", "daily.help_giveup_html", "daily.help_4"]
# 本編（アプリ）の中のデイリーが写した、宣言でない文（9.5。遊び方の行のアイコン）
APP_DAILY_JS_ANON = ['@$("hi-hint").appendChild($("hint").querySelector("svg").cloneNode(true));',
                     '@$("hi-giveup").appendChild($("dgiveup").querySelector("svg").cloneNode(true));']


def _js_value(s, i):
    """s[i] から始まる値（文字列か { … }）の文字列。文字列の中の括弧と引用符は数えない"""
    if s[i] == '"':
        j = i + 1
        while s[j] != '"':
            j += 2 if s[j] == "\\" else 1
        return s[i:j + 1]
    assert s[i] == "{", s[i:i + 20]
    depth, j, q = 0, i, None
    while True:
        c = s[j]
        if q:
            if c == "\\":
                j += 1
            elif c == q:
                q = None
        elif c in "\"'`":
            q = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return s[i:j + 1]
        j += 1


def dict_of(stmt):
    """const NAME={ja:{…},en:{…}}; の文から {"ja": {キー: 値の文字列}, "en": {…}}"""
    import re
    ja, en = stmt.index("{ja:{"), stmt.index("\nen:{")
    out = {}
    for lang, part in (("ja", stmt[ja:en]), ("en", stmt[en:])):
        d = {}
        for m in re.finditer(r'^\s*"([a-z]+\.[a-z0-9_]+)":', part, re.M):
            d[m.group(1)] = _js_value(part, m.end())
        out[lang] = d
    return out


def compare(daily, main, exclude):
    """(同じだったもの, 違ったもの, 除外で飛ばしたもの, デイリーだけのもの)。
    daily / main は [(鍵, 文字列)…]。同じ鍵が本編に複数あるときは、そのどれかと同じならよい"""
    by = {}
    for k, text in main:
        by.setdefault(k, []).append(text)
    same, diff, skipped, own = [], [], [], []
    for k, text in daily:
        if k not in by:
            own.append(k)
        elif k in exclude:
            skipped.append(k)
        elif text in by[k]:
            same.append(k)
        else:
            diff.append(k)
    return same, diff, skipped, own


def run(ui):
    main = dui.read(dui.MAIN_HTML)
    daily = dui.read(dui.DAILY_HTML)

    # 11.46・D1.34: どこからも読まない宣言（8.7 で点数を消した後の hintMax・lastScore）は、どちらのページにも無い
    import re
    ui.check("JS: 使わない宣言 hintMax・lastScore が、本編にも Web にも無い（11.46・D1.34。moves はケースが手数として読むので残す）",
             [len(re.findall(r"\b(hintMax|lastScore)\b", dui.script_of(x))) for x in (main, daily)], [0, 0])

    # ── JS ──
    mj = [(dui.js_key(n, t), t) for n, t in dui.split_js(dui.script_of(main))]
    dj = [(dui.js_key(n, t), t) for n, t in dui.split_js(dui.script_of(daily))]
    same, diff, skipped, own = compare(dj, mj, dui.JS_EXCLUDE)
    ui.check("JS: 本編と同じ名前の文は、文字列が同じ", diff, [])
    ui.check("JS: 複製するはずの文がそろっている（18-3）",
             [k for k in REQUIRED_JS + REQUIRED_JS_ANON if k not in same], [])
    main_keys = {k for k, _ in mj}
    main_text = dict(mj)
    ui.check("JS: 除外の一覧の名前は、本編にある",
             [k for k in dui.JS_EXCLUDE if k not in main_keys], [])
    ui.check("JS: 除外の一覧に、もう本編と同じになっているものが無い",
             [k for k, t in dj if k in dui.JS_EXCLUDE and main_text.get(k) == t], [])
    # 辞書の共通の塊は、塊ごと同じ（16-2。上の照合に入っているが、名前で確かめておく）
    ui.check("JS: STR_CORE・t・pickLang・applyI18n が照合に入っている",
             [k for k in ("STR_CORE", "t", "pickLang", "applyI18n") if k not in same], [])
    ui.check("JS: 同じだった文の数が、そろえる数以上",
             len(same) >= len(REQUIRED_JS) + len(REQUIRED_JS_ANON), True)

    ui.check("JS: 本編の中のデイリーが写した宣言でない文は、本編と同じ（9.5）",
             [k for k in APP_DAILY_JS_ANON if k not in same], [])

    # ── 辞書（9.5）。本編の STR_APP が Web と同じ名前で持つキーは、同じ文 ──
    app = dict_of(main_text["STR_APP"])
    web = dict_of(dict(dj)["STR_DAILY"])
    shared = {lang: sorted(k for k in app[lang] if k in web[lang]) for lang in ("ja", "en")}
    ui.check("辞書: 本編が Web のデイリーと同じ名前で持つキーは、日本語・英語とも同じ文",
             [lang + " " + k for lang in ("ja", "en") for k in shared[lang] if app[lang][k] != web[lang][k]], [])
    ui.check("辞書: 同じ名前のキーは、日本語と英語で同じ組（片方だけ写していない）", shared["ja"], shared["en"])
    ui.check("辞書: 遊び方で写したキーがそろっている（9.5）",
             [k for k in APP_DAILY_KEYS if k not in shared["ja"]], [])

    # ── CSS ──
    mc = dui.split_css(dui.style_of(main))
    dc = dui.split_css(dui.style_of(daily))
    same, diff, skipped, own = compare(dc, mc, dui.CSS_EXCLUDE)
    ui.check("CSS: 本編と同じセレクタの規則は、中身が同じ", diff, [])
    ui.check("CSS: 複製するはずの規則がそろっている（18-3）",
             [k for k in REQUIRED_CSS if k not in same], [])
    main_sel = {k for k, _ in mc}
    # @font-face（11.38・D1.29 の数字の字と、11.47・D1.35 の画面の字 Zen Kaku Gothic New の 3 つの太さ）。Web は ../fonts/ から読む。
    # 場所をそろえれば本編と同じで、どちらも 4 つ
    mf = [b for k, b in mc if k == "@font-face"]
    df = [b.replace("url(../fonts/", "url(fonts/") for k, b in dc if k == "@font-face"]
    ui.check("CSS: @font-face は本編と Web で 4 つずつ（数字の字と、画面の字の 400・500・700）・場所（Web は ../fonts/）のほかは同じ・字は docs/fonts/ の中",
             [len(mf), len(df), mf == df, sum("url(fonts/oxanium/digits.woff2)" in b for b in mf),
              [w for w in (400, 500, 700) if sum("url(fonts/zenkaku/zk-%d.woff2)" % w in b for b in mf) == 1]],
             [4, 4, True, 1, [400, 500, 700]])
    ui.check("CSS: 除外の一覧のセレクタは、本編にある",
             [k for k in dui.CSS_EXCLUDE if k not in main_sel], [])
    # 本編（アプリ）の中のデイリーが、Web から 1 文字も変えずに写した規則（8.9。DAILY-SPEC 21 章）。
    # 本編にもあるので、デイリーだけの規則ではなくなり、同じ中身かを照合される側に入る
    ui.check("CSS: 本編の中のデイリーが写した規則は、本編と同じ（8.9）",
             [k for k in APP_DAILY_CSS if k not in same], [])
    # デイリーだけの規則。ここが変わったら、複製した規則のセレクタを書き換えていないかを見る
    ui.check("CSS: デイリーだけの規則", sorted(own),
             sorted(x for x in ["body.daily", "#app.daily", "#banline", "#nopuzzle", "#dfoot",
                     # D0.3
                     "#dinfo span", "#dgiveup", "#play.dplay", "#play.done .bottom",
                     "#play.done #expr,#play.locked #expr,#play.locked #tray", "#play.done #dgiveup",
                     ".eq.gaveup", "#result", ".rcols", ".rcol .rv", ".rcol .rv b", ".rcol .rv b.none",
                     ".rcol .rv .ru", ".rcol .rn", "#solbox", "#solbox .hintrow", ".applink",
                     ".applink:active", "#app.daily.scrolly", ".dsheet", ".dsheet .shead",
                     ".dsheet h2", MEDIA + "#dfoot", MEDIA + ".rcol .rv", MEDIA + ".rcol .rv b",
                     MEDIA + ".applink",
                     # D0.4
                     ".rshare", ".rshare:active", ".rshare .ic",
                     # D0.5
                     ".rcol .rv .ru:empty", "#dhelpbody", "#dhelpbody p", "#dhelpbody code", "#dhelpbody code sup",
                     # D0.6
                     "#dhelpbody .hlink", "#dhelpbody .hlink a",
                     # D0.8（みんなの結果）
                     "#aggbox", "#aggbox .at", "#aggbox .ap", "#aggbox .ar", "#aggbox .ac", "#aggbox .ac b",
                     "#aggbox .ac span", "#aggbox .ab", "#aggbox .bar", "#aggbox .bar i", "#aggbox .bar span",
                     "#aggbox .bar.me i", "#aggbox .bar.me span", "#aggbox.tight", "#aggbox.tight .at",
                     "#aggbox.tight .ar", "#aggbox.tight .ac b", "#aggbox.tight .ac span,#aggbox.tight .bar span",
                     # D0.11（カレンダー）
                     "#dstatbody", "#dcal", "#dcal .chead", "#dcal .chead b", "#dcal .chead button:disabled",
                     "#dcal-grid", "#dcal-grid .dw", "#dcal-grid .dc", "#dcal-grid .dc:active", "#dcal-grid .dc i",
                     "#dcal-grid .dc.s i", "#dcal-grid .dc.g i", "#dcal-grid .dc.n::after", "#dcal-grid .dc.x",
                     "#dcal-grid .dc.today", "#dcal-grid .dc.sel", "#dcal-grid .dc.today.sel",
                     "#dcal-legend", "#dcal-legend span", "#dcal-legend i", "#dcal-legend i.s", "#dcal-legend i.g",
                     "#dcal-legend i.n", "#dcal-line", "#dcal-line b",
                     # D0.12（調整の版）
                     "#dstatbody #statlist", "#play.done .readout", "#aggbox.tight.pend", "#aggbox.tight.pend .at",
                     "#aggbox.tight.pend .ap", MEDIA + "#statlist .stat",
                     MEDIA + "#statlist .stat .sv b,#statlist .stat .sv .none",
                     # D0.13（設定）
                     "#dsetbody", "#dmid", "#dmid.tight",
                     # D0.16（遊び方の見本の盤。.hd1 .dn3 は、止まっている形と動きの 2 つ）
                     ".hfig", ".hstep", ".hstep.hs10", "#dhelpbody .hfig .hcap", ".hdemo", ".dexpr", ".dnum", ".dtok", ".dtok.op",
                     ".dtok.par", ".dslot", ".dslot>*", ".dzone", ".dhot", ".dtray", ".dchip", ".dghost", ".deq",
                     ".hd1 .dn0,.hd1 .dn1,.hd1 .ds1", ".hd1 .dn3", ".hd1 .dn0", ".hd1 .dn1", ".hd1 .dn2", ".hd1 .dn3",
                     ".hd1 .ds1", ".hd1 .dzone", ".hd1 .dhot", ".hd1 .ds1 .dtok", ".hd1 .dghost", ".hd1 .dpick",
                     "@keyframes hd-n0", "@keyframes hd-n1", "@keyframes hd-n2", "@keyframes hd-n3", "@keyframes hd-s1",
                     "@keyframes hd-zone", "@keyframes hd-hot", "@keyframes hd-tok", "@keyframes hd-ghost",
                     "@keyframes hd-pick", "#dhelpbody p.hico", "#dhelpbody p.hico .hi", "#dhelpbody p.hico .hi .ic",
                     # D0.17（名前。#dinfo の左の余白は、名前と日付を入れる #dmid へ移した）
                     ".dbrand", ".dbrand b", ".dbrand span", "#dhead", "#nobrand", "#nobrand.hide",
                     WIDE + "body.daily", WIDE + "#dhead", WIDE + "#dhead .dbrand", WIDE + "#dhead .dbrand span",
                     WIDE + "#app.daily", WIDE + "#dmid .dbrand,#nobrand",
                     # D0.26（ポップアップ。変数は html に置く ―― 本編から複製した :root とセレクタを分ける）
                     "html", "@keyframes popfade", "@keyframes popin", "@keyframes popfadeout", "@keyframes popout",
                     ".dcard", ".dsheet.closing", ".dsheet.closing>.dcard", "body.pop #app",
                     ".dcard>:last-child", ".dcard>.more",
                     # D0.28（ギブアップの確認をポップアップに。D0.3 の #gubox の 4 規則は消した）
                     "#dgusheet", "#dgusheet .dcard", "#gu-text", "#dgusheet .gubtns", "#dgusheet .gubtns button",
                     "#dgusheet .gubtns button:active", "body.gu #banline,body.gu .readout,body.gu #field",
                     # D0.30・D0.31（色。白が既定。本編から複製した規則は変えず、html:not(.dark) の下で上書きする）
                     "html:not(.dark)", 'html:not(.dark) body[data-theme="ai"]', "html:not(.dark) #dcal",
                     "html:not(.dark) #toast", "html:not(.dark) #ghost", "html:not(.dark) .dghost", "html:not(.dark) .dcard",
                     # D0.31（統計を 3 つ横並び）
                     "#dstatbody #statlist .stat", "#dstatbody #statlist .stat .sv",
                     # D0.35（式が出来るまでの薄い「10」）
                     ".eq.goal",
                     # D0.36（言語の行の高さをスイッチの行にそろえる）
                     "#dsetbody .tv",
                     # D0.37（別の端末へ移す。設定の 5 行目と、移す画面）
                     "#t-move-g", "#t-move-g::before", "#t-move-g.hide", "#dmovebody", "#dmovebody p", "#dmovebody h3",
                     "#dmovebody .mvsec", ".mvbtn", ".mvbtn:active", ".mvbtn:disabled", "#mv-out.hide,#mv-issue.hide",
                     "#mv-code", "#mv-qr", "#mv-qr svg", "#mv-left", "#dmovebody .mvmsg", "#dmovebody .mvmsg:not(:empty)",
                     "#dmovebody .mvmsg.err", "#mv-in", "#mv-in::placeholder", "#mv-in:focus"]
                    if x not in APP_DAILY_CSS))
