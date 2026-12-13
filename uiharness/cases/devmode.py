# -*- coding: utf-8 -*-
"""開発者モードに入る道（11.49。GAME-SPEC 4-5）。

- ホームの題を 7 回押しても開発者にならない（11.48 までの道は消した）
- 11.48 までの合い言葉（大文字・小文字・記号を混ぜた形も）では開発者にならず、ふつうの共有コードと同じ扱い（「コードが違います」）
- 合い言葉は、入れた文字列の UTF-8 の SHA-256 が devKey() と同じときだけ。本物の合い言葉は使わない ―― devKey() を、
  ケースだけの文字列（ui.DEV_TEST_KEY と、前後に空白のある文字列）の SHA-256 に差し替えて確かめる。
  大文字・小文字・前後の空白は変えずに比べる。違えば「コードが違います」で、合い言葉が違うとは言わない
- 差し替えないと、ケースの文字列では入らない（本物の値はケースの文字列のハッシュではない）
- 開発者になると挑戦が開く・保存に dev と印 devGate が入り、開き直しても開発者のまま
- 印 devGate の無い保存（11.48 まで）で開発者だった端末は、開いたときに開発者でなくなる。devVars・devSecs は残る。
  開発者の値は効かない。保存し直すと印が付き、合い言葉を入れ直せば戻り、それからは開き直しても開発者のまま
- SKIP100 は開発者のときだけ効く（開発者でなければ、ふつうの共有コードと同じ扱いで、進みは変わらない）
- 本物の共有コードは今までどおり開ける・入れ物の長さの上限は 64
"""
import hashlib
import json
import time

from uiharness import ui as uilib

NAME = "開発者モードに入る道"

DV = {"tenScaleN": 7, "tenScaleC": 7, "dur": 999, "catch": 99}   # 10 の倍率は 11.52 から形で 2 つ
STATE = "[G.dev,SCR,$('codein').placeholder===t('home.code_bad'),G.ci,G.cleared]"


def stored(ui):
    ui.ev("saveNow()")
    return json.loads(ui.ev("localStorage.getItem(SAVE_KEY)"))


def reopen(ui):
    """今の保存のまま開き直す（保存の文字をそのまま入れて開く。ui.open() の種は開くたびに保存を入れ直すため）"""
    ui.ev("saveNow()")
    ui.open(ui.ev("localStorage.getItem(SAVE_KEY)"))


