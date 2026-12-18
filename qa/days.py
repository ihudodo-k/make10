# -*- coding: utf-8 -*-
"""日付と連続（最終テスト 4）。

A. 時刻帯: UTC-10〜UTC+14 の 14 の時刻帯 × いくつかの瞬間（夏時間の切り替わりの前後を含む）で、Web のデイリーの番号（DAILY_NO）と
   本編の dlyToday() が、Python の zoneinfo で出した「その土地の日付」の番号と同じか。カレンダーが JS エラー無しで描けるか
B. 日付が変わる瞬間: 23:59:58 に開いたまま 0:00 をまたいで、解く・ギブアップする（Web と本編）。記録の日・次の日の表示・JS エラー
C. 時計を戻す・進める: 先の日を解いた後に時計を戻して解く。記録が消えないか・固まらないか。起点日より前・列の終わりより後
D. 連続と報酬（10.8）: 45 日を、Web で解く・本編で解く・ギブアップ（Web / 本編）・飛ばす を混ぜてたどり、毎日、
   連続日数（Web の streakNow・本編の dlyStreak）・統計（解いた日数・最長）・本編のヒントの残数（3 日連続ごとに。11.39 から区間の m 回目で min(m, 5) 個。DREW_V2_FROM より前の日は 1 つ。11.58 から DREW_V3_FROM から後の日は印 ok があるときだけ。ここでは通信を止めているので渡らない）を、独立に数えた値と比べる

    python qa/days.py
"""
import datetime
import json
import random
import sys
import time

from common import browser, safe_output, Report, aev
from uiharness import ui as uilib

PRE = r"""window.__ERRS=[];addEventListener('error',e=>__ERRS.push('error: '+(e.message||e)));
addEventListener('unhandledrejection',e=>__ERRS.push('reject: '+e.reason));
(function(){const o=console.error;console.error=function(){__ERRS.push('console.error: '+[].join.call(arguments,' '));o.apply(console,arguments)}})();
window.fetch=function(){return Promise.reject(new TypeError('offline (qa)'))};
window.__p=function(s){clearAll();let i=0;
  for(const ch of s.replace(/\s+/g,'')){if(/[0-9]/.test(ch)){i++}else if(ch==='('){put('lp',i);i++}
  else if(ch===')'){put('rp',i);i++}else if(ch==='!'){put('!',i);i++}else{put(ch,i);i++}}render()};
"""
START = datetime.date(2026, 10, 26)
TZS = ["Pacific/Honolulu", "America/Anchorage", "America/Los_Angeles", "America/New_York", "America/Sao_Paulo", "UTC",
       "Europe/London", "Europe/Berlin", "Asia/Kolkata", "Asia/Kathmandu", "Asia/Tokyo", "Australia/Lord_Howe",
       "Pacific/Chatham", "Pacific/Kiritimati"]


class P:
    """保存に触らずに開く（同じオリジンなので、本編と Web のデイリーは同じ localStorage を使う）"""

    def __init__(self, chrome):
        self.c = chrome
        self.sid = None

    def open(self, url, ms=None, tz=None):
        if self.sid:
            self.c.remove_on_new_document(self.sid)
        old = getattr(self.c, "_make10_seed", None)
        if old:
            self.c.remove_on_new_document(old)
            self.c._make10_seed = None
        if tz:
            self.c.ws.call("Emulation.setTimezoneOverride", {"timezoneId": tz})
        self.sid = self.c.on_new_document(PRE + ("" if ms is None else uilib.NOW % {"ms": ms}))
        self.c.goto(url, ready="complete|undefined" if "/daily/" in url else "complete|string")
        if "/daily/" not in url:
            self.c.ev(uilib.SOLVE)
        time.sleep(0.15)

    def ev(self, x):
        return aev(self.c, x)

    def errs(self):
        return self.c.ev("window.__ERRS||['ページが壊れた']")


CHROME = None
# その土地の壁時計の時刻 → 1970 年からのミリ秒。Chrome の Intl（timeZone を指定。ゲームのコードは通さない）で求める
MSAT = r"""((tz,y,m,d,h,mi,s)=>{const want=Date.UTC(y,m-1,d,h,mi,s);let t=want;
  const f=new Intl.DateTimeFormat('en-US',{timeZone:tz,hourCycle:'h23',year:'numeric',month:'numeric',day:'numeric',hour:'numeric',minute:'numeric',second:'numeric'});
  for(let i=0;i<4;i++){const p=Object.fromEntries(f.formatToParts(new Date(t)).map(x=>[x.type,+x.value]));
    const got=Date.UTC(p.year,p.month-1,p.day,p.hour,p.minute,p.second);t+=want-got}return t})(%s)"""
