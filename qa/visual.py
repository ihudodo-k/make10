# -*- coding: utf-8 -*-
"""見た目（最終テスト 7）。8 つの画面の大きさ（11.51 で 384×742 を足した） × 日本語・英語（Web は白・黒も）× 画面ごとに、
- 横にはみ出す（文書が横に動く・字のある要素が画面の外へ出る）
- 字が切れる（overflow が隠す・省略記号で、中身が箱より広い）
- 字のある要素どうしが重なる（親子でないもの。面積の 25% 以上）
- 問題の画面で縦にスクロールが出る（CLAUDE.md の画面のルール）
を見る。あわせて、字の大きさを 1.3 倍・2 倍にしたとき（Android の文字の大きさの設定に近いもの。全要素の font-size を倍にする）も見る。
問題が出た画面は PNG を qa/shots/ に残す（.gitignore はしないが、コミットはしない）

    python qa/visual.py [--quick] [--langs ja,en,es,pt-BR,de,fr] [--sizes 320x568,360x640]

11.28・D1.24 から 6 つの言語（--langs で絞れる。既定は 6 つ全部）
"""
import argparse
import base64
import json
import os
import sys
import time

from common import browser, safe_output, Report, ROOT
from storage_fuzz import Page

# 384×742 は実機（Galaxy）のアプリの中の広さ（11.51。それまでの大きさはホームが収まらない高さ 701〜807 を通らなかった）
SIZES = [(320, 568), (360, 640), (360, 690), (384, 742), (390, 844), (412, 915), (768, 1024), (1440, 900)]
SHOTS = os.path.join(ROOT, "qa", "shots")

CHECK = r"""((isPlay)=>{const W=innerWidth,H=innerHeight,out=[];
  const vis=e=>{if(e.closest('.hide,[hidden]'))return false;const s=getComputedStyle(e);if(s.visibility==='hidden'||+s.opacity===0||s.display==='none')return false;
    for(let a=e;a;a=a.parentElement){const t=getComputedStyle(a);if(+t.opacity===0||t.display==='none')return false}
    const r=e.getBoundingClientRect();return r.width>0&&r.height>0};
  const name=e=>(e.id?'#'+e.id:'')+(e.className&&typeof e.className==='string'?'.'+e.className.trim().split(/\s+/).join('.'):'')||e.tagName;
  const path=e=>{const p=[];for(let a=e;a&&a!==document.body&&p.length<3;a=a.parentElement)p.unshift(name(a));return p.join(' > ')};
  const texts=[];
  for(const e of document.body.querySelectorAll('*')){
    if(e.closest('#devpanel')&&!window.__DEV)continue;
    if(e.closest('#ghost,.ghost,.dghost,svg,#banner'))continue;
    const own=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());
    if(!own||!vis(e))continue;
    const r=e.getBoundingClientRect();
    const cx=Math.min(W-1,Math.max(0,r.left+r.width/2)),cy=Math.min(H-1,Math.max(0,r.top+r.height/2)),tp=document.elementFromPoint(cx,cy);
    const onTop=!!tp&&(e.contains(tp)||tp.contains(e));
    if(onTop)texts.push([e,r,[...e.getClientRects()].filter(q=>q.width>0&&q.height>0)]);
    if(r.right>W+1||r.left<-1)out.push(['画面の横の外',path(e),e.textContent.trim().slice(0,30),Math.round(r.left),Math.round(r.right)]);
    const s=getComputedStyle(e);
    if((s.overflowX!=='visible'||s.textOverflow==='ellipsis')&&e.scrollWidth>e.clientWidth+1&&e.clientWidth>2)
      out.push(['字が切れる',path(e),e.textContent.trim().slice(0,30),e.scrollWidth,e.clientWidth]);
    // 枠の外へ字がはみ出す（overflow が visible で切れないが、隣にかかる。2026-12-08。みんなの結果の見出し 68px）。
    // ブロックの箱だけ（インラインは clientWidth が 0）。画面の読み上げ用に見えなくしている文（.btnlabel）は除く
    else if(s.overflowX==='visible'&&!e.closest('.btnlabel')&&e.scrollWidth>e.clientWidth+1&&e.clientWidth>2)
      out.push(['字が枠からはみ出す',path(e),e.textContent.trim().slice(0,30),e.scrollWidth,e.clientWidth]);
    // 親が隠している（overflow hidden の祖先の箱から出る）
    for(let a=e.parentElement;a&&a!==document.body;a=a.parentElement){const t=getComputedStyle(a);
      if(t.overflowX==='hidden'||t.overflowX==='clip'||t.overflow==='hidden'){const q=a.getBoundingClientRect();
        if(r.right>q.right+1||r.left<q.left-1){out.push(['箱からはみ出して切れる',path(e),e.textContent.trim().slice(0,30),Math.round(r.right-q.right),path(a)])}
        break}}
  }
  // 重なりは行ごとの箱（getClientRects）で比べる。2 行に折り返したインラインの要素は、外箱（getBoundingClientRect）が 2 行ぶんの幅いっぱいになり、
  // 隣の字に重なって見えるため（2026-12-07。本編の中のデイリーの「#43 · Mon, Dec 7」が 320px で折り返したとき）
  for(let i=0;i<texts.length;i++)for(let j=i+1;j<texts.length;j++){const [a,,la]=texts[i],[b,,lb]=texts[j];
    if(a.contains(b)||b.contains(a))continue;
    let hit=null;
    for(const ra of la)for(const rb of lb){
      const w=Math.min(ra.right,rb.right)-Math.max(ra.left,rb.left),h=Math.min(ra.bottom,rb.bottom)-Math.max(ra.top,rb.top);
      if(w<=1||h<=1)continue;const m=Math.min(ra.width*ra.height,rb.width*rb.height);
      if(w*h>m*0.25&&!hit)hit=[w,h]}
    if(hit)out.push(['重なる',path(a)+' / '+path(b),(a.textContent.trim().slice(0,16))+' / '+(b.textContent.trim().slice(0,16)),Math.round(hit[0]),Math.round(hit[1])])}
  if(document.documentElement.scrollWidth>W+1)out.push(['文書が横に動く',document.documentElement.scrollWidth,W]);
  if(isPlay&&document.documentElement.scrollHeight>H+1)out.push(['問題の画面で縦にスクロール',document.documentElement.scrollHeight,H]);
  return out})(%s)"""

