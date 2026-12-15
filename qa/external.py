# -*- coding: utf-8 -*-
"""外とのやり取り（最終テスト 6）。

A. 集計（/r）の返事: 返事が来ない（中断の合図だけで終わる）・JSON でない・HTML の入った値・数の形が違う・遅い
B. 移す（/x・/x/take）の返事: 中身に HTML・先の日・1 万日・__proto__・設定の型違い・コードの形が違う
C. URL の値: ?date= ?lang= ?agg= ?try= #move= にでたらめな値（長い・HTML・記号・ずっと先の日付）
D. 共有コードの入れ物（本編 #codein）・移すコードの入れ物（Web #mv-in）に HTML や長い文字を入れて押す
どれも JS エラー・入れた HTML が要素として出ること（__XSS が数えられる）を見る。サーバーへは送らない（fetch を差し替える）

    python qa/external.py
"""
import json
import sys
import time

from common import browser, safe_output, Report
from storage_fuzz import Page, DKEY

XSS = "<img src=x onerror=\"window.__XSS=(window.__XSS||0)+1\">"
MOCK = r"""window.__XSS=0;window.__REQ=[];
window.fetch=function(u,o){u=String(u);__REQ.push(u);const R=window.__REPLY&&window.__REPLY(u,o);
  if(R==='hang')return new Promise((res,rej)=>{const s=o&&o.signal;if(s)s.addEventListener('abort',()=>rej(new DOMException('aborted','AbortError')))});
  if(!R)return Promise.reject(new TypeError('offline (qa)'));
  return Promise.resolve({ok:R.status===200,status:R.status,json:async()=>{if(typeof R.body==='string')return JSON.parse(R.body);return JSON.parse(JSON.stringify(R.body))}})};
"""


def solved_store(no, sol):
    return json.dumps({"v": 1, "days": {str(no): {"r": "s", "t": 40, "h": 0, "sh": 0, "e": sol}}, "cur": None})


def part_a(rep, chrome, durl):
    d = Page(chrome, durl)
    d.open(None, None, extra=MOCK, query="")
    no, sol = d.ev("[DAILY_NO,PUZZLE&&PUZZLE.sol]")
    replies = {
        "JSON でない 200": {"status": 200, "body": "<html>oops"},
        "HTML の入った値": {"status": 200, "body": {"n": no, "s": XSS, "g": 1, "s0": 1, "b": [XSS, 1, 1, 1, 1]}},
        "数が文字": {"status": 200, "body": {"n": no, "s": "100", "g": "5", "s0": "1", "b": ["1", "1", "1", "1", "1"]}},
        "負・小数・巨大": {"status": 200, "body": {"n": no, "s": -1, "g": 1.5, "s0": 1e30, "b": [1, 1, 1, 1, 1]}},
        "s0 が s より大きい": {"status": 200, "body": {"n": no, "s": 40, "g": 0, "s0": 400, "b": [10, 10, 10, 10, 0]}},
        "帯の和が s と違う": {"status": 200, "body": {"n": no, "s": 40, "g": 0, "s0": 4, "b": [400, 0, 0, 0, 0]}},
        "b の長さが違う": {"status": 200, "body": {"n": no, "s": 40, "g": 0, "s0": 4, "b": [1, 2]}},
        "別の日の番号": {"status": 200, "body": {"n": no + 1, "s": 40, "g": 0, "s0": 4, "b": [8, 8, 8, 8, 8]}},
        "500": {"status": 500, "body": {"e": "x"}}, "429": {"status": 429, "body": "x"},
        "400 range": {"status": 400, "body": {"e": "range"}}, "400 JSON でない": {"status": 400, "body": "<x"},
        "返事が来ない": "hang", "通信できない": None,
    }
    notes, bad = [], []
    for label, rp in replies.items():
        d.open(None, None, extra=MOCK + "window.__REPLY=()=>(%s);" % json.dumps(rp), query="")
        d.ev("__p(PUZZLE.sol)")
        time.sleep(5.0 if rp == "hang" else 1.5)
        r = d.ev("[document.getElementById('aggbox').className,document.getElementById('aggbox').innerText.replace(/\\s+/g,' ').slice(0,120),"
                 "(JSON.parse(localStorage.getItem(%s))||{days:{}}).days[DAILY_NO],window.__XSS,__REQ.length]" % json.dumps(DKEY))
        e = d.errs()
        if e or r[3]:
            bad.append((label, r, e[:2]))
        if label in ("s0 が s より大きい", "帯の和が s と違う") and "hide" not in r[0]:
            notes.append((label, r[1]))
    if bad:
        rep.bug("B", "集計の返事がおかしいと JS エラーか、HTML が要素として出る", bad[:4])
    else:
        rep.ok("集計（/r）の返事 %d 通り（JSON でない・HTML・数の型違い・500・429・400・来ない（4 秒で打ち切り）・通信できない）で、JS エラー無し・HTML は出ない" % len(replies), len(replies))
    if notes:
        rep.bug("C", "集計の返事の数どうしが合わない（ヒントなしが解いた人より多い・帯の和が解いた人数と違う）ときも、そのまま出す（「ヒントなし」が 100% を超えるなど）。aggOk() は数ごとの形だけを見る",
                notes)