LOCALDATE = "new Intl.DateTimeFormat('en-CA',{timeZone:%s}).format(new Date(%d))"


def ms_at(tz, y, m, d, hh=12, mm=0, ss=0):
    return int(CHROME.ev(MSAT % json.dumps([tz, y, m, d, hh, mm, ss])[1:-1]))


def local_date(tz, ms):
    return datetime.date.fromisoformat(CHROME.ev(LOCALDATE % (json.dumps(tz), ms)))


def no_of(day):
    return (day - START).days + 1


def part_a(rep, chrome, murl, durl):
    p = P(chrome)
    instants = [datetime.datetime(2026, 12, 6, h, 30, tzinfo=datetime.timezone.utc) for h in (0, 9, 10, 11, 14, 23)]
    instants += [datetime.datetime(2026, 11, 1, 9, 30, tzinfo=datetime.timezone.utc),       # アメリカの夏時間の終わり
                 datetime.datetime(2027, 3, 14, 10, 30, tzinfo=datetime.timezone.utc),      # アメリカの夏時間の始まり
                 datetime.datetime(2027, 3, 28, 0, 30, tzinfo=datetime.timezone.utc),       # ヨーロッパの夏時間の始まり
                 datetime.datetime(2027, 4, 4, 14, 0, tzinfo=datetime.timezone.utc),        # 南半球（ロード・ハウ・チャタム）の夏時間の終わり
                 datetime.datetime(2026, 10, 25, 23, 0, tzinfo=datetime.timezone.utc),      # 起点日の前後（どこかでは起点日・どこかでは前日）
                 datetime.datetime(2029, 10, 28, 12, 0, tzinfo=datetime.timezone.utc)]      # 列の終わりの前後
    bad, n = [], 0
    for tz in TZS:
        for ins in instants:
            n += 1
            ms = int(ins.timestamp() * 1000)
            want = no_of(local_date(tz, ms))
            p.open(durl, ms, tz)
            got_w = p.ev("[DAILY_NO,!!PUZZLE,document.getElementById('dinfo').textContent]")
            cal = p.ev("(()=>{try{typeof calOpen==='function'?calOpen():document.getElementById('dcal-btn')&&document.getElementById('dcal-btn').click();return ''}catch(e){return e.message}})()")
            ew = p.errs()
            p.open(murl + "?lang=ja", ms, tz)
            got_m = p.ev("(()=>{const t=dlyToday();return [t.no,!!t.pz]})()")
            p.ev("go('home');document.getElementById('m-daily').click()")
            em = p.errs()
            exp_pz = 1 <= want <= 1099
            if got_w[0] != want or got_m[0] != want or got_w[1] != exp_pz or got_m[1] != exp_pz or ew or em or cal:
                bad.append((tz, ins.isoformat(), want, got_w[:2], got_m, (ew + em)[:2], cal))
    if bad:
        rep.bug("A", "時刻帯によってデイリーの番号が違う・JS エラー（%d / %d）" % (len(bad), n), bad[:5])
    else:
        rep.ok("時刻帯 %d × 瞬間 %d（夏時間の切り替わり・起点日の前後・列の終わりを含む）で、Web と本編の番号がその土地の日付どおり・カレンダーも JS エラー無し"
               % (len(TZS), len(instants)), n)


def clear(p):
    p.ev("localStorage.removeItem('make10.daily.v1');localStorage.removeItem('make10.progress.v4');true")


