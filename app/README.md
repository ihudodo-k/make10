# Solve10 の Android アプリ（Capacitor）

アプリ化の計画は、リポジトリの直下の `APP-PLAN.md`。ここは、**組み立てに要る道具と、人が流すコマンド**の手順。
土台は 11.48（2026-12-11。ブランチ `app-prep`）で作った。まだストアには出さない。

## 中身

| もの | 中身 |
|---|---|
| `package.json`・`package-lock.json` | Capacitor 8.7.1（11.60 で 8.3.8 から上げた。8.3.8 は npm audit が critical（GHSA-rvm3-566m-v7fv。CapacitorHttp を使うときだけの穴で、このアプリは使っていない）と出していた。Capacitor 8 の中の今の版。上げた後の `npm audit` は 0 件）（`@capacitor/core`・`@capacitor/android`・`@capacitor/cli`）と App の部品 8.1.2（戻るボタンと終了）・Share の部品 8.0.3（11.53。共有ボタンで Android の共有の画面を出す。**11.61 からは予備**で、先に使うのは自作の部品 `ShareSheetPlugin.java`（`MainActivity` が登録。選んだか閉じただけかを見分ける。DAILY-SPEC 9 章）。Capacitor 8 に合う最後の版で、9 は Capacitor 9 が要る）・AppLauncher の部品 8.0.1（11.55。設定のプライバシーポリシーを端末のブラウザーで開く。Capacitor 8 に合う最後の版）・**広告の部品 `@capacitor-community/admob` 8.5.1**（11.59。バナーとリワードと Google の同意の画面 UMP。8.x の最後の版で、9.0.0 から先は `@capacitor/core` 9 が要る。部品の Android の側が使う Google の SDK の版は幅で書かれているので、`android/variables.gradle` の `playServicesAdsVersion` 25.4.0・`userMessagingPlatformVersion` 4.0.0 と、`android/gradle.properties` の `nativeUIEngineVersion` 1.2.1 で固定した）。版は固定。部品を足したら `npm.cmd ci` → `npx.cmd cap sync android` で Android のプロジェクトにも入る |
| `capacitor.config.json` | アプリの ID `app.solve10`（2026-12-18 に `app.make10` から替えた。Play Console のアプリのパッケージ名が `app.solve10` で作られていて、そちらは変えられないため。**Play ストアに出した後は変えられない**。`android/app/build.gradle` の `applicationId` と `strings.xml` の `package_name`・`custom_url_scheme` も同じ。**Java の package と `namespace` は `app.make10` のまま**（R と `MainActivity` の場所を決めるだけで、端末とストアが見る ID とは別。`AndroidManifest.xml` の `.MainActivity` は namespace から `app.make10.MainActivity` になる。FileProvider は `${applicationId}` なので `app.solve10.fileprovider`））・名前 `Solve10`（11.56 から。前は Make10。ホーム画面のアイコンの下の名前は `android/app/src/main/res/values/strings.xml` の `app_name` も同じ）・中身の場所 `www`・WebView の中の名前 `https://app.make10.app`（サーバーが受け付ける Origin。APP-PLAN 3 章）・状態バーの字は明るい（`SystemBars` の `DARK`） |
| `www/` | **Git に入れない**（生成物）。`python make10.py app` が `docs/index.html` と `docs/fonts/` の字から作る。**11.49 から、開発者モードと開発者パネルを外して作る**（ストアに出すため。`docs/index.html` の DEV の印の所を外し、`HAS_DEV` を false に。GAME-SPEC 4-5）。実機で開発者パネルを使える試しの組み立ては、まだ作れない（作るかは相談中） |
| `android/` | `npx cap add android` が作った Android Studio のプロジェクト。手で直したのは 3 か所: `AndroidManifest.xml`（縦向き固定 `screenOrientation="portrait"`・振動の権限 `VIBRATE`）・`MainActivity.java`（端末の文字の大きさを効かせない `textZoom` 100）・`res/values/styles.xml`（状態バーと下のバーの色 `#121213`。11.55 から、Android 15 からの帯の裏に見える窓の地 `windowBackground` も `#121213`・3 つのボタンの帯の膜を外す `enforceNavigationBarContrast` false。わけは APP-PLAN 4 章）。**11.60 から、ホーム画面のアイコンと起動画面**: `res/mipmap-*/`（アダプティブアイコンの前景・単色・7.x のアイコン）・`res/drawable-*/splash_icon.png`（起動画面の絵）は `python store/make.py android` が作る（手で直さない）。地の色は `res/values/ic_launcher_background.xml`（#121213）。起動画面は `styles.xml` の `AppTheme.NoActionBarLaunch`（地 #121213・絵 `splash_icon`）。Capacitor の見本の `splash.png`（白い地と印）と使っていなかった見本のアイコンの部品は消した。WebView の地は `capacitor.config.json` の `backgroundColor`（#121213。読み込みの前に白く光らない） |

