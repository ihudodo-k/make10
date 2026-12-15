# -*- coding: utf-8 -*-
"""ケースから使う道具一式。

判定は**できるだけ DOM の見える値**で取る（`ui.text("cnum")` など）。
内部の変数を直接読むのは、画面に出ていないもの（保存データの選別結果など）と、
盤面を組むところに限る ―― 見えている文字で判定しないと、
「変数は正しいのに画面には出ていない」を見落とす（4.5 → 4.6 で 1 度やった）。
"""
import hashlib
import json
import time


def nav_js(nav):
    """端末の言語の差し替え（11.27）。nav は文字（navigator.language。languages はそれ 1 つ）か、並び（languages。language は先頭）"""
    lst = list(nav) if isinstance(nav, (list, tuple)) else ([nav] if nav else [])
    return (json.dumps(lst[0] if lst else ""), json.dumps(lst))


# 保存データを仕込む種まき script。読み込みのたびに本体より先に走る。
# JS エラーは window.__ERRS に、トーストは window.__TOASTS に溜める
SEED = """
window.__ERRS=[];
window.__TOASTS=[];
addEventListener('error',e=>__ERRS.push('error: '+(e.message||e)));
addEventListener('unhandledrejection',e=>__ERRS.push('reject: '+e.reason));
(function(){
  const o=console.error;
  console.error=function(){__ERRS.push('console.error: '+[].join.call(arguments,' '));
    o.apply(console,arguments)};
})();
%(nav)s
try{
  localStorage.removeItem(%(key)s);
  localStorage.removeItem(%(key)s+".broken");   // 壊れた保存の退避（11.24）も、開くたびに消す
  %(seed)s
}catch(e){}
%(daily)s
%(now)s
// 集計のサーバー（api.make10.app）へは送らない（9.2）。要求は window.__AGG に溜め、返事は window.__AGG_REPLY
// （{status, body}）があればそれを返し、無ければ通信できないときと同じに失敗させる。本物のサーバーに試しの数を残さない
window.__AGG=[];
window.__AGG_REPLY=%(agg)s;
(function(){
  const of=window.fetch;
  window.fetch=function(u,o){
    if(String(u).startsWith("https://api.make10.app/")){
      __AGG.push({url:String(u),method:(o&&o.method)||"GET",body:(o&&o.body)||null});
      const r=window.__AGG_REPLY;
      if(!r)return Promise.reject(new TypeError("offline (harness)"));
      return Promise.resolve({ok:r.status===200,status:r.status,json:async()=>JSON.parse(JSON.stringify(r.body))});
    }
    return of.apply(this,arguments);
  };
})();
"""

# デイリーの保存のキー（8.9。Web のデイリーと同じ。DAILY-SPEC 21-3）。ui.open() は既定で消してから開く
DAILY_KEY = "make10.daily.v1"

# 端末の時計を固定の時刻から進める（8.9。デイリーの「今日」を決めるため）。Date.now() と引数なしの new Date() だけを
# 差し替え、時刻の進み方は本物のまま（経過時間の計算が変わらない）
NOW = """
(function(){
  const D=Date, off=%(ms)d-D.now();
  class FD extends D{constructor(...a){if(a.length)super(...a);else super(D.now()+off)}
    static now(){return D.now()+off}}
  window.Date=FD;
})();
"""

# 解答例どおりに記号を置いて解く。数字は最初から並んでいるので読み飛ばす。
# put() は canPut() を通さないが、置く場所は解答例そのものなので合法な並びになる
SOLVE = """
window.__solve=function(){
  let i=0;
  for(const ch of cur.sol.replace(/\\s+/g,'')){
    if(/[0-9]/.test(ch)){i++;}
    else if(ch==='('){put('lp',i);i++;}
    else if(ch===')'){put('rp',i);i++;}
    else if(ch==='!'){put('!',i);i++;}
    else {put(ch,i);i++;}
  }
  render();
  return $('eq').textContent+'|'+$('sub').textContent;
};
(function(){
  const o=window.toast;
  window.toast=function(m){__TOASTS.push(m);return o.apply(this,arguments)};
})();
"""

SAVE_KEY = "make10.progress.v4"


class Fail(Exception):
    pass


