# -*- coding: utf-8 -*-
"""計算の照らし合わせ（最終テスト 2）。

ランダムに作った式（と、わざと壊した並び）を、make10.py の独立のパーサ parse_eval（Fraction）と、
本編・Web のデイリーの JS（parse() と ev()。ページの関数をそのまま呼ぶ）の両方で計算し、
「式として読めるか」と「値」が同じかを見る。必ず入れる式（累乗の右から計算・0 ^ 0・0!・12! を超える階乗・0 で割る・
とても大きい数と小さい数・10 にとても近い値）は EDGE に書いた。

    python qa/calc_cross.py              # 既定 60000 本（半分は木から作った式、半分はわざと壊した並びも含む）
    python qa/calc_cross.py --n 2000     # 少なく
"""
import argparse
import json
import random
import sys
import time

from common import browser, main_ui, daily_ui, safe_output, Report, ROOT   # noqa: F401

import make10                                                               # noqa: E402

OPS = "+-*/^"
PREC = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3}


def tok_str(toks):
    out = []
    for t in toks:
        out.append({"num": str(t.get("v")), "op": t.get("v"), "fac": "!", "lp": "(", "rp": ")"}[t["t"]])
    return " ".join(out)


def rand_tree(rng, lo, hi, digits):
    """digits[lo:hi] を葉に持つ二分木。節は ("op", 左, 右) か ("num", 位置)、どちらにも階乗の印"""
    if hi - lo == 1:
        node = ["num", lo]
    else:
        k = rng.randint(lo + 1, hi - 1)
        node = ["bin", rng.choice(OPS), rand_tree(rng, lo, k, digits), rand_tree(rng, k, hi, digits)]
    fac = 0
    r = rng.random()
    if r < 0.18:
        fac = 1
    elif r < 0.21:
        fac = 2                       # ( x! )!
    return node + [fac]


def render(node, digits, rng, parent_op=None, side=None):
    """木を、ゲームのトークンの並びにする。必要な括弧に加えて、ときどき余分な括弧も付ける"""
    fac = node[-1]
    if node[0] == "num":
        toks = [{"t": "num", "v": digits[node[1]]}]
        atom = True
    else:
        op = node[1]
        l = render(node[2], digits, rng, op, "l")
        r = render(node[3], digits, rng, op, "r")
        toks = l + [{"t": "op", "v": op}] + r
        atom = False
    need = False
    if not atom:
        if fac:
            need = True
        elif parent_op is not None:
            p, q = PREC[node[1]], PREC[parent_op]
            if p < q:
                need = True
            elif p == q:
                # 左結合（+ - * /）は右の子に括弧、右結合（^）は左の子に括弧
                if parent_op == "^":
                    need = side == "l"
                else:
                    need = side == "r"
        if not need and rng.random() < 0.08:
            need = True
    if need:
        toks = [{"t": "lp"}] + toks + [{"t": "rp"}]
    if fac >= 1:
        toks = toks + [{"t": "fac"}]
    if fac == 2:
        toks = [{"t": "lp"}] + toks + [{"t": "rp"}, {"t": "fac"}]
    return toks


def broken(rng, digits):
    """わざと壊しうる並び: 数字は順に 4 つ、間に演算子が 0〜1 個、括弧と ! をでたらめに"""
    toks = []
    for i, d in enumerate(digits):
        for _ in range(rng.choice([0, 0, 0, 1, 2])):
            toks.append({"t": "lp"})
        toks.append({"t": "num", "v": d})
        for _ in range(rng.choice([0, 0, 0, 1, 2])):
            toks.append({"t": rng.choice(["rp", "fac", "rp"])})
        if i < 3 and rng.random() < 0.93:
            toks.append({"t": "op", "v": rng.choice(OPS)})
    return toks


def py_eval(toks):
    try:
        v = make10.parse_eval(tok_str(toks))
    except make10.VerifyError:
        return None
    except (OverflowError, ValueError, ZeroDivisionError, RecursionError) as e:      # 落ち方の違いも見る
        return "PYERR:%s" % type(e).__name__
    return "%d" % v.numerator if v.denominator == 1 else "%d/%d" % (v.numerator, v.denominator)


