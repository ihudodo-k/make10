# -*- coding: utf-8 -*-
"""保存の壊れ方（最終テスト 3）。

本編の保存（make10.progress.v4）と、デイリーの保存（make10.daily.v1。本編の中と Web の両方が読む）を、
項目ごとに壊して（null・数・文字・配列・中身の型違い・途中で切れた JSON など）開き、
- JS エラーが出ないか・ホーム（Web はデイリーの盤）が出るか・遊べるか（解く・統計・設定・カレンダー）
- 壊していないほかの項目が、読んだ G と、その後に書かれた保存に残っているか（ほかの記録が消えないか）
を見る。localStorage が使えない（触ると例外）・容量が一杯（setItem が例外）のときも見る。

    python qa/storage_fuzz.py
"""
import json
import sys
import time

from common import browser, safe_output, Report, aev
from uiharness import ui as uilib

SAVE_KEY = "make10.progress.v4"
DKEY = "make10.daily.v1"

PRE = r"""window.__ERRS=[];window.__TOASTS=[];addEventListener('error',e=>__ERRS.push('error: '+(e.message||e)+' @'+(e.error&&e.error.stack||'').split(String.fromCharCode(10)).slice(1,4).join(' / ')));
addEventListener('unhandledrejection',e=>__ERRS.push('reject: '+e.reason));
(function(){const o=console.error;console.error=function(){__ERRS.push('console.error: '+[].join.call(arguments,' '));o.apply(console,arguments)}})();
window.fetch=function(){return Promise.reject(new TypeError('offline (qa)'))};
"""


def seed_js(main_raw, daily_raw, extra=""):
    """ページの最初に走らせる文。main_raw / daily_raw は保存にそのまま入れる文字列（None なら消す）。読み込みのたびに入れ直す"""
    s = PRE + "try{if(1){"
    for k, v in ((SAVE_KEY, main_raw), (DKEY, daily_raw)):
        if v is None:
            s += "localStorage.removeItem(%s);" % json.dumps(k)
        else:
            s += "localStorage.setItem(%s,%s);" % (json.dumps(k), json.dumps(v))
    s += "localStorage.removeItem(%s);" % json.dumps(SAVE_KEY + ".broken")    # 壊れた保存の退避（11.24）も、開くたびに消す
    s += "}}catch(e){}\n" + extra
    return s


class Page:
    def __init__(self, chrome, url):
        self.c = chrome
        self.url = url
        self.sid = None

    def open(self, main_raw=None, daily_raw=None, extra="", query="?lang=ja"):
        if self.sid:
            self.c.remove_on_new_document(self.sid)
        old = getattr(self.c, "_make10_seed", None)
        if old:
            self.c.remove_on_new_document(old)
            self.c._make10_seed = None
        self.sid = self.c.on_new_document(seed_js(main_raw, daily_raw, extra))
        self.c.goto(self.url + query, ready="complete|undefined" if "/daily/" in self.url else "complete|string")
        if "/daily/" not in self.url:
            self.c.ev(uilib.SOLVE)
        time.sleep(0.2)

    def ev(self, x):
        return aev(self.c, x)

    def errs(self):
        return self.c.ev("window.__ERRS||['__ERRS が無い（ページが壊れた）']")

    def stored(self, key):
        return self.c.ev("(()=>{try{return localStorage.getItem(%s)}catch(e){return 'EXC:'+e.name}})()" % json.dumps(key))


# 本編を遊ぶ: クラシックを 1 問解く・統計・設定・フリープレイ・本編の中のデイリー・ホーム。途中の例外も集める
PLAY_MAIN = r"""(async()=>{const out=[];const w=ms=>new Promise(r=>setTimeout(r,ms));
  const step=async(n,f)=>{try{await f()}catch(e){out.push(n+': '+e.message)}};
  await step('home',()=>go('home'));
  await step('course',()=>start('course'));await w(100);
  await step('solve',()=>__solve());await w(900);
  await step('next',()=>{const b=document.getElementById('wnext');if(b&&b.offsetParent)b.click()});await w(200);
  await step('stats',()=>go('stats'));await w(100);
  await step('settings',()=>go('settings'));await w(100);
  await step('free',()=>{go('home');start('free')});await w(100);
  await step('daily',()=>{go('home');document.getElementById('m-daily').click()});await w(200);
  await step('home2',()=>go('home'));await w(400);
  return out})()"""