def part_b(rep, chrome, murl, durl):
    p = P(chrome)
    tz = "Asia/Tokyo"
    for tzx in (tz, "Pacific/Kiritimati", "Pacific/Honolulu"):
        day = datetime.date(2026, 12, 10)
        n = no_of(day)
        # Web: 23:59:58 に開いて、0:00 を過ぎてから解く
        p.open(durl, ms_at(tzx, 2026, 12, 10, 23, 59, 58), tzx)
        clear(p)
        p.open(durl, ms_at(tzx, 2026, 12, 10, 23, 59, 58), tzx)
        time.sleep(2.6)
        p.ev("__p(PUZZLE.sol)")
        time.sleep(1.2)
        r = p.ev("[DAILY_NO,Object.keys(DATA.days),document.getElementById('play').classList.contains('done')]")
        e = p.errs()
        p.open(durl, ms_at(tzx, 2026, 12, 11, 0, 0, 30), tzx)
        r2 = p.ev("[DAILY_NO,!!DATA.days[%d],!!DATA.days[%d],streakNow()]" % (n, n + 1))
        e += p.errs()
        if r[0] != n or r[1] != [str(n)] or not r[2] or r2 != [n + 1, True, False, 1] or e:
            rep.bug("A", "Web: 日付をまたいで解くと、記録の日・次の日の表示がおかしい（%s）" % tzx, [r, r2, e[:2]])
        else:
            rep.ok("Web（%s）: 23:59:58 に開いて 0:00 を過ぎてから解くと、開いた日の記録になり、翌日に開くと翌日の問題・連続 1" % tzx)
        # 本編: 23:59:58 にデイリーへ入り、0:00 を過ぎてからギブアップ・ホームへ戻る
        p.open(murl + "?lang=ja", ms_at(tzx, 2026, 12, 10, 23, 59, 58), tzx)
        clear(p)
        p.open(murl + "?lang=ja", ms_at(tzx, 2026, 12, 10, 23, 59, 58), tzx)
        p.ev("G.hconf=false;go('home');document.getElementById('m-daily').click()")
        time.sleep(2.6)
        p.ev("dlyGiveUp()")
        time.sleep(0.8)
        r = p.ev("[PUZZLE&&PUZZLE.no,Object.keys(DATA.days),DATA.days[%d]&&DATA.days[%d].r]" % (n, n))
        p.ev("go('home')")
        time.sleep(0.3)
        r2 = p.ev("[dlyToday().no,document.getElementById('m-daily-v').textContent]")
        p.ev("document.getElementById('m-daily').click()")
        time.sleep(0.3)
        r3 = p.ev("[PUZZLE&&PUZZLE.no,document.getElementById('play').classList.contains('done')]")
        e = p.errs()
        if r[0] != n or r[1] != [str(n)] or r[2] != "g" or r2[0] != n + 1 or r3 != [n + 1, False] or e:
            rep.bug("A", "本編: 日付をまたいでギブアップすると、記録の日・ホームの表示がおかしい（%s）" % tzx, [r, r2, r3, e[:2]])
        else:
            rep.ok("本編（%s）: 23:59:58 にデイリーへ入り 0:00 を過ぎてからギブアップすると、入った日の記録・ホームへ戻ると翌日の問題（未着手）" % tzx)
        # 本編: ホームを開いたまま 0:00 をまたぐ（描き直さない）→ デイリーを押す
        p.open(murl + "?lang=ja", ms_at(tzx, 2026, 12, 10, 23, 59, 58), tzx)
        p.ev("G.hconf=false;go('home')")
        time.sleep(2.6)
        p.ev("document.getElementById('m-daily').click()")
        time.sleep(0.3)
        r = p.ev("[PUZZLE&&PUZZLE.no,document.getElementById('play').classList.contains('done')]")
        e = p.errs()
        if r != [n + 1, False] or e:
            rep.bug("B", "本編: ホームを開いたまま 0:00 をまたいでデイリーを押すと、前の日の問題になる（%s）" % tzx, [r, e[:2]])
        else:
            rep.ok("本編（%s）: ホームを開いたまま 0:00 をまたいでデイリーを押すと、新しい日の問題" % tzx)