FONT = r"""((k)=>{const L=[...document.querySelectorAll('*')].map(e=>[e,parseFloat(getComputedStyle(e).fontSize)]);
  for(const [e,f] of L)e.style.setProperty('font-size',(f*k)+'px','important');return L.length})(%s)"""

W = 0.5


def main_screens(p):
    """(名前, 問題の画面か, 用意する JS)"""
    return [
        ("ホーム", False, "go('home')"),
        ("問題", True, "go('home');start('course')"),
        ("問題（いちばん長い答え）", True, "go('home');MODE='free';loadPuzzle(FREE.reduce((a,b)=>a.sol.length>=b.sol.length?a:b));go('play')"),
        ("正解の後", True, "go('home');start('course');setTimeout(()=>__solve(),50)"),
        ("ヒントを開いた", True, "go('home');start('course');G.hintStock=5;setTimeout(()=>{document.getElementById('hint').click()},50)"),
        ("ヒント 3（全解答）", True, "go('home');start('course');G.hintStock=5;G.hints[codeOf(cur)]=2;setTimeout(()=>{for(let i=0;i<3;i++)document.getElementById('hint').click()},50)"),
        ("ヒントの確認", True, "go('home');start('course');G.hintStock=5;G.hconf=true;setTimeout(()=>document.getElementById('hint').click(),50)"),
        ("統計", False, "go('stats')"),
        ("遊び方（^ と ! を開く）", False, "go('help');setTimeout(()=>{document.getElementById('hm-pow').click();document.getElementById('hm-fac').click()},50)"),
        ("設定", False, "go('settings')"),
        ("ライセンス", False, "go('licenses')"),
        ("デイリー", True, "go('home');document.getElementById('m-daily').click()"),
        ("デイリーを解いた後", True, "go('home');document.getElementById('m-daily').click();setTimeout(()=>__solve(),80)"),
        # みんなの結果（30 件以上の数字の形）。集計のサーバーには届かないので、Web の見本と同じ数字を入れて描く（2026-12-08）
        ("デイリーを解いた後（みんなの結果）", True, "go('home');document.getElementById('m-daily').click();"
         "setTimeout(()=>{__solve();setTimeout(()=>{aggData={s:412,g:96,s0:268,b:[38,121,147,82,24]};drawAgg();dlyLayout()},900)},80)"),
        ("デイリーのギブアップ確認", True, "go('home');document.getElementById('m-daily').click();setTimeout(()=>document.getElementById('dgiveup').click(),80)"),
        ("デイリーのギブアップ後", True, "go('home');document.getElementById('m-daily').click();setTimeout(()=>dlyGiveUp(),80)"),
        ("デイリーの統計（カレンダー）", False, "go('dailystats')"),
        ("開発者パネル", False, "window.__DEV=1;G.dev=true;devPanelShow(true)"),
    ]


def web_screens():
    return [
        ("問題", True, ""),
        ("正解の後", True, "__p(PUZZLE.sol)"),
        ("正解の後（みんなの結果）", True, "__p(PUZZLE.sol);setTimeout(()=>{aggData=AGG_DEMO.demo;drawAgg();layoutResult()},900)"),
        ("ギブアップ確認", True, "document.getElementById('dgiveup').click()"),
        ("ギブアップ後", True, "giveUp()"),
        ("ヒント（もらう前）", True, "pressHint()"),
        ("ヒント 2", True, "shareCount=2;hintUsed=0;pressHint();pressHint()"),
        ("遊び方（^ と ! を開く）", False, "document.getElementById('dhelp').click();setTimeout(()=>{document.getElementById('hm-pow').click();document.getElementById('hm-fac').click()},50)"),
        ("設定", False, "document.getElementById('dset').click()"),
        ("統計とカレンダー", False, "__p(PUZZLE.sol);setTimeout(()=>document.getElementById('dstats').click(),1200)"),
    ]


