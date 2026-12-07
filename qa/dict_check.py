# -*- coding: utf-8 -*-
"""辞書（最終テスト 7 の続き）。本編と Web のデイリーの辞書のキーを、ページの中で読んでいる所（t("…")・data-i18n…="…"・
キーの文字そのもの）があるかで数え、どこからも読まれていないキーを出す。`prefix.` + 変数 の形で組むキーは、その前置きで探す。
あわせて、日本語・英語のキーの過不足・感嘆の !・日本語の文の「本編」を、ページの辞書の値から（ケース i18n とは別の書き方で）見る。
11.28・D1.24 から 6 つの言語（ja・en・es・pt-BR・de・fr）: どの言語も日本語と同じキーを持つこと・感嘆の ! と ¡ が無いこと・本編と Web の同じキーの文が同じこと。

    python qa/dict_check.py
"""
import json
import re
import sys

from common import browser, safe_output, Report, aev
from storage_fuzz import Page

DUMP = r"""(()=>{const o={};for(const [n,v] of Object.entries({STR_CORE:typeof STR_CORE!=='undefined'?STR_CORE:null,STR_APP:typeof STR_APP!=='undefined'?STR_APP:null,STR_DAILY:typeof STR_DAILY!=='undefined'?STR_DAILY:null})){if(v)o[n]=v}return o})()"""


def keys_of(d):
    """{lang:{key:text}} を、言語ごとのキーの集合に（入れ子でも平らでも）"""
    out = {}
    for name, v in d.items():
        for lang, tbl in v.items():
            if isinstance(tbl, dict):
                out.setdefault(lang, {}).update(tbl)
    return out