def part_c(rep, chrome, murl, durl):
    p = P(chrome)
    tz = "Asia/Tokyo"
    p.ev = p.ev
    p.open(durl, ms_at(tz, 2026, 12, 20), tz)
    clear(p)
    # 先の日（12/20）を Web で解く → 時計を戻して 12/10 を本編で解く → 12/20 の記録が残るか
    p.open(durl, ms_at(tz, 2026, 12, 20), tz)
    p.ev("__p(PUZZLE.sol)")
    time.sleep(1.2)
    p.open(murl + "?lang=ja", ms_at(tz, 2026, 12, 10), tz)
    p.ev("G.hconf=false;go('home');document.getElementById('m-daily').click()")
    time.sleep(0.3)
    p.ev("__solve()")
    time.sleep(1.5)
    p.ev("go('home')")
    time.sleep(0.4)
    saved = p.ev("Object.keys(JSON.parse(localStorage.getItem('make10.daily.v1')).days)")
    st = p.ev("[dlyStreak(dlyToday().no),G.hintStock,G.dRew]")
    e = p.errs()
    p.open(durl, ms_at(tz, 2026, 12, 10), tz)
    w = p.ev("[DAILY_NO,Object.keys(DATA.days),streakNow(),statsNow()]")
    e += p.errs()
    want = sorted([str(no_of(datetime.date(2026, 12, 20))), str(no_of(datetime.date(2026, 12, 10)))], key=int)
    if sorted(saved, key=int) != want or sorted(w[1], key=int) != want or e:
        rep.bug("S", "時計を戻して解くと、先の日の記録が消える・JS エラー", [saved, w, e[:2]])
    else:
        rep.ok("時計を進めて解いた日（12/20）は、時計を戻して本編で解いた後も残る（Web・本編とも）。連続 %s・統計 %s" % (w[2], w[3]))
    # 起点日より前・列の終わりより後・ずっと先（2100 年）・1970 年
    bad = []
    for label, ms in (("起点日の前日", ms_at(tz, 2026, 10, 25)), ("列の終わりの翌日", ms_at(tz, 2029, 10, 29)),
                      ("2100 年", ms_at(tz, 2100, 1, 1)), ("1970 年", 3600 * 1000 * 12), ("負の時刻（1960 年）", -315619200000)):
        p.open(durl, ms, tz)
        r = p.ev("[DAILY_NO,!!PUZZLE,document.getElementById('dinfo').textContent,document.body.innerText.length>0]")
        e = p.errs()
        p.open(murl + "?lang=ja", ms, tz)
        p.ev("go('home');document.getElementById('m-daily').click()")
        time.sleep(0.2)
        r2 = p.ev("[dlyToday().no,document.getElementById('m-daily-v').textContent,document.getElementById('home').classList.contains('hide')]")
        p.ev("go('stats')")
        e += p.errs()
        if e or r[1]:
            bad.append((label, r, r2, e[:2]))
    if bad:
        rep.bug("B", "問題の無い日（起点日の前・列の後・遠い年）に開くと JS エラー", bad)
    else:
        rep.ok("問題の無い日 5 通り（起点日の前日・列の終わりの翌日・2100 年・1970 年・1960 年）で、Web と本編が JS エラー無し・「問題がありません」")


