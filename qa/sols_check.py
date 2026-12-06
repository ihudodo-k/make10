# -*- coding: utf-8 -*-
"""用意された答えが本当に解けるか（最終テスト 2）。

本編のクラシック（COURSE）・挑戦（CHAL）・フリープレイ（FREE）の全問と、デイリーの列の全日（DAILY_DAYS。本編の中と Web の両方）で、
答え（sol。デイリーは sols の全部）を盤に実際に置き（put() と render()。ゲームの関数のまま）、読み出し行が正解（.eq.hit）になるかを見る。
同じ答えを make10.py の独立のパーサ（parse_eval）でも計算し、10 になること・使えない記号を使っていないことを見る。
あわせて、共有コード（codeOf → byCode）が全問で元の問題に戻ることも見る。

    python qa/sols_check.py
"""
import json
import sys
import time

from common import browser, main_ui, daily_ui, safe_output, Report

import make10                                                               # noqa: E402

PLACE = r"""window.__place=function(s){clearAll();let i=0;
  for(const ch of s.replace(/\s+/g,'')){if(/[0-9]/.test(ch)){i++}else if(ch==='('){put('lp',i);i++}
    else if(ch===')'){put('rp',i);i++}else if(ch==='!'){put('!',i);i++}else{put(ch,i);i++}}
  render();return T().map(t=>t.t==='num'?t.v:t.t==='op'?t.v:t.t==='fac'?'!':t.t==='lp'?'(':')').join('')};"""
CHECK = r"""(()=>{const L=%s,bad=[];const t0=performance.now();
  for(const [p,s] of L){cur=p;uid=1;S={toks:p.id.split('').map(v=>({id:uid++,t:'num',v:+v}))};held=null;solved=true;
    let got;try{got=__place(s)}catch(e){bad.push([p.id,p.rc,s,'例外 '+e.message]);continue}
    const eq=document.getElementById('eq');
    if(!eq.classList.contains('hit'))bad.push([p.id,p.rc,s,'置いた式 '+got+' → 読み出し行 '+eq.textContent+' / '+eq.className]);
    else if(got!==s.replace(/\s+/g,'').replace(/×/g,'*').replace(/÷/g,'/'))bad.push([p.id,p.rc,s,'置けた式が違う '+got]);}
  return bad})()"""
LISTS = {"COURSE": "COURSE", "CHAL": "CHAL", "FREE": "FREE", "DAILY": "DAILY_DAYS"}
BAN = {"A0": "+", "S0": "-", "M0": "*", "D0": "/", "P0": "^", "F0": "!"}


def norm(s):
    return s.replace(" ", "").replace("×", "*").replace("÷", "/").replace("−", "-")


def pairs(rows, all_sols):
    out = []
    for p in rows:
        for s in (p.get("sols") if all_sols and p.get("sols") else [p["sol"]]):
            out.append([{k: p[k] for k in ("id", "rc", "d", "sol") if k in p}, norm(s)])
    return out


def py_check(rep, label, prs):
    bad = []
    for p, s in prs:
        try:
            v = make10.parse_eval(s)
        except make10.VerifyError as e:
            bad.append((p["id"], p["rc"], s, str(e)))
            continue
        if v != 10:
            bad.append((p["id"], p["rc"], s, "値 %s" % v))
        ban = BAN.get(p["rc"])
        if ban and ban in s:
            bad.append((p["id"], p["rc"], s, "使えない記号 %s を使っている" % ban))
        if "".join(ch for ch in s if ch.isdigit()) != p["id"]:
            bad.append((p["id"], p["rc"], s, "数字の並びが問題と違う"))
    if bad:
        rep.bug("A", "%s: 答えが make10.py の独立の計算で 10 にならない・使えない記号を使う（%d 件）" % (label, len(bad)), bad[:8])
    else:
        rep.ok("%s: 答え %d 本が make10.py の独立の計算で 10・使えない記号なし・数字の並びが問題どおり" % (label, len(prs)), len(prs))


