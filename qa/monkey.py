# -*- coding: utf-8 -*-
"""乱打（最終テスト 5）。本物の入力（CDP のマウスとタッチ）で、見えているボタンを押す・盤の上でつまんで運ぶ・
2 本指で同時に触る・途中で画面の大きさを変える・隠す（visibilitychange）・取り消す（touchCancel）を、乱数で 1 万手。
50 手ごとに、JS エラー・固まり（返事が 5 秒以上ない）・式の数字の並び（数字は動かない）・保存が読めるか・ヒントの残数の形を見る。
最後に 500 問を続けて解き、イベントの受け手の数・ヒープ・保存の大きさの伸びを見る。

    python qa/monkey.py [--steps 10000] [--seed 1] [--page main|daily|both]
"""
import argparse
import json
import random
import sys
import threading
import time

from common import browser, safe_output, Report, aev
from storage_fuzz import Page, SAVE_KEY, DKEY

CANDS = r"""(()=>{const out=[];const W=innerWidth,H=innerHeight;
  for(const e of document.querySelectorAll('button,[role=button],.mi,.row,.tok,.chip,#eq,.tray *,a,input[type=checkbox],label,.sw,.day,.cal *,.gub,#title,h1')){
    if(e.closest('a[href^="http"],a[target=_blank]')||e.matches('a[href^="http"],a[href^="mailto"],a[target=_blank]'))continue;   // ページの外へ出るリンクは押さない（新しいタブが前に出ると、元のタブへの入力が返事をしなくなる）
    const r=e.getBoundingClientRect();if(r.width<4||r.height<4)continue;
    const x=r.left+r.width/2,y=r.top+r.height/2;if(x<0||y<0||x>W||y>H)continue;
    const top=document.elementFromPoint(x,y);if(!top||!(top===e||e.contains(top)))continue;
    out.push([Math.round(x),Math.round(y),e.id||e.className||e.tagName]);}
  return out})()"""
TOKS = r"""(()=>{const out=[];for(const e of document.querySelectorAll('#eq .t,#eq > *,.tray .tk,.tray > *,#tray > *,.trayrow > *')){
  const r=e.getBoundingClientRect();if(r.width<2)continue;out.push([Math.round(r.left+r.width/2),Math.round(r.top+r.height/2)])}return out})()"""
STATE = r"""(()=>{const o={};try{o.err=(window.__ERRS||['ページが壊れた']).slice(0,3);o.nerr=(window.__ERRS||[1]).length;
  if(typeof S==='object'&&S&&S.toks&&cur){o.digits=S.toks.filter(t=>t.t==='num').map(t=>t.v).join('');o.id=cur.id}
  try{const k=%s;const v=localStorage.getItem(k);o.saveOk=v===null||!!JSON.parse(v);o.saveLen=v?v.length:0}catch(e){o.saveOk='EXC '+e.message}
  if(typeof G==='object'){o.hs=G.hintStock}
  }catch(e){o.exc=e.message}return o})()"""


def own_tab(chrome):
    """ほかのタブ（ページが開いたもの）を閉じ、自分のタブを前に出す。
    後ろに回ったタブは、入力（Input.dispatch…）が返事をせず 60 秒で切れ、タイマーも間引かれる（2026-12-07。プライバシーポリシーのリンクで起きた）"""
    me = chrome.ws.call("Target.getTargetInfo")["targetInfo"]["targetId"]
    n = 0
    for t in chrome.ws.call("Target.getTargets")["targetInfos"]:
        if t["type"] == "page" and t["targetId"] != me:
            chrome.ws.call("Target.closeTarget", {"targetId": t["targetId"]})
            n += 1
    chrome.ws.call("Page.bringToFront")
    return n


