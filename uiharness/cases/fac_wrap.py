# -*- coding: utf-8 -*-
"""2 つ目の ! は括弧で囲んで置き、「( A! )!」のどちらかの ! を外すと括弧も外す（11.57・D1.39。GAME-SPEC 4-2）。

- 付ける: すぐ前の ! の右に ! を置くと、すぐ前の ! が掛かっている所の全体を括弧で囲んでから、その右に置く
  （3! → ( 3! )!・( 2 + 1 )! → ( ( 2 + 1 )! )!・2 + 3! → 2 + ( 3! )!）。ドラッグでもタップ配置でも
- 括弧はトレイの ( と ) から 1 つずつ。どちらかが残っていなければ置けない（枠が開かない）
- 外す: 「( A! )!」（A は数 1 つか、括弧のまとまり）のどちらかの ! を、外へ出す・運ぶ・タップで消すと、外側の括弧の組も外れる。
  自分で置いた括弧でも同じ（形で決める）。外れた括弧はトレイに戻る
- 括弧を先に外したときは、今までの「!! を残さない」（dropFacRun）が効く
- 手数: 置く 1 回は 1 手（付いた括弧は数えない）。外へ出す・タップで消すは 0 手、運ぶは 1 手（今までどおり）
- 計算: ( 3! )! = 720。( 4! )! は 12! を超えるので計算できない。( A! )! の括弧は薄くならない
Web のデイリーは daily_cases/fac_wrap.py が、開き方だけを替えて同じ run() を回す（本編と Web で同じ）。
操作は本物のマウス（CDP）で行う。
"""
import time

NAME = "2 つ目の ! は括弧で囲む・外すと括弧も外れる"

PLACE = """
window.__place=function(s,d){
  clearAll();if(d)__digits(d);let i=0;   // d: 数字を先に差し替える（組んだ途中で、元の数字のまま 10 になって正解にならないように）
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
window.__left=()=>[PAREN_STOCK-cnt('lp'),PAREN_STOCK-cnt('rp')];
"""


def mouse(ui, typ, x, y):
    ui.c.ws.call("Input.dispatchMouseEvent",
                 {"type": typ, "x": x, "y": y, "button": "left",
                  "buttons": 1 if typ != "mouseReleased" else 0, "clickCount": 1})


def center(ui, sel):
    return ui.ev("(()=>{const b=document.querySelector(%r).getBoundingClientRect();"
                 "return [b.left+b.width/2,b.top+b.height/2]})()" % sel)


def tap(ui, sel):
    x, y = center(ui, sel)
    mouse(ui, "mousePressed", x, y)
    mouse(ui, "mouseReleased", x, y)
    time.sleep(0.3)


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


def set_tap(ui, on):
    ui.ev("held=null;tapMode=%s;render()" % ("true" if on else "false"))


def fac_sel(ui, k):
    """左から k 番目（0 から）の ! のセレクタ"""
    return "#expr .tok[data-id='%d']" % ui.ev("T().filter(t=>t.t==='fac')[%d].id" % k)


