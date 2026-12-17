# -*- coding: utf-8 -*-
"""階乗を重ねない（D0.9。本編 7.9・GAME-SPEC 2-4・4-3 と同じ決まり。本編の文を 1 文字も変えずに写してある）。

「数字 ! ) !」の ) を外す・別の枠へ運ぶ・タップ配置で消すと、! が隣り合って「!!」になっていた
（置くときは canPut が止めるが、外した後の列は誰も見ていなかった）。
- 外した・運んだ後に !! が残っていたら、後ろの ! も一緒に外す（dropFacRun）。手数には数えない
- parse は ! の連続を読まない（!! のある列は「この式は計算できません」）
- ( 3! )! の括弧は、要る括弧なので薄くしない
操作は本物のマウス（CDP）で行う。外へ出す・運ぶと、タップ配置で押して消す（D0.13 で設定から選べるようになった）を見る。最後に、置く・外す・運ぶを数万手ぶん歩いて、どの列も決まりを満たすことを見る。
"""
import time

from uiharness import daily_ui as dui

NAME = "階乗を重ねない（!! を作らせない）"

PLACE = """
window.__place=function(s){
  clearAll();let i=0;
  for(const ch of s.replace(/\\s+/g,'')){
    if(/[0-9]/.test(ch)){i++;}
    else if(ch==='('){put('lp',i);i++;}
    else if(ch===')'){put('rp',i);i++;}
    else if(ch==='!'){put('!',i);i++;}
    else {put(ch,i);i++;}
  }
  render();
  return __toks();
};
window.__toks=()=>T().map(t=>t.t==='num'?'n':t.t==='op'?t.v:t.t==='fac'?'!':t.t==='lp'?'(':')').join(' ');
window.__digits=d=>{T().filter(t=>t.t==='num').forEach((t,i)=>{t.v=+d[i]})};
"""
# 置く・外す・運ぶを、ページの本物の関数で、操作の処理（onUp・タップ）と同じ順に呼んで歩く
WALK = r"""(function(steps){
  const CH={num:'n',op:'o',fac:'f',lp:'(',rp:')'}, KIND={op:'+',fac:'!',lp:'lp',rp:'rp'};
  const ser=()=>T().map(t=>CH[t.t]).join('');
  const bad=s=>{if(s.includes('ff'))return '!!';
    if((s.match(/\(/g)||[]).length>4||(s.match(/\)/g)||[]).length>4)return '括弧が 4 つを超える';
    for(let i=0;i<s.length;i++){const a=s[i-1],c=s[i],b=s[i+1];
      if(c==='f'&&!(a==='n'||a===')'))return '! の前';
      if(c==='('&&!(b==='n'||b==='('))return '( の後';
      if(c===')'&&!(a==='n'||a==='f'||a===')'))return ') の前';
      if(c==='o'&&(!(a==='n'||a==='f'||a===')')||!(b==='n'||b==='(')))return '演算子の前後'}
    return null};
  let seed=20261010;const rnd=n=>{seed=(seed*1103515245+12345)%2147483648;return seed%n};
  const seen=new Set(),broken=[];let cut=0,unread=0,wrap=0,unwrap=0;
  clearAll();
  for(let k=0;k<steps;k++){
    if(k%400===0)clearAll();
    const movable=T().filter(t=>t.t!=='num'), r=rnd(10);
    if(r<5||!movable.length){                       // 置く
      const kind=['+','!','lp','rp','!','rp','lp'][rnd(7)], live=[...livePositions(kind)];
      if(live.length){const p=live[rnd(live.length)],n0=T().length;put(kind,p);if(T().length===n0+3)wrap++}
    }else{
      const tk=movable[rnd(movable.length)], n0=T().length;
      if(r<8){const pr=facPair(tk.id);dropTok(tk.id);dropIds(pr);if(pr.length)unwrap++;   // 外す（外へ出す・タップで消す）
        const n1=T().length;dropFacRun();if(T().length<n1)cut++}
      else{const live=[...livePositions(KIND[tk.t])];                        // 運ぶ
        if(live.length){const p=live[rnd(live.length)],was=T().findIndex(x=>x.id===tk.id),ins=was<p?p-1:p;
          const pr=facPair(tk.id);dropTok(tk.id);put(KIND[tk.t],ins);dropIds(pr);if(pr.length)unwrap++;
          const n1=T().length;dropFacRun();if(T().length<n1)cut++}}
    }
    const s=ser();seen.add(s);const b=bad(s);if(b&&broken.length<5)broken.push([s,b]);
    // 演算子が 3 つそろっていて括弧が合っている列は、式として読める（!! が無いので）
    if(s.split('o').length===4){const m=match();if(Object.values(m).every(x=>x!==null)&&!parse(T()))unread++}
  }
  clearAll();render();
  return {broken,states:seen.size,cut,unread,wrap,unwrap}})(__STEPS__)"""