def edge_cases():
    """必ず入れる式（文字列 → トークン）"""
    src = [
        "2^3^2", "(2^3)^2", "2^(3^2)", "0^0+9+1", "0^0*9+1", "0^(0)+0+9", "0!+9+0*0", "0!*0!*0!+7",
        "(5-4)!+9+0", "3!!+1", "(3!)!+1-9", "(3!)!/(7*0+1)", "(4!)!/1+1", "(7+6)!-1+1", "(9+4)!/1/1", "(9+3)!/9/9",
        "1/0+1+1", "1/(1-1)*9", "0/0+1+1", "(1-1)^(0-1)+1", "0^(0-5)+1+1", "1^(9!)+9+0", "(0-1)^(9!)+9+2", "(1-2)^(9!)^(4!)+1+1",
        "9^9^9+1", "9^(9*9)+1+1", "2^(0-9)*9*9", "9^(0-9)*9+1", "(9^9)^9-1+1", "9^24+1+1-1", "9^25+1-1+1",
        "1/3+1/3*3", "(1/3)*3+9", "10/1+0*0", "9+1/9*9/9", "9+(9/9)^9", "(9-1/9)*9/8", "(8+2/9)*9/8", "9+9^(0-9)*9^9",
        "2^(1/2)+8+1", "4^(1/2)+8+0", "(0-8)^(1/3)+1+1", "(0-2)^(0-2)*4*10", "((((1+2))))+3+4", "1+2+3+4",
        "5*5-5-5*2", "7-7+7/7", "6!/72+0+0", "(2+3)!/12+0", "12!/12!*10", "(3!)!/(3!)!*1",
    ]
    out = []
    for s in src:
        toks = []
        for ch in s:
            if ch.isdigit():
                toks.append({"t": "num", "v": int(ch)})
            elif ch == "(":
                toks.append({"t": "lp"})
            elif ch == ")":
                toks.append({"t": "rp"})
            elif ch == "!":
                toks.append({"t": "fac"})
            else:
                toks.append({"t": "op", "v": ch})
        out.append(toks)
    return out


JS = ("(()=>{const L=%s;return L.map(x=>{let a;try{a=parse(x)}catch(e){return 'JSERR:'+e.message}"
      "if(!a)return null;let v;try{v=ev(a)}catch(e){return 'JSERR:'+e.message}"
      "if(!v)return null;return v.d===1n?v.n.toString():v.n+'/'+v.d})})()")


def run(n, seed):
    safe_output()
    rep = Report("計算の照らし合わせ")
    rng = random.Random(seed)
    cases = edge_cases()
    while len(cases) < n:
        digits = [rng.randint(0, 9) for _ in range(4)]
        if rng.random() < 0.6:
            cases.append(render(rand_tree(rng, 0, 4, digits), digits, rng))
        else:
            cases.append(broken(rng, digits))
    want = [py_eval(c) for c in cases]
    stats = {"valid": sum(1 for w in want if w and not w.startswith("PYERR")), "ten": sum(1 for w in want if w == "10")}
    with browser(8821) as (chrome, murl, durl):
        for label, ui, open_ in (("本編", main_ui(chrome, murl), lambda u: u.open({"ci": 0, "cleared": 0})),
                                 ("Web のデイリー", daily_ui(chrome, durl), lambda u: u.open())):
            open_(ui)
            got = []
            t0 = time.time()
            for i in range(0, len(cases), 1500):
                got += ui.ev(JS % json.dumps(cases[i:i + 1500]))
            diff = [(tok_str(c), w, g) for c, w, g in zip(cases, want, got) if w != g]
            if diff:
                rep.bug("A", "%s: make10.py と JS の計算が違う式が %d 本" % (label, len(diff)), diff[:12])
            else:
                rep.ok("%s: %d 本（読める式 %d・値が 10 の式 %d）で、読めるかと値がすべて make10.py と同じ（%.0f 秒）"
                       % (label, len(cases), stats["valid"], stats["ten"], time.time() - t0))
            errs = [g for g in got if isinstance(g, str) and g.startswith("JSERR")]
            if errs:
                rep.bug("A", "%s: JS の計算が例外を投げた式がある" % label, errs[:5])
    pyerr = [(tok_str(c), w) for c, w in zip(cases, want) if w and w.startswith("PYERR")]
    if pyerr:
        print("  （参考: make10.py 側が例外で落ちた式 %d 本: %s）" % (len(pyerr), pyerr[:3]))
    return rep.summary()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60000)
    ap.add_argument("--seed", type=int, default=20261206)
    a = ap.parse_args()
    sys.exit(run(a.n, a.seed))
