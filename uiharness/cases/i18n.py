# -*- coding: utf-8 -*-
"""画面の文の辞書（7.5・GAME-SPEC 13 章）。

画面に出る文は辞書（STR_CORE / STR_APP）に入れ、HTML と JS には直書きしない。
ここで見るのは 3 つ:
  1. HTML と JS に、プレイヤー向けの日本語の直書きが残っていないこと
     （開発者パネルなど、辞書に入れないものは下の一覧で除外する）
  2. 辞書のすべてのキーがどこかで使われていること・使われているキーがすべて辞書にあること
  3. 画面を巡っても、辞書に無いキーを引いた警告や、置き換えの印 {名前} の残りが出ないこと

1 と 2 の「使われているキー」は **ソースを読んで**数える（アプリの t() を通さない）。
辞書のキーの一覧だけはページから取る（辞書そのものが正なので）。
"""
import json
import os
import re

NAME = "画面の文の辞書"

HTML = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                    "docs", "index.html")
JA = re.compile("[぀-ヿ㐀-鿿！-｠々〆]")
KEY = re.compile(r'"([a-z]+\.[a-z0-9_]+)"')

# 辞書に入れないもの（7.5 の決定）。足す・外すときは GAME-SPEC 13 章も直す
EXCLUDE_HTML_IDS = ["dv-open-row",   # 設定画面の中の、開発者パネルの入口
                    "devpanel"]      # 開発者パネル（広告バナーの仮の文は 11.43 で無くした。#banner も見る）
EXCLUDE_JS_CTX = ["STR_CORE", "STR_APP",          # 辞書そのもの
                  # 開発者パネル
                  "THEMES", "applyDevPos", "renderDevPanel", "fillDigitInk", "ago",
                  "renderDevMeasured", "devVarInput", "#dv-min.onclick", "#dv-copy.onclick",
                  "renderSizes", "#dv-sizecopy.onclick",          # 寸法のスライダー（11.1）
                  "SFX_NAME", "renderSfxDev", "#dv-sfxcopy.onclick",          # 効果音の節（11.11 で常設）
                  "PROG_RESET_TXT"]                                           # 進捗をリセット（11.50 から開発者パネル）
EXCLUDE_JS_LINE = "console."                      # console の文
# 英語の文を空にしてよいキー（8.9。本編の中のデイリー）。Web のデイリーと同じキー・同じ文で持つ（DAILY-SPEC 21-5）
EN_EMPTY_OK = {"daily.unit_times": "英語は単位を出さない（列の名前が Hints なので数字だけ。Web のデイリーと同じ）"}
# キーを文字列で書かずに t() を呼んでよい所（applyI18n が属性の値で引く 1 か所だけ）
ALLOW_NONLITERAL = ["e.getAttribute"]
ATTRS = ["data-i18n", "data-i18n-html", "data-i18n-label", "data-i18n-ph", "data-i18n-pre"]


def _strip_js_comments(lines):
    """行ごとに、コメントを落とした文字列を返す（文字列の中の // は残す）"""
    out = []
    inblock = False
    for l in lines:
        s = ""
        j = 0
        while j < len(l):
            if inblock:
                e = l.find("*/", j)
                if e < 0:
                    j = len(l)
                    break
                inblock = False
                j = e + 2
                continue
            c = l[j]
            if c in "\"'`":
                e = j + 1
                while e < len(l) and l[e] != c:
                    if l[e] == "\\":
                        e += 1
                    e += 1
                s += l[j:e + 1]
                j = e + 1
                continue
            if l.startswith("//", j):
                break
            if l.startswith("/*", j):
                inblock = True
                j += 2
                continue
            s += c
            j += 1
        out.append(s)
    return out