def mouse(ui, typ, x, y):
    ui.c.ws.call("Input.dispatchMouseEvent",
                 {"type": typ, "x": x, "y": y, "button": "left",
                  "buttons": 1 if typ != "mouseReleased" else 0, "clickCount": 1})


def center(ui, sel):
    return ui.ev("(()=>{const b=document.querySelector(%r).getBoundingClientRect();"
                 "return [b.left+b.width/2,b.top+b.height/2]})()" % sel)


def drag(ui, src, dest):
    """src（セレクタ）をつまんで、dest（セレクタか座標を返す関数）で離す"""
    x, y = center(ui, src)
    mouse(ui, "mousePressed", x, y)
    mouse(ui, "mouseMoved", x, y - 6)
    time.sleep(0.45)                                   # 枠が開き終わるのを待つ
    tx, ty = dest() if callable(dest) else center(ui, dest)
    for k in range(1, 6):
        mouse(ui, "mouseMoved", x + (tx - x) * k / 5, (y - 6) + (ty - (y - 6)) * k / 5)
        time.sleep(0.03)
    mouse(ui, "mouseReleased", tx, ty)
    time.sleep(0.5)


def run(ui):
    start, rows = dui.page_data()
    ui.open(date=start.isoformat())
    ui.ev(PLACE)
    BASE = "( n n ! ) ! n n"
    above = lambda: ui.ev("(()=>{const r=$('field').getBoundingClientRect();return [r.left+r.width/2,r.top-70]})()")  # noqa: E731
    RP = "#expr .tok.rp"

    # ══ 報告の手順: ( 1 2! )! 3 4 の ) を、盤の外へ出す ══
    ui.check("組んだ形（置くだけでは !! にならない）", ui.ev("__place('(12!)!34')"), BASE)
    # 11.57・D1.39: すぐ前の ! の右には置ける（括弧で囲んでから置く。ケース fac_wrap）。! の左には今までどおり置けない
    ui.check("! の左には ! を置けない・すぐ前の ! の右は置ける（11.57。括弧で囲む）（canPut）",
             ui.ev("[canPut('!',3),canPut('!',4),canPut('!',6)]"), [False, True, True])
    m0 = ui.ev("moves")
    drag(ui, RP, above)
    ui.check(") を盤の外へ出す: 後ろの ! も一緒に外れて、!! が残らない", ui.ev("__toks()"), "( n n ! n n")
    ui.check("外へ出すのは手数に数えない（一緒に消えた ! も）", ui.ev("moves") - m0, 0)
    ui.check_no_errors(") を外へ出して JS エラー 0")

    # ══ ) を別の枠へ運ぶ ══
    ui.ev("__place('(12!)!34')")
    m0 = ui.ev("moves")
    drag(ui, RP, ".zone.live[data-p='8']")
    ui.check(") を式の右端へ運ぶ: 運び終えた後に、後ろの ! が外れる（運んだ ) は残る）", ui.ev("__toks()"), "( n n ! n n )")
    ui.check("運ぶのは 1 手（一緒に消えた ! は数えない）", ui.ev("moves") - m0, 1)

    # ══ 元の場所へ戻しただけでは、! は消えない ══
    ui.ev("__place('(12!)!34')")
    live = ui.ev("(()=>{const rp=T().find(t=>t.t==='rp');return [T().indexOf(rp),[...livePositions('rp')]]})()")
    ui.check("運べる枠に、今の場所のすぐ右がある（そこへ置くと列は変わらない）", [live[0], live[0] + 1 in live[1]], [4, True])
    drag(ui, RP, ".zone.live[data-p='4']")   # 元の位置の枠（11.4・D1.8 から、つまんだ記号のすぐ左に 1 つだけ開く。11.3 までは右隣の 5 が同じ所だった）
    ui.check(") をつまんで元の場所へ戻す: 列はそのまま（! は 2 つとも残る）", ui.ev("__toks()"), BASE)
    drag(ui, RP, lambda: center(ui, RP))
    ui.check(") をつまんで、そのまま離す: 列はそのまま", ui.ev("__toks()"), BASE)

    # ══ タップ配置で消す（D0.13。設定のスイッチで切り替える）══
    ui.check("はじめはドラッグで置く（タップ配置はオフ）", ui.ev("tapMode"), False)
    ui.ev("document.getElementById('t-tap').click()")
    ui.ev("__place('(12!)!34')")
    x, y = center(ui, RP)
    mouse(ui, "mousePressed", x, y)
    mouse(ui, "mouseReleased", x, y)
    time.sleep(0.3)
    ui.check("タップ配置で ) を押して消す: 後ろの ! も一緒に外れる", [ui.ev("tapMode"), ui.ev("__toks()")], [True, "( n n ! n n"])
    ui.ev("document.getElementById('t-tap').click()")
    ui.check("ドラッグに戻す", ui.ev("tapMode"), False)

    # ══ ほかの外し方は、今までどおり ══
    ui.ev("__place('(12!)!34')")
    drag(ui, "#expr .tok.lp", above)
    ui.check("( を外へ出す: ( だけが外れる", ui.ev("__toks()"), "n n ! ) ! n n")
    ui.ev("__place('(12!)!34')")
    drag(ui, "#expr .tok.fac", above)
    ui.check("内側の ! を外へ出す: その ! だけが外れる", ui.ev("__toks()"), "( n n ) ! n n")
    ui.ev("__place('(1+2)!34')")
    drag(ui, RP, above)
    ui.check("! が 1 つだけのとき: ) を外しても ! は残る", ui.ev("__toks()"), "( n + n ! n n")
    ui.check("入れ子: ( ( 1! )! )! の内側の ) を外すと、! が 1 つ外れるだけ",
             ui.ev("(()=>{__place('((1!)!)!234');const rp=T().find(t=>t.t==='rp');dropTok(rp.id);dropFacRun();return __toks()})()"),
             "( ( n ! ) ! n n n")
    ui.check("dropFacRun は、!! が無ければ何も外さず、位置もそのまま返す",
             ui.ev("(()=>{__place('(12!)!34');const f=dropFacRun();return [__toks(),[0,3,7,null].map(f)]})()"),
             [BASE, [0, 3, 7, None]])
    ui.check("dropFacRun が返す関数は、外した ! より後ろの位置を 1 つ詰める",
             ui.ev("(()=>{__place('(12!)!34');dropTok(T().find(t=>t.t==='rp').id);const f=dropFacRun();"
                   "return [0,3,4,5,6,null].map(f)})()"), [0, 3, 4, 4, 5, None])

    # ══ !! のある列は、式として読まない ══
    ui.ev("__place('1!+2+3+4');__digits('6823')")
    ui.check("parse: 3 ! ! は読まない。( 3! )! は読めて 720",
             ui.ev("(()=>{const n={id:1,t:'num',v:3},f=()=>({id:9,t:'fac'}),v=a=>a?String(ev(a).n):null;"
                   "return [v(parse([n,f(),f()])),v(parse([{id:2,t:'lp'},n,f(),{id:3,t:'rp'},f()])),v(parse([n,f()]))]})()"),
             [None, "720", "6"])
    ui.ev("__place('6!+8+2-3!');T().push({id:uid++,t:'fac'});render()")
    ui.check("!! を直に組んだ列（6! + 8 + 2 − 3!!）: 計算できない扱いで、正解にならない",
             [ui.ev("__toks()"), ui.text("eq"), ui.text("sub"), ui.ev("solved"), ui.ev("$('eq').classList.contains('hit')"),
              ui.ev("playing()")],
             ["n ! + n + n - n ! !", "この式は計算できません", "0 で割る、階乗が大きすぎる、などの理由です", False, False, True])

    # ══ ( 3! )! の括弧は、要る括弧なので薄くしない ══
    ui.ev("__place('6!+8+2+(3!)!');__digits('6823');render()")
    ui.check("6! + 8 + 2 + ( 3! )!: 値は 1450。括弧は薄くならない（外すと !! になり、同じ式として読めないため）",
             [ui.text("eq"), ui.ev("document.querySelectorAll('#expr .tok.dead').length")], ["1450", 0])
    ui.ev("__place('(6!)+8+2+3');__digits('6823');render()")
    ui.check("( 6! ) + 8 + 2 + 3: 要らない括弧は、今までどおり薄くなる",
             [ui.text("eq"), ui.ev("document.querySelectorAll('#expr .tok.dead').length")], ["733", 2])

    # ══ グレーの括弧の文は、式の下に出さない（11.32・D1.28。遊び方で説明する）══
    ui.check("グレーの括弧があっても、式の下（#sub）は空・注意の色でもない。括弧のグレーは今のまま（11.32）",
             [ui.text("sub"), ui.ev("$('sub').className"), ui.ev("document.querySelectorAll('#expr .tok.dead.lp,#expr .tok.dead.rp').length")],
             ["", "sub", 2])
    ui.check("グレーの括弧の文のキー（read.dead_paren）は、6 つの言語のどの辞書にも無い（11.32）",
             ui.ev("Object.entries(STR_CORE).filter(([,d])=>'read.dead_paren' in d).map(([l])=>l)"), [])

    # ══ 数万手ぶん歩いて、どの列も決まりを満たす ══
    w = ui.ev(WALK.replace("__STEPS__", "40000"))
    ui.check("置く・外す・運ぶを 4 万手: 決まりに反する列（!! など）が 1 つも出ない", w["broken"], [])
    ui.check("4 万手のあいだ、演算子が 3 つそろって括弧が合った列は、どれも式として読める", w["unread"], 0)
    ui.check("歩きが空振りしていない（通った列が 5,000 種類より多く、! を一緒に外した回・括弧で囲んだ回・括弧の組を外した回が 100 回より多い）",
             [w["states"] > 5000, w["cut"] > 100, w["wrap"] > 100, w["unwrap"] > 100], [True] * 4)
    ui.check_no_errors()
