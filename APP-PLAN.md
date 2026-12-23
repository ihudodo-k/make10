# Solve10 アプリ化の計画（Capacitor・Android・縦向き固定）

2026-12-11 に書いた（ユーザーの指示。ブランチ `app-prep`）。この文書は計画で、決まったことは実装と一緒に GAME-SPEC・DAILY-SPEC・CLAUDE.md へ移す。
材料は CLAUDE.md の「残っている作業」、DAILY-SPEC 21-8「アプリ化のときに直すこと」、GAME-SPEC 9 章・11 章、DESIGN.md 3 章、
最終テスト（2026-12-06〜07。C-4 の字の大きさ 2 倍・収益化の前に塞ぐこと・2 つのタブ）。

**段の区切り**

| 段 | 中身 | 状態 |
|---|---|---|
| 第 1 段 | この計画・字をページの中から読む（11.47・D1.35）・Capacitor の土台と、アプリの中かどうかの判定（11.48） | 済み（main。11.47〜11.51） |
| 第 2 段 | ~~サーバーがアプリの Origin を受け付ける~~（**作った**。ブランチ `app-origin`。本番へ置くのは人。3 章）・共有とコピーを Capacitor の部品に（**本編の共有ボタンは 11.53 で Share の部品にした**。コピーは WebView でも動くので部品は入れていない。本編の中のデイリーの共有も 11.54・D1.37 で部品にした。2 章）・~~設定のライセンスとプライバシーポリシー~~（**11.55 で作った**。5 章）・戻るボタンの残り・~~状態バーの色をテーマに合わせる~~（**11.55 で直した**。実機の色は人が見る。4 章） | サーバーは作った（本番はまだ）。ほかはこれから |
| 第 3 段 | 署名・クローズドテスト（12 人以上・14 日）・ストアのページ・申告 → 製品版 | 人が行う作業が中心 |

---

## 1. アプリの中身の作り方

- **元は本編の `docs/index.html` だけ。** Web のデイリー（`docs/daily/`）は入れない。デイリーは本編の中のデイリー（8.9〜。DAILY-SPEC 21 章）を使う
- アプリの中に入れるもの（Capacitor の `webDir`。`app/www/`）:

  | 入れるもの | 元 | 写し方 |
  |---|---|---|
  | `index.html` | `docs/index.html` | 開発者モードと開発者パネル（DEV の印で囲んだ所）を外し、`HAS_DEV` を false にする（11.49。GAME-SPEC 4-5）。ほかは 1 文字も変えない（Web とアプリの違いはページの中で判定する。下の 6） |
  | `fonts/oxanium/digits.woff2`・`OFL.txt` | `docs/fonts/oxanium/` | そのまま |
  | ~~`fonts/oxanium/digits-wght.woff2`~~ | 同じ | **写さない**（11.49。開発者が数字の太さを動かすときだけ読むもの） |
  | `fonts/zenkaku/*.woff2`・`OFL.txt` | `docs/fonts/zenkaku/`（11.47〜） | そのまま |

  入れないもの: `docs/daily/`・`docs/privacy/`（アプリからは公開 URL を開く）・`docs/CNAME`・`robots.txt`・`sitemap.xml`・アイコン（アプリのアイコンは Android の資源で別に作る）
- **写す道具は `python make10.py app`**（11.48 で作った）。`app/www/` を空にしてから上の表のものを写し、写したものの一覧と大きさを出す。
  **`app/www/` は Git に入れない**（`.gitignore`。生成物で、`docs/` と二重に持つとどちらが正か分からなくなるため）。
  組み立ての前に毎回 `python make10.py app` → `npx cap sync android` の順に流す
- 問題データ（BLOB）とデイリーの問題の列は `index.html` の中にあるので、写せばそのまま入る。**ネットが無くても遊べる**
  - デイリーの列は、アプリを出した時点の列しか持たない（今は 2029-10-28（日）まで）。列の終わりより前に新しい版を出す。
    どれだけ埋めるかはユーザーが決める（DAILY-SPEC 21-8）。列の終わりの日は「問題がありません」になる（今と同じ）