def main_base(p):
    """よく遊んだ人の保存（壊す前の元）。コードはページの BLOB から取る"""
    p.open()
    codes = p.ev("({c:COURSE.slice(0,40).map(codeOf),h:CHAL.slice(0,6).map(codeOf),f:FREE.slice(0,5).map(codeOf)})")
    base = {"ci": 37, "cleared": 40, "tap": False, "fact": False, "vib": True, "sfx": True, "fx": True, "hconf": True, "easy": True,
            "theme": "ai", "stats": {"n": 41, "sec": 900, "band": {"1": 30, "2": 11}},
            "hist": [{"c": c, "s": 20 + i, "t": 1764900000000 + i} for i, c in enumerate(codes["c"][:12])],
            "seen": codes["c"] + codes["f"], "swap": {}, "chalDone": codes["h"][:3], "chalShown": codes["h"],
            "freeChal": [], "chalRem": 1, "hints": {codes["c"][0]: 2, codes["c"][1]: 3}, "hintStock": 77, "dRew": 1,
            "lang": "auto", "dev": False}
    return base, codes


# 壊し方（項目, 値）。値はそのまま JSON に入れる
BAD_VALUES = [None, 5, -3, "x", "", True, [], {}, [None], [5], ["x"], {"a": None}, {"a": 5}, [[1]], 1e300]
FIELDS = ["ci", "cleared", "stats", "hist", "seen", "swap", "chalDone", "chalShown", "freeChal", "chalRem", "hints",
          "hintStock", "dRew", "lang", "theme", "devVars", "devSecs", "tap", "vib", "sfx", "fx", "hconf", "easy", "dev"]
# 読んだ G で比べる項目（壊していない項目が残っているか）
KEEP = ["ci", "cleared", "seen", "chalDone", "chalShown", "chalRem", "hints", "hintStock", "dRew", "hist", "stats"]
SNAP = "JSON.stringify({ci:G.ci,cleared:G.cleared,seen:G.seen,chalDone:G.chalDone,chalShown:G.chalShown,chalRem:G.chalRem,hints:G.hints,hintStock:G.hintStock,dRew:G.dRew,hist:G.hist,stats:G.stats})"


PERSIST = ["hints", "hintStock", "chalDone", "chalShown", "chalRem", "dRew"]


def after_lost(p, want, f):
    """遊んだ後（クラシックを 1 問解いた）の保存に、壊していない項目が残っているか。解くと増える項目は「減っていない」を見る"""
    try:
        st = json.loads(p.stored(SAVE_KEY))
    except Exception:                                       # noqa: BLE001
        return ["保存が読めない"]
    out = [k for k in PERSIST if k != f and st.get(k) != want.get(k)]
    for k in ("ci", "cleared"):
        if k != f and not (isinstance(st.get(k), int) and st[k] >= want[k]):
            out.append(k)
    if f != "seen" and not set(want["seen"]) <= set(st.get("seen") or []):
        out.append("seen")
    if f != "hist" and len(st.get("hist") or []) < min(100, len(want["hist"])):
        out.append("hist")
    if f != "stats" and not ((st.get("stats") or {}).get("n", -1) >= want["stats"]["n"]):
        out.append("stats")
    return out


