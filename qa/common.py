# -*- coding: utf-8 -*-
"""最終テスト（qa-final）の道具の共通部分。

headless Chrome と配信を立ち上げ、本編（uilib.UI）と Web のデイリー（daily_ui.UI）の道具を返す。
ポートは道具ごとに別にして、ほかの検証（verify_ui.py 8790・verify_daily.py 8791・promo 8811）と同時に流せるようにする。
ゲームのコードは読むだけで、書き換えない。
"""
import contextlib
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from uiharness import cdp, ui as uilib, daily_ui as dui      # noqa: E402

DOCS = os.path.join(ROOT, "docs")


def safe_output():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="backslashreplace")
        except Exception:                                   # noqa: BLE001
            pass


@contextlib.contextmanager
def browser(port, size=(430, 900)):
    """(chrome, main_url, daily_url) を返す。終わったら閉じる"""
    serve = cdp.serve(DOCS, port)
    profile = tempfile.mkdtemp(prefix="make10-qa-")
    chrome = cdp.Chrome(port + 600, profile)
    chrome.metrics(*size)
    try:
        yield chrome, "http://127.0.0.1:%d/index.html" % port, "http://127.0.0.1:%d/daily/index.html" % port
    finally:
        chrome.close()
        serve.shutdown()
        serve.server_close()
        shutil.rmtree(profile, ignore_errors=True)


def main_ui(chrome, url, name="qa"):
    return uilib.UI(chrome, url, [], name)


def daily_ui(chrome, url, size=(430, 900), name="qa"):
    return dui.UI(chrome, url, [], name, size)


class Report:
    """見つけたものと、試した数を集める"""

    def __init__(self, title):
        self.title = title
        self.found = []
        self.tried = []

    def bug(self, sev, what, detail=""):
        self.found.append((sev, what, detail))
        print("  [%s] %s%s" % (sev, what, ("  … " + str(detail)[:400]) if detail else ""), flush=True)

    def ok(self, what, n=None):
        self.tried.append((what, n))
        print("  [ok] %s%s" % (what, "（%s）" % n if n is not None else ""), flush=True)

    def summary(self):
        print("\n== %s: 見つけたもの %d・何も見つからなかった確かめ %d ==" % (self.title, len(self.found), len(self.tried)))
        for f in self.found:
            print("  %s %s" % (f[0], f[1]))
        return 1 if self.found else 0


def aev(chrome, expr):
    """Runtime.evaluate で、Promise の結果を待って値を返す（cdp.Chrome.ev は待たない）"""
    import json as _json
    r = chrome.ws.call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "userGesture": True, "awaitPromise": True})
    if "exceptionDetails" in r:
        d = r["exceptionDetails"]
        raise RuntimeError("JS 例外: " + _json.dumps(d.get("exception", d), ensure_ascii=False)[:500] + "  式: " + expr[:120])
    return r["result"].get("value")