def scan_source(path=HTML):
    """ソースから (直書きの日本語の一覧, 使われているキーの集合, キーを文字列で書いていない t() の引数,
    t() の呼び出しごとの (キー, 渡している名前, 行))。HTML の属性で引くキーは名前を渡さない呼び出しとして数える"""
    with open(path, encoding="utf-8") as f:
        L = f.read().split("\n")
    n = len(L)
    i_style1 = next(i for i, l in enumerate(L) if l.strip() == "</style>")
    i_script = next(i for i, l in enumerate(L) if l.strip() == "<script>")
    i_blob0 = next(i for i, l in enumerate(L) if l.startswith("const BLOB=`"))
    i_blob1 = next(i for i in range(i_blob0 + 1, n) if L[i].endswith("`;"))
    left = []
    used = set()
    calls = []
    # ── HTML（コメントを落とし、除外する要素の中は見ない）
    body = "\n".join(L[i_style1 + 1:i_script])
    body = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), body, flags=re.S)
    skip_depth = 0
    for k, l in enumerate(body.split("\n")):
        ln = i_style1 + 2 + k
        opens = len(re.findall(r"<div\b", l))
        closes = len(re.findall(r"</div>", l))
        if skip_depth == 0 and any('id="%s"' % x in l for x in EXCLUDE_HTML_IDS):
            skip_depth = opens - closes
            continue
        if skip_depth > 0:
            skip_depth += opens - closes
            continue
        for a in ATTRS:
            for m in re.finditer(r'\b%s="([^"]*)"' % re.escape(a), l):
                used.add(m.group(1))
                calls.append((m.group(1), [], ln))
        if JA.search(l):
            left.append("HTML %d: %s" % (ln, l.strip()[:60]))
    # ── JS（コメントを落とし、辞書・開発者パネル・console は見ない）
    idx = [i for i in range(i_script + 1, n) if not (i_blob0 <= i <= i_blob1)]
    stripped = _strip_js_comments([L[i] for i in idx])
    ctx = ""
    nonlit = []
    for j, (i, s) in enumerate(zip(idx, stripped)):
        m = re.match(r'^(?:async )?function (\w+)|^\$\("([\w-]+)"\)\.(on\w+|addEventListener)|^(?:const|let) (\w+)\s*=', L[i])
        if m:
            ctx = m.group(1) or (m.group(2) and "#" + m.group(2) + "." + m.group(3)) or m.group(4)
        if ctx in ("STR_CORE", "STR_APP"):
            continue
        for cm in re.finditer(r"(?<![\w.$])t\(", s):
            # 1 つ目の引数（キー）を、括弧と文字列の入れ子を数えて切り出す（9.1）。Web のデイリーから写した
            # t(p.sol.includes("(")?"…":"…") のように、キーの式の中に呼び出しがあっても読む。
            # 渡す名前が次の行へ続く書き方（写した calLine() など。9.0）も読めるよう、後ろの数行をつなぐ
            full = s[cm.end():] + "".join(stripped[j + 1:j + 4])
            arg1, k, depth, inq = "", 0, 0, None
            while k < len(full):
                ch = full[k]
                if inq:
                    if ch == "\\":
                        arg1 += full[k:k + 2]
                        k += 2
                        continue
                    if ch == inq:
                        inq = None
                elif ch in "\"'`":
                    inq = ch
                elif ch in "([{":
                    depth += 1
                elif ch in ")]}":
                    if depth == 0:
                        break
                    depth -= 1
                elif ch == "," and depth == 0:
                    break
                arg1 += ch
                k += 1
            keys = KEY.findall(arg1)
            if keys:
                used.update(keys)
                # 渡している名前（{名前:値} の左側）を拾う。t("key") だけなら空。
                # 名前の入った変数で渡しているとき（写した shareTextOf() の v など）は、名前を数えない（None）
                names = set()
                rest = full[k:]
                if rest.startswith(","):
                    rest = rest[1:].lstrip()
                    if not rest.startswith("{"):
                        names = None
                if names is not None and rest.startswith("{"):
                    depth = 0
                    part = ""
                    for ch in rest[1:]:
                        if ch in "([{":
                            depth += 1
                        elif ch in ")]}":
                            if depth == 0:
                                break
                            depth -= 1
                        if ch == "," and depth == 0:
                            names.add(part.split(":")[0].strip())
                            part = ""
                        else:
                            part += ch
                    if part.strip():
                        names.add(part.split(":")[0].strip())
                for key in keys:
                    calls.append((key, None if names is None else sorted(names), i + 1))
            elif not s.startswith("function t("):
                nonlit.append(arg1.strip().split("(")[0])
        if JA.search(s) and ctx not in EXCLUDE_JS_CTX and EXCLUDE_JS_LINE not in s:
            left.append("JS %d (%s): %s" % (i + 1, ctx, s.strip()[:60]))
    return left, used, nonlit, calls


