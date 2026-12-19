# -*- coding: utf-8 -*-
"""広告（アプリの中だけ。11.59。GAME-SPEC 10 章・APP-PLAN 7 章）。

- Web（window.Capacitor が無い）: 広告の処理が動かない（部品に触らない・枠は 52px と 14px のまま・ヒント 0 は赤字のまま・設定の入口は隠れたまま）
- 番号: ページに広告の番号を書かない。debug の組み立ては Google の試し用の広告ユニット、release だけが本物（build.gradle）。
  アプリ ID は AndroidManifest。番号は AdConfig の部品（AdConfigPlugin.java）が BuildConfig から渡す。部品の版は固定
- アプリ（Capacitor と AdMob・AdConfig の偽物）: 起動の順（設定を読む → 同意の情報 → 要るなら同意の画面 → 初期化 → バナー）・
  バナーは 320×50 の固定（BANNER）を下の真ん中に・枠の位置（下の 50px が広告・その上 10px・区切りの線 1px）・どの画面の中身も広告の所に無い・
  問題の画面がスクロールしない・同意が無いと始めない・「プライバシーの選択」は要るときだけ
- リワード: ヒント 0 で押すと確認（見る・いいえ）・報酬の合図でだけ 1 つ増える（返事が来ても合図が無ければ増えない）・途中で閉じた／読み込めない／
  見せられない／待ちすぎで増えない・案内のトースト・読み込み中に閉じたら見せない・2 回押し・戻るボタン・見ている間は効果音を止める・
  本編の中のデイリーでは出ない
- 6 つの言語の文（感嘆の ! が無い）と、320×568 で確認の箱が画面に収まる
"""
import json
import os
import re
import time

NAME = "広告（アプリの中だけ・バナーとリワード）"

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SIZES = {"normal": (430, 900), "compact": (360, 690)}