class Monkey:
    def __init__(self, chrome, page, rng, key):
        self.c = chrome
        self.p = page
        self.rng = rng
        self.key = key
        self.log = []

    def mouse(self, typ, x, y, buttons=1):
        self.c.ws.call("Input.dispatchMouseEvent", {"type": typ, "x": x, "y": y, "button": "left",
                                                     "buttons": buttons if typ != "mouseReleased" else 0, "clickCount": 1})

    def touch(self, typ, pts):
        self.c.ws.call("Input.dispatchTouchEvent", {"type": typ, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})

    def step(self):
        r = self.rng.random()
        W, H = self.c.ev("[innerWidth,innerHeight]")
        if r < 0.45:
            c = self.p.ev(CANDS)
            if not c:
                return "なし"
            x, y, name = self.rng.choice(c)
            if self.rng.random() < 0.5:
                self.mouse("mousePressed", x, y)
                self.mouse("mouseReleased", x, y)
            else:
                self.touch("touchStart", [(x, y)])
                self.touch("touchEnd", [])
            return "押す %s" % name
        if r < 0.80:
            src = self.p.ev(TOKS) or [[W // 2, H // 2]]
            x, y = self.rng.choice(src)
            tx, ty = self.rng.randrange(W), self.rng.randrange(H)
            n = self.rng.randint(2, 8)
            use_touch = self.rng.random() < 0.5
            interrupt = self.rng.random()
            if use_touch:
                self.touch("touchStart", [(x, y)])
            else:
                self.mouse("mousePressed", x, y)
            for i in range(1, n + 1):
                px, py = x + (tx - x) * i // n, y + (ty - y) * i // n
                if use_touch:
                    self.touch("touchMove", [(px, py)])
                else:
                    self.mouse("mouseMoved", px, py)
                if i == n // 2:
                    if interrupt < 0.05:
                        self.c.metrics(self.rng.choice([320, 360, 390, 430, 768]), self.rng.choice([568, 640, 690, 844, 900]))
                    elif interrupt < 0.10:
                        self.c.ev("Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>'hidden'});"
                                  "document.dispatchEvent(new Event('visibilitychange'));"
                                  "Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>'visible'});"
                                  "document.dispatchEvent(new Event('visibilitychange'))")
                    elif interrupt < 0.15 and use_touch:
                        self.touch("touchCancel", [])
                        return "つまんで取り消し"
                    elif interrupt < 0.22 and use_touch:
                        # 2 本目の指
                        self.touch("touchMove", [(px, py), (self.rng.randrange(W), self.rng.randrange(H))])
            if use_touch:
                self.touch("touchEnd", [])
            else:
                self.mouse("mouseReleased", tx, ty)
            return "運ぶ"
        if r < 0.86:
            pts = [(self.rng.randrange(W), self.rng.randrange(H)) for _ in range(self.rng.randint(2, 3))]
            self.touch("touchStart", pts)
            self.touch("touchMove", [(x + 10, y + 15) for x, y in pts])
            self.touch("touchEnd", [])
            return "多点"
        if r < 0.91:
            # 速い連打
            c = self.p.ev(CANDS)
            if c:
                x, y, name = self.rng.choice(c)
                for _ in range(self.rng.randint(3, 8)):
                    self.mouse("mousePressed", x, y)
                    self.mouse("mouseReleased", x, y)
                return "連打 %s" % name
            return "なし"
        if r < 0.94:
            # 戻る（Android の戻る）。同じページの履歴を 1 つ足してから戻るので、ページの外（最初の about:blank や開き直す前のページ）へは出ず、
            # ページの popstate だけが動く（2026-12-07。外へ出ると、遅れて動く移動の最中に読んで「navigated or closed」になり、about:blank で保存が読めなかった）
            self.c.ev("Math.random()<0.3?(history.pushState(history.state,''),history.back()):0")
            return "戻る"
        if r < 0.97:
            self.c.metrics(self.rng.choice([320, 360, 390, 430, 768, 1440]), self.rng.choice([568, 640, 690, 844, 900, 1024]))
            return "大きさ"
        # 解く（答えがあれば）
        self.c.ev("(()=>{try{if(typeof __solve==='function'&&typeof cur!=='undefined'&&cur&&!solved)__solve();"
                  "else if(typeof __p==='function'&&typeof PUZZLE!=='undefined'&&PUZZLE&&playing())__p(PUZZLE.sol)}catch(e){}})()")
        return "解く"

    def check(self, i):
        res = {}

        def f():
            try:
                res["v"] = self.p.ev(STATE % json.dumps(self.key))
            except Exception as e:                           # noqa: BLE001
                res["v"] = {"exc": str(e)}
        th = threading.Thread(target=f, daemon=True)
        th.start()
        th.join(5)
        if th.is_alive():
            return {"freeze": True}
        return res["v"]


def run_page(rep, chrome, url, key, label, steps, seed):
    own_tab(chrome)
    p = Page(chrome, url)
    p.open(None, None, query="" if "/daily/" in url else "?lang=ja")
    if "/daily/" not in url:
        # 問題を一度開いてからホームへ（問題を開く前に設定のタップ配置を切り替えると JS エラーになる件は、別に報告済み。乱打で何度も踏まないため）
        p.ev("G.hconf=true;start('course');go('home')")
    rng = random.Random(seed)
    m = Monkey(chrome, p, rng, key)
    bad = []
    seen_err = 0
    kinds = {}
    t0 = time.time()
    for i in range(steps):
        try:
            k = m.step()
        except Exception as e:                               # noqa: BLE001
            k = "例外 " + str(e)[:80]
            if "JS 例外" not in str(e):
                bad.append((i, "道具の例外", str(e)[:200], m.log[-4:]))
                # 読み直して続ける
                p.open(None, None, query="" if "/daily/" in url else "?lang=ja")
                continue
        if k.startswith("戻る"):
            time.sleep(0.2)
            if not str(chrome.ev("location.href")).startswith("http"):   # 念のため。ページの外へ出ていたら開き直す
                p.open(None, None, query="" if "/daily/" in url else "?lang=ja")
                k = "戻る 外へ出たので開き直した"
        kinds[k.split(" ")[0]] = kinds.get(k.split(" ")[0], 0) + 1
        m.log.append(k)
        if i % 50 == 49:
            if own_tab(chrome):
                bad.append((i, "道具: ほかのタブが開いていた（閉じて続けた）", m.log[-6:]))
            s = m.check(i)
            if s.get("freeze"):
                bad.append((i, "固まった（5 秒返事なし）", m.log[-5:]))
                break
            if s.get("exc"):
                bad.append((i, "状態が読めない", s["exc"]))
            if s.get("nerr", 0) > seen_err:
                bad.append((i, "JS エラー", s.get("err"), m.log[-6:]))
                seen_err = s["nerr"]
            if s.get("digits") is not None and s.get("digits") != s.get("id"):
                bad.append((i, "式の数字の並びが問題と違う", s.get("digits"), s.get("id"), m.log[-6:]))
            if s.get("saveOk") is not True:
                bad.append((i, "保存が読めない", s.get("saveOk"), aev(chrome, "location.href"), m.log[-6:]))
            if "hs" in s and not (isinstance(s["hs"], int) and s["hs"] >= 0):
                bad.append((i, "ヒントの残数の形が違う", s["hs"]))
            if len(bad) > 30:
                break
    dt = time.time() - t0
    chrome.metrics(430, 900)
    if bad:
        rep.bug("B", "%s: 乱打 %d 手で問題（%d 件。最初: %s）" % (label, steps, len(bad), bad[0][1]), bad[:6])
    else:
        rep.ok("%s: 乱打 %d 手（%s）で、JS エラー・固まり・数字の並びの崩れ・保存の壊れ無し（%.0f 秒）"
               % (label, steps, ", ".join("%s %d" % kv for kv in sorted(kinds.items(), key=lambda x: -x[1])), dt), steps)


def listeners(chrome):
    """window と document と全要素のイベントの受け手の数（CDP の DOMDebugger）"""
    tot = 0
    for expr in ("window", "document"):
        oid = chrome.ws.call("Runtime.evaluate", {"expression": expr})["result"]["objectId"]
        tot += len(chrome.ws.call("DOMDebugger.getEventListeners", {"objectId": oid})["listeners"])
    arr = chrome.ws.call("Runtime.evaluate", {"expression": "Array.from(document.querySelectorAll('*'))"})["result"]["objectId"]
    props = chrome.ws.call("Runtime.getProperties", {"objectId": arr, "ownProperties": True})["result"]
    for pr in props:
        if pr["name"].isdigit():
            tot += len(chrome.ws.call("DOMDebugger.getEventListeners", {"objectId": pr["value"]["objectId"]})["listeners"])
    return tot


def heap(chrome):
    chrome.ws.call("HeapProfiler.collectGarbage")
    m = {x["name"]: x["value"] for x in chrome.ws.call("Performance.getMetrics")["metrics"]}
    return int(m["JSHeapUsedSize"]), int(m["Nodes"]), int(m.get("JSEventListeners", 0))


def run_500(rep, chrome, url):
    own_tab(chrome)
    p = Page(chrome, url)
    p.open(None, None)
    chrome.ws.call("Performance.enable")
    p.ev("G.hconf=false;G.ci=0;start('course')")
    time.sleep(0.3)
    marks = []
    for i in range(500):
        p.ev("__solve()")
        time.sleep(0.75)
        p.ev("(()=>{const b=document.getElementById('wnext');if(b)b.click()})()")
        time.sleep(0.12)
        if i in (9, 99, 249, 499):
            time.sleep(0.6)
            marks.append((i + 1, heap(chrome), listeners(chrome), len(p.stored(SAVE_KEY) or ""), p.ev("[G.ci,G.cleared,G.stats.n]")))
    e = p.errs()
    (n0, h0, l0, s0, g0), (n1, h1, l1, s1, g1) = marks[0], marks[-1]
    grow = (h1[0] - h0[0]) / 1024
    msg = "500 問を続けて解く: %s" % "; ".join("%d 問目 ヒープ %.1fMB・要素 %d・受け手 %d（Performance %d）・保存 %d 字・[ci,累計,n] %s"
                                             % (n, h[0] / 1048576, h[1], l, h[2], s, g) for n, h, l, s, g in marks)
    if e or l1 > l0 + 5 or h1[1] > h0[1] * 1.5 or grow > 4096 or g1[1] < 490:
        rep.bug("B", "500 問を続けて解くと、受け手・要素・ヒープが増え続けるか、数が合わない", [msg, e[:3]])
    else:
        rep.ok(msg + "。受け手と要素は増えず、JS エラー無し", 500)


def main():
    safe_output()
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--page", default="both")
    ap.add_argument("--no500", action="store_true")
    a = ap.parse_args()
    rep = Report("乱打")
    with browser(8827) as (chrome, murl, durl):
        chrome.ws.call("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})
        chrome.on_new_document(r"""addEventListener('DOMContentLoaded',()=>{if(typeof PUZZLE==='undefined')return;window.__p=function(s){clearAll();let i=0;
          for(const ch of s.replace(/\s+/g,'')){if(/[0-9]/.test(ch)){i++}else if(ch==='('){put('lp',i);i++}
          else if(ch===')'){put('rp',i);i++}else if(ch==='!'){put('!',i);i++}else{put(ch,i);i++}}render()}});
          window.open=()=>null;""")
        if a.page in ("main", "both"):
            run_page(rep, chrome, murl, SAVE_KEY, "本編", a.steps, a.seed)
        if a.page in ("daily", "both"):
            run_page(rep, chrome, durl, DKEY, "Web のデイリー", a.steps, a.seed + 1)
        if not a.no500:
            run_500(rep, chrome, murl)
    return rep.summary()


if __name__ == "__main__":
    sys.exit(main())