def run_main(rep, chrome, murl):
    p = Page(chrome, murl)
    base, codes = main_base(p)
    p.open(json.dumps(base))
    want = json.loads(p.ev(SNAP))
    if p.errs():
        rep.bug("S", "本編: 正しい保存で開いても JS エラー", p.errs()[:3])
    n = 0
    lost = {}
    crashes = {}
    for f in FIELDS:
        for v in BAD_VALUES:
            n += 1
            s = dict(base)
            s[f] = v
            p.open(json.dumps(s))
            got = json.loads(p.ev(SNAP) or "{}")
            miss = [k for k in KEEP if k != f and got.get(k) != want.get(k)]
            errs = p.errs()
            play = p.ev(PLAY_MAIN)
            errs2 = p.errs()
            time.sleep(0.3)
            miss += ["保存の後の " + k for k in after_lost(p, want, f)]
            if miss:
                lost.setdefault(f, []).append((json.dumps(v), miss))
            if errs or play or errs2:
                crashes.setdefault(f, []).append((json.dumps(v), (errs + play + errs2)[:2]))
    for f, l in lost.items():
        rep.bug("S", "本編: 保存の %s が壊れている（%s など）と、壊れていないほかの記録 %s が読まれず、次の保存で消える"
                % (f, ", ".join(x[0] for x in l[:4]), sorted({k for x in l for k in x[1]})), l[:3])
    for f, l in crashes.items():
        if f in lost:
            continue
        rep.bug("B", "本編: 保存の %s が壊れている（%s など）と、開いた後の操作で JS エラー" % (f, ", ".join(x[0] for x in l[:4])), l[:2])
    rep.ok("本編: 保存の %d 項目 × %d 通りの壊し方（%d 回開いた）。上の項目のほかは、固まらず・ほかの記録も残った"
           % (len(FIELDS), len(BAD_VALUES), n), n)
    # 保存全体が壊れている
    whole = {"途中で切れた JSON": json.dumps(base)[:200], "空の文字": "", "配列": "[]", "数": "5", "文字": '"abc"', "null": "null",
             "ci が文字": json.dumps(dict(base, ci="3")), "とても長い（2MB の seen）": json.dumps(dict(base, seen=base["seen"] * 6000)),
             "__proto__": json.dumps(base)[:-1] + ',"__proto__":{"ci":999,"hintStock":-5}}'}
    bad = []
    for label, raw in whole.items():
        p.open(raw)
        play = p.ev(PLAY_MAIN)
        e = p.errs()
        home = p.ev("!!document.getElementById('m-course')&&document.getElementById('m-course').offsetParent!==null")
        if e or play or not home:
            bad.append((label, (e + play)[:2], home))
    if bad:
        rep.bug("S", "本編: 保存全体が壊れていると、開けない・JS エラー", bad[:4])
    else:
        rep.ok("本編: 保存全体の壊れ方 %d 通り（途中で切れた JSON・配列・数・2MB など）で、開いて遊べる" % len(whole), len(whole))
    # 途中で切れた JSON: 読めなかった保存は、上書きする前に退避のキー（11.24）に元の文字のまま残るか
    raw = json.dumps(base)[:200]
    p.open(raw)
    p.ev(PLAY_MAIN)
    time.sleep(0.4)
    br = p.stored(SAVE_KEY + ".broken")
    if br != raw:
        rep.bug("S", "本編: 保存が途中で切れて読めないと、最初の保存で既定の G に上書きされ、元の文字がどこにも残らない",
                "退避のキー: %r" % (br[:60] if br else br))
    else:
        rep.ok("本編: 途中で切れた保存は、上書きの前に %s.broken へ元の文字のまま退避される" % SAVE_KEY)
    # 正しい保存では退避しない
    p.open(json.dumps(base))
    if p.stored(SAVE_KEY + ".broken") is not None:
        rep.bug("C", "本編: 正しい保存なのに退避のキーが書かれる")


# ── デイリーの保存 ──────────────────────────────────────────────
def daily_base(p, start_no):
    days = {str(n): {"r": "s" if n % 3 else "g", "t": 60 + n if n % 3 else None, "h": n % 3, "sh": n % 2, "e": None}
            for n in range(1, start_no)}
    for n in range(1, start_no):
        if days[str(n)]["r"] == "s":
            days[str(n)]["e"] = None
    return {"v": 1, "days": days, "cur": None, "set": {"easy": 0, "tap": 1, "dark": 1, "sfx": 1, "fx": 1, "lang": "auto"}}