def run():
    safe_output()
    rep = Report("辞書")
    with browser(8831) as (chrome, murl, durl):
        res = {}
        for label, url, path in (("本編", murl, "docs/index.html"), ("Web", durl, "docs/daily/index.html")):
            p = Page(chrome, url)
            p.open(None, None, query="?lang=ja" if label == "本編" else "")
            d = keys_of(p.ev(DUMP))
            src = open(path, encoding="utf-8").read()
            res[label] = (d, src)
            langs = sorted(d)
            ja = d.get("ja", {})
            en = d.get("en", {})
            miss_en = sorted(set(ja) - set(en))
            extra_en = sorted(set(en) - set(ja))
            if miss_en or extra_en:
                rep.bug("C", "%s: 日本語と英語の辞書のキーが合わない（英語に無い %d・日本語に無い %d）" % (label, len(miss_en), len(extra_en)), (miss_en[:8], extra_en[:8]))
            else:
                rep.ok("%s: 日本語と英語の辞書のキーが同じ（%d キー。言語 %s）" % (label, len(ja), langs), len(ja))
            want_langs = ["de", "en", "es", "fr", "ja", "pt-BR"]
            if langs != want_langs:
                rep.bug("C", "%s: 辞書の言語が 6 つでない" % label, langs)
            for lg in ("es", "pt-BR", "de", "fr"):
                o = d.get(lg, {})
                miss, extra = sorted(set(ja) - set(o)), sorted(set(o) - set(ja))
                if miss or extra:
                    rep.bug("C", "%s: 日本語と %s の辞書のキーが合わない（%s に無い %d・日本語に無い %d）" % (label, lg, lg, len(miss), len(extra)), (miss[:8], extra[:8]))
                else:
                    rep.ok("%s: 日本語と %s の辞書のキーが同じ（%d キー）" % (label, lg, len(ja)), len(ja))
            # 使われていないキー
            # 辞書の部分を除いたソース（辞書の行は "key":"…" の形）
            body = re.sub(r'^\s*"[A-Za-z0-9_.]+"\s*:\s*(".*?"|\{.*?\})\s*,?\s*$', "", src, flags=re.M)
            unused = []
            for k in sorted(ja):
                if ('"%s"' % k) in body or ("'%s'" % k) in body or ("`%s`" % k) in body:
                    continue
                # 前置き + 変数で組む形（t("help."+x) / t(`hint.${x}`)）
                parts = k.split(".")
                found = False
                for i in range(len(parts) - 1, 0, -1):
                    pre = ".".join(parts[:i]) + "."
                    last = parts[i]
                    if re.search(r'["\'`]%s["\'`]?\s*\+|\$\{' % re.escape(pre), body) and re.search(r'["\'`]%s' % re.escape(pre), body):
                        found = True
                        break
                    # キーの終わりだけが別の所にある（"st_"+名前 など）
                    m = re.match(r"([a-z]+_)", last)
                    if m and re.search(r'["\'`]%s%s["\'`]?\s*\+' % (re.escape(pre), re.escape(m.group(1))), body):
                        found = True
                        break
                if not found:
                    unused.append(k)
            if label == "Web":
                # Web の STR_CORE は本編から 1 文字も変えずに写した塊（DAILY-SPEC 18-3）。本編だけが読むキー（rule.*・tray.* など）は、
                # 本編のソースで読まれていればよい（11.28 で足した。11.26 までは、ここで 4 つが見つかったものとして出ていた）
                core = set(p.ev("Object.keys(STR_CORE.ja)"))
                msrc = res["本編"][1]
                unused = [k for k in unused if not (k in core and ('"%s"' % k) in re.sub(r'^\s*"[A-Za-z0-9_.]+"\s*:\s*(".*?"|\{.*?\})\s*,?\s*$', "", msrc, flags=re.M))]
            if unused:
                rep.bug("C", "%s: どこからも読まれていないように見える辞書のキー %d 個（ソースにキーの文字が無い。組み立てて読む形を見落としている可能性あり）" % (label, len(unused)), unused[:40])
            else:
                rep.ok("%s: 辞書のキーはどれもソースのどこかで読まれている" % label)
            vals = lambda v: list(v.values()) if isinstance(v, dict) else [v]      # noqa: E731
            bang = [(lg, k, v) for lg in sorted(d) for k, vv in d.get(lg, {}).items() for v in vals(vv) if isinstance(v, str)
                    and (re.search(r"[A-Za-zÀ-ÖØ-öø-ÿŒœ぀-ヿ一-鿿)」）]!(?![!0-9])", v.replace("</b>", "").replace("</code>", "")) or "！" in v or "¡" in v)
                    and not re.search(r"\d!|\)!|! ?は|! is|! means|<code>!|\"!\"|!</", v)]
            if bang:
                rep.bug("C", "%s: 辞書の文に感嘆の ! らしきもの" % label, bang[:6])
            else:
                rep.ok("%s: 辞書の文に感嘆の ! と ¡ が無い（6 つの言語。階乗の ! は除く）" % label)
            honpen = [(k, v) for k, v in ja.items() if isinstance(v, str) and "本編" in v]
            if honpen:
                rep.bug("C", "%s: 日本語の文に「本編」" % label, honpen[:5])
            else:
                rep.ok("%s: 日本語の文に「本編」が無い" % label)
        # 本編と Web で同じキーの文が違う（STR_CORE は同じはず）
        (dm, _), (dw, _) = res["本編"], res["Web"]
        diff = [(lg, k) for lg in ("ja", "en", "es", "pt-BR", "de", "fr") for k in set(dm.get(lg, {})) & set(dw.get(lg, {})) if dm[lg][k] != dw[lg][k]]
        if diff:
            rep.bug("C", "本編と Web で、同じキーの文が違う（%d）" % len(diff), sorted(diff)[:10])
        else:
            rep.ok("本編と Web に両方あるキーは、文が同じ（%d キー）" % len(set(dm.get("ja", {})) & set(dw.get("ja", {}))))
    return rep.summary()


if __name__ == "__main__":
    sys.exit(run())