# 開発者の合い言葉の代わりに、ケースの中だけで使う文字列とその SHA-256（11.49。enter_dev()）。本物の合い言葉とは関係が無い
DEV_TEST_KEY = "ケースだけの鍵 Case Key 11.49"
DEV_TEST_HASH = hashlib.sha256(DEV_TEST_KEY.encode("utf-8")).hexdigest()

class UI:
    def __init__(self, chrome, url, results, viewport):
        self.c = chrome
        self.url = url
        self.results = results
        self.viewport = viewport      # "normal" / "compact"
        self._seed_id = None
        self.case = ""

    # ── 開く ───────────────────────────────────────────────
    def open(self, save=None, lang="ja", nav=None, daily=None, keep_daily=False, now=None, agg=None, hconf=False, query=None):
        """保存データを仕込んでから開き直す。save=None なら保存データ無し。save が文字なら、そのまま入れる（11.24）。
        壊れた保存の退避（make10.progress.v4.broken）は、開くたびに消す

        lang … 表示する言語を ?lang= で固定する（7.6）。**既定は日本語に固定** ―― ケースの期待値は
               日本語の文で書いてあり、headless Chrome の言語（en-US）に左右させないため。
               None なら ?lang= を付けない（言語の決め方そのものを見るケース用）
        nav  … navigator.language をこの値に差し替えてから読み込む（None なら触らない）
        daily … デイリーの保存（make10.daily.v1）に入れる中身（8.9。dict か、そのまま入れる文字列）。
               None なら消して開く。keep_daily=True なら消さずに、前に開いたときの保存のまま開く
        now  … 端末の時計をこの時刻（1970 年からのミリ秒）から進める（8.9。None なら本物の時計）
        agg  … 集計のサーバーの返事 {"status": 200, "body": {…}}（9.2）。None なら通信できないときと同じに失敗する。
               要求は送らずに window.__AGG に溜まる
        hconf … ヒント前の確認（11.20。G.hconf）。**既定は False** ―― 開いた後に G.hconf=false にする（保存はしない）。
               ほかのケースは丸ボタンを押してすぐヒントが開く前提で書いてあるため。None なら保存のまま（既定はオン）。
               確認そのものを見るケース（hint_confirm）だけが None で開く
        query … URL に足す値（11.53。たとえば "c=ABCDE"。?lang= の後ろに & でつなぐ。lang=None なら ? で始める）
        save の dict に "dev": True があり "devGate" が無ければ、"devGate": 1 を足す（11.49。印の無い保存の開発者は、ゲームが 1 回だけ開発者で
        なくすため。開発者として開くケースの書き方は今までどおりでよい）。印の無い古い保存そのものを見るときは、文字で渡す"""
        seed = ""
        if isinstance(save, dict) and save.get("dev") is True and "devGate" not in save:
            save = {**save, "devGate": 1}
        if save is not None:
            # 文字なら、そのまま入れる（11.24。途中で切れた JSON など、壊れた保存を入れるため）
            seed = "localStorage.setItem(%s,%s);" % (
                json.dumps(SAVE_KEY),
                json.dumps(save if isinstance(save, str) else json.dumps(save, ensure_ascii=False)))
        dseed = ""
        if daily is not None:
            body = daily if isinstance(daily, str) else json.dumps(daily, ensure_ascii=False)
            dseed = "try{localStorage.setItem(%s,%s)}catch(e){}" % (json.dumps(DAILY_KEY), json.dumps(body))
        elif not keep_daily:
            dseed = "try{localStorage.removeItem(%s)}catch(e){}" % json.dumps(DAILY_KEY)
        # 種まきは Chrome 1 つにつき 1 本だけにする（8.9）。前のケースや版の照合（check_version）の道具が残した種は、
        # 読み込みのたびに先に走る。今までは後から足した種が保存を上書きするので困らなかったが、keep_daily の
        # 「消さずに開く」は、残った種がデイリーの保存を消してしまい成り立たない
        old = getattr(self.c, "_make10_seed", None)
        if old:
            self.c.remove_on_new_document(old)
        self._seed_id = self.c._make10_seed = self.c.on_new_document(
            SEED % {"key": json.dumps(SAVE_KEY), "seed": seed,
                    "daily": dseed, "now": "" if now is None else NOW % {"ms": now},
                    "agg": json.dumps(agg),
                    "nav": "" if nav is None else
                    "Object.defineProperty(navigator,'language',{get:()=>%s,configurable:true});"
                    "Object.defineProperty(navigator,'languages',{get:()=>%s,configurable:true});"
                    % nav_js(nav)})
        q = ["lang=" + lang] if lang else []
        if query:
            q.append(query)
        self.c.goto(self.url + ("?" + "&".join(q) if q else ""))
        self.c.ev(SOLVE)
        if hconf is False:
            self.c.ev("typeof G==='object'&&(G.hconf=false)")

    # ── 開発者（11.49）──────────────────────────────────────
    def enter_dev(self, text=None):
        """共有コードの入れ物に合い言葉を入れて「開く」を押し、開発者にする。本物の合い言葉は使わない ―― ゲームの devKey() を、
        ケースだけの文字列 DEV_TEST_KEY の SHA-256 に差し替えてから入れる（text を渡せば、その文字列を入れる）。押した後の G.dev を返す"""
        self.c.ev("devKey=()=>%s" % json.dumps(DEV_TEST_HASH))
        self.c.ev("$('codein').value=%s;$('codego').click()" % json.dumps(DEV_TEST_KEY if text is None else text))
        for _ in range(40):
            if self.c.ev("G.dev"):
                break
            time.sleep(0.05)
        return self.c.ev("G.dev")

    def reset_progress(self):
        """進捗をリセット（11.50 から開発者パネルのボタン #dv-progreset だけ。2 回押し）。パネルを開かずに、ボタンを 2 回押す"""
        self.click("dv-progreset")
        self.click("dv-progreset")

    # ── 読む ───────────────────────────────────────────────
    def ev(self, expr):
        return self.c.ev(expr)

    def text(self, el_id):
        """見えている文字。要素が無ければ None を返す（非表示は空文字と区別する）"""
        return self.c.ev("(function(){const e=$(%s);return e?e.textContent:null})()"
                         % json.dumps(el_id))

    def visible(self, el_id):
        return self.c.ev(
            "(function(){const e=$(%s);if(!e)return false;"
            "const s=getComputedStyle(e);"
            "return s.display!=='none'&&s.visibility!=='hidden'&&e.offsetHeight>0})()"
            % json.dumps(el_id))

    def click(self, el_id):
        self.c.ev("$(%s).click()" % json.dumps(el_id))
        time.sleep(0.12)

    def pick_lang(self, v):
        """設定の言語の一覧から v（auto / ja / en / es / pt-BR / de / fr）を選ぶ（11.27）。一覧が閉じていれば行を押して開く"""
        self.c.ev("(()=>{if($('t-lang-list').hidden)$('t-lang').click();$(%s).click()})()" % json.dumps("t-lang-" + v))
        time.sleep(0.12)

    def errors(self):
        return self.c.ev("__ERRS")

    def toasts(self):
        return self.c.ev("__TOASTS")

    def scrolls(self):
        """問題画面はスクロールを発生させない（CLAUDE.md 画面のルール）"""
        return self.c.ev(
            "document.documentElement.scrollHeight>innerHeight+1")

    # ── 解く ───────────────────────────────────────────────
    def solve(self, wait=1.0):
        """今の問題を解答例どおりに解いて win() の発火を待つ。
        戻り値は #eq と #sub の文字（"10|" になるはず。11.17 から #sub は空）"""
        r = self.c.ev("__solve()")
        time.sleep(wait)
        return r

    def solved_text(self):
        """今の問題を solve() で解いた直後に #eq|#sub に出るはずの文字（GAME-SPEC 8 章）。
        6.6 で「お見事」をやめ、段階によらず常に「正解」だった。11.17 で「正解」を出さなくなり、#sub は空"""
        return "10|"

    # ── 判定 ───────────────────────────────────────────────
    def check(self, name, got, want):
        ok = got == want
        self.results.append((ok, self.viewport, self.case, name, got, want))
        return ok

    def check_no_errors(self, name="JS エラー 0"):
        return self.check(name, self.errors(), [])