def run(ui):
    # ── 題を 7 回押す ──
    ui.open({"ci": 0, "cleared": 5})
    ui.ev("for(let i=0;i<9;i++)document.querySelector('#home .title').click()")
    time.sleep(0.2)
    ui.check("題を 9 回続けて押しても開発者にならない（挑戦もロックのまま）",
             ui.ev("[G.dev,$('m-chal').classList.contains('lock')]"), [False, True])

    # ── 11.48 までの合い言葉 ──
    got = []
    for w in ("make10dev", "MAKE10DEV", "Make10-Dev", " make10dev "):
        ui.ev("go('home');$('codein').placeholder=t('home.code_placeholder')")
        ui.enter_dev(w)
        got.append(ui.ev(STATE))
    ui.check("11.48 までの合い言葉（4 つの形）では開発者にならず、「コードが違います」・ホームのまま・進みは変わらない",
             got, [[False, "home", True, 0, 5]] * 4)

    # ── 差し替えないと、ケースの文字列では入らない ──
    ui.open({"ci": 0, "cleared": 5})
    ui.ev("$('codein').value=%s;$('codego').click()" % json.dumps(uilib.DEV_TEST_KEY))
    time.sleep(0.3)
    ui.check("devKey() を差し替えないと、ケースの文字列では開発者にならない（「コードが違います」）",
             ui.ev(STATE), [False, "home", True, 0, 5])

    # ── 正しいハッシュになる文字列だけ ──
    near = [uilib.DEV_TEST_KEY.upper(), uilib.DEV_TEST_KEY.lower(), uilib.DEV_TEST_KEY + " ", " " + uilib.DEV_TEST_KEY,
            uilib.DEV_TEST_KEY[:-1], uilib.DEV_TEST_KEY.replace("ケース", "けーす")]
    got = []
    for w in near:
        ui.ev("go('home');$('codein').placeholder=t('home.code_placeholder')")
        ui.enter_dev(w)
        got.append(ui.ev(STATE))
    ui.check("ケースの文字列に近い 6 つ（全部大文字・全部小文字・後ろの空白・前の空白・1 字欠け・かな）は、開発者にならず「コードが違います」",
             got, [[False, "home", True, 0, 5]] * 6)
    ui.ev("$('codein').placeholder=t('home.code_placeholder')")
    ui.check("ケースの文字列そのもので開発者になる・挑戦が開く・入れ物は空で、「コードが違います」は出ていない",
             [ui.enter_dev(), ui.ev("$('m-chal').classList.contains('lock')"), ui.ev("$('codein').value"),
              ui.ev("$('codein').placeholder===t('home.code_bad')"), ui.ev("G.cleared")],
             [True, False, "", False, 100])
    s = stored(ui)
    ui.check("保存に dev: true と印 devGate: 1", [s.get("dev"), s.get("devGate")], [True, 1])
    reopen(ui)
    ui.check("開き直しても開発者のまま", ui.ev("G.dev"), True)

    # 前後に空白のある合い言葉は、空白も含めて比べる（削らない）
    sp = "  空白つき ケース  "
    h = hashlib.sha256(sp.encode("utf-8")).hexdigest()
    ui.open({"ci": 0, "cleared": 5})
    ui.ev("devKey=()=>%s" % json.dumps(h))
    ui.ev("$('codein').value=%s;$('codego').click()" % json.dumps(sp.strip()))
    time.sleep(0.3)
    a = ui.ev("G.dev")
    ui.ev("$('codein').value=%s;$('codego').click()" % json.dumps(sp))
    time.sleep(0.3)
    ui.check("前後に空白のある合い言葉: 空白を削った形では入らず、空白も含めた形で入る", [a, ui.ev("G.dev")], [False, True])

    # ── 古い保存（印 devGate が無い）──
    old = json.dumps({"ci": 3, "cleared": 120, "dev": True, "devVars": DV, "devSecs": {"basic": 0}})
    ui.open(old)
    ui.check("印の無い保存の開発者は、開発者でなくなる・devVars と devSecs は残る・開発者の値は効かない（10 の倍率は既定。ゆったりした形 3・詰めた形 3.5）",
             [ui.ev("G.dev"), ui.ev("[G.devVars.tenScaleN,G.devVars.dur,G.devVars.catch,G.devSecs.basic]"),
              ui.ev("getComputedStyle(document.documentElement).getPropertyValue('--tenScale').trim()"),
              ui.ev("G.ci"), ui.ev("G.cleared")],
             [False, [7, 999, 99, 0], "3.5" if ui.viewport == "compact" else "3", 3, 120])
    s = stored(ui)
    ui.check("保存し直すと印 devGate: 1 が付き、dev は false・devVars は残る",
             [s.get("dev"), s.get("devGate"), s.get("devVars", {}).get("tenScaleN")], [False, 1, 7])
    ui.check("合い言葉を入れ直せば開発者に戻り、保存の値が効く（10 の倍率 7）",
             [ui.enter_dev(), ui.ev("getComputedStyle(document.documentElement).getPropertyValue('--tenScale').trim()")], [True, "7"])
    reopen(ui)
    ui.check("それからは開き直しても開発者のまま（印は 1 回だけ）", ui.ev("[G.dev,G.devVars.tenScaleN]"), [True, 7])
    ui.open(json.dumps({"ci": 0, "cleared": 0, "dev": True, "devGate": 2}))
    ui.check("印の値が 1 でない保存も、開発者でなくなる", ui.ev("G.dev"), False)

    # ── SKIP100 ──
    ui.open({"ci": 3, "cleared": 3})
    ui.enter_dev("skip100")
    ui.check("開発者でないと SKIP100 は効かず、「コードが違います」", ui.ev(STATE), [False, "home", True, 3, 3])
    ui.open({"ci": 3, "cleared": 3, "dev": True})
    ui.ev("$('codein').value='skip100';$('codego').click()")
    time.sleep(0.2)
    ui.check("開発者なら SKIP100 でクラシックが 100 問進む", ui.ev("[G.ci,G.cleared]"), [103, 103])

    # ── 本物の共有コード・入れ物 ──
    ui.open({"ci": 0, "cleared": 0})
    code = ui.ev("codeOf(COURSE[5])")
    ui.ev("$('codein').value=%s;$('codego').click()" % json.dumps(" " + code + " "))
    time.sleep(0.2)
    ui.check("本物の共有コード（前後の空白つき）は今までどおり開ける・開発者にならない",
             ui.ev("[SCR,MODE,codeOf(cur),G.dev]"), ["play", "share", code, False])
    ui.check("共有コードの入れ物の長さの上限は 64（合い言葉が入るように。11.48 までは 7）", ui.ev("$('codein').maxLength"), 64)
    ui.check_no_errors()