def run_daily(rep, chrome, murl, durl):
    # 今日の番号（本物の時計）
    p = Page(chrome, durl)
    p.open(query="")
    today = p.ev("DAILY_NO")
    sols = p.ev("DAILY_DAYS.slice(0,%d).map(r=>r.sol)" % max(1, today))
    base = {"v": 1, "days": {}, "cur": None, "set": {"easy": 0, "tap": 1, "dark": 1, "sfx": 1, "fx": 1, "lang": "auto"}}
    for n in range(1, today):
        if n % 5 == 0:
            base["days"][str(n)] = {"r": "g", "t": None, "h": 2, "sh": 1}
        else:
            base["days"][str(n)] = {"r": "s", "t": 30 + n, "h": n % 3, "sh": 0, "e": sols[n - 1].replace(" ", "")}
    goods = sorted(base["days"])
    probes = [
        ("days が null", dict(base, days=None)), ("days が配列", dict(base, days=[1, 2])), ("days が文字", dict(base, days="x")),
        ("1 日だけ null", dict(base, days=dict(base["days"], **{"3": None}))),
        ("1 日だけ型違い", dict(base, days=dict(base["days"], **{"3": {"r": 5, "t": "x"}}))),
        ("番号が変（0・-1・abc・1e9）", dict(base, days=dict(base["days"], **{"0": {"r": "s", "t": 1}, "-1": {"r": "s", "t": 1},
                                                                        "abc": {"r": "s", "t": 1}, "1000000000": {"r": "s", "t": 1}}))),
        ("e に HTML", dict(base, days=dict(base["days"], **{"2": {"r": "s", "t": 5, "h": 0, "sh": 0, "e": "<img src=x onerror=__ERRS.push('XSS')>"}}))),
        ("t が巨大・負", dict(base, days=dict(base["days"], **{"2": {"r": "s", "t": 1e300, "h": 0, "sh": 0}, "4": {"r": "s", "t": -5, "h": 0, "sh": 0}}))),
        ("cur が壊れている", dict(base, cur={"no": "x", "start": "y"})), ("cur が今日・start が未来", dict(base, cur={"no": today, "start": 9e15, "h": 9, "sh": -1})),
        ("cur が今日・start が文字", dict(base, cur={"no": today, "start": "abc", "h": 1, "sh": 0})),
        ("set が null", dict(base, set=None)), ("set の型違い", dict(base, set={"easy": "x", "tap": [], "dark": {}, "sfx": "0", "fx": None, "lang": 5})),
        ("v が 2", dict(base, v=2)),
    ]
    raws = [(l, json.dumps(x)) for l, x in probes] + [("途中で切れた JSON", json.dumps(base)[:150]), ("配列", "[]"), ("空", ""),
                                                        ("__proto__ の日", json.dumps(base)[:-2] + '},"__proto__":{"days":{"1":{"r":"g"}}}}')]
    bad, lost = [], []
    # Web
    for label, raw in raws:
        p.open(None, raw, query="")
        r = p.ev("(async()=>{const o=[];const w=ms=>new Promise(r=>setTimeout(r,ms));"
                 "try{document.getElementById('dcal')&&typeof openCal==='function'&&openCal()}catch(e){o.push('cal '+e.message)}"
                 "try{typeof drawStreak==='function'&&drawStreak()}catch(e){o.push('streak '+e.message)}"
                 "await w(200);return o})()")
        e = p.errs()
        keep = p.ev("Object.keys(DATA.days)")
        miss = [k for k in goods if k not in keep and not (label.startswith("1 日だけ") and k == "3")
                and not (label in ("e に HTML", "t が巨大・負") and k in ("2", "4"))]
        if e or r:
            bad.append(("Web " + label, (e + r)[:2]))
        if miss and label not in ("days が null", "days が配列", "days が文字", "途中で切れた JSON", "配列", "空"):
            lost.append(("Web " + label, miss[:5]))
        if "XSS" in str(e):
            rep.bug("S", "Web のデイリー: 保存の式 e に入れた HTML が実行される（XSS）", label)
    # 本編の中のデイリー
    m = Page(chrome, murl)
    for label, raw in raws:
        m.open(None, raw)
        r = m.ev("(async()=>{const o=[];const w=ms=>new Promise(r=>setTimeout(r,ms));"
                 "try{go('home');document.getElementById('m-daily').click()}catch(e){o.push('daily '+e.message)}await w(300);"
                 "try{go('home')}catch(e){o.push('home '+e.message)}await w(100);return o})()")
        e = m.errs()
        if e or r:
            bad.append(("本編 " + label, (e + r)[:2]))
    if bad:
        rep.bug("B", "デイリーの保存が壊れていると JS エラー（%d 通り）" % len(bad), bad[:5])
    if lost:
        rep.bug("S", "デイリーの保存の一部が壊れていると、壊れていない日の記録まで読まれない", lost[:4])
    if not bad and not lost:
        rep.ok("デイリーの保存の壊れ方 %d 通り × 2（Web・本編の中）で、JS エラー無し・壊れていない日は残る" % len(raws), len(raws) * 2)
    return today