def part_d(rep, chrome, murl, durl, days=45, seed=7):
    """45 日をたどる。行い: W=Web で解く・A=本編で解く・g=Web でギブアップ・G=本編でギブアップ・-=開かない"""
    rng = random.Random(seed)
    tz = "Asia/Tokyo"
    p = P(chrome)
    # 11.39: 新しい数え方を使い始める番号 v2 をまたぐように、#(v2-25) から 45 日。v2-4〜v2+10 は解き続け（前の日の到達は 1 つ・
    # v2 から後は 2〜5 つ）、v2+11 に本編でギブアップして切り、v2+12〜v2+17 も解く（切れた後は 1 つから）。ほかの日は混ぜる
    p.open(murl + "?lang=ja", ms_at(tz, 2026, 11, 2, 8), tz)
    v2 = p.ev("DREW_V2_FROM")     # 新しい数え方を使い始める番号（値だけページから読む。数え方はここで独立に書く）
    # 11.58・D1.40: v3 から後の到達は、記録に印 ok（集計のサーバーが 200 で受け取った）があるときだけ渡る。ここでは通信をいつも
    # 失敗させる（PRE の fetch）ので ok はどの日にも付かず、v3 から後の到達には渡らない（区間の長さには数える）
    v3 = p.ev("DREW_V3_FROM")
    first = datetime.date(2026, 10, 26) + datetime.timedelta(days=max(0, v2 - 26))
    p.open(murl + "?lang=ja", ms_at(tz, first.year, first.month, first.day, 8), tz)
    clear(p)
    p.open(murl + "?lang=ja", ms_at(tz, first.year, first.month, first.day, 8), tz)
    p.ev("G.hintStock=50;save();go('home')")
    time.sleep(0.4)
    base_stock = p.ev("G.hintStock")
    gains = []
    rec = {}
    acts = []
    paid = None
    bad = []
    for i in range(days):
        day = first + datetime.timedelta(days=i)
        n = no_of(day)
        a = rng.choice("WWWAAAgG--") if i > 2 else "WAW"[i]
        if v2 - 4 <= n <= v2 + 10 or v2 + 12 <= n <= v2 + 17:
            a = "WA"[n % 2]
        elif n == v2 + 11:
            a = "G"
        acts.append(a)
        ms = ms_at(tz, day.year, day.month, day.day, 9)
        if a in "Wg":
            p.open(durl, ms, tz)
            if a == "W":
                p.ev("__p(PUZZLE.sol)")
            else:
                p.ev("giveUp()")
            time.sleep(1.3)
        elif a in "AG":
            p.open(murl + "?lang=ja", ms, tz)
            p.ev("G.hconf=false;go('home');document.getElementById('m-daily').click()")
            time.sleep(0.3)
            if a == "A":
                p.ev("__solve()")
            else:
                p.ev("dlyGiveUp()")
            time.sleep(1.5)
        if a in "WA":
            rec[n] = "s"
        elif a in "gG":
            rec[n] = "g"
        # 独立に数える
        k, m = 0, n
        if m in rec:
            if rec[m] != "s":
                k = 0
                m = None
        else:
            m -= 1
        if m is not None:
            while rec.get(m) == "s":
                k += 1
                m -= 1
        due, run = 0, 0
        for x in range(1, n + 1):
            if rec.get(x) == "s":
                run += 1
                if run % 3 == 0 and x < v3:
                    due += 1 if x < v2 else min(run // 3, 5)
            else:
                run = 0
        if paid is None:
            paid = due            # 最初に数えたときの達成から（それより前は渡さない）
        mx, run, prev = 0, 0, None
        for x in sorted(k2 for k2, v in rec.items() if v == "s"):
            run = run + 1 if prev is not None and x == prev + 1 else 1
            mx = max(mx, run)
            prev = x
        # 本編のホームで（報酬はここで渡る）
        p.open(murl + "?lang=ja", ms_at(tz, day.year, day.month, day.day, 21), tz)
        p.ev("go('home')")
        time.sleep(0.3)
        gm = p.ev("[dlyStreak(dlyToday().no),G.hintStock,G.dRew]")
        em = p.errs()
        p.open(durl, ms_at(tz, day.year, day.month, day.day, 21), tz)
        gw = p.ev("(()=>{const s=statsNow();return [streakNow(),s.solved,s.max]})()")
        ew = p.errs()
        want_stock = base_stock + (due - paid)
        gains.append(due - paid - (gains and sum(gains) or 0))
        if gm[0] != k or gw != [k, sum(1 for v in rec.values() if v == "s"), mx] or gm[1] != want_stock or em or ew:
            bad.append((str(day), "".join(acts), {"連続": [gm[0], gw[0], k], "解いた日数": [gw[1]], "最長": [gw[2], mx],
                                                  "残数": [gm[1], want_stock], "dRew": gm[2], "err": (em + ew)[:2]}))
    if bad:
        rep.bug("A", "連続日数・統計・3 日ごとの報酬が、独立に数えた値と違う日がある（%d / %d 日）" % (len(bad), days), bad[:4])
    else:
        rep.ok("%d 日（行い %s・#%d〜#%d。新しい数え方は #%d から・#%d から後は印 ok が無いので渡らない）を Web・本編・ギブアップ・飛ばした日を混ぜてたどり、毎日、連続日数（Web・本編）・解いた日数・最長・"
               "ヒントの残数（その日に渡った数 %s）が独立に数えた値と同じ"
               % (days, "".join(acts), no_of(first), no_of(first) + days - 1, v2, v3, "".join(str(g) if g else "." for g in gains)), days)
    if not any(g >= 2 for g in gains):
        rep.bug("C", "45 日の中に、新しい数え方で 2 つ以上渡る日が無い（確かめになっていない。seed か行いの混ぜ方を見直す）", gains)


def run():
    safe_output()
    rep = Report("日付と連続")
    with browser(8824) as (chrome, murl, durl):
        global CHROME
        CHROME = chrome
        part_a(rep, chrome, murl, durl)
        part_b(rep, chrome, murl, durl)
        part_c(rep, chrome, murl, durl)
        part_d(rep, chrome, murl, durl)
    return rep.summary()


if __name__ == "__main__":
    sys.exit(run())