## 2. 外とのつながり

本編の `docs/index.html` が外とつながる所の全部（2026-12-11 に `https://` を全部拾って確かめた）:

| もの | 今（Web） | アプリでどうするか |
|---|---|---|
| Google Fonts（Zen Kaku Gothic New。`fonts.googleapis.com`・`fonts.gstatic.com`） | 読んでいた | **11.47 でやめた**（`docs/fonts/zenkaku/` に絞った字を置き、ページの中から読む）。アプリはネットが無くても同じ字 |
| 数字の字（Oxanium） | `docs/fonts/oxanium/`（11.38〜） | そのまま入る |
| みんなの結果（`https://api.make10.app/r`。本編の中のデイリー） | Web からは送れる | アプリは Origin が違うので今は断られ、「通信できないとき」と同じに何も出さない。**サーバーを直してから**出る（下の 3） |
| 別の端末へ移す（`https://api.make10.app/x`・`/x/take`） | 本編には無い（Web のデイリーだけ） | 第 2 段で決める（下の 6） |
| プライバシーポリシー（`https://make10.app/privacy/`。設定の 1 行。11.55） | 新しいタブ | 端末のブラウザーで開く（AppLauncher の部品 `@capacitor/app-launcher` 8.0.1。5 章） |
| 共有（`navigator.share`）・コピー（`navigator.clipboard`） | ブラウザーの機能 | Android の WebView は `navigator.share` を持たない。**11.61 から自作の部品 `ShareSheet`（`ShareSheetPlugin.java`。DAILY-SPEC 9 章）が先で、`@capacitor/share` は予備。** 前の記録: **本編の共有ボタンは 11.53 で Capacitor の Share の部品（`@capacitor/share` 8.0.3）にした**（アプリの中のときだけ。閉じただけなら何もしない・部品が無い・失敗したときだけコピー。Web は今のまま。GAME-SPEC 5-5）。コピー（`navigator.clipboard`）は WebView でも動いている（実機で確かめた）ので、Clipboard の部品は入れていない。**本編の中のデイリーの共有（`doShare()`）も 11.54・D1.37 で部品を使う形にした**（Web のデイリーと同じ文。閉じただけならコピーしない・部品が無い／失敗したときだけコピー。DAILY-SPEC 8 章・21-8） |
| 共有の文の URL（`SHARE_URL`・`DAILY_URL`） | `https://make10.app/?c=コード`（11.53。開くとその問題）・`…/daily/` | 受け取った人は今は Web で開く。**アプリで開く道（Android の App Links。`make10.app` に `assetlinks.json` を置き、アプリに intent-filter を足す）は、署名の鍵を作った後**（`assetlinks.json` に鍵の指紋が要る）。**Play ストアへの案内（アプリが無い人をストアへ）は、ストアに出した後**。本編の Web 版を閉じた後は、Play ストアの URL か `/daily/` に替える（下の 6） |
| 計測（Cloudflare Web Analytics） | Web のデイリーだけ（ホスト名が `make10.app` のときだけ） | 本編には無い。アプリにも入れない |
| 振動（`navigator.vibrate`） | ブラウザーの機能 | WebView でも動く（要るのは `VIBRATE` の権限。Capacitor の土台に入っている）。第 2 段で実機で確かめる |
| 効果音（AudioContext） | ブラウザーの機能 | WebView でも動く。第 2 段で実機で確かめる |
| 保存（`localStorage`） | ブラウザーの機能 | 最初の版はそのまま（WebView の `localStorage` はアプリのデータとして残る）。アプリのデータを消すと消える。Capacitor Preferences へ移すかは、最初の版の後に決める（GAME-SPEC 9 章） |

**ネットが無くても遊べること**: 字・問題・デイリーの列が中にあるので、全部遊べる。ネットが要るのはみんなの結果だけで、無ければ今と同じに出さない。

## 3. サーバー（`worker/`）