# ── localStorage が使えない・一杯 ──────────────────────────────
DENY = r"""try{Object.defineProperty(window,'localStorage',{configurable:true,get(){throw new DOMException('denied','SecurityError')}})}catch(e){__ERRS.push('qa: 差し替えに失敗 '+e.message)}"""
FULL = r"""(function(){const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(String(k).startsWith('make10'))throw new DOMException('full','QuotaExceededError');return o.apply(this,arguments)}})();"""


def run_unavailable(rep, chrome, murl, durl):
    p = Page(chrome, murl)
    d = Page(chrome, durl)
    for label, extra in (("触ると例外（SecurityError）", DENY), ("容量が一杯（QuotaExceededError）", FULL)):
        d.open(None, None, extra="", query="")      # 前の差し替えを外す
        p.open(None, None, extra=extra)
        play = p.ev(PLAY_MAIN)
        reset = p.ev("(async()=>{try{document.getElementById('dv-progreset').click();document.getElementById('dv-progreset').click();"
                     "await new Promise(r=>setTimeout(r,300));return [G.ci,G.cleared]}catch(e){return 'EXC '+e.message}})()")
        e = p.errs()
        if play or e:
            rep.bug("B", "本編: localStorage が%sとき、遊ぶ途中で JS エラー" % label, (e + play)[:3])
        else:
            rep.ok("本編: localStorage が%sときも、解く・統計・設定・デイリーが JS エラー無しで動く" % label)
        if isinstance(reset, str):
            rep.bug("B", "本編: localStorage が%sとき、開発者パネルの「進捗をリセット」（11.50 から。それまでは設定の行）を 2 回押すと例外で止まり、リセットされない" % label, reset)
        p.open(None, None, extra="")
        d.open(None, None, extra=extra, query="")
        r = d.ev("(async()=>{const o=[];try{__place(PUZZLE.sol)}catch(e){o.push('solve '+e.message)}"
                 "await new Promise(r=>setTimeout(r,1500));"
                 "try{document.getElementById('dset').click();document.getElementById('t-dark').click()}catch(e){o.push('set '+e.message)}"
                 "return o.concat([document.getElementById('play').classList.contains('done')?'':'結果の画面にならない'].filter(Boolean))})()"
                 .replace("__place(PUZZLE.sol)", "window.__p(PUZZLE.sol)"))
        e = d.errs()
        if r or e:
            rep.bug("B", "Web のデイリー: localStorage が%sとき、解く・設定で JS エラーか結果の画面にならない" % label, (e + r)[:3])
        else:
            rep.ok("Web のデイリー: localStorage が%sときも、解いて結果の画面になり、設定も JS エラー無し" % label)


def run():
    safe_output()
    rep = Report("保存")
    with browser(8823) as (chrome, murl, durl):
        # Web のページにも __p（答えを置く）を入れる
        chrome.on_new_document(r"""addEventListener('DOMContentLoaded',()=>{window.__p=function(s){clearAll();let i=0;
          for(const ch of s.replace(/\s+/g,'')){if(/[0-9]/.test(ch)){i++}else if(ch==='('){put('lp',i);i++}
          else if(ch===')'){put('rp',i);i++}else if(ch==='!'){put('!',i);i++}else{put(ch,i);i++}}render()}});""")
        if "--skip-main" not in sys.argv:
            run_main(rep, chrome, murl)
        if "--only-unavail" not in sys.argv:
            run_daily(rep, chrome, murl, durl)
        run_unavailable(rep, chrome, murl, durl)
    return rep.summary()


if __name__ == "__main__":
    sys.exit(run())