def run_body(ui):
    ui.ev(PLACE)
    FAC = "#tray .chip[data-op='!']"
    above = lambda: ui.ev("(()=>{const r=$('field').getBoundingClientRect();return [r.left+r.width/2,r.top-70]})()")  # noqa: E731
    set_tap(ui, False)

    # ══ 付ける: ドラッグ ══
    ui.check("1! 2 3 4: すぐ前の ! の右（位置 2）に置ける・! の左（位置 1）には置けない・置ける場所の一覧に入る",
             [ui.ev("__place('1!234')"), ui.ev("canPut('!',2)"), ui.ev("canPut('!',1)"), ui.ev("livePositions('!').has(2)")],
             ["n ! n n n", True, False, True])
    m0 = ui.ev("moves")
    x, y = center(ui, FAC)
    mouse(ui, "mousePressed", x, y)
    mouse(ui, "mouseMoved", x, y - 6)
    time.sleep(0.45)
    ui.check("ドラッグ中: ! の右の枠が置き場所として開く（live）", ui.ev("!!document.querySelector(\"#expr .zone.live[data-p='2']\")"), True)
    tx, ty = center(ui, "#expr .zone.live[data-p='2']")
    for k in range(1, 6):
        mouse(ui, "mouseMoved", x + (tx - x) * k / 5, (y - 6) + (ty - (y - 6)) * k / 5)
        time.sleep(0.03)
    mouse(ui, "mouseReleased", tx, ty)
    time.sleep(0.5)
    ui.check("ドラッグで ! の右に置く: 1! → ( 1! )!・1 手・括弧がトレイから 1 つずつ減る",
             [ui.ev("__toks()"), ui.ev("moves") - m0, ui.ev("__left()")], ["( n ! ) ! n n n", 1, [3, 3]])
    ui.check_no_errors("ドラッグで囲んで JS エラー 0")

    # ══ 付ける: タップ配置 ══
    set_tap(ui, True)
    ui.ev("__place('1+2!34')")
    m0 = ui.ev("moves")
    tap(ui, FAC)
    ui.check("タップ配置で ! を選ぶ: 2! の右（位置 4）の枠が開く", [ui.ev("held"), ui.ev("!!document.querySelector(\"#expr .zone.live[data-p='4']\")")], ["!", True])
    tap(ui, "#expr .zone.live[data-p='4']")
    ui.check("タップ配置: 1 + 2! → 1 + ( 2! )!・1 手", [ui.ev("__toks()"), ui.ev("moves") - m0], ["n + ( n ! ) ! n n", 1])
    for src, want, note in (("(1+2)!34", "( ( n + n ) ! ) ! n n", "( 1 + 2 )! → ( ( 1 + 2 )! )!（掛かっている所の全体）"),
                            ("1!234", "( n ! ) ! n n n", "式の頭"),
                            ("1234!", "n n n ( n ! ) !", "式の終わり")):
        ui.ev("__place(%r)" % src)
        p = ui.ev("T().findIndex(t=>t.t==='fac')+1")
        tap(ui, FAC)
        tap(ui, "#expr .zone.live[data-p='%d']" % p)
        ui.check("タップ配置: " + note, ui.ev("__toks()"), want)
    set_tap(ui, False)

    # ══ 括弧の残り ══
    ui.check("括弧の残り 1 つずつ（( 3 つ・) 3 つ置いてある）: 置ける。置いた後は 0 と 0",
             [ui.ev("__place('(((1!)2)3)4')"), ui.ev("__left()"), ui.ev("canPut('!',5)"),
              ui.ev("(()=>{put('!',5);return [__toks(),__left()]})()")],
             ["( ( ( n ! ) n ) n ) n", [1, 1], True, ["( ( ( ( n ! ) ! ) n ) n ) n", [0, 0]]])
    ui.check("( が残っていない（4 つ置いてある）: 置けない・置ける場所の一覧にも無い",
             [ui.ev("__place('((((1!)2)3)4')"), ui.ev("__left()"), ui.ev("canPut('!',6)"), ui.ev("livePositions('!').has(6)")],
             ["( ( ( ( n ! ) n ) n ) n", [0, 1], False, False])
    ui.check(") が残っていない（4 つ置いてある）: 置けない",
             [ui.ev("__place('(1!)2)3)4)')"), ui.ev("__left()"), ui.ev("canPut('!',3)")],
             ["( n ! ) n ) n ) n )", [3, 0], False])
    ui.ev("__place('((((1!)2)3)4')")
    set_tap(ui, True)
    tap(ui, FAC)
    ui.check("( が残っていないとき、タップ配置で ! を選んでも 1! の右の枠は開かない",
             ui.ev("!!document.querySelector(\"#expr .zone.live[data-p='6']\")"), False)
    set_tap(ui, False)
    ui.check("対の無い ) の右の ! の右には置けない（掛かっている所が決まらない）",
             [ui.ev("__place('1)!234')"), ui.ev("canPut('!',3)")], ["n ) ! n n n", False])

    # ══ 外す: ( 1! )! のどちらの ! でも ══
    for k, name in ((1, "外側"), (0, "内側")):
        ui.ev("__place('(1!)!234')")
        m0 = ui.ev("moves")
        drag(ui, fac_sel(ui, k), above)
        ui.check("( 1! )! の%sの ! を外へ出す: 1!・括弧がトレイに戻る・0 手" % name,
                 [ui.ev("__toks()"), ui.ev("__left()"), ui.ev("moves") - m0], ["n ! n n n", [4, 4], 0])
        ui.ev("__place('(1!)!234')")
        m0 = ui.ev("moves")
        drag(ui, fac_sel(ui, k), "#expr .zone.live[data-p='8']")
        ui.check("( 1! )! の%sの ! を式の右端へ運ぶ: 1! 2 3 4!・括弧も外れる・1 手" % name,
                 [ui.ev("__toks()"), ui.ev("__left()"), ui.ev("moves") - m0], ["n ! n n n !", [4, 4], 1])
        ui.ev("__place('(1!)!234')")
        set_tap(ui, True)
        m0 = ui.ev("moves")
        tap(ui, fac_sel(ui, k))
        ui.check("( 1! )! の%sの ! をタップ配置で押して消す: 1!・0 手" % name,
                 [ui.ev("__toks()"), ui.ev("__left()"), ui.ev("moves") - m0], ["n ! n n n", [4, 4], 0])
        set_tap(ui, False)
    for k in (0, 1):
        ui.ev("__place('((1+2)!)!34')")
        drag(ui, fac_sel(ui, k), above)
        ui.check("( ( 1 + 2 )! )! の%sの ! を外す: ( 1 + 2 )!" % ("内側", "外側")[k], ui.ev("__toks()"), "( n + n ) ! n n")
    ui.ev("__place('(1!)!234')")
    drag(ui, fac_sel(ui, 1), "#expr .zone.live[data-p='4']")
    ui.check("外側の ! をつまんで元の場所へ戻す: 列はそのまま（括弧も外れない）", ui.ev("__toks()"), "( n ! ) ! n n n")
    drag(ui, fac_sel(ui, 1), lambda: center(ui, fac_sel(ui, 1)))
    ui.check("外側の ! をつまんで、そのまま離す: 列はそのまま", ui.ev("__toks()"), "( n ! ) ! n n n")

    # 自分で置いた括弧（タップ配置で (・)・! を 1 つずつ置く）でも、形で決めて外れる
    ui.ev("__place('1!234')")
    set_tap(ui, True)
    for op, p in (("lp", 0), ("rp", 3), ("!", 4)):
        tap(ui, "#tray .chip[data-op='%s']" % op)
        tap(ui, "#expr .zone.live[data-p='%d']" % p)
    ui.check("自分で (・)・! を置いて ( 1! )!（自動の括弧は付かない）", [ui.ev("__toks()"), ui.ev("__left()")], ["( n ! ) ! n n n", [3, 3]])
    tap(ui, fac_sel(ui, 1))
    ui.check("自分で置いた括弧でも、外側の ! を消すと括弧も外れる", [ui.ev("__toks()"), ui.ev("__left()")], ["n ! n n n", [4, 4]])
    set_tap(ui, False)
    ui.check("形が「( A! )!」でなければ括弧は外れない: ( 1 2! )! の内側の ! / ( 1! + 2 )! の ! / 1! + ( 2 )!",
             [ui.ev("(()=>{__place('(12!)!34');return facPair(T().filter(t=>t.t==='fac')[0].id).length})()"),
              ui.ev("(()=>{__place('(1!+2)!34');return facPair(T().filter(t=>t.t==='fac')[0].id).length})()"),
              ui.ev("(()=>{__place('1!+(2)!34');return facPair(T().filter(t=>t.t==='fac')[1].id).length})()")], [0, 0, 0])

    # ══ 括弧のほうを先に外す（今までの「!! を残さない」が効く）══
    ui.ev("__place('(1!)!234')")
    drag(ui, "#expr .tok.rp", above)
    ui.check("( 1! )! の ) を外へ出す: 後ろの ! も一緒に外れて ( 1!（!! を残さない。7.9）", ui.ev("__toks()"), "( n ! n n n")
    ui.ev("__place('(1!)!234')")
    drag(ui, "#expr .tok.lp", above)
    ui.check("( 1! )! の ( を外へ出す: ( だけが外れる（1! )! は ) が間にあるので !! にならない）", ui.ev("__toks()"), "n ! ) ! n n n")

    # ══ 計算と、薄い括弧 ══
    ui.ev("__place('(1!)!+2+3+4','3234')")
    ui.check("( 3! )! + 2 + 3 + 4 = 729（( 3! )! = 720）・括弧は薄くならない",
             [ui.text("eq"), ui.ev("document.querySelectorAll('#expr .tok.dead').length")], ["729", 0])
    ui.ev("__place('(1!)!+2+3+4','4234')")
    ui.check("( 4! )! は 12! を超えるので計算できない", ui.text("eq"), "この式は計算できません")
    ui.ev("__place('((1+2)!)!-3-4','1234')")
    ui.check("( ( 1 + 2 )! )! − 3 − 4 = 713・括弧は 1 組も薄くならない",
             [ui.text("eq"), ui.ev("document.querySelectorAll('#expr .tok.dead').length")], ["713", 0])
    ui.check("コードの読み直し（put）でも 3!! は ( 3! )! になる", ui.ev("__place('1!!234')"), "( n ! ) ! n n n")
    ui.ev("clearAll();render()")
    ui.check_no_errors()


def run(ui):
    ui.open({"ci": 0, "cleared": 0, "hintStock": 50})
    ui.ev("go('home'); start('free')")
    run_body(ui)