- **作った（ブランチ `app-origin`。2026-12-13）。本番へ置くのは人（下の「本番に置く順番」）。** それまでは `ALLOW_ORIGIN = "https://make10.app"` の 1 つだけを受け付け、ほかは 403（`{"e":"origin"}`）だった
- **アプリの Origin を決める**: Capacitor の Android は既定で `https://localhost`。**`server.hostname` を `app.make10.app` にする案**（11.48 の土台はこの形）。
  Origin が `https://app.make10.app` になり、ほかのアプリの `https://localhost` と区別できる。`make10.app` の下の名前なので、持ち主もはっきりする
  （この名前の DNS は作らない。WebView の中だけの名前で、外へは出ない）
- **サーバーの変更**（作った）: `ALLOW_ORIGIN` を「`,` で区切った一覧」にし（前後の空白は捨て、空の項目は無視する）、要求の Origin が一覧に**そのまま**あれば、その Origin を `Access-Control-Allow-Origin` に返す
  （前方一致・後方一致では通さない。一覧に無い・Origin が無ければ今と同じ 403 `{"e":"origin"}` で、`Access-Control-Allow-Origin` は付けない。一覧そのものは返さない。`Vary: Origin` はいつも付ける）。
  `/r`・`/x`・`/x/take` と OPTIONS（前もっての問い合わせ）の全部で同じ扱い（**OPTIONS は、それまで誰にでも 204 だった**のを、一覧に無い Origin には 403 にした）。
  `wrangler.toml` は `ALLOW_ORIGIN = "https://make10.app,https://app.make10.app"`（`make10.py daily` が書くのは `DAILY_START` の行だけなので、ぶつからない）。
  `worker/test/local_test.mjs` に、アプリの Origin で `/r` の GET・POST・OPTIONS と `/x`・`/x/take` が通りヘッダーがアプリの Origin・`make10.app` も今までどおり・
  ほかの Origin（`https://example.com`・`http://app.make10.app`・`https://app.make10.app.example.com`・`https://x.app.make10.app`・`https://localhost`・Origin 無し）は 403・一覧の書き方の揺れ、を足した
  （`npm.cmd test` 55/55。わざと壊した 7 つ（一覧の 1 つ目しか見ない・一覧の全部を返す・前方一致・空白を捨てない・空の項目を捨てない・OPTIONS を誰にでも 204・前の比べ方）がどれも赤）
- **本番に置く順番**（今までと同じく**サーバーが先**）:
  1. サーバーの変更を `worker/` で `npm.cmd test` → `npm.cmd run deploy`（人が行う）。この時点で Web は何も変わらない（`make10.app` は今までどおり受け付ける）
  2. 本番で `curl.exe -i -H "Origin: https://app.make10.app" "https://api.make10.app/r?n=1"` が 200 で、`Access-Control-Allow-Origin: https://app.make10.app`
  3. その後でアプリを組み立てて試す（アプリが先だと、テストの人の結果は断られて、何も出ないだけで済むが、確かめられない）
- WAF の回数の制限（10 秒に 5 回）は IP ごとなので、アプリでもそのまま効く

## 4. Android の作法