Capacitor 9 は Node 24 以上が要る（このパソコンは Node 22）ので、Node 22 で動く 8 にした。

## 道具を入れる（人が行う。1 回だけ）

2026-12-11 に入れた（Android Studio・Temurin 21・SDK の API 36）。入れ直すときの手順:

1. **Android Studio** を入れる: https://developer.android.com/studio から Windows 用を落として入れる（既定のまま進める）。
   最初の起動の「Setup Wizard」で **Standard** を選ぶと、Android SDK（`C:\Users\0ihud\AppData\Local\Android\Sdk`）が入る。
   **Android Studio に付いている JDK（jbr）は使わない**: 今は Java 25 で、Gradle 8.14.3 は Java 25 の上で動かない（Java 25 は Gradle 9.1.0 から。
   Gradle と AGP の版は上げない）
2. **JDK は Temurin 21 を入れる**: https://adoptium.net/ から Windows 用の JDK 21（.msi）を落として入れる。インストーラーの途中の
   「Set JAVA_HOME variable」を入れる（JAVA_HOME が `C:\Program Files\Eclipse Adoptium\jdk-21.0.13.10002-hotspot\` のようになる）
3. **SDK に API 36 を足す**: 初回の案内（Standard）では API 37 だけが入る。Android Studio の **Settings → Languages & Frameworks → Android SDK**
   の **SDK Platforms** で **Android 16（API 36）** に印を付けて Apply。**SDK Tools** の **Android SDK Build-Tools**・**Android SDK Platform-Tools** にも印があることを見る
4. ANDROID_HOME を足す（ユーザーの環境変数。入れた後に PowerShell を開き直す）:
   ```
   [Environment]::SetEnvironmentVariable("ANDROID_HOME", "$env:LOCALAPPDATA\Android\Sdk", "User")
   ```
5. **Python はフルパスで流す**: この PC では `python` と `py` が Microsoft Store の案内に向いていて動かない。
   `C:\Users\0ihud\AppData\Local\Python\bin\python.exe` を使う

## 組み立てる（人が流す。PowerShell で）

**フォルダーの名前**: 本体のフォルダー `C:\ゲーム\make10` の名前に英数字以外があると、AGP が「Your project path contains non-ASCII characters」で止める。
`subst M: C:\ゲーム\make10` で英数字だけのドライブ M: に見せ、`M:\app\android` で gradlew を流す（`overridePathCheck` は使わない）。

- subst は再起動で消える。再起動したら、もう一度 `subst M: C:\ゲーム\make10` を流す（M: が既にあれば要らない。`subst` だけで今の割り当てが出る）
- M: は本体のフォルダーそのもの（写しではない）。**M: の中で消したものは本体からも消える**

最初に Node のパスを足す（この PC では Node が PATH に入っていない。その窓の中だけ効く）:

```
$env:Path = "C:\Users\0ihud\tools\node-v22.23.3-win-x64;" + $env:Path
subst M: C:\ゲーム\make10
cd M:\
C:\Users\0ihud\AppData\Local\Python\bin\python.exe make10.py app
cd app
npm.cmd ci
npx.cmd cap sync android
cd android
.\gradlew.bat --version
.\gradlew.bat assembleDebug
```

- `.\gradlew.bat --version` の「Launcher JVM」が 21（`21.0.13.1 (Eclipse Adoptium …)`）で、「Daemon JVM」が Temurin 21 の場所であることを見る（25 や jbr なら JAVA_HOME が jbr を向いている）
- Temurin を入れる前から開いていた窓（PowerShell や、そこから立ち上げた道具）には JAVA_HOME が入っていない。開き直す
- できると `BUILD SUCCESSFUL`（2026-12-12 に、この手順で 38 秒。APK は約 5.0 MB）
- `cap sync` が書き直す `capacitor.settings.gradle`・`capacitor.build.gradle` は、`.gitattributes` で行の終わりを LF に決めてあるので、
  sync の後も `git status` に出ない

- できたもの: `app\android\app\build\outputs\apk\debug\app-debug.apk`（署名なしの試しの版。Git に入れない）
- 端末に入れる: 端末の「開発者向けオプション」で USB デバッグを入れて USB でつなぎ、`npx.cmd cap run android`（`app\` の中で）。
  または Android Studio で `app\android` を開いて ▶（Run）。エミュレーターでもよい
- `docs/index.html` を直したら、毎回 `python make10.py app` → `npx.cmd cap sync android` から流し直す（`www/` も Android の中の写しも、元の直しを自分では追わない）

## 広告（AdMob。11.59。GAME-SPEC 10 章）

- **番号**: アプリ ID `ca-app-pub-4676895451156605~7632744596` は `android/app/src/main/AndroidManifest.xml` の meta-data。
  広告ユニットの番号は `android/app/build.gradle` の `buildTypes` の `buildConfigField`（`AD_TEST`・`AD_BANNER`・`AD_REWARD`）。
  **debug（`assembleDebug`）は必ず Google の試し用の広告ユニット**（バナー `ca-app-pub-3940256099942544/6300978111`・リワード `ca-app-pub-3940256099942544/5224354917`）、
  **本物（バナー `…/7066602530`・リワード `…/7725078083`）は release（`bundleRelease`）だけ**。ページ（`docs/index.html`）には番号を書かず、
  `android/app/src/main/java/app/make10/AdConfigPlugin.java`（`MainActivity` が登録する小さな部品）が BuildConfig の値を渡す。手で切り替える所は無い
- **試しの広告と本物の広告**: debug の APK では、試しの広告に「Test Ad」の印が出る。印が出ない（本物の広告が出ている）なら止めて相談する
  （自分の本物の広告を押すと、AdMob のアカウントが止められることがある）
- **テスト端末の登録**（release の AAB を内部テストで自分の端末に入れて、本物の広告ユニットで確かめるとき。人が行う）:
  1. 端末に release の版を入れて開き、USB でつないだパソコンで `adb logcat -s Ads`（または Android Studio の Logcat で `Ads` を絞る）を見る
  2. 広告を読み込むと `Use RequestConfiguration.Builder().setTestDeviceIds(Arrays.asList("33BE2250B43518CCDA7DE426D04EE231"))` のような行が出る。
     この `"…"` の 32 文字がその端末の ID（広告 ID のハッシュ）
  3. AdMob の画面の「設定」→「テストデバイス」→「テストデバイスを追加」に、その ID（または端末の広告 ID）を入れる。これでその端末には、本物の広告ユニットでも試しの広告が出る。
     コードにもリポジトリにも書かない（端末の ID を公開しないため）
  4. 同意の画面（UMP）を EEA の扱いで試すときは、AdMob の「プライバシーとメッセージ」で確かめる（コードの `debugGeography` は使っていない）
- **バナーの位置**: 部品はバナーを WebView の親（Capacitor 8 の SystemBars が下のバーの高さぶん縮めた所）の下の真ん中に置く。
  ページの枠 `#banner`（アプリの中は 61px）の下の 50px に、320×50 の固定のバナーがぴったり重なる（ずれていたら写真を撮って相談）