# Capacitor・App・AdMob・AdConfig の偽物。動きは window.__ADM で決め、呼ばれた順を window.__ADL に溜める
#   cfg     … AdConfig.get() の返事
#   consent … requestConsentInfo() の返事。form … showConsentForm() の返事。priv … showPrivacyOptionsForm() の返事
#   prep    … ok（読み込める）/ fail（読み込めない）/ hang（返事が来ない）
#   show    … reward（見せて、報酬の合図 → 閉じる）/ cancel（見せて、報酬の前に閉じる）/ fail（見せられない）/ quiet（返事は来るが報酬の合図が無い）
FAKE = r"""
window.__capL=[];window.__ADL=[];window.__ADH={};
window.__ADM={cfg:{test:true,banner:'TEST-BANNER',reward:'TEST-REWARD'},
  consent:{status:'NOT_REQUIRED',isConsentFormAvailable:false,canRequestAds:true,privacyOptionsRequirementStatus:'NOT_REQUIRED'},
  form:{status:'OBTAINED',canRequestAds:true,privacyOptionsRequirementStatus:'REQUIRED'},
  priv:{status:'OBTAINED',canRequestAds:true,privacyOptionsRequirementStatus:'REQUIRED'},
  prep:'ok',show:'reward',hang:null};
(()=>{const L=(n,o)=>window.__ADL.push(o===undefined?[n]:[n,o]);
const fire=(n,d)=>{for(const f of (window.__ADH[n]||[]).slice())f(d||{})};
const wait=ms=>new Promise(r=>setTimeout(r,ms));
window.Capacitor={isNativePlatform:()=>true,getPlatform:()=>'android',
 isPluginAvailable:n=>Object.prototype.hasOwnProperty.call(window.Capacitor.Plugins,n),
 Plugins:{
  App:{addListener:(n,f)=>{window.__capL.push([n,f]);return Promise.resolve({remove(){}})},exitApp:()=>{}},
  AdConfig:{get:async()=>{L('cfg');return {...window.__ADM.cfg}}},
  AdMob:{
   addListener:async(n,f)=>{(window.__ADH[n]=window.__ADH[n]||[]).push(f);
     return {remove(){const a=window.__ADH[n]||[];const i=a.indexOf(f);if(i>=0)a.splice(i,1)}}},
   requestConsentInfo:async o=>{L('consent');return {...window.__ADM.consent}},
   showConsentForm:async()=>{L('form');return {...window.__ADM.form}},
   showPrivacyOptionsForm:async()=>{L('priv');return {...window.__ADM.priv}},
   initialize:async o=>{L('init')},
   showBanner:async o=>{L('banner',o)},
   prepareRewardVideoAd:o=>{L('prep',o);const m=window.__ADM.prep;
     if(m==='hang')return new Promise((ok,no)=>{window.__ADM.hang=ok});
     if(m==='fail')return wait(50).then(()=>{fire('onRewardedVideoAdFailedToLoad',{code:3});throw {code:'3',message:'No fill'}});
     return wait(50).then(()=>{fire('onRewardedVideoAdLoaded');return {adUnitId:o.adId}})},
   showRewardVideoAd:async()=>{L('show');const m=window.__ADM.show;
     if(m==='fail'){fire('onRewardedVideoAdFailedToShow',{code:1});throw {code:'1',message:'show failed'}}
     fire('onRewardedVideoAdShowed');
     await wait(300);
     if(m==='cancel'){setTimeout(()=>fire('onRewardedVideoAdDismissed'),0);throw {code:'REWARDED_AD_CANCELLED',message:'dismissed'}}
     if(m==='reward')fire('onRewardedVideoAdReward',{type:'coins',amount:1});
     setTimeout(()=>fire('onRewardedVideoAdDismissed'),300);
     return {type:'coins',amount:1}}
  }}};})();
"""
BACK = "window.__capL.find(x=>x[0]==='backButton')[1]()"
LOG = "window.__ADL.map(x=>x[0])"
BOX = "[$('hcbox').classList.contains('show'),$('hcbox').innerText.replace(/\\s+/g,' ').trim(),[...$('hcbox').querySelectorAll('button')].map(b=>b.textContent)]"
STOCK = "[G.hintStock,JSON.parse(localStorage.getItem('make10.progress.v4')||'{}').hintStock]"
TOAST = "(()=>{const t=$('toast');return t&&t.classList.contains('show')?t.textContent:''})()"   # 出ているトーストの文（無ければ空）
# 広告の所（画面の下の 50px）に重なる、見えている中身（#banner と、その中を除く）
UNDER_AD = r"""(()=>{const H=innerHeight,top=H-50,bad=[];
for(const e of document.querySelectorAll('#app *')){if(e.closest('#banner'))continue;
 const s=getComputedStyle(e);if(s.visibility==='hidden'||s.display==='none'||+s.opacity===0)continue;
 const r=e.getBoundingClientRect();if(!r.width||!r.height)continue;
 const sc=e.closest('.sheet'),bot=sc?Math.min(r.bottom,sc.getBoundingClientRect().bottom):r.bottom;   // シートの中は、シートの下の端で切れる（その先はスクロールで見える）
 if(e.children.length&&!['BUTTON','INPUT'].includes(e.tagName)&&!e.classList.contains('tok'))continue;
 if(bot>top+0.5&&r.top<H)bad.push((e.id||e.className||e.tagName)+'@'+Math.round(bot))}
return bad.slice(0,6)})()"""
DICT = {
    "ja": ["広告を見て、ヒントを 1 つもらいますか？", "見る", "広告を読み込んでいます", "広告を読み込めませんでした。時間をおいて試してください", "プライバシーの選択"],
    "en": ["Watch an ad to get 1 hint?", "Watch", "Loading ad", "Couldn't load an ad. Please try again later", "Privacy choices"],
    "es": ["¿Ver un anuncio para conseguir 1 pista?", "Ver", "Cargando anuncio", "No se pudo cargar el anuncio. Inténtalo más tarde", "Opciones de privacidad"],
    "pt-BR": ["Assistir a um anúncio para ganhar 1 dica?", "Assistir", "Carregando anúncio", "Não foi possível carregar o anúncio. Tente mais tarde", "Opções de privacidade"],
    "de": ["Werbung ansehen und 1 Tipp bekommen?", "Ansehen", "Werbung wird geladen", "Werbung konnte nicht geladen werden. Bitte versuche es später erneut", "Datenschutzoptionen"],
    "fr": ["Regarder une pub pour obtenir 1 indice\u00a0?", "Regarder", "Chargement de la pub", "Impossible de charger la pub. Réessaie plus tard", "Choix de confidentialité"],
}
KEYS = ["hint.ad_ask", "hint.ad_watch", "hint.ad_loading", "toast.ad_fail", "settings.ad_privacy"]