| もの | どうするか | どの段 |
|---|---|---|
| **戻るボタン** | 本編にはもう `goBack()` がある（`popstate` で呼ぶ。ヒントの確認を閉じる → 問題の画面ならホーム → 設定は入る前の画面 → 統計と遊び方は設定 → ホームなら「もう一度タップでゲームを終了します」、2.5 秒の中にもう一度で終了）。アプリでは Capacitor の App の `backButton` を `goBack()` につなぐ（11.48）。足すもの: ギブアップの確認を閉じる・開発者パネルを閉じる（11.48）。正解のカードが出ているときは今のまま（問題の画面からホームへ） | 第 1 段・第 2 段で実機 |
| 終了の確認の文 | `toast.exit_confirm`（6 つの言語にある）。「（アプリ版ではここで終了します）」の `toast.exit_app` は Web でだけ出る | そのまま |
| **縦向き固定** | `AndroidManifest.xml` の activity に `android:screenOrientation="portrait"`（11.48） | 第 1 段 |
| **ホーム画面のアイコンと起動画面** | 11.59 までは Capacitor の見本のまま（白い地に青い X の印）だった。**11.60 から**: ストアのアイコンと同じ盤の絵（金の 10・線・白の 1 2 3 4。`store/icon-512.png`）で、アダプティブアイコン（地は色 `#121213`・前景 `mipmap-*/ic_launcher_foreground.png`・テーマのアイコン（Android 13〜）の単色 `ic_launcher_monochrome.png`・7.x の `ic_launcher.png`・`ic_launcher_round.png`）。前景の盤は 108dp の層の真ん中で、対角線 62dp（安全な範囲は直径 66dp の円）。円・スクワークル・角丸・しずくで切り抜いても欠けない（`store/check/crop-*.png`。`store/make.py android` が画素で確かめる）。**起動画面**は、地を `#121213` にして真ん中に同じ盤の絵（`drawable-*/splash_icon.png`。288dp・絵は直径 192dp の円の中）を出す（`styles.xml` の `AppTheme.NoActionBarLaunch`。Android 12 からの `windowSplashScreenBackground`・`windowSplashScreenAnimatedIcon`。7〜11 は同じ値で窓の地が描く）。地だけにしなかったのは、Android 12 からは何も指定しないと端末の明暗で白い地と既定の印が出るためで、絵を出しても出さなくても白く光るかは変わらない（白く光らないのは、起動画面・本編の窓の地・WebView の地 `capacitor.config.json` の `backgroundColor` の 3 つが同じ #121213 だから）。絵は `python store/make.py android` が作る（手で直さない）。実機での見え方は人が確かめる | 11.60 |
| **状態バーと画面の下（ナビゲーションバー）の色** | 黒のテーマ（`--ink` の黒 #121213）に合わせる。11.48 は Android のテーマ（`styles.xml`）の `statusBarColor`・`navigationBarColor` で塗ったが、実機（Galaxy・Android 15 以上）で上の帯が #000000・下の 3 つのボタンの帯が #0e0e0e ほどで、ページの地と段差があった。**原因（11.55 で確かめた）**: ① targetSdk 36 なので Android 15 から画面の端まで描く（edge-to-edge）のが決まりで、`statusBarColor`・`navigationBarColor` は効かない（帯は透明）。② ページは `viewport-fit=cover` を使っていないので帯の下に潜らず、Capacitor 8 の SystemBars（本体の部品。`insetsHandling` css）が WebView の親に帯の高さの余白を付ける。帯の裏に見えるのは窓の地で、SystemBars は窓の地を `windowBackground` の色で塗る（`SystemBars.setStyle()`）。それが `@android:color/black`（#000000）だった。③ 3 つのボタンの帯には、Android 15 から半透明の膜が既定で重なる（`enforceNavigationBarContrast` が真）。**直し（11.55）**: `styles.xml` の `windowBackground` を #121213 にし、`enforceNavigationBarContrast`・`enforceStatusBarContrast` を false にした（Android 10 から効く）。字と印は明るいまま（`SystemBars` の `style` DARK・`windowLightStatusBar`・`windowLightNavigationBar` が false）。Android 14 までは今までどおり `statusBarColor`・`navigationBarColor` で塗る。部品は足していない（本体の SystemBars が塗る窓の地の色を、Android のテーマで決めるだけで足りるため）。ページは帯の下に潜らないまま（11.51 のホームは変わらない）。実機の色は人がスクリーンショットで確かめる。白のテーマ（ライトモード）を本編に入れたら、窓の地と `SystemBars` の `style` をテーマに合わせて替える | 第 1 段・第 2 段（11.55） |
| **画面の端の余白（safe area）** | 本編は `env(safe-area-inset-*)` を使っていない。edge-to-edge で状態バーの下に上の段が潜るなら、`viewport-fit=cover` と `env(safe-area-inset-top/bottom)` を `.top` と広告の枠（`--bannerH`）に足す。実機で見てから決める | 第 2 段 |
| **文字の大きさの設定** | **WebView の `textZoom` を 100 に固定する**（ユーザーの案。11.48 で入れた）。端末で文字を大きくしても、アプリの中の字は変わらない。1.3 倍は 11.26 で崩れないようにしたが、2 倍は崩れる（最終テスト C-4）。固定すればどちらも起きない。見えにくい人への配慮は、後でアプリの設定に「文字を大きく」を足すかで考える | 第 1 段 |
| **長押しと文字の選択** | 盤とトレイは `user-select:none`・`touch-action:none` が付いている。ほかの文（遊び方・統計）は選べる。アプリでは長押しの選択と、選択のメニューを止める（`-webkit-user-select:none`・`-webkit-touch-callout:none` を body に。**問題の共有コード `#pcodev` だけは選べるまま**（6.4。タップでコピーもある））。アプリの中のときだけ効く class で入れる | 第 2 段 |
| **引っぱって更新** | WebView には無い（Chrome のアプリの機能）。body の `overscroll-behavior:none` も入っている。実機で、上へ引いても再読み込みが起きないことだけ見る | 第 2 段で確かめ |
| 画面を回したとき・分割画面 | 縦向き固定で回らない。分割画面と大きい画面（タブレット）は、Web の `qa/visual.py` の 1440×900 で崩れないことを見ているので、そのまま | 確かめだけ |
| アプリを裏に回したとき | 効果音は `visibilitychange` で止める（今ある）。2 つのタブの読み直し（11.25）は、アプリでは窓が 1 つなので起きない | そのまま |

