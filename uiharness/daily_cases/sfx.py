# -*- coding: utf-8 -*-
"""効果音（D1.9。本編 11.5 と同じ音の仕組み。DAILY-SPEC 18-3・13 章）。

盤の音（つまむ・吸着・置く・外す・差し替える・押せない記号）は本編と同じ文。正解はいつも段階 3、ヒントは pressHint の 2 か所。
D1.12 から外す・差し替えるも鳴らす関数を呼ぶ。開発者パネルは無く、DEV_DEFAULT の既定の音で鳴る（D1.14 からユーザーが決めた値。正解の音には全体の調整を掛けない）。
オン・オフは Web の設定（#dsetsheet）の「効果音」の行で、保存はデイリーの保存の set.sfx（本編の保存とは別のキー）。
本編のケース sfx と同じ道具で見る:
- 触る前は鳴らない・オンなら 8 つの場面で既定の案の声・オフならどれも声を作らない・吸着の間あけ・隠れたら止める
- 設定の行（日本語・英語）・保存（set.sfx が無い古い保存はオン・0 ならオフ）・切り替えると保存される
"""
import datetime
import json
import time

from uiharness import daily_ui as dui
from uiharness.cases.origin_zone import PLACE
from uiharness.cases.sfx import FAKE, clear_checks, common, default_fp, vol_checks, vol_ui

NAME = "効果音（本編と同じ音）"


def run(ui):
    start, _rows = dui.page_data()

    def prep(day):
        ui.open(date=day.isoformat())
        ui.ev("shareCount=2")              # ヒントは共有で増える（1 日 2 回まで）。ヒントの音を見るために増やしておく
        ui.ev(PLACE)

    prep(start)
    ui.check("デイリー: 古い保存データが無くても、効果音はオン", ui.ev("G.sfx"), True)

    def solve():
        ui.ev("__place(PUZZLE.sol)")
        time.sleep(0.45)

    def hint():
        ui.ev("$('hint').click()")

    def toggle():
        ui.ev("$('t-sfx').click()")
        time.sleep(0.1)

    def fresh():
        prep(start + datetime.timedelta(days=1))
        ui.ev(FAKE)
    common(ui, solve, hint, "デイリー ", toggle, fresh)
    ui.check("デイリー: 開発者パネルが無く、既定の音（DEV_DEFAULT。本編と同じ文）", ui.ev("[typeof renderSfxDev,G.devVars,DEV_DEFAULT.sfxWin,DEV_DEFAULT.sfxSwap]"),
             ["undefined", None, 4, 3])
    # 全部消す（D1.21。本編 11.23 と同じ確かめ）
    prep(start)
    clear_checks(ui, "デイリー ")
    ui.check_no_errors("デイリー: 全部消すの音で JS エラー 0")
    # 全体の調整（D1.13）: Web は開発者パネルが無く、いつも既定（D1.14 からユーザーが決めた値。正解の音は元のまま）
    prep(start)
    default_fp(ui, "デイリー ")
    ui.check("デイリー: 全体の調整の既定（DEV_DEFAULT。本編と同じ文）", ui.ev("[DEV_DEFAULT.sfxPitch,DEV_DEFAULT.sfxBright,DEV_DEFAULT.sfxLen,DEV_DEFAULT.sfxSub]"), [0.82, 20000, 0.95, 100])
    # 音量（D1.26。本編 11.30 と同じ確かめ）
    prep(start)
    vol_checks(ui, "デイリー ")
    ui.check_no_errors("デイリー: JS エラー 0")

    # 設定の音量の行（D1.26）。保存はデイリーの保存の set.sfxVol（?date= を付けないと保存する）
    def page(ui, store=None, lang="ja"):
        ui.open(store=store if store is not None else {"v": 1, "days": {}, "set": {"easy": 0, "tap": 0, "dark": 0, "lang": "auto"}}, lang=lang)
        ui.ev("$('dset').click()")
        time.sleep(0.25)
    io = {"saved": "JSON.parse(localStorage.getItem(DAILY_KEY)).set.sfxVol", "vol": "G.sfxVol",
          "store": lambda v: {"v": 1, "days": {}, "set": {"easy": 0, "tap": 0, "dark": 1, "lang": "auto", "sfxVol": v}},
          "store_old": lambda: {"v": 1, "days": {}, "set": {"easy": 0, "tap": 0, "dark": 1, "lang": "auto"}},
          "kept": "DATA.set.dark", "kept_want": 1, "reset": False,
          "rows": ["t-easy", "t-tap", "t-dark", "t-sfx", "t-sfxvol", "t-fx", "t-lang"], "root": "dsetsheet"}
    vol_ui(ui, "デイリー ", page, io)
    ui.check_no_errors("デイリー: 音量の行で JS エラー 0")

    # 設定の行と保存（?date= を付けないと保存する）
    old = {"v": 1, "days": {}, "set": {"easy": 0, "tap": 0, "dark": 0, "lang": "auto"}}
    ui.open(store=old)
    ui.ev("$('dset').click()")
    time.sleep(0.2)
    ui.check("デイリー: 設定の「効果音」の行はダークモードの次・古い保存（set.sfx が無い）はオン",
             [ui.ev("[...$('dsetsheet').querySelectorAll('.toggle:not(.langlist .toggle)')].map(b=>b.id)"), ui.ev("$('t-sfx').textContent"),
              ui.ev("$('t-sfx').classList.contains('on')"), ui.ev("G.sfx")],
             [["t-easy", "t-tap", "t-dark", "t-sfx", "t-sfxvol", "t-fx", "t-lang", "t-move"], "効果音", True, True])
    ui.ev("$('t-sfx').click()")
    time.sleep(0.2)
    saved = ui.saved()
    ui.check("デイリー: 切り替えると、デイリーの保存の set.sfx が 0（本編の保存のキーは使わない）",
             [saved["set"].get("sfx"), ui.ev("G.sfx"), ui.ev("localStorage.getItem('make10.progress.v4')")], [0, False, None])
    ui.open(store={**old, "set": {**old["set"], "sfx": 0}})
    ui.check("デイリー: 保存に set.sfx:0 があれば、読み直してもオフ", [ui.ev("G.sfx"), ui.ev("DATA.set.sfx")], [False, 0])
    ui.open(store=old, lang="en")
    ui.check("デイリー: 英語の設定の行は「Sound effects」", ui.ev("$('t-sfx').textContent"), "Sound effects")
    ui.check_no_errors("デイリー: 設定で JS エラー 0")