def read(rel):
    return open(os.path.join(ROOT, rel), encoding="utf-8").read()


def zero_play(ui, mode="course"):
    """ヒントの残り 0 で問題の画面へ"""
    ui.ev("G.hintStock=0;G.hints={};save();go('home');start('%s')" % mode)
    time.sleep(0.15)


def run(ui):
    W, H = SIZES[ui.viewport]

    # ══ Web ══
    ui.open({"ci": 3, "cleared": 3, "hintStock": 0})
    ui.check("Web: アプリでない（IS_APP 偽）・広告の部品を探さない（adPlug が null）・始めない（AD.on 偽・設定を読んでいない）",
             ui.ev("[IS_APP,adPlug(),AD.on,AD.cfg,'Capacitor' in window]"), [False, None, False, None, False])
    ui.check("Web: 枠は今までどおり（--bannerH 52px・--bannerGap 14px。広告は出さない）",
             ui.ev("[getComputedStyle(document.documentElement).getPropertyValue('--bannerH').trim(),"
                   "getComputedStyle(document.documentElement).getPropertyValue('--bannerGap').trim(),$('banner').getBoundingClientRect().height]"),
             ["52px", "14px", 52])
    zero_play(ui)
    ui.click("hint")
    time.sleep(0.15)
    ui.check("Web: ヒント 0 で押すと、今までどおり赤字「ヒントの残りがありません」だけ（広告の確認は出ない）",
             [ui.ev("$('hcbox').classList.contains('show')"), ui.text("sub"), ui.ev("$('sub').className")],
             [False, "ヒントの残りがありません", "sub warn"])
    ui.ev("go('settings')")
    ui.check("Web: 設定の「プライバシーの選択」は隠れている", ui.ev("$('go-adprivacy').offsetHeight"), 0)
    ui.check_no_errors("Web: JS エラー 0")

    # ══ 番号と組み立て ══
    page = read("docs/index.html")
    ui.check("ページに広告の番号（ca-app-pub-）を書いていない（番号は組み立ての型から AdConfig が渡す）", "ca-app-pub-" in page, False)
    gradle = read("app/android/app/build.gradle")
    bt = re.search(r"buildTypes\s*\{(.*?)\n    \}\n", gradle, re.S)
    body = bt.group(1) if bt else ""
    dbg = re.search(r"debug\s*\{(.*?)\n        \}", body, re.S)
    rel = re.search(r"release\s*\{(.*?)\n        \}", body, re.S)
    dbg, rel = (dbg.group(1) if dbg else ""), (rel.group(1) if rel else "")
    fields = lambda s: dict(re.findall(r'buildConfigField\s+"\w+",\s+"(AD_\w+)",\s+(\S+)', s))
    ui.check("debug の組み立ては Google の試し用の広告ユニット（バナー 6300978111・リワード 5224354917）と AD_TEST 真",
             fields(dbg), {"AD_TEST": '"true"', "AD_BANNER": "'\"ca-app-pub-3940256099942544/6300978111\"'",
                           "AD_REWARD": "'\"ca-app-pub-3940256099942544/5224354917\"'"})
    ui.check("release だけが本物の広告ユニット（バナー 7066602530・リワード 7725078083）と AD_TEST 偽",
             fields(rel), {"AD_TEST": '"false"', "AD_BANNER": "'\"ca-app-pub-4676895451156605/7066602530\"'",
                           "AD_REWARD": "'\"ca-app-pub-4676895451156605/7725078083\"'"})
    ui.check("本物の広告ユニットの番号は build.gradle の release にだけある（ほかに書いていない）・BuildConfig を作る",
             [gradle.count("4676895451156605/"), "buildConfig true" in gradle], [2, True])
    man = read("app/android/app/src/main/AndroidManifest.xml")
    ui.check("AndroidManifest に AdMob のアプリ ID（ca-app-pub-4676895451156605~7632744596）",
             re.findall(r'android:name="com\.google\.android\.gms\.ads\.APPLICATION_ID"\s+android:value="([^"]+)"', man),
             ["ca-app-pub-4676895451156605~7632744596"])
    plug = read("app/android/app/src/main/java/app/make10/AdConfigPlugin.java")
    act = read("app/android/app/src/main/java/app/make10/MainActivity.java")
    ui.check("AdConfig の部品は BuildConfig の 3 つを返し、MainActivity が super.onCreate より前に登録する",
             ['@CapacitorPlugin(name = "AdConfig")' in plug,
              all('BuildConfig.%s' % k in plug for k in ("AD_TEST", "AD_BANNER", "AD_REWARD")),
              0 <= act.find("registerPlugin(AdConfigPlugin.class)") < act.find("super.onCreate(savedInstanceState)")], [True, True, True])
    pkg = json.loads(read("app/package.json"))
    var = read("app/android/variables.gradle")
    props = read("app/android/gradle.properties")
    ui.check("部品の版は固定（@capacitor-community/admob 8.5.1・play-services-ads 25.4.0・UMP 4.0.0・画面の部品 1.2.1）",
             [pkg["dependencies"].get("@capacitor-community/admob"), "playServicesAdsVersion = '25.4.0'" in var,
              "userMessagingPlatformVersion = '4.0.0'" in var, "nativeUIEngineVersion=1.2.1" in props], ["8.5.1", True, True, True])

    # ══ アプリ ══
    sid = ui.c.on_new_document(FAKE)
    try:
        ui.open({"ci": 3, "cleared": 3, "hintStock": 0})
        time.sleep(0.3)
        ui.check("アプリ: 起動の順は 設定を読む → 同意の情報 → 初期化 → バナー（同意の画面が要らないときは出さない）",
                 ui.ev(LOG), ["cfg", "consent", "init", "banner"])
        ui.check("バナーは 320×50 の固定（BANNER）を下の真ん中に・余白 0・debug の番号と試しの印をそのまま渡す",
                 ui.ev("window.__ADL.find(x=>x[0]==='banner')[1]"),
                 {"adId": "TEST-BANNER", "adSize": "BANNER", "position": "BOTTOM_CENTER", "margin": 0, "isTesting": True})
        ui.check("アプリの枠: --bannerH 61px（線 1px ＋ 10px ＋ 広告 50px）・--bannerGap 20px・#banner は画面の下の端に 61px・上の線 1px",
                 ui.ev("(()=>{const r=$('banner').getBoundingClientRect(),s=getComputedStyle($('banner')),d=getComputedStyle(document.documentElement);"
                       "return [d.getPropertyValue('--bannerH').trim(),d.getPropertyValue('--bannerGap').trim(),r.bottom===innerHeight,r.height,s.borderTopWidth,"
                       "s.borderTopStyle]})()"),
                 ["61px", "20px", True, 61, "1px", "solid"])
        # どの画面でも、中身が広告の所（下の 50px）に無い
        bad = {}
        for scr, js in (("home", "go('home')"), ("play", "go('home');start('course')"), ("settings", "go('settings')"),
                        ("help", "go('settings');go('help')"), ("stats", "go('settings');go('stats')"),
                        ("licenses", "go('settings');go('licenses')"), ("daily", "go('home');$('m-daily').click()")):
            ui.ev(js)
            time.sleep(0.25)
            b = ui.ev(UNDER_AD)
            if b:
                bad[scr] = b
        ui.check("どの画面（ホーム・問題・設定・遊び方・統計・ライセンス・本編の中のデイリー）でも、見えている中身が広告の所（下の 50px）に無い", bad, {})
        ui.ev("go('home');start('course')")
        time.sleep(0.2)
        g = ui.ev("(()=>{const c=[...document.querySelectorAll('#tray .chip')].map(e=>e.getBoundingClientRect().bottom),"
                  "b=$('banner').getBoundingClientRect();return [Math.round(b.top-Math.max(...c)),Math.round(innerHeight-50-Math.max(...c)),"
                  "$('app').scrollHeight<=innerHeight,document.scrollingElement.scrollHeight<=innerHeight]})()")
        ui.check("問題の画面: トレイの記号から区切りの線まで 29px 以上・広告まで 40px 以上（11.58 までは線まで 23〜24px・広告の所まで 25〜26px）・スクロールしない",
                 [g[0] >= 29, g[1] >= 40, g[2], g[3]], [True, True, True, True])
        ui.check_no_errors("アプリの起動とバナー: JS エラー 0")

        # ── 同意 ──
        ui.ev("go('settings')")
        ui.check("同意を後から変える入口が要らないとき（NOT_REQUIRED）は、設定に「プライバシーの選択」を出さない",
                 ui.ev("$('go-adprivacy').offsetHeight>0"), False)
        # 偽物の値は開き直すと既定に戻るので、FAKE の後に走る種で書き換えてから開く
        sid2 = ui.c.on_new_document("window.__ADM.consent={status:'REQUIRED',isConsentFormAvailable:true,canRequestAds:false,"
                                    "privacyOptionsRequirementStatus:'UNKNOWN'};")
        try:
            ui.open({"ci": 3, "cleared": 3, "hintStock": 0})
            time.sleep(0.3)
            ui.check("同意が要る地域（REQUIRED・画面あり）: 同意の画面を出してから、頼めるなら初期化してバナー",
                     ui.ev(LOG), ["cfg", "consent", "form", "init", "banner"])
            ui.ev("go('settings')")
            ui.check("同意の画面の後に入口が要る（REQUIRED）なら、設定に「プライバシーの選択」を出す（プライバシーポリシーの下）",
                     ui.ev("[$('go-adprivacy').offsetHeight>0,$('go-adprivacy').previousElementSibling.id,$('go-adprivacy').textContent]"),
                     [True, "go-privacy", "プライバシーの選択"])
            ui.click("go-adprivacy")
            time.sleep(0.2)
            ui.check("「プライバシーの選択」を押すと、同意を変える画面（showPrivacyOptionsForm）を出す。初期化を二度しない",
                     ui.ev(LOG), ["cfg", "consent", "form", "init", "banner", "priv"])
        finally:
            ui.c.remove_on_new_document(sid2)
        sid2 = ui.c.on_new_document("window.__ADM.consent={status:'REQUIRED',isConsentFormAvailable:true,canRequestAds:false,"
                                    "privacyOptionsRequirementStatus:'REQUIRED'};window.__ADM.form={status:'REQUIRED',canRequestAds:false,"
                                    "privacyOptionsRequirementStatus:'REQUIRED'};window.__ADM.priv={status:'OBTAINED',canRequestAds:true,"
                                    "privacyOptionsRequirementStatus:'REQUIRED'};")
        try:
            ui.open({"ci": 3, "cleared": 3, "hintStock": 0})
            time.sleep(0.3)
            ui.check("同意が得られない（canRequestAds 偽）: 初期化もバナーもしない（広告を頼まない）", ui.ev(LOG), ["cfg", "consent", "form"])
            zero_play(ui)
            ui.click("hint")
            time.sleep(0.1)
            ui.click("hc-yes")
            time.sleep(0.3)
            ui.check("同意が無いままリワードを選ぶ: 読み込まず、「広告を読み込めませんでした…」・ヒントは増えない",
                     [ui.ev(LOG)[-1], ui.ev(TOAST), ui.ev(STOCK)],
                     ["form", "広告を読み込めませんでした。時間をおいて試してください", [0, 0]])
            ui.ev("go('settings')")
            ui.click("go-adprivacy")
            time.sleep(0.3)
            ui.check("後から「プライバシーの選択」で同意すると（canRequestAds 真）、そこで初期化してバナーを出す",
                     ui.ev(LOG), ["cfg", "consent", "form", "priv", "init", "banner"])
        finally:
            ui.c.remove_on_new_document(sid2)
        sid2 = ui.c.on_new_document("window.__ADM.cfg={test:false,banner:'REAL-BANNER',reward:'REAL-REWARD'};")
        try:
            ui.open({"ci": 3, "cleared": 3, "hintStock": 0})
            time.sleep(0.3)
            ui.check("release の番号（AD_TEST 偽）なら、本物の番号と isTesting 偽を渡す（ページは手で切り替えない）",
                     ui.ev("window.__ADL.find(x=>x[0]==='banner')[1]"),
                     {"adId": "REAL-BANNER", "adSize": "BANNER", "position": "BOTTOM_CENTER", "margin": 0, "isTesting": False})
        finally:
            ui.c.remove_on_new_document(sid2)

        # ── リワード ──
        ui.open({"ci": 3, "cleared": 3, "hintStock": 0})
        time.sleep(0.3)
        zero_play(ui)
        ui.click("hint")
        time.sleep(0.15)
        ui.check("ヒント 0 で押すと、ヒントの確認と同じ箱に「広告を見て、ヒントを 1 つもらいますか？」と 見る・いいえ（まだ読み込まない・増えない）",
                 [ui.ev(BOX), "prep" in ui.ev(LOG), ui.ev(STOCK)],
                 [[True, "広告を見て、ヒントを 1 つもらいますか？ 見る いいえ", ["見る", "いいえ"]], False, [0, 0]])
        ui.check("箱の見た目はヒントの確認と同じ（#hcbox・ボタンは .gub）・赤字は出さない",
                 ui.ev("[[...$('hcbox').querySelectorAll('.gub')].length,$('sub').classList.contains('warn')]"), [2, False])
        ui.click("hc-no")
        time.sleep(0.1)
        ui.check("いいえ: 閉じて、読み込まない・増えない", [ui.ev(BOX)[0], "prep" in ui.ev(LOG), ui.ev(STOCK)], [False, False, [0, 0]])
        ui.click("hint")
        time.sleep(0.1)
        ui.ev(BACK)
        ui.check("戻るボタン: 確認を閉じるだけ（問題の画面のまま）", [ui.ev(BOX)[0], ui.ev("SCR")], [False, "play"])
        ui.click("hint")
        time.sleep(0.1)
        ui.click("hint")
        ui.check("確認が出ている間に丸ボタンをもう一度: 閉じるだけ", ui.ev(BOX)[0], False)

        # 見て、報酬の合図が来る
        ui.click("hint")
        time.sleep(0.1)
        ui.ev("$('hc-yes').click();$('hc-yes')&&$('hc-yes').click()")
        time.sleep(0.02)
        ui.check("見る: 箱は「広告を読み込んでいます」になり、ボタンが消える（2 回押しても読み込みは 1 回）",
                 [ui.ev(BOX), ui.ev(LOG).count("prep")], [[True, "広告を読み込んでいます", []], 1])
        time.sleep(0.2)
        ui.check("読み込みには リワードの番号と試しの印を渡す（debug）",
                 ui.ev("window.__ADL.find(x=>x[0]==='prep')[1]"), {"adId": "TEST-REWARD", "isTesting": True})
        ui.check("見ている間（Showed の後）: AD.showing 真・まだ報酬の前なので増えない", [ui.ev("AD.showing"), ui.ev(STOCK)], [True, [0, 0]])
        time.sleep(0.25)
        ui.check("報酬の合図で 1 つ増え、すぐ保存する（閉じる前）", ui.ev(STOCK), [1, 1])
        time.sleep(0.45)
        ui.check("閉じたら: 箱を閉じ、トースト「ヒント +1」・AD.busy と AD.showing は偽・聞き手を外す",
                 [ui.ev(BOX)[0], ui.ev(TOAST), ui.ev("[AD.busy,AD.showing]"),
                  ui.ev("['onRewardedVideoAdReward','onRewardedVideoAdShowed','onRewardedVideoAdDismissed','onRewardedVideoAdFailedToShow']"
                        ".map(n=>(window.__ADH[n]||[]).length)")],
                 [False, "ヒント +1", [False, False], [0, 0, 0, 0]])
        ui.click("hint")
        time.sleep(0.1)
        ui.check("増えた 1 つで、今までどおりヒントを開ける（1 段階目・残り 0）", ui.ev("[hintLv,G.hintStock]"), [1, 0])

        def watch(mode, prep="ok", wait=1.0):
            ui.c.ev("window.__ADM.show=%s;window.__ADM.prep=%s" % (json.dumps(mode), json.dumps(prep)))
            ui.ev("loadPuzzle(nextOf('course')||cur)")
            zero_play(ui)
            ui.ev("$('toast')&&$('toast').classList.remove('show')")
            ui.click("hint")
            time.sleep(0.1)
            ui.click("hc-yes")
            time.sleep(wait)
            return [ui.ev(STOCK), ui.ev(TOAST), ui.ev(BOX)[0], ui.ev("[AD.busy,AD.showing]")]

        ui.check("途中で閉じた（報酬の前）: 増えない・案内は出さない・箱は閉じる",
                 watch("cancel"), [[0, 0], "", False, [False, False]])
        r = watch("fail")
        ui.check("見せられない: 増えない・「広告を読み込めませんでした…」", [r[0], r[1], r[2], r[3]],
                 [[0, 0], "広告を読み込めませんでした。時間をおいて試してください", False, [False, False]])
        r = watch("reward", prep="fail")
        ui.check("読み込めない（在庫なし・オフライン）: 見せない・増えない・「広告を読み込めませんでした…」",
                 [r[0], r[1], r[2], ui.ev(LOG)[-1]],
                 [[0, 0], "広告を読み込めませんでした。時間をおいて試してください", False, "prep"])
        ui.check("返事は来ても報酬の合図が無い: 増えない（増やすのは合図だけ）", watch("quiet")[0], [0, 0])
        # 読み込みの間に閉じる
        ui.c.ev("window.__ADM.show='reward';window.__ADM.prep='hang'")
        zero_play(ui)
        ui.click("hint")
        time.sleep(0.1)
        ui.click("hc-yes")
        time.sleep(0.1)
        ui.ev(BACK)
        ui.check("読み込みの間に戻るボタン: 箱を閉じる（問題の画面のまま）", [ui.ev(BOX)[0], ui.ev("SCR")], [False, "play"])
        ui.c.ev("window.__ADM.hang({})")
        time.sleep(0.5)
        ui.check("その後に読み込めても、広告を見せない・増えない・案内も出さない・次を押せる",
                 [ui.ev(LOG)[-1], ui.ev(STOCK), ui.ev(TOAST), ui.ev("AD.busy")], ["prep", [0, 0], "", False])
        shows = ui.ev(LOG).count("show")
        # 待ちすぎ（normal の回だけ。10 秒かかる）
        if ui.viewport == "normal":
            ui.c.ev("window.__ADM.prep='hang'")
            zero_play(ui)
            ui.click("hint")
            time.sleep(0.1)
            ui.click("hc-yes")
            time.sleep(10.6)
            ui.check("読み込みが 10 秒で終わらない: 「広告を読み込めませんでした…」・増えない・箱を閉じる",
                     [ui.ev(TOAST), ui.ev(STOCK), ui.ev(BOX)[0], ui.ev("AD.busy")],
                     ["広告を読み込めませんでした。時間をおいて試してください", [0, 0], False, False])
            ui.c.ev("window.__ADM.hang({})")
            time.sleep(0.3)
            ui.check("待ちすぎた後に読み込めても、見せない", ui.ev(LOG).count("show"), shows)
        # 効果音: 見ている間は AudioContext を止め、閉じたら戻す
        ui.ev("window.__SFXL=[];sfxCtx={suspend(){window.__SFXL.push('suspend');return Promise.resolve()},"
              "resume(){window.__SFXL.push('resume');return Promise.resolve()},state:'running'}")
        watch("reward")
        ui.check("効果音: 見ている間は AudioContext を止め（suspend）、閉じたら戻す（resume）", ui.ev("window.__SFXL"), ["suspend", "resume"])
        ui.ev("sfxCtx=null")
        # 残りがあるときは出ない・本編の中のデイリーでは出ない
        ui.ev("G.hintStock=3;save();go('home');start('course')")
        n0 = len(ui.ev(LOG))
        ui.click("hint")
        time.sleep(0.1)
        ui.check("残りがあるときは広告の確認を出さず、今までどおり開く（ヒントの確認がオフ）", [ui.ev("[hintLv,G.hintStock]"), len(ui.ev(LOG))], [[1, 2], n0])
        ui.ev("G.hintStock=0;save();go('home');$('m-daily').click()")
        time.sleep(0.2)
        ui.click("hint")
        time.sleep(0.15)
        ui.check("本編の中のデイリー（残りを使わない）では、残り 0 でも広告の確認を出さない",
                 [ui.ev("$('hcbox').innerText.includes('広告')"), len(ui.ev(LOG))], [False, n0])
        ui.check_no_errors("リワード: JS エラー 0")

        # ── 6 つの言語 ──
        got = {lg: ui.ev("[%s].map(k=>STR_APP[%s][k])" % (",".join(json.dumps(k) for k in KEYS), json.dumps(lg))) for lg in DICT}
        ui.check("6 つの言語の文（I18N-GLOSSARY の呼びかけ方。es は tú・de は du・fr は tu）", got, DICT)
        ui.check("どの言語の文にも感嘆の ! が無い", [lg for lg, v in got.items() if any("!" in x or "！" in x for x in v)], [])
        if ui.viewport == "compact":
            fits = {}
            for lg in DICT:
                ui.c.metrics(320, 568)
                ui.open({"ci": 3, "cleared": 3, "hintStock": 0}, lang=lg)
                time.sleep(0.3)
                zero_play(ui)
                ui.click("hint")
                time.sleep(0.15)
                r = ui.ev("(()=>{const b=$('hcbox').getBoundingClientRect(),bs=[...$('hcbox').querySelectorAll('button')].map(e=>e.getBoundingClientRect()),"
                          "n=[...document.querySelectorAll('#expr .num')].map(e=>e.getBoundingClientRect()),c=[...document.querySelectorAll('#tray .chip')].map(e=>e.getBoundingClientRect()),"
                          "hit=(a,l)=>l.some(r=>a.right>r.left&&a.left<r.right&&a.bottom>r.top&&a.top<r.bottom);"
                          "return [b.left>=0&&b.right<=innerWidth,bs.every(r=>r.right<=innerWidth&&r.width>=60),hit(b,n),hit(b,c),"
                          "$('hcbox').querySelector('.hbin').scrollWidth<=$('hcbox').querySelector('.hbin').clientWidth+1]})()")
                if r != [True, True, False, False, True]:
                    fits[lg] = r
                ui.ev("go('settings')")
            ui.check("320×568: 6 つの言語で、広告の確認の箱が画面に収まり、文が切れず、式の数字とトレイの記号に重ならない", fits, {})
            ui.c.metrics(W, H)
        ui.check_no_errors("言語: JS エラー 0")
    finally:
        ui.c.remove_on_new_document(sid)
        ui.c.metrics(W, H)