## 5. 設定に置くもの

**11.55 で作った**（決まりは GAME-SPEC 5-0-1。ケース `legal`）。

- **プライバシーポリシーへのリンク**: 設定の「その他」の終わり（統計の下・版の表示の上）に 1 行。`https://make10.app/privacy/` を、アプリでは端末のブラウザーで開く
  （AppLauncher の部品 `@capacitor/app-launcher` 8.0.1 の `openUrl`。部品が無い・開けないときは Capacitor 本体が外のホストへの移動を端末のブラウザーへ渡す。
  どちらでもアプリの WebView は make10.app へ移らない。`allowNavigation` に make10.app を足さない）。Web では新しいタブ。
  文は辞書（6 つの言語）。Play Console の「データの安全性」とストアのページにも同じ URL を書く
- **プライバシーの選択（11.59）**: 広告の同意（Google の UMP）を後から変える入口。プライバシーポリシーの下に、同意が要る地域でだけ出す（GAME-SPEC 10 章）
- **ライセンス**: 設定の 1 行（プライバシーポリシーの下）から開くシート。Oxanium と Zen Kaku Gothic New の、名前・著作権の表示・SIL Open Font License 1.1 の全文
  （`docs/fonts/*/OFL.txt` を開いたときに読む）と、Capacitor（`@capacitor/core`・`android`・`app`・`share`・`app-launcher`）の著作権の表示と MIT の全文。
  OFL と MIT の文は英語のまま（訳さない）。見出しと 1 行の説明だけを辞書に入れた。**部品を足したら、ここにも足す**（ケース `legal` が `app/package.json` と突き合わせる）
- ~~アプリの APK には、Capacitor が使う AndroidX などの Google のライブラリ（Apache License 2.0）も入る。これをライセンスの画面に足すかは、ストアに出す前に決める（11.55 では足していない）~~ **済み**（11.55 の追補。ユーザーの指示）:
  `app/android` で `gradlew :app:dependencies --configuration releaseRuntimeClasspath` の一覧（解決後の版で 50 件）を取り、POM のライセンスを見た。どれも Apache License 2.0
  （AndroidX 41・Apache Cordova の `org.apache.cordova:framework`・Kotlin と kotlinx-coroutines と `org.jetbrains:annotations`・Guava の `listenablefuture`・JSpecify）。
  部品の中に NOTICE ファイルは無い。ライセンスの画面の「ソフトウェア」（11.61 までは「部品」）の Capacitor の下に、名前の一覧（`group:artifact`。版は書かない。中身の無い `kotlinx-coroutines-bom` は除いた 49 件）と
  Apache License 2.0 の全文（AndroidX の部品の `LICENSE.txt`。条文は apache.org の文と同じ）を置いた（`#lic-apache`。辞書に入れない）。
  **Android の部品（Capacitor・`build.gradle` の依存）を足したら・版を上げたら、同じコマンドで一覧を取り直し、ここにも足す**（Apache 2.0 でないものがあれば、その文も足す）
