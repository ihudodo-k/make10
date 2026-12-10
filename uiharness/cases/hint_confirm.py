# -*- coding: utf-8 -*-
"""ヒントを開く前の確認（11.20。GAME-SPEC 6 章・DESIGN.md 3 章）。

設定「ヒント前の確認」（G.hconf。既定オン）がオンなら、残数を 1 つ使う直前にだけ、ヒントの箱の場所（#hcbox）に
「ヒントを開きますか？」（2 段階目からは「次のヒントを開きますか？」）と はい・いいえ を出す。
- はい: 今までどおり開いて 1 つ使う。いいえ・カードの外を押す・戻る操作: 何も使わずに閉じる
- 確認が出ている間に丸ボタンをもう一度押すと、閉じるだけ（2 回押しで開かない）。はい は丸ボタンと重ならない
- 使わない操作（閉じた後の見返し・‹ ›・×・全解答を送る）と残数 0 では出さない
- 設定オフなら出さずにすぐ開く。保存は G の hconf（fx と同じ並び）。古い保存データ（無い）はオン。リセットで変えない
- 本編の中のデイリー（共有で 1 回・1 日 2 回）でも、使うときだけ同じ確認を出す
- 11.41: 確認（とデイリーのギブアップの確認）は、320×568〜390×844 で式の数字とトレイの記号に重ならない（ovPlace()）
ほかのケースは ui.open() の既定で確認をオフにして開く（ui.py）。このケースだけ hconf=None で、保存のまま開く。
"""
import time

from uiharness.cases.daily import NOW

NAME = "ヒントを開く前の確認"

SAVE = "JSON.parse(localStorage.getItem('make10.progress.v4'))"
# [確認が出ているか, 確認の文, ヒントの段階 hintLv, この問題で到達した段階, 残数]
ST = ("[$('hcbox').classList.contains('show'),($('hcbox').querySelector('.hbin')||{}).textContent||'',"
      "hintLv,hintReached(),G.hintStock]")


# [確認が出ているか, 式の数字と重なる数, トレイの記号と重なる数, はい が丸ボタンに重なるか]（11.41）
OVER = r"""((sel)=>{const b=document.querySelector(sel),box=b.getBoundingClientRect(),r=e=>e.getBoundingClientRect();
const hit=q=>[...document.querySelectorAll(q)].filter(e=>e.offsetParent).filter(e=>{const a=r(e);return a.top<box.bottom-0.5&&a.bottom>box.top+0.5&&a.left<box.right&&a.right>box.left}).length;
const y=r(b.querySelector('.gub')),h=r($('hint'));
return [b.classList.contains('show'),hit('#expr .num'),hit('#tray .chip'),y.right>h.left&&y.left<h.right&&y.bottom>h.top&&y.top<h.bottom]})"""


def press(ui, sel):
    """本物のマウスの入力（CDP）で、要素の中央を押して離す"""
    x, y = ui.ev("(e=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})(document.querySelector('%s'))" % sel)
    for t in ("mouseMoved", "mousePressed", "mouseReleased"):
        ui.c.ws.call("Input.dispatchMouseEvent", {"type": t, "x": x, "y": y, "button": "left", "clickCount": 1})
    time.sleep(0.25)


def course(ui, save):
    ui.open(save, hconf=None)
    ui.ev("go('home');start('course')")
    time.sleep(0.3)