def part_b(rep, chrome, durl):
    d = Page(chrome, durl)
    base = "?date=%s&try=1"
    d.open(None, None, extra=MOCK, query="")
    today = d.ev("DAILY_NO")
    date = d.ev("(()=>{const n=new Date();return n.getFullYear()+'-'+String(n.getMonth()+1).padStart(2,'0')+'-'+String(n.getDate()).padStart(2,'0')})()")
    q = base % date
    many = {str(k): {"r": "s", "t": 30, "h": 0, "sh": 0, "e": XSS} for k in range(1, 10001)}
    takes = {
        "HTML の入った式": {"status": 200, "body": {"d": {"v": 1, "days": {"1": {"r": "s", "t": 30, "h": 0, "sh": 0, "e": XSS}}, "set": {"lang": XSS}}}},
        "先の日": {"status": 200, "body": {"d": {"v": 1, "days": {str(today + 5): {"r": "s", "t": 30, "h": 0, "sh": 0}}}}},
        "1 万日": {"status": 200, "body": {"d": {"v": 1, "days": many}}},
        "__proto__": {"status": 200, "body": '{"d":{"v":1,"days":{"__proto__":{"r":"s","t":1,"h":0,"sh":0},"constructor":{"r":"g","h":0}},"set":{"__proto__":{"dark":1}}}}'},
        "d が配列": {"status": 200, "body": {"d": [1, 2]}}, "d が null": {"status": 200, "body": {"d": None}},
        "設定の型違い": {"status": 200, "body": {"d": {"v": 1, "days": {}, "set": {"easy": "x", "tap": [1], "dark": {}, "sfx": "0", "fx": None, "lang": 9}}}},
        "404": {"status": 404, "body": {"e": "code"}}, "来ない": "hang",
    }
    bad = []
    for label, rp in takes.items():
        d.open(None, None, extra=MOCK + "window.__REPLY=(u)=>u.endsWith('/take')?(%s):null;" % json.dumps(rp), query=q)
        d.ev("moveOpen('ABCDEF')")
        time.sleep(0.2)
        d.ev("moveTake()")
        time.sleep(5.0 if rp == "hang" else 1.0)
        r = d.ev("[document.getElementById('mv-rmsg').textContent,Object.keys(DATA.days).length,Object.keys(DATA.days).filter(k=>+k>DAILY_NO).length,"
                 "window.__XSS,JSON.stringify(DATA.set),({}).r===undefined]")
        e = d.errs()
        if e or r[3] or r[2] or not r[5]:
            bad.append((label, r, e[:2]))
    issues = {"コードに HTML": {"status": 200, "body": {"c": XSS, "s": 600}}, "コードが短い": {"status": 200, "body": {"c": "ABC", "s": 600}},
              "s が負": {"status": 200, "body": {"c": "ABCDEF", "s": -5}}, "s が巨大": {"status": 200, "body": {"c": "ABCDEF", "s": 1e300}},
              "429": {"status": 429, "body": {}}, "来ない": "hang"}
    for label, rp in issues.items():
        d.open(None, None, extra=MOCK + "window.__REPLY=(u)=>u.endsWith('/x')?(%s):null;" % json.dumps(rp), query=q)
        d.ev("moveOpen()")
        time.sleep(0.2)
        d.ev("moveIssue()")
        time.sleep(5.0 if rp == "hang" else 1.0)
        r = d.ev("[document.getElementById('mv-smsg').textContent,document.getElementById('mv-code').textContent,document.getElementById('mv-left').textContent,window.__XSS]")
        e = d.errs()
        if e or r[3]:
            bad.append(("出す " + label, r, e[:2]))
        if label == "s が巨大":
            big = r
    if bad:
        rep.bug("B", "移すときの返事がおかしいと JS エラー・HTML が出る・先の日が入る", bad[:4])
    else:
        rep.ok("移す（/x/take %d 通り・/x %d 通り。HTML・先の日・1 万日・__proto__・型違い・404・429・来ない）で、JS エラー無し・HTML は出ない・先の日は入らない"
               % (len(takes), len(issues)), len(takes) + len(issues))
    if "NaN" in str(big) or "Infinity" in str(big):
        rep.bug("C", "移すコードの有効時間 s が巨大な返事だと、残り時間の表示が %s になる" % big[2])


