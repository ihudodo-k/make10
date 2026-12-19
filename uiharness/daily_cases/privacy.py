# -*- coding: utf-8 -*-
"""プライバシーポリシー（D0.6。DAILY-SPEC 17-6）。

- デイリーの遊び方のいちばん下に、プライバシーポリシーへのリンクがあること（両方の言語）
- リンクの先（docs/privacy/index.html）が開けて、日本語と英語の両方・書く内容・問い合わせ先がそろっていること
- スクリプトを持たないこと・3 画面で横にはみ出さないこと
"""
import re
import time

from uiharness import daily_ui as dui

NAME = "プライバシーポリシー"

MAIL = "make10alfa@gmail.com"
READY = "complete|undefined"


def run(ui):
    start, rows = dui.page_data()

    # ══ 遊び方のいちばん下のリンク ══
    for lang, text in (("ja", "プライバシーポリシー"), ("en", "Privacy Policy")):
        ui.open(date=start.isoformat(), lang=lang)
        ui.ev("dhelp.click()")
        time.sleep(0.2)
        ui.check("%s: 遊び方のいちばん下に、プライバシーポリシーへのリンク" % lang,
                 ui.ev("(function(){dhelpbody.scrollTop=1e6;const a=document.getElementById('dprivacy');const r=a.getBoundingClientRect(),"
                       "b=dhelpbody.getBoundingClientRect(),ps=[...dhelpbody.querySelectorAll('p:not(.hlink)')];"
                       "return [a.textContent,new URL(a.href).pathname,a.target,a.rel,"
                       "r.top>=ps[ps.length-1].getBoundingClientRect().bottom,r.bottom<=b.bottom+0.5&&r.right<=b.right,"
                       "dhelpbody.scrollHeight<=dhelpbody.clientHeight+1||innerWidth<=360]})()"),      # 幅 360 では、カードの中が動く（360×640 は D0.26・360×690 は D0.27 から）
                 [text, "/privacy/", "_blank", "noopener", True, True, True])
    ui.check("リンクは副次色の小さい字で、下線がある",
             ui.ev("(function(){const s=getComputedStyle(dprivacy);"
                   "return [s.color,s.fontSize,s.textDecorationLine]})()"),
             ["rgb(154, 156, 161)", "12px", "underline"])
    href = ui.ev("dprivacy.href")
    ui.check_no_errors("遊び方を開いて JS エラー 0")

    # ══ リンクの先のページ ══
    ui.c.goto(href, ready=READY)
    src = dui.read(dui.DOCS + "/privacy/index.html")
    ui.check("リンクの先が開ける（題に「プライバシーポリシー」と Privacy Policy と Solve10）",
             ui.ev("document.title"), "プライバシーポリシー / Privacy Policy — Solve10")
    ui.check("日本語と英語の節が 1 ページに並ぶ（切り替えは持たない）",
             ui.ev("[...document.querySelectorAll('main section')].map(s=>[s.id,s.lang,s.querySelector('h1').textContent])"),
             [["ja", "ja", "プライバシーポリシー"], ["en", "en", "Privacy Policy"]])
    ui.check("どちらの節も、見出しが 10 個で同じ数",
             ui.ev("[...document.querySelectorAll('main section')].map(s=>s.querySelectorAll('h2').length)"), [10, 10])
    ui.check("どちらの節にも、問い合わせ先のアドレス（mailto のリンク）",
             ui.ev("[...document.querySelectorAll('main section')].map(s=>[...s.querySelectorAll('a[href^=\"mailto:\"]')]"
                   ".map(a=>a.getAttribute('href')+'|'+a.textContent).join(' '))"),
             ["mailto:%s|%s" % (MAIL, MAIL)] * 2)
    ja = ui.ev("document.getElementById('ja').textContent")
    en = ui.ev("document.getElementById('en').textContent")
    # 書く内容（17-6）。送る 4 つ・足した数だけを保存・見分ける番号を付けない・Cloudflare に IP・クッキーなし・端末の中の記録と消し方・
    # 別の端末へ移すとき（D0.37）
    need_ja = ["問題番号", "結果（解いた／ギブアップ）", "かかった時間（秒）", "使ったヒントの回数", "足し合わせた数だけ",
               "人や端末を見分ける番号も付けません", "Cloudflare", "IP アドレス", "クッキーは使いません",
               "localStorage", "サイトデータ", "期限を決めずに保存", "GitHub", "Google", "最終更新",
               # D0.37（別の端末へ移す。10-1）: 設定も端末に保存・移すときだけ預ける・10 分で受け取れなくなる（総点検の M3）・IP は回数を数えるだけ
               "設定（途中の値の表示・タップで配置・ダークモード・言語・効果音・正解の演出）", "別の端末へ移すとき", "10 分を過ぎると誰も受け取れなくなり", "サーバーの処理の中で消えます",
               # 点検の H2（WAF。17-3）: IP はデータ移行のときと結果を送るときに、Cloudflare の側で回数を数えるだけ
               "データ移行のときと、結果を送るとき", "IP アドレスを、Cloudflare の側で回数を数えるためにだけ使い、保存はしません",
               # アプリの広告（本編 11.59）: AdMob・広告 ID・同意と「プライバシーの選択」・Web には広告を出さない
               "アプリの広告（Google AdMob）", "広告 ID（Android の広告 ID", "Google の同意の画面", "「プライバシーの選択」",
               "Web 版（make10.app）とデイリーの Web ページには広告を出しません", "Google のサービスを使用するサイトやアプリから収集した情報の Google による使用"]
    need_en = ["Puzzle number", "Result (solved / gave up)", "Time taken (seconds)", "Number of hints used",
               "only running totals", "No identifier for you or your device", "Cloudflare", "IP address",
               "does not use cookies", "localStorage", "site data", "no set time limit", "GitHub", "Google", "Last updated",
               "your settings (intermediate values, tap to place, dark mode, language, sound effects, and solve animation)", "when you move to another device",
               "no one can receive them after 10 minutes", "deleted later during the server's processing",
               "When you transfer data and when you send a result", "used only to count requests on Cloudflare's side",
               "It is not stored.",
               "Ads in the app (Google AdMob)", "Advertising ID (the Android advertising ID", "Google's consent screen", "“Privacy choices”",
               "No ads are shown on the web version (make10.app) or on the Daily web page", "How Google uses information from sites or apps that use our services"]
    ui.check("日本語の節に、書く内容がそろっている", [w for w in need_ja if w not in ja], [])
    ui.check("英語の節に、書く内容がそろっている", [w for w in need_en if w not in en], [])
    # 期限を過ぎた預かりものは、次に誰かが預けたときか、そのコードで受け取ろうとしたときに消す（10-1）。
    # 「10 分で消える」とは書かない（公開前の総点検の M3）
    ui.check("預けたものを「10 分で消す」と書いていない（期限の後は受け取れなくなり、後で消す）",
             [w for w in ("10 分で消え", "10 分たった時点で消") if w in ja] +
             [w for w in ("deleted after 10 minutes", "or after 10 minutes") if w in en], [])
    ui.check("英語の節に、日本語の文字が無い",
             re.findall(r"[　-ヿ㐀-鿿＀-￯]", en)[:5], [])
    ui.check("ページはスクリプトを持たず、外から読むのはフォントだけ",
             [len(re.findall(r"<script", src)),
              sorted(set(re.findall(r'<(?!a\b)[^>]*?(?:src|href)="(https?://[^/"]+)', src)) - {"https://make10.app"})],
             [0, ["https://fonts.googleapis.com", "https://fonts.gstatic.com"]])
    ui.check("外へのリンク（読み込みではない <a>）は make10.app と、Google の広告の説明（policies.google.com。本編 11.59）だけ",
             sorted(set(re.findall(r'<a\b[^>]*?href="(https?://[^/"]+)', src))), ["https://make10.app", "https://policies.google.com"])
    # 画面の幅は、決めた値（ui.size）と比べる。innerWidth は、中身が広いと Chrome が合わせて広げてしまう
    ui.check("横にはみ出さない。文字は 12px 以上",
             ui.ev("(function(){const w=document.documentElement;const m=document.querySelector('main').getBoundingClientRect();"
                   "const small=[...document.querySelectorAll('main *')].filter(e=>e.children.length===0&&e.textContent.trim()"
                   "&&parseFloat(getComputedStyle(e).fontSize)<12).length;"
                   "const out=[...document.querySelectorAll('main *')].filter(e=>{const r=e.getBoundingClientRect();"
                   "return r.width>0&&(r.left<-0.5||r.right>__W__+0.5)}).length;"
                   "return [w.scrollWidth<=__W__+1&&out===0,m.left>=0&&m.right<=__W__+0.5,small]})()".replace("__W__", str(ui.size[0]))),
             [True, True, 0])
    ui.check("デイリーへ戻るリンクがある", ui.ev("new URL(document.querySelector('.brand a').href).pathname"), "/daily/")