- **11.59（広告の部品）で足したもの**: 一覧を取り直すと 79 件になった。広告の部品 `@capacitor-community/admob` と、その中の画面の部品 `io.github.webview-native-ui:engine`・`org.checkerframework:checker-qual`（どれも MIT。`#lic-admob` に著作権の表示と MIT の文）、
  Google の SDK（`com.google.android.gms:play-services-*` 9 件・`com.google.android.play:hsdp`・`com.google.android.ump:user-messaging-platform`。POM のライセンスは Android Software Development Kit License。`#lic-google` に名前と、ライセンスの名前と場所）、
  Apache 2.0 の 11 件の AndroidX（browser・datastore・room・sqlite・work・privacysandbox ほか）・Guava の `guava`・`failureaccess`・`error_prone_annotations`・`j2objc-annotations`・`jsr305`・`kotlinx-coroutines-bom`（`#lic-apache` の一覧へ）

## 6. Web とアプリで違う所

| もの | Web | アプリ |
|---|---|---|
| 判定 | — | `window.Capacitor?.isNativePlatform?.()` が真のときだけアプリ（11.48 の `IS_APP`。Web では必ず偽で、何も変わらない） |
| Web のデイリーの「もっと解きたい人はアプリで」（`APP_LINK`） | 今は `false` | アプリを公開したら `true` にし、行き先を Play ストアの URL に（DAILY-SPEC 13-5） |
| 本編の Web 版を閉じる・`/` を `/daily/` へ移す | 今は開いている | **製品版の公開の後**。クローズドテストの間は Web の本編を残す（テストの人が比べられる）。閉じるときは、記録の引き継ぎはしない（CLAUDE.md の残っている作業） |
| データ移行 | Web のデイリーだけ（コードを出す・受け取る） | 最初の版は持たない。足すなら「Web のデイリーの記録を受け取る」だけ（保存の形は同じ。DAILY-SPEC 21 章の表）。サーバーの Origin の変更（3）の後でないと動かない |
| 広告の枠 | 言葉の無い枠（11.43。高さ `--bannerH` 52px・トレイとの間 14px）。広告は出さない | **AdMob のバナー（11.59）**。枠は 61px（線 1px ＋ 10px ＋ 320×50 の広告）・トレイとの間 20px。リワード（ヒント 0 のとき）と同意（UMP）・設定の「プライバシーの選択」も。決まりは GAME-SPEC 10 章 |
| 共有の URL | `make10.app/?c=コード`（11.53） | 同じ URL（今は Web で開く）。App Links は署名の鍵の後・Play ストアへの案内はストアに出した後（2 章の表）。Web の本編を閉じたら Play ストアか `/daily/` |
| 進捗をリセット | 開発者パネルのボタンだけ（11.50。設定の行は消した） | 無い（開発者パネルごと外す） |
| 開発者パネル | 合い言葉だけ（11.49。ハッシュで比べる。11.48 まではタイトル 7 回タップか、コードに書いた合い言葉） | **入れない**（11.49。`python make10.py app` が外す。Web のページでは今までどおり） |

## 7. 収益化の前に塞ぐこと（最初の版は広告も課金も無い前提）

**11.58・D1.40 で 1 と 2 を塞ぎ（案 1-A。DAILY-SPEC 21-9）、11.59 で広告（バナーとリワード）を入れた。** 下は当時の記録