def run(ui):
    left, used, nonlit, calls = scan_source()
    ui.check("HTML と JS に、プレイヤー向けの日本語の直書きが残っていない", left, [])
    ui.check("キーを文字列で書かない t() は applyI18n の 1 か所だけ", nonlit, ALLOW_NONLITERAL)

    ui.open()
    core = set(ui.ev("Object.keys(STR_CORE.ja)"))
    app = set(ui.ev("Object.keys(STR_APP.ja)"))
    ui.check("辞書が空でない（共通の塊・本編だけの塊）", [len(core) > 0, len(app) > 0], [True, True])
    ui.check("共通の塊と本編の塊に同じキーが無い", sorted(core & app), [])
    ui.check("キーは「場所.中身」の形",
             sorted(k for k in core | app if not re.match(r"^[a-z]+\.[a-z0-9_]+$", k)), [])
    ui.check("使われているキーがすべて辞書にある", sorted(used - (core | app)), [])
    ui.check("辞書のすべてのキーがどこかで使われている", sorted((core | app) - used), [])
    ui.check("文が空のキーが無い・複数形の文は other を持つ", ui.ev(
        """(()=>{const bad=[];for(const d of [STR_CORE.ja,STR_APP.ja])for(const [k,v] of Object.entries(d)){
             if(typeof v==='string'){if(!v)bad.push(k)}
             else if(!v||typeof v.other!=='string'||!v.other)bad.push(k)}
           return bad})()"""), [])
    # 9.4: 画面の呼び名は「クラシック」（英語は Classic）。仕様書とコードの中の呼び名（course・本編）は変えない
    ui.check("日本語の辞書の文に「本編」が無い（画面の呼び名はクラシック。9.4）", ui.ev(
        """(()=>{const bad=[];for(const d of [STR_CORE.ja,STR_APP.ja])for(const [k,v] of Object.entries(d)){
             const s=typeof v==='string'?v:Object.values(v).join('');if(s.includes('本編'))bad.push(k)}
           return bad})()"""), [])
    # 11.56: 遊ぶ人に見える名前は Solve10（どの言語でも訳さず、この形）。前の名前 Make10 は辞書のどの文にも残さない
    ui.check("6 つの言語の辞書の文に前の名前 Make10 が無く、名前は Solve10 の形（共有の文・ライセンスの説明。11.56）", ui.ev(
        r"""(()=>{const bad=[],n={};for(const d of [STR_CORE,STR_APP])for(const lang of LANGS)for(const [k,v] of Object.entries(d[lang]||{})){
             for(const s of (typeof v==='string'?[v]:Object.values(v))){if(/Make10|MAKE10/.test(s))bad.push(lang+':'+k);
               if(s.includes('Solve10'))n[lang]=(n[lang]||0)+1}}
           return [bad,LANGS.map(l=>n[l]||0)]})()"""), [[], [7] * 6])
    # 10.9: 文の中で感嘆の ！ / ! を使わない（CLAUDE.md・BRAND.md）。階乗の !（4!・12!・( 3! )!・「! は階乗」）は記号なので別 ――
    # 文字（英字・かな・漢字）のすぐ後の ! を感嘆とみなす。数字・) ・! ・空白・行頭・タグの後の ! は記号。全角の ！ はいつも感嘆
    ui.check("6 つの言語の辞書の文に感嘆の ！ / ! と、スペイン語の ¡ が無い（階乗の ! は別。10.9・11.28）", ui.ev(
        r"""(()=>{const bad=[];for(const d of [STR_CORE,STR_APP])for(const lang of LANGS)for(const [k,v] of Object.entries(d[lang]||{})){
             for(const s of (typeof v==='string'?[v]:Object.values(v))){const x=s.replace(/<[^>]*>/g,' ');
               if(/[！¡]/.test(x)||/[A-Za-zÀ-ÖØ-öø-ÿŒœ぀-ヿ㐀-鿿]!/.test(x))bad.push(lang+':'+k+' '+s)}}
           return bad})()"""), [])
    ui.check("感嘆の ! の見分け: 字のすぐ後の ! は、アクセントの付いた字（é!）も拾う（見分けの式の確かめ）", ui.ev(
        r"""['Résolu!','¡Bien','Fertig!','3! = 6','Was ist !?','12!</b>'].map(s=>/[！¡]/.test(s)||/[A-Za-zÀ-ÖØ-öø-ÿŒœ぀-ヿ㐀-鿿]!/.test(s))"""),
        [True, True, True, False, False, False])
    ui.check("感嘆の ! の見分けが、階乗の ! を拾わない（式・記号の名前の文が辞書にあり、確かめに掛からない）", ui.ev(
        r"""[STR_CORE,STR_APP].flatMap(d=>['ja','en'].flatMap(l=>Object.values(d[l]).flatMap(v=>typeof v==='string'?[v]:Object.values(v))))
             .filter(s=>s.includes('!')).length>0"""), True)
    ui.check("_html で終わるキーだけがタグを含む", ui.ev(
        """(()=>{const bad=[];for(const d of [STR_CORE.ja,STR_APP.ja])for(const [k,v] of Object.entries(d)){
             const s=typeof v==='string'?v:Object.values(v).join('');
             if(/<[a-z]/.test(s)!==/_html$/.test(k))bad.push(k)}
           return bad})()"""), [])

    # ── 英語（7.7）: 日本語と同じキーを全部持ち、印と複数形の形が揃っている
    ui.check("英語: 辞書のすべてのキーに英語がある（共通の塊・本編だけの塊。余分なキーも無い）", ui.ev(
        """[STR_CORE,STR_APP].map(d=>[Object.keys(d.ja).filter(k=>!(k in d.en)),
             Object.keys(d.en).filter(k=>!(k in d.ja))])"""), [[[], []], [[], []]])
    # 英語の文を空にしてよいキー（8.9）。Web のデイリーと同じキー・同じ文で持つもの
    ui.check("英語: 空にしてよいキーは、one と other がどちらも空", ui.ev(
        "[%s].map(k=>JSON.stringify(STR_APP.en[k]))" % ",".join(json.dumps(k) for k in EN_EMPTY_OK)),
        ['{"one":"","other":""}'] * len(EN_EMPTY_OK))
    ui.check("英語: 文が空のキーが無い・複数形のキーは日本語と同じで、one と other を持つ", [k for k in ui.ev(
        """(()=>{const bad=[];for(const d of [STR_CORE,STR_APP])for(const [k,v] of Object.entries(d.en)){
             const j=d.ja[k];
             if(typeof j==='object'){if(!v||typeof v!=='object'||typeof v.one!=='string'||!v.one
                 ||typeof v.other!=='string'||!v.other||Object.keys(v).sort().join()!=='one,other')bad.push(k)}
             else if(typeof v!=='string'||!v)bad.push(k)}
           return bad})()""") if k not in EN_EMPTY_OK], [])
    ui.check("英語: 置き換えの印が日本語と同じ（複数形は one と other のどちらも）", ui.ev(
        """(()=>{const m=s=>[...new Set((s.match(/\{(\w+)\}/g)||[]))].sort().join(),bad=[];
           for(const d of [STR_CORE,STR_APP])for(const [k,j] of Object.entries(d.ja)){const e=d.en[k];if(e===undefined)continue;
             const want=m(typeof j==='string'?j:Object.values(j).join(' '));
             for(const s of (typeof e==='string'?[e]:Object.values(e)))if(m(s)!==want)bad.push(k+': '+want+' / '+m(s))}
           return bad})()"""), [])
    ui.check("英語: _html で終わるキーだけがタグを含む", ui.ev(
        """(()=>{const bad=[];for(const d of [STR_CORE.en,STR_APP.en])for(const [k,v] of Object.entries(d)){
             const s=typeof v==='string'?v:Object.values(v).join('');
             if(/<[a-z]/.test(s)!==/_html$/.test(k))bad.push(k)}
           return bad})()"""), [])
    ui.check("英語: 文に全角の空白が無い（区切りは「 · 」。7.7）", ui.ev(
        """(()=>{const bad=[];for(const d of [STR_CORE.en,STR_APP.en])for(const [k,v] of Object.entries(d)){
             const s=typeof v==='string'?v:Object.values(v).join('');if(s.includes('\u3000'))bad.push(k)}
           return bad})()"""), [])
    ui.check("言語の名前は、どの言語でもその言語自身の言葉。項目名もどれも「言語 / Language」（11.27・11.28）", ui.ev(
        "['settings.lang_ja','settings.lang_en','settings.lang_es','settings.lang_pt_br','settings.lang_de','settings.lang_fr','settings.lang']"
        ".map(k=>[...new Set(LANGS.map(l=>STR_APP[l][k]))])"),
        [["日本語"], ["English"], ["Español"], ["Português (Brasil)"], ["Deutsch"], ["Français"], ["言語 / Language"]])
    # ── 4 つの言語（11.28）: 英語と同じ決まり（キーが全部ある・印と複数形の形・タグ・全角の空白なし・日本語の字なし）
    for lg in ("es", "pt-BR", "de", "fr"):
        ui.check("%s: 辞書のすべてのキーがある（共通の塊・本編だけの塊。余分なキーも無い）" % lg, ui.ev(
            """[STR_CORE,STR_APP].map(d=>[Object.keys(d.ja).filter(k=>!(k in d[%s])),
                 Object.keys(d[%s]).filter(k=>!(k in d.ja))])""" % (json.dumps(lg), json.dumps(lg))), [[[], []], [[], []]])
        ui.check("%s: 文が空のキーが無い・複数形のキーは one と other を持つ（空にしてよいキーは英語と同じものと、統計の問の単位）" % lg, [k for k in ui.ev(
            """(()=>{const bad=[];for(const d of [STR_CORE,STR_APP])for(const [k,v] of Object.entries(d[%s])){
                 const j=d.ja[k];
                 if(typeof j==='object'){if(!v||typeof v!=='object'||typeof v.one!=='string'||!v.one
                     ||typeof v.other!=='string'||!v.other||Object.keys(v).sort().join()!=='one,other')bad.push(k)}
                 else if(typeof v!=='string'||!v)bad.push(k)}
               return bad})()""" % json.dumps(lg)) if k not in EN_EMPTY_OK and k != "unit.puzzle"], [])
        ui.check("%s: 置き換えの印が日本語と同じ" % lg, ui.ev(
            """(()=>{const m=s=>[...new Set((s.match(/\{(\w+)\}/g)||[]))].sort().join(),bad=[];
               for(const d of [STR_CORE,STR_APP])for(const [k,j] of Object.entries(d.ja)){const e=d[%s][k];if(e===undefined)continue;
                 const want=m(typeof j==='string'?j:Object.values(j).join(' '));
                 for(const s of (typeof e==='string'?[e]:Object.values(e)))if(m(s)!==want)bad.push(k)}
               return bad})()""" % json.dumps(lg)), [])
        ui.check("%s: _html で終わるキーだけがタグを含む・全角の空白が無い・日本語の字が無い（言語の行と言語の名前は別）" % lg, ui.ev(
            """(()=>{const bad=[];for(const d of [STR_CORE,STR_APP])for(const [k,v] of Object.entries(d[%s])){
                 const s=typeof v==='string'?v:Object.values(v).join('');
                 if(/<[a-z]/.test(s)!==/_html$/.test(k)||s.includes('\u3000')
                    ||(!/^settings\.lang(_ja)?$/.test(k)&&/[぀-ヿ㐀-鿿]/.test(s)))bad.push(k)}
               return bad})()""" % json.dumps(lg)), [])
        ui.check("%s: 式と記号の書き方は英語と同じ（<code> の中身が同じ）" % lg, ui.ev(
            """(()=>{const c=s=>(s.match(/<code>[^<]*<\/code>/g)||[]).join('|'),bad=[];
               for(const d of [STR_CORE,STR_APP])for(const [k,j] of Object.entries(d.en)){
                 if(typeof j!=='string'||!d[%s][k])continue;if(c(j)!==c(d[%s][k]))bad.push(k)}
               return bad})()""" % (json.dumps(lg), json.dumps(lg))), [])


    # 置き換えの印 {名前} と、呼ぶ側が渡す名前が合っていること（1 つでも違えば印が文字のまま出る）
    marks = ui.ev("""(()=>{const o={};for(const [k,v] of Object.entries(STR)){
        const s=typeof v==='string'?v:Object.values(v).join(' ');
        o[k]=[...new Set((s.match(/\{(\w+)\}/g)||[]).map(x=>x.slice(1,-1)))].sort()}return o})()""")
    plural = set(ui.ev("Object.keys(STR).filter(k=>typeof STR[k]==='object')"))
    ui.check("複数形の文を引く所は、必ず n を渡している",
             ["%s（%d 行目）" % (k, ln) for k, names, ln in calls
              if names is not None and k in plural and "n" not in names], [])
    # 名前の入った変数で渡している所（names が None）は、ソースからは名前が分からないので数えない
    ui.check("置き換えの印の名前を数えない所は、Web のデイリーから写した shareTextOf() だけ",
             sorted({k for k, names, ln in calls if names is None}),
             ["daily.share_after", "daily.share_after_rank", "daily.share_before", "daily.share_giveup",
              "daily.share_giveup_rate"])
    ui.check("置き換えの印の名前が、呼ぶ側の渡す名前と合っている",
             ["%s（%d 行目）: 辞書 %s / 呼ぶ側 %s" % (k, ln, marks.get(k), names)
              for k, names, ln in calls if names is not None
              # 複数形の文は、選ぶためだけに n を渡してよい（文に {n} が無くても）
              if k in marks and marks[k] != [x for x in names if not (x == "n" and k in plural and "n" not in marks[k])]], [])

    # ── t() の動き
    ui.check("置き換えの印 {名前} が入る", ui.ev('t("read.banned",{op:"×"})'), "× は使えません")
    ui.check("複数形の文は n で選ぶ（日本語は 1 通り）",
             ui.ev('[t("home.total",{n:1}),t("home.total",{n:2}),t("unit.puzzle",{n:1})]'),
             ["累計 1 問", "累計 2 問", "問"])
    ui.check("辞書に無いキーはキーそのものが返る", ui.ev('t("no.such_key")'), "no.such_key")

    # ── 画面を巡っても、無いキーの警告や {名前} の残りが出ない
    ui.ev("""window.__WARN=[];(function(){const o=console.warn;
      console.warn=function(){__WARN.push([].join.call(arguments,' '));o.apply(console,arguments)}})();
      window.__LEFT=[];window.__look=function(w){
        const tx=document.body.innerText+' '+[...document.querySelectorAll('[title],[aria-label],[placeholder]')]
          .map(e=>(e.title||'')+' '+(e.getAttribute('aria-label')||'')+' '+(e.placeholder||'')).join(' ');
        const m=(tx.match(/\\{[a-z]+\\}/g)||[]).concat(Object.keys(STR).filter(k=>tx.includes(k)));
        if(m.length)__LEFT.push(w+': '+m.join(','))};1""")
    ui.check("流し込む印（data-i18n…）を持つ要素はすべて中身が入っている", ui.ev(
        """[...document.querySelectorAll('[data-i18n],[data-i18n-html],[data-i18n-label],[data-i18n-ph],[data-i18n-pre]')]
           .filter(e=>!((e.textContent||'').trim()||e.title||e.placeholder)).map(e=>e.id||e.tagName)"""), [])
    ui.ev('__look("home")')
    ui.click("gear"); ui.ev('__look("settings")')
    ui.click("go-help"); ui.ev('__look("help")')
    ui.ev('go("stats");__look("stats")')
    ui.ev('go("home")')
    ui.click("m-course"); ui.ev('__look("play")')
    for i in range(3):
        ui.click("hint"); ui.ev('__look("hint%d")' % (i + 1))
    ui.solve(); ui.ev('__look("win")')
    ui.ev('go("stats");__look("stats2")')
    ui.check("画面を巡っても、置き換えの印やキーが文字のまま出ない", ui.ev("__LEFT"), [])
    ui.check("画面を巡っても、辞書に無いキーを引いた警告が出ない", ui.ev("__WARN"), [])
    # 11.19: 設定の 2 行を Web のデイリーの文（daily.set_easy・daily.set_tap）にそろえ、括弧の注意を短くして下の文（read.paren_extra）を消した
    ui.check("11.19 の文: 設定「途中の値を表示」「タップで配置」（Web と同じ）・括弧の注意「括弧が不対応」（英語は今のまま）・read.paren_extra は辞書に無い",
             ui.ev("[STR_APP.ja['settings.easy'],STR_APP.ja['settings.tap'],STR_APP.en['settings.easy'],STR_APP.en['settings.tap'],"
                   "STR_CORE.ja['read.paren_mismatch'],STR_CORE.en['read.paren_mismatch'],'read.paren_extra' in STR_CORE.ja||'read.paren_extra' in STR_CORE.en]"),
             ["途中の値を表示", "タップで配置", "Show intermediate values", "Tap to place", "括弧が不対応", "Parentheses don't match", False])
    ui.ev("go('settings')")
    ui.check("11.19 の文: 設定の画面の行も同じ文", ui.ev("[$('t-easy').textContent,$('t-tap').textContent]"), ["途中の値を表示", "タップで配置"])
    ui.check_no_errors()