- **実機で見ること**: 下の「試しの版で見ること」の最後の段

## 試しの版で見ること（人が行う）

APP-PLAN 4 章の表。縦向きのまま回らない・状態バーと下のバーがページの地と同じ #121213 で段差が無く、字と印が明るい（11.55）・設定の「プライバシーポリシー」で端末のブラウザーが開き、アプリに戻るとアプリは設定のまま（11.55）・設定の「ライセンス」が読める・上の段が状態バーに潜っていないか（潜るなら第 2 段で safe area を足す）・
戻るボタン（ヒントの確認を閉じる → 問題の画面からホーム → ホームで「もう一度タップでゲームを終了します」→ もう一度で終わる）・
端末の文字の大きさを最大にしても、アプリの中の字が変わらない・振動・効果音・ネットを切っても遊べる（みんなの結果だけ出ない）

共有（11.61。デイリーのヒントの知らせの箱から）: コピー・Quick Share・LINE（送らずに戻る）・Gmail を選ぶとヒントが開く・戻るで閉じる・開いたままホームへ出て戻るでは何も起きず、箱が残る。
debug の APK は `adb logcat -s ShareSheet` に知らせの種類と結果を出す（release は出さない）。Play ストア版と並べて入れるときは、`app/` の写しで `applicationId` を替えて組み立てる