残っているのは 2 つ（CLAUDE.md の残っている作業・DAILY-SPEC 21-9・`qa/tabs_move.py` の「既知」。3 は 11.49 で片付いた）:
1. 端末の日付を進めて解くと、デイリーの連続の報酬（ヒント）が渡る（11.39 から最大 5 つ。21 日で 25）
2. データ移行で受け取った日にも報酬が渡る
3. ~~開発者モードの合い言葉がコードに見えている~~ **11.49 で片付いた**: 合い言葉はページに書かず、ハッシュで比べる。題を 7 回押す道は消した。
   開発者で得をする仕掛けは 2 つ（挑戦が開く・`SKIP100` でクラシックが 100 問進む）で、どちらも開発者のときだけ。ストアのアプリには開発者モードごと入れない

**案**: 最初の版には広告も課金も無いので、ヒントを増やしても得をするのは本人だけで、お金にも他の人にも影響しない。
**リリースの後に回す**のを勧める。ただし次の 2 つは最初の版の前にしておく:
- ~~3 の合い言葉~~（11.49 で片付いた）
- 2: アプリの最初の版にデータ移行を入れないなら、アプリでは起きない
収益化（広告・ヒントの購入）の前には、1 を DAILY-SPEC 21-9 の案（①解いた時刻の順・②サーバーの時刻・③1 日 1 つまで）のどれかで塞ぎ、2 を受け取った日を数えない形にする。

## 8. 字の大きさ・見た目で残っていること

- 字の大きさ 2 倍で崩れる所（最終テスト C-4）: `textZoom` を 100 に固定すればアプリでは起きない（4）。Web は残る
- ライトモード（本編）: 急がない（CLAUDE.md の残っている作業）。入れたら状態バーの色をテーマで替える

## 9. 人が手で行う作業と順番

**鍵・パスワード・トークンは Claude Code に渡さない。** 署名の鍵（keystore）はリポジトリの外に置き、`.gitignore` でも守る（`*.jks`・`*.keystore`・`keystore.properties`。11.48）。

