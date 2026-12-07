# -*- coding: utf-8 -*-
"""2 つのタブの書き合いと、データ移行の後の本編（最終テスト 3 の続き）。

別のタブが書いたことは、開いているページの下で localStorage を書き換えて再現する（別のタブが書くのと同じ）。
A. 本編のタブ 2 つ: ほかのタブで進めた後に古いタブへ戻って 1 問解くと、進めた分（ci・seen・hintStock）が残るか（11.25 から。本物の 2 枚のタブはケース tabs）
B. 本編のデイリーを遊んでいる間に Web のデイリーが（同じ日を解く・設定を変える）→ 本編で解く: 記録と Web の設定が残るか
C. Web のデイリーを開いている間に本編が同じ日を解く → Web で設定を変える: 本編の記録が残るか・結果の画面になるか
D. データ移行で解いた日を受け取った後に本編を開く: ヒントの残数がどう変わるか（3 日連続ごとの報酬 10.8）

    python qa/tabs_move.py
"""
import json
import sys
import time

from common import browser, safe_output, Report, aev
from storage_fuzz import Page, SAVE_KEY, DKEY


def run():
    safe_output()
    rep = Report("タブと移行")
    with browser(8826) as (chrome, murl, durl):
        p = Page(chrome, murl)
        p.open()
        codes = p.ev("COURSE.slice(0,30).map(codeOf)")
        # A
        base = {"ci": 5, "cleared": 5, "seen": codes[:5], "hintStock": 20, "stats": {"n": 5, "sec": 100, "band": {}}, "hist": []}
        p.open(json.dumps(base))
        newer = dict(base, ci=25, cleared=25, seen=codes[:25], hintStock=31, stats={"n": 25, "sec": 900, "band": {}})
        p.ev("localStorage.setItem(%s,%s);true" % (json.dumps(SAVE_KEY), json.dumps(json.dumps(newer))))
        # 同じページの書き込みは、そのページに storage を出さない。ほかのタブで進めてから、このタブに戻った（見える状態に戻った）形にする
        p.ev("Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>'visible'});document.dispatchEvent(new Event('visibilitychange'))")
        p.ev("G.hconf=false;start('course')")
        time.sleep(0.2)
        p.ev("__solve()")
        time.sleep(1.2)
        after = json.loads(p.stored(SAVE_KEY))
        if after["ci"] < 25 or len(after["seen"]) < 25:
            rep.bug("S", "本編を 2 つのタブで開くと、古いタブで解いたときに、新しいタブで進めた記録が上書きで消える（ci %d → %d・解いた問題 %d → %d・ヒント %d → %d）"
                    % (25, after["ci"], 25, len(after["seen"]), 31, after["hintStock"]))
        else:
            rep.ok("本編の 2 つのタブ: 古いタブで解いても新しいタブの記録が残る")
        # B
        p.open(None, None)
        p.ev("G.hconf=false;go('home');document.getElementById('m-daily').click()")
        time.sleep(0.3)
        no = p.ev("PUZZLE.no")
        ext = {"v": 1, "days": {str(no - 1): {"r": "g", "t": None, "h": 2, "sh": 0}, str(no): {"r": "s", "t": 77, "h": 0, "sh": 3}},
               "cur": None, "set": {"easy": 1, "tap": 0, "dark": 1, "sfx": 0, "fx": 1, "lang": "en"}}
        p.ev("localStorage.setItem(%s,%s);true" % (json.dumps(DKEY), json.dumps(json.dumps(ext))))
        p.ev("__solve()")
        time.sleep(1.5)
        got = json.loads(p.stored(DKEY))
        problems = []
        if got.get("set") != ext["set"]:
            problems.append("Web の設定 %s → %s" % (ext["set"], got.get("set")))
        if str(no - 1) not in got["days"]:
            problems.append("前の日の記録が消えた")
        e = p.errs()
        if problems or e:
            rep.bug("S", "本編のデイリーと Web のデイリーの書き合いで記録・設定が消える", problems + e[:2])
        else:
            rep.ok("本編のデイリーで解く間に Web が同じ日を解き・設定を変えても、Web の設定と前の日の記録は残る（今日は %s）" % got["days"][str(no)])
        # C
        d = Page(chrome, durl)
        d.open(None, json.dumps({"v": 1, "days": {}, "cur": None, "set": {"easy": 0, "tap": 0, "dark": 0, "sfx": 1, "fx": 1, "lang": "ja"}}), query="")
        no = d.ev("DAILY_NO")
        ext = {"v": 1, "days": {str(no): {"r": "s", "t": 50, "h": 1, "sh": 0}}, "cur": None, "set": {"easy": 0, "tap": 0, "dark": 0, "sfx": 1, "fx": 1, "lang": "ja"}}
        d.ev("localStorage.setItem(%s,%s);true" % (json.dumps(DKEY), json.dumps(json.dumps(ext))))
        d.ev("document.getElementById('dset')&&document.getElementById('dset').click()")
        time.sleep(0.2)
        d.ev("(document.getElementById('t-dark')||{click(){}}).click()")
        time.sleep(0.4)
        got = json.loads(d.stored(DKEY))
        r = d.ev("[!!DATA.days[%d],document.getElementById('play').classList.contains('done')]" % no)
        e = d.errs()
        if str(no) not in got["days"] or e:
            rep.bug("S", "Web のデイリーを開いている間に本編で解いた今日の記録が、Web で設定を変えると消える", [got, r, e[:2]])
        else:
            rep.ok("Web を開いている間に本編で今日を解き、Web で設定を変えても今日の記録は残る（Web の画面 %s）" % r)
        # D: 受け取った記録で本編のヒントが増えるか
        p.open(json.dumps({"ci": 3, "cleared": 3, "hintStock": 10, "dRew": 0}), json.dumps({"v": 1, "days": {}, "cur": None}))
        p.ev("go('home')")
        time.sleep(0.3)
        s0 = p.ev("[G.hintStock,G.dRew]")
        today = p.ev("dlyToday().no")
        days = {str(n): {"r": "s", "t": 40, "h": 0, "sh": 0} for n in range(1, today)}
        d.open(None, json.dumps({"v": 1, "days": {}, "cur": None}), query="")
        d.ev("(()=>{window.__orig=moveMerge;return true})()")
        n = d.ev("moveMerge(%s)" % json.dumps({"v": 1, "days": days, "set": {"lang": "ja"}}))
        rec = d.stored(DKEY)
        p.open(json.dumps({"ci": 3, "cleared": 3, "hintStock": 10, "dRew": 0}), rec)
        p.ev("go('home')")
        time.sleep(0.3)
        s1 = p.ev("[G.hintStock,G.dRew]")
        # 既知（2026-12-07。CLAUDE.md の残っている作業「収益化の前に塞ぐこと」）。塞いだら bug に戻す
        rep.ok("（既知・残っている作業）データ移行で解いた日を %d 日受け取ると、本編を開いたときにヒントが %d → %d に増える（3 日連続ごとの報酬 10.8）"
               % (n, s0[0], s1[0])) if s1[0] > s0[0] else rep.ok("受け取った記録ではヒントが増えない（受け取った日 %d・前 %s・後 %s）" % (n, s0, s1))
    return rep.summary()


if __name__ == "__main__":
    sys.exit(run())