def shot(chrome, label):
    os.makedirs(SHOTS, exist_ok=True)
    fn = os.path.join(SHOTS, "".join(c if c.isalnum() or c in "-_." else "_" for c in label)[:120] + ".png")
    data = chrome.ws.call("Page.captureScreenshot", {"format": "png"})["data"]
    with open(fn, "wb") as f:
        f.write(base64.b64decode(data))
    return os.path.relpath(fn, ROOT)


def run_all(rep, chrome, murl, durl, sizes, fonts, langs=("ja", "en")):
    m = Page(chrome, murl)
    d = Page(chrome, durl)
    found = {}
    n = 0
    for (w, h) in sizes:
        chrome.metrics(w, h)
        for fk in fonts:
            for lang in langs:
                for name, is_play, js in main_screens(m):
                    m.open(None, None, query="?lang=" + lang)
                    m.ev("G.hconf=false;" + ("" if name != "ヒントの確認" else ""))
                    m.ev(js)
                    time.sleep((2.4 if "みんな" in name else 1.6) if "解いた" in name or "正解" in name else 0.5)
                    if fk != 1:
                        m.ev(FONT % fk)
                        time.sleep(0.3)
                    r = m.ev(CHECK % json.dumps(is_play)) or []
                    r += [["JS エラー", x] for x in m.errs()]
                    n += 1
                    if r:
                        key = ("本編", name, fk)
                        lab = "main_%s_%dx%d_%s_f%s" % (name, w, h, lang, fk)
                        found.setdefault(key, []).append(("%dx%d %s" % (w, h, lang), r[:4], shot(chrome, lab) if len(found.get(key, [])) < 2 else ""))
                for dark in (0, 1):
                    for name, is_play, js in web_screens():
                        store = json.dumps({"v": 1, "days": {}, "cur": None, "set": {"easy": 0, "tap": 0, "dark": dark, "sfx": 1, "fx": 1, "lang": lang}})
                        d.open(None, store, query="")
                        d.ev(js)
                        time.sleep((2.4 if "みんな" in name else 1.8) if ("正解" in name or "統計" in name) else 0.5)
                        if fk != 1:
                            d.ev(FONT % fk)
                            time.sleep(0.3)
                        r = d.ev(CHECK % json.dumps(is_play)) or []
                        r += [["JS エラー", x] for x in d.errs()]
                        n += 1
                        if r:
                            key = ("Web", name, fk)
                            lab = "web_%s_%dx%d_%s_%s_f%s" % (name, w, h, lang, "dark" if dark else "light", fk)
                            found.setdefault(key, []).append(("%dx%d %s %s" % (w, h, lang, "黒" if dark else "白"), r[:4], shot(chrome, lab) if len(found.get(key, [])) < 2 else ""))
    return found, n


def main():
    safe_output()
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--fonts", action="store_true", help="字の大きさ 1.3・2 倍だけ")
    ap.add_argument("--langs", default="ja,en,es,pt-BR,de,fr", help="言語（, で区切る）")
    ap.add_argument("--sizes", default="", help="画面の大きさ（320x568,360x640 のように。既定は 8 つ）")
    a = ap.parse_args()
    rep = Report("見た目")
    with browser(8830) as (chrome, murl, durl):
        chrome.on_new_document(r"""addEventListener('DOMContentLoaded',()=>{if(typeof PUZZLE==='undefined')return;window.__p=function(s){clearAll();let i=0;
          for(const ch of s.replace(/\s+/g,'')){if(/[0-9]/.test(ch)){i++}else if(ch==='('){put('lp',i);i++}
          else if(ch===')'){put('rp',i);i++}else if(ch==='!'){put('!',i);i++}else{put(ch,i);i++}}render()}});""")
        langs = [x for x in a.langs.split(",") if x]
        sizes = [tuple(int(v) for v in x.split("x")) for x in a.sizes.split(",") if x]
        if a.fonts:
            found, n = run_all(rep, chrome, murl, durl, sizes or [(360, 640), (390, 844)], [1.3, 2], langs)
        else:
            found, n = run_all(rep, chrome, murl, durl, sizes or (SIZES[:2] if a.quick else SIZES), [1], langs)
        for (page, name, fk), lst in sorted(found.items()):
            kinds = sorted({x[0] for _, r, _ in lst for x in r})
            rep.bug("C", "%s「%s」%s: %s（%d 通り。例 %s）" % (page, name, "" if fk == 1 else "字 %s 倍" % fk, "・".join(kinds), len(lst), lst[0][0]),
                    [(s, r, p) for s, r, p in lst[:3]])
        rep.ok("見た目: %d 画面を見た" % n, n)
    return rep.summary()


if __name__ == "__main__":
    sys.exit(main())