def run(ui):
    base = {"ci": 0, "cleared": 0, "hintStock": 5}
    course(ui, base)
    ui.check("古い保存データ（hconf が無い）: ヒント前の確認はオン", ui.ev("G.hconf"), True)
    ui.check("押す前: 確認は出ていない", ui.ev(ST), [False, "", 0, 0, 5])

    # 1 段階目
    press(ui, "#hint")
    ui.check("1 段階目を開く: 確認「ヒントを開きますか？」が出て、まだ何も使わない・箱は開かない",
             ui.ev(ST), [True, "ヒントを開きますか？", 0, 0, 5])
    ui.check("確認の形はギブアップの確認と同じ（ヒントの箱の場所・はい と いいえ）",
             ui.ev("[$('hcbox').classList.contains('hintbox'),$('hcbox').getAttribute('role'),"
                   "[...$('hcbox').querySelectorAll('button.gub')].map(b=>[b.id,b.textContent])]"),
             [True, "alertdialog", [["hc-yes", "はい"], ["hc-no", "いいえ"]]])
    ui.check("はい は丸ボタンと重ならない（2 回押しで開かない）・確認は画面の中",
             ui.ev("(()=>{const a=$('hc-yes').getBoundingClientRect(),h=$('hint').getBoundingClientRect(),b=$('hcbox').getBoundingClientRect();"
                   "return [!(a.left<h.right&&a.right>h.left&&a.top<h.bottom&&a.bottom>h.top),b.top>=0,b.bottom<=innerHeight,a.width>=44&&a.height>=36]})()"),
             [True, True, True, True])
    press(ui, "#hint")
    ui.check("確認が出ている間に丸ボタンをもう一度押す: 閉じるだけで、開かない・使わない", ui.ev(ST), [False, "", 0, 0, 5])
    press(ui, "#hint")
    press(ui, "#hc-no")
    ui.check("いいえ: 閉じるだけで何も使わない", ui.ev(ST), [False, "", 0, 0, 5])
    press(ui, "#hint")
    press(ui, "#expr")
    ui.check("カードの外（式）を押す: 閉じるだけで何も使わない", ui.ev(ST), [False, "", 0, 0, 5])
    press(ui, "#hint")
    ui.ev("goBack()")
    time.sleep(0.2)
    ui.check("戻る操作: 確認を閉じるだけで、問題の画面のまま・何も使わない", [ui.ev(ST), ui.ev("SCR")], [[False, "", 0, 0, 5], "play"])
    press(ui, "#hint")
    press(ui, "#hc-yes")
    ui.check("はい: 1 段階目が開き、1 つ使う（保存にも）", [ui.ev(ST), ui.ev(SAVE + ".hintStock")], [[False, "", 1, 1, 4], 4])

    # 2 段階目
    press(ui, "#hint")
    ui.check("2 段階目を開く: 確認の文は「次のヒントを開きますか？」・1 段階目は開いたまま", ui.ev(ST), [True, "次のヒントを開きますか？", 1, 1, 4])
    press(ui, "#hc-yes")
    ui.check("はい: 2 段階目が開き、1 つ使う", ui.ev(ST), [False, "", 2, 2, 3])

    # 使わない操作では出さない
    ui.ev("$('hint-prev').click()")
    ui.check("‹ で 1 段階目へ戻る: 確認は出ない・使わない", ui.ev(ST), [False, "", 1, 2, 3])
    ui.ev("$('hint-next').click()")
    ui.check("› で 2 段階目へ（到達済み）: 確認は出ない・使わない", ui.ev(ST), [False, "", 2, 2, 3])
    ui.ev("$('hint-close').click()")
    ui.check("× で閉じる: 確認は出ない", ui.ev(ST), [False, "", 0, 2, 3])
    press(ui, "#hint")
    ui.check("閉じた後に丸ボタン（見返し）: 確認は出ずに 2 段階目をもう一度出す・使わない", ui.ev(ST), [False, "", 2, 2, 3])
    press(ui, "#hint")
    ui.check("3 段階目を開く: 「次のヒントを開きますか？」", ui.ev(ST), [True, "次のヒントを開きますか？", 2, 2, 3])
    press(ui, "#hc-yes")
    ui.check("はい: 3 段階目（全解答）が開き、1 つ使う", ui.ev(ST), [False, "", 3, 3, 2])
    if ui.ev("!!$('hint-sol')"):
        ui.ev("$('hint-sol').click()")
        ui.check("全解答を送る: 確認は出ない・使わない", ui.ev(ST), [False, "", 3, 3, 2])
    press(ui, "#hint")
    ui.check("3 まで開いて丸ボタン（無効）: 確認は出ない", ui.ev(ST), [False, "", 3, 3, 2])

    # 問題が変わる・画面を離れると閉じる
    ui.ev("loadPuzzle(COURSE[1])")
    press(ui, "#hint")
    ui.ev("go('home')")
    ui.check("確認が出ているときに画面を離れる: 確認は閉じ、何も使わない", [ui.ev(ST)[0], ui.ev("G.hintStock")], [False, 2])

    # 残数 0
    course(ui, {"ci": 0, "cleared": 0, "hintStock": 0})
    press(ui, "#hint")
    ui.check("残数 0: 確認は出ず、今までどおり「ヒントの残りがありません」", [ui.ev(ST), ui.text("sub")],
             [[False, "", 0, 0, 0], "ヒントの残りがありません"])

    # 設定
    course(ui, base)
    ui.ev("go('settings')")
    ui.check("設定: 「ヒント前の確認」の行は操作の節の最後（タップで配置の次）・オン・ほかの行と同じ高さと文字",
             [ui.ev("[...$('settings').querySelector('.group').querySelectorAll('.toggle')].map(b=>b.id)"), ui.ev("$('t-hconf').textContent"),
              ui.ev("$('t-hconf').classList.contains('on')"),
              ui.ev("['t-tap','t-hconf'].map(id=>{const b=$(id),c=getComputedStyle(b);return [b.getBoundingClientRect().height,c.fontSize,c.fontWeight]})")],
             [["t-easy", "t-vib", "t-sfx", "t-sfxvol", "t-fx", "t-tap", "t-hconf"], "ヒント前の確認", True,
              [ui.ev("(b=>{const c=getComputedStyle(b);return [b.getBoundingClientRect().height,c.fontSize,c.fontWeight]})($('t-tap'))")] * 2])
    ui.click("t-hconf")
    time.sleep(0.4)
    ui.check("オフにすると見た目がオフ・保存に hconf:false", [ui.ev("$('t-hconf').classList.contains('on')"), ui.ev("G.hconf"), ui.ev(SAVE + ".hconf")],
             [False, False, False])
    ui.ev("goBack()")
    time.sleep(0.3)
    press(ui, "#hint")
    ui.check("オフ: 確認は出ずに、すぐ 1 段階目が開いて 1 つ使う", ui.ev(ST), [False, "", 1, 1, 4])

    # 保存・読み直し・リセット
    course(ui, {**base, "hconf": False})
    ui.check("保存にオフがあれば、読み直してもオフ", ui.ev("G.hconf"), False)
    ui.ev("go('settings')")
    ui.reset_progress()   # 11.50 から開発者パネルのボタン
    time.sleep(0.4)
    ui.check("進捗をリセットしても、ヒント前の確認は変わらない（オフのまま）", [ui.ev("G.hconf"), ui.ev(SAVE + ".hconf")], [False, False])
    for label, save in (("hconf が数でない値（\"x\"）", {**base, "hconf": "x"}), ("hconf が null", {**base, "hconf": None})):
        course(ui, save)
        ui.check("古い保存データ（%s）: 壊れず、オンとして読む" % label, ui.ev("G.hconf"), True)

    # 本編の中のデイリー（共有で 1 回・1 日 2 回）
    ui.open({"ci": 0, "cleared": 120, "hintStock": 5}, hconf=None, now=NOW)
    ui.click("m-daily")
    time.sleep(0.3)
    DST = "[$('hcbox').classList.contains('show'),($('hcbox').querySelector('.hbin')||{}).textContent||'',hintShown,hintUsed,G.hintStock]"
    press(ui, "#hint")
    ui.check("デイリー・共有の前（使えるヒントが無い）: 確認は出ず、今までどおり知らせの箱", ui.ev(DST), [False, "", "lock", 0, 5])
    ui.ev("hintBox(null);shareCount=2;drawHintBtn()")
    press(ui, "#hint")
    ui.check("デイリー・1 つ目: 確認「ヒントを開きますか？」・まだ使わない", ui.ev(DST), [True, "ヒントを開きますか？", None, 0, 5])
    press(ui, "#hc-no")
    ui.check("デイリー・いいえ: 使わない", ui.ev(DST), [False, "", None, 0, 5])
    press(ui, "#hint")
    press(ui, "#hc-yes")
    ui.check("デイリー・はい: 1 つ目が開く（本編の残数は変わらない）", ui.ev(DST), [False, "", 1, 1, 5])
    ui.ev("hintBox(null)")
    press(ui, "#hint")
    ui.check("デイリー・閉じた後に丸ボタン（見返し）: 確認は出ずに 1 つ目をもう一度", ui.ev(DST), [False, "", 1, 1, 5])
    press(ui, "#hint")
    ui.check("デイリー・2 つ目: 「次のヒントを開きますか？」", ui.ev(DST), [True, "次のヒントを開きますか？", 1, 1, 5])
    press(ui, "#hint")
    ui.check("デイリー・確認が出ている間に丸ボタン: 閉じるだけ", ui.ev(DST), [False, "", 1, 1, 5])
    press(ui, "#hint")
    press(ui, "#hc-yes")
    ui.check("デイリー・はい: 2 つ目が開く", ui.ev(DST), [False, "", 2, 2, 5])
    press(ui, "#dgiveup")
    ui.check("デイリー・ギブアップの確認とは別の箱（ヒントの確認は出ていない）",
             [ui.ev("$('gubox').classList.contains('show')"), ui.ev("$('hcbox').classList.contains('show')")], [True, False])
    ui.ev("dlyGuHide()")
    ui.open({"ci": 0, "cleared": 120, "hintStock": 5, "hconf": False}, hconf=None, now=NOW)
    ui.click("m-daily")
    ui.ev("shareCount=1;drawHintBtn()")
    time.sleep(0.3)
    press(ui, "#hint")
    ui.check("デイリー・設定オフ: 確認は出ずにすぐ開く", ui.ev(DST), [False, "", 1, 1, 5])

    # 英語・辞書
    ui.open(base, lang="en", hconf=None)
    ui.ev("go('home');start('course')")
    time.sleep(0.3)
    press(ui, "#hint")
    ui.check("英語: 「Open a hint?」と Yes・No", [ui.ev(ST)[1], ui.ev("[$('hc-yes').textContent,$('hc-no').textContent]")], ["Open a hint?", ["Yes", "No"]])
    ui.check("辞書: 日本語と英語（感嘆の ! を使わない）",
             ui.ev("['settings.hconf','hint.confirm_first','hint.confirm_next'].map(k=>[STR_APP.ja[k],STR_APP.en[k]])"),
             [["ヒント前の確認", "Confirm before hints"], ["ヒントを開きますか？", "Open a hint?"], ["次のヒントを開きますか？", "Open the next hint?"]])
    ui.ev("go('settings')")
    ui.check("英語の設定の行は「Confirm before hints」で 1 行", ui.ev("[$('t-hconf').textContent,$('t-hconf').getBoundingClientRect().height===$('t-tap').getBoundingClientRect().height]"),
             ["Confirm before hints", True])
    # 11.41: 確認の 1 行は、どの画面でも式の数字とトレイの記号に重ならない（320×568 では式の下 11px に重なっていた。ovPlace() が下へずらす）
    vw, vh = ui.ev("[innerWidth,innerHeight]")
    for w, h in ((320, 568), (360, 640), (360, 690), (390, 844), (vw, vh)):
        ui.c.metrics(w, h)
        for daily in (False, True):
            if daily:
                ui.open({"ci": 0, "cleared": 120, "hintStock": 5}, hconf=None, now=NOW)
                ui.click("m-daily")
                ui.ev("shareCount=1;drawHintBtn()")
            else:
                course(ui, base)
            time.sleep(0.3)
            for sel, how in (("#hcbox", "ヒント前の確認"), ("#gubox", "ギブアップの確認")):
                if sel == "#gubox" and not daily:
                    continue
                press(ui, "#hint" if sel == "#hcbox" else "#dgiveup")
                ui.check("%d×%d・%s・%s: 確認は出ていて、式の数字・トレイの記号に重ならず、はい は丸ボタンに重ならない" % (w, h, "デイリー" if daily else "クラシック", how),
                         ui.ev(OVER + "('%s')" % sel), [True, 0, 0, False])
                press(ui, "#hint" if sel == "#hcbox" else "#dgiveup")
    ui.c.metrics(vw, vh)
    ui.check_no_errors("JS エラー 0")