def part_c(rep, chrome, murl, durl):
    vals = ["", "x", XSS, "%00", "1" * 5000, "2026-02-30", "9999-12-31", "0000-01-01", "2026-1-1", "2026-12-06T00:00", "-1", "NaN",
            "ja&lang=en", "EN", "en-US", "zz", "__proto__", "constructor", "demo", "pending", "1", "true"]
    bad = []
    n = 0
    d = Page(chrome, durl)
    m = Page(chrome, murl)
    for v in vals:
        enc = v.replace("&", "%26").replace("#", "%23") if "lang=" not in v else v
        for q in ("?date=%s" % enc, "?lang=%s" % enc, "?date=2026-12-06&agg=%s" % enc, "?date=2026-12-06&try=%s" % enc, "?date=%s&try=1&agg=demo" % enc,
                  "#move=%s" % enc):
            n += 1
            d.open(None, None, extra=MOCK, query=q)
            r = d.ev("[document.title,window.__XSS,document.body.innerText.length]")
            e = d.errs()
            if e or r[1] or not r[2]:
                bad.append(("Web " + q[:60], r, e[:2]))
        n += 1
        m.open(None, None, extra=MOCK, query="?lang=%s" % enc)
        r = m.ev("[document.documentElement.lang,window.__XSS,document.getElementById('m-course').offsetParent!==null]")
        e = m.errs()
        if e or r[1] or not r[2]:
            bad.append(("本編 ?lang=" + v[:40], r, e[:2]))
        # 共有の URL の問題コード（11.53）。でたらめな値は黙ってホーム・URL から消える
        n += 1
        m.open(None, None, extra=MOCK, query="?c=%s" % enc)
        r = m.ev("[window.__XSS,SCR,/[?&]c=/.test(location.href),document.getElementById('m-course').offsetParent!==null]")
        e = m.errs()
        if e or r[0] or r[1] != "home" or r[2] or not r[3]:
            bad.append(("本編 ?c=" + v[:40], r, e[:2]))
    if bad:
        rep.bug("B", "URL のでたらめな値で JS エラー・HTML が出る・画面が空", bad[:5])
    else:
        rep.ok("URL のでたらめな値 %d 通り（?date= ?lang= ?agg= ?try= #move= と本編の ?c=（11.53。ホームのまま・URL から消える）に HTML・5000 字・無い日付・%%00 など）で、JS エラー無し・HTML は出ない・画面が出る" % n, n)


def part_d(rep, chrome, murl, durl):
    m = Page(chrome, murl)
    m.open(None, None, extra=MOCK)
    vals = [XSS, "<script>__XSS++</script>", "A" * 5000, "ＡＢＣＤＥ", "\u0000‮", "'\"`${1}", "javascript:alert(1)", "make10dev", "  abcde  "]
    bad = []
    for v in vals:
        m.ev("go('home');document.getElementById('codein').value=%s;document.getElementById('codego').click()" % json.dumps(v))
        time.sleep(0.2)
        r = m.ev("[window.__XSS,document.querySelectorAll('img[src=x]').length,typeof cur,document.getElementById('codein').placeholder]")
        e = m.errs()
        if e or r[0] or r[1]:
            bad.append(("本編 " + v[:30], r, e[:2]))
    dev = m.ev("G.dev")
    d = Page(chrome, durl)
    for v in vals:
        d.open(None, None, extra=MOCK + "window.__REPLY=()=>null;", query="?date=2026-12-06&try=1")
        d.ev("moveOpen();document.getElementById('mv-in').value=%s;moveTake()" % json.dumps(v))
        time.sleep(0.4)
        r = d.ev("[window.__XSS,document.querySelectorAll('img[src=x]').length,document.getElementById('mv-rmsg').textContent]")
        e = d.errs()
        if e or r[0] or r[1]:
            bad.append(("Web " + v[:30], r, e[:2]))
    if bad:
        rep.bug("S", "共有コード・移すコードの入れ物に HTML を入れると実行される・JS エラー", bad[:4])
    else:
        rep.ok("共有コードの入れ物（本編）と移すコードの入れ物（Web）に %d 通り（HTML・<script>・5000 字・全角・制御文字など）を入れて押しても、JS エラー無し・HTML は出ない" % len(vals), len(vals) * 2)
    # 11.49 から、開発者に入るのはハッシュの合うただ 1 つの合い言葉だけ。11.48 までの言葉（上の vals の中）では入らない
    if dev:
        rep.bug("A", "共有コードの入れ物に 11.48 までの合い言葉（make10dev）を入れると開発者モードになる（11.49 で消したはず）")
    else:
        rep.ok("共有コードの入れ物に 11.48 までの合い言葉を入れても、開発者モードにならない（11.49）", 1)


def run():
    safe_output()
    rep = Report("外とのやり取り")
    with browser(8829) as (chrome, murl, durl):
        chrome.on_new_document(r"""addEventListener('DOMContentLoaded',()=>{if(typeof PUZZLE==='undefined')return;window.__p=function(s){clearAll();let i=0;
          for(const ch of s.replace(/\s+/g,'')){if(/[0-9]/.test(ch)){i++}else if(ch==='('){put('lp',i);i++}
          else if(ch===')'){put('rp',i);i++}else if(ch==='!'){put('!',i);i++}else{put(ch,i);i++}}render()}});""")
        part_a(rep, chrome, durl)
        part_b(rep, chrome, durl)
        part_c(rep, chrome, murl, durl)
        part_d(rep, chrome, murl, durl)
    return rep.summary()


if __name__ == "__main__":
    sys.exit(run())