1. **Android Studio と JDK を入れる**（このパソコンには入っていない。2026-12-11 に確かめた）。手順は `app/README.md`
2. `app/` で `npm.cmd install` → `python make10.py app` → `npx.cmd cap sync android` → `cd android` → `.\gradlew.bat assembleDebug`（試しの組み立て。署名なし）
3. 手元の Android の端末（USB デバッグ）かエミュレーターで、試しの版を入れて触る（縦向き・状態バー・戻るボタン・字・効果音・振動）
4. **サーバーの変更を本番に置く**（3 章。第 2 段の後）
5. **Google Play Console の登録**（開発者アカウント。個人なら本人確認と、端末の確認がある。登録料）
6. **アプリの署名**: Play App Signing を使う。アップロード用の鍵を作り、リポジトリの外に保管し、控えも取る（なくすと更新できない）。**アプリの ID（パッケージ名）は `app.solve10`**（2026-12-18。Play Console のアプリがこの名前で作られていたので、`app.make10` から合わせた。WebView の中の名前 `app.make10.app` は替えない（3 章。サーバーの `ALLOW_ORIGIN`））。**2026-12-18 に鍵を作った**（`C:\Users\0ihud\keys\solve10-upload.jks`・別名 `upload`）。合い言葉は `app/android/keystore.properties` に書く（Git に入れない）。`.\gradlew.bat bundleRelease` で、この鍵で署名した AAB ができる（`versionCode`・`versionName` は `APP_VERSION` から自動。11.57 → 1157・`"11.57"`）。書き方と手順は `app/README.md` の「鍵（署名）」。**鍵の控えを、このパソコンの外にも取る**（人が行う）
7. **アプリを作る**（Play Console）: 名前・既定の言語・無料・アプリの種類（ゲーム・パズル）
8. **ストアのページ**: 短い説明・長い説明（6 つの言語のどこまでにするか）・アイコン 512×512・フィーチャー グラフィック 1024×500・スクリーンショット（縦。2 枚以上）。**画像は 2026-12-21 に作った**（`store/`。`python store/make.py` で作り直す。スクリーンショットは 1080×1920 を en と ja で 6 枚ずつ。同じ日の 2 回目で、アイコンをフィーチャーグラフィックの右の盤の絵に替え、上に見出しを置いた説明つきの 12 枚 `store/captioned/` を足した。説明なしの 12 枚も残す）。**同じ日の 3 回目で、6 つの言語の全部にした**: 掲載の文（アプリ名・短い説明・詳しい説明）を `store/listing/<言語>.md` に置き（en と ja はユーザーが Play Console に入れた文をゲームと照らして直したもの・es・pt-BR・de・fr はその訳。`python store/make.py listing` が字数と感嘆の ! を確かめる）、説明つきと説明なしのスクリーンショットを es・pt-BR・de・fr でも 6 枚ずつ作った（画面はその言語で写す）
9. **データの安全性の申告**: 集めるもの（みんなの結果に送る 4 つの数。個人とは結びつかない・暗号化して送る・消してほしいの窓口）。プライバシーポリシーの URL `https://make10.app/privacy/`。広告なし
   **11.59（広告を入れた）からの案**（申告は人が行う。Google の説明 https://developers.google.com/admob/android/privacy/play-data-disclosure と照らして決める）:

   | データの種類（Play の区分） | 集める | 共有 | 目的 | 必須か | 何が・どこから |
   |---|---|---|---|---|---|
   | デバイスまたはその他の ID | はい | はい（Google） | 広告またはマーケティング・分析・不正防止、セキュリティ、コンプライアンス | 必須 | 広告 ID・アプリセット ID。Google Mobile Ads SDK |
   | 位置情報 → おおよその位置情報 | はい | はい（Google） | 広告またはマーケティング・分析・不正防止 | 必須 | IP アドレスから推定。Google Mobile Ads SDK |
   | アプリのアクティビティ → アプリの操作 | はい | はい（Google） | 広告またはマーケティング・分析・不正防止 | 必須 | 広告の表示・タップ・動画の再生。Google Mobile Ads SDK |
   | アプリの情報とパフォーマンス → クラッシュログ・診断 | はい | はい（Google） | 分析・不正防止 | 必須 | Google Mobile Ads SDK |
   | アプリのアクティビティ → その他の操作（ゲームの結果） | はい | いいえ | アプリの機能（みんなの結果） | 必須 | デイリーの 4 つの数（問題番号・結果・時間・ヒントの回数）。人や端末と結びつけず、足した数だけを保存。集計のサーバー（Cloudflare） |

   ほかの答え: 送るものはすべて暗号化（HTTPS）・アカウントは無い・名前やメールは集めない・削除の依頼の窓口はプライバシーポリシーのアドレス（結果は足した数だけなので、1 人分は消せないと書く）・
   アプリの中の遊んだ記録と設定は端末の中だけ（申告に入れない）・データ移行はアプリに無い
10. **コンテンツのレーティング**（アンケート。暴力などなし）・対象年齢・ニュース アプリでない・政府のアプリでない など、Play Console の「アプリのコンテンツ」の全部
11. **クローズドテスト**: 個人の新しい開発者アカウントは、**12 人以上のテスターが 14 日続けて参加**してから製品版を申請できる。テスターの Google アカウントの一覧（メール）を用意し、テストのトラックに招く
12. 14 日の後に製品版を申請 → 審査 → 公開。公開したら 6 章の `APP_LINK` と Web の本編を閉じる作業

## 10. 確かめ方

- Web の回帰（`verify_ui.py`・`verify_daily.py`）は、アプリの中かどうかの判定が偽のまま流れる。**Web では何も変わらない**ことは、判定が偽のときの値と、全部のケースが通ることで見る
- アプリの中の動き（判定が真）は、ハーネスで `window.Capacitor` の偽物を入れて開くケース `app`（11.48）で見る（戻るボタンの呼び先・終了・判定の class）。実機の確かめは人が行う（9 章の 3）