広告（11.59。debug の APK で）: どの画面でも下に「Test Ad」のバナーが出て、枠の下の 50px にぴったり重なる（上の区切りの線とバナーの間に 10px の地）・ページの中身を隠さない・
ネットを切って開き直すと枠は空のまま（並びが動かない）・**記号をつまんで下へ動かし、バナーの上で離しても広告が開かない**（下の手順）・
ヒント 0 で丸ボタン → 「広告を見て、ヒントを 1 つもらいますか？」→ 見る → 試しの動画を最後まで見て閉じると「ヒント +1」・途中で閉じると増えない・
ネットを切って見るを押すと「広告を読み込めませんでした…」・広告の間は効果音が鳴らない・広告を閉じたら戻るボタンは今までどおり

**記号をバナーの上で離す確かめ（人が行う）**: 問題の画面で、トレイの記号（たとえば ×）を指で押したまま、下の区切りの線を越えてバナーの上まで動かし、
バナーの上で指を離す。式は変わらず（外へ出した扱い）、広告のページ（ブラウザーや Play ストア）が開かず、アプリが前のまま残ればよい。
タップ配置（設定）をオンにして記号を選んでから、バナーの外の地（バナーの左右の帯）を押しても同じ。10 回ほど続けて、1 回も開かないこと

## 鍵（署名）

**署名の鍵（`*.jks`・`*.keystore`）と、その合い言葉を書いたファイル（`keystore.properties`）は、リポジトリに入れない**（`.gitignore` で守っている）。
鍵や合い言葉は Claude Code に渡さない。Play App Signing を使うので、ここで作るのは「アップロード用の鍵」（APP-PLAN 9 章の 6）。

- アップロード用の鍵は 2026-12-18 に人が作った: `C:\Users\0ihud\keys\solve10-upload.jks`（別名 `upload`。リポジトリの外）。
  証明書の SHA-256 は `51:20:DA:90:6C:0B:AE:1A:4F:14:E0:F5:76:B1:7E:B0:BF:B8:5E:9F:04:04:20:C1:F9:3E:24:9B:A5:CE:4F:A6`（公開してよい値）
- **鍵の控えを取る**: `.jks` と合い言葉を、このパソコンの外（USB メモリ・パスワード管理の道具など）にも置く。
  なくしたときは Play Console でアップロード用の鍵の取り替えを頼めるが、手間と日数がかかる

### keystore.properties の書き方

`app\android\keystore.properties`（`android\` の直下。`gradlew` の所）に、次の 4 行を書く（値は自分のもの。ここには書かない）:

```
storeFile=鍵のファイルの場所（例: C:/Users/0ihud/keys/solve10-upload.jks。区切りは / か \\）
storePassword=鍵の入れ物の合い言葉
keyAlias=upload
keyPassword=鍵の合い言葉
```

- `storeFile` が相対の場所なら `app\android\` から数える
- 4 つのどれかが無い・鍵のファイルが無いときは、組み立てが分かる文で止まる
- **ファイルが無いとき**: release は署名せずに組み立て、「keystore.properties が無いので、release は署名しないで組み立てる」と出す（ストアには上げられない）。debug はいつもどおり

### ストアに出す形（AAB）を組み立てる

上の「組み立てる」と同じ窓で、`assembleDebug` の代わりに:

```
cd M:\
C:\Users\0ihud\AppData\Local\Python\bin\python.exe make10.py app
cd app
npm.cmd ci
npx.cmd cap sync android
cd android
.\gradlew.bat bundleRelease
```

- できたもの: `app\android\app\build\outputs\bundle\release\app-release.aab`（Git に入れない。2026-12-18 に 11.57 で約 3.8 MB）
- **版は手で書かない**: `android/app/build.gradle` が、cap sync の写したページ（`android/app/src/main/assets/public/index.html`）の `APP_VERSION` から決める。
  `versionName` は `"11.57"` の形、`versionCode` は 上の位 × 100 ＋ 下の位（11.57 → 1157。版が上がるほど大きくなる）。
  下の位が 100 以上になると止まる（そのときは決め方を変える）。ページがまだ無いときは release を組み立てない
- Play Console は、前に上げたものより `versionCode` が大きくないと受け取らない。**同じ版を上げ直すことはできない**ので、上げ直すときは `APP_VERSION` を上げてから組み立てる
- 署名の確かめ: `keytool -printcert -jarfile app\android\app\build\outputs\bundle\release\app-release.aab` の `SHA256` が、上の証明書の値と同じ