def run():
    safe_output()
    rep = Report("用意された答え")
    with browser(8822) as (chrome, murl, durl):
        ui = main_ui(chrome, murl)
        ui.open({"ci": 0, "cleared": 0})
        ui.ev("go('home');MODE='free';loadPuzzle(FREE[0]);go('play')")
        ui.ev(PLACE)
        sizes = ui.ev("({COURSE:COURSE.length,CHAL:CHAL.length,FREE:FREE.length,DAILY:DAILY_DAYS.length,"
                      "last:DAILY_DAYS.length?DAILY_DAYS[DAILY_DAYS.length-1].no:0,start:DAILY_START})")
        print("  本編のデータ: %s" % sizes, flush=True)
        for name, var in LISTS.items():
            rows = ui.ev("%s.map(p=>({id:p.id,rc:p.rc,d:p.d,sol:p.sol,sols:p.sols||null}))" % var)
            prs = pairs(rows, name == "DAILY")
            py_check(rep, "本編 %s" % name, prs)
            t0 = time.time()
            bad = []
            for i in range(0, len(prs), 400):
                bad += ui.ev(CHECK % json.dumps(prs[i:i + 400], ensure_ascii=False))
            if bad:
                rep.bug("A", "本編 %s: 答えを盤に置いても正解にならない（%d 件）" % (name, len(bad)), bad[:8])
            else:
                rep.ok("本編 %s: 答え %d 本を盤に置いて、どれも正解（%.0f 秒）" % (name, len(prs), time.time() - t0), len(prs))
        # 共有コード: codeOf → byCode が元の問題に戻る（全問）
        r = ui.ev("(()=>{let n=0,bad=[];for(const p of [...COURSE,...CHAL,...FREE]){n++;const c=codeOf(p),q=byCode(c);"
                  "if(q!==p&&!(q&&q.id===p.id&&q.rc===p.rc))bad.push([p.id,p.rc,c])}return [n,bad.slice(0,8),bad.length]})()")
        if r[2]:
            rep.bug("A", "共有コードから元の問題に戻らない（%d 問）" % r[2], r[1])
        else:
            rep.ok("共有コード: 全問 %d で codeOf → byCode が元の問題に戻る" % r[0], r[0])
        ui.check_no_errors("")
        errs = [x for x in ui.results if not x[0]]
        if errs:
            rep.bug("S", "本編: 答えを置く間に JS エラー", errs[:3])
        # Web のデイリー
        d = daily_ui(chrome, durl)
        d.open()
        d.ev(PLACE)
        rows = d.ev("DAILY_DAYS.map(p=>({id:p.id,rc:p.rc,d:p.d,sol:p.sol,sols:p.sols||null}))")
        prs = pairs(rows, True)
        same = d.ev("JSON.stringify(DAILY_DAYS.map(p=>[p.no,p.id,p.rc,p.sols]))") == ui.ev("JSON.stringify(DAILY_DAYS.map(p=>[p.no,p.id,p.rc,p.sols]))")
        if same:
            rep.ok("デイリーの列は本編の中と Web で同じ（%d 日・最後の日 %s）" % (len(rows), d.ev("(()=>{const s=DAILY_START.split('-').map(Number);const x=new Date(s[0],s[1]-1,s[2]+DAILY_DAYS.length-1);return x.getFullYear()+'-'+(x.getMonth()+1)+'-'+x.getDate()})()")), len(rows))
        else:
            rep.bug("A", "デイリーの列が本編の中と Web で違う")
        t0 = time.time()
        bad = []
        for i in range(0, len(prs), 400):
            bad += d.ev(CHECK % json.dumps(prs[i:i + 400], ensure_ascii=False))
        if bad:
            rep.bug("A", "Web のデイリー: 答えを盤に置いても正解にならない（%d 件）" % len(bad), bad[:8])
        else:
            rep.ok("Web のデイリー: 答え %d 本（全日の sols）を盤に置いて、どれも正解（%.0f 秒）" % (len(prs), time.time() - t0), len(prs))
    return rep.summary()


if __name__ == "__main__":
    sys.exit(run())
