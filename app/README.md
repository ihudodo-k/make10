# Make10 の Android アプリ（Capacitor）

アプリ化の計画は、リポジトリの直下の `APP-PLAN.md`。ここは、**組み立てに要る道具と、人が流すコマンド**の手順。
土台は 11.48（2026-12-11。ブランチ `app-prep`）で作った。まだストアには出さない。

## 中身

| もの | 中身 |
|---|---|
| `package.json`・`package-lock.json` | Capacitor 8.3.8（`@capacitor/core`・`@capacitor/android`・`@capacitor/cli`）と App の部品 8.1.2（戻るボタンと終了）。版は固定 |
| `capacitor.config.json` | アプリの ID `app.make10`（**Play ストアに出した後は変えられない**。変えるなら最初の upload の前に）・名前 `Make10`・中身の場所 `www`・WebView の中の名前 `https://app.make10.app`（サーバーが受け付ける Origin。APP-PLAN 3 章）・状態バーの字は明るい（`SystemBars` の `DARK`） |
| `www/` | **Git に入れない**（生成物）。`python make10.py app` が `docs/index.html` と `docs/fonts/` の字から作る。**11.49 から、開発者モードと開発者パネルを外して作る**（ストアに出すため。`docs/index.html` の DEV の印の所を外し、`HAS_DEV` を false に。GAME-SPEC 4-5）。実機で開発者パネルを使える試しの組み立ては、まだ作れない（作るかは相談中） |
| `android/` | `npx cap add android` が作った Android Studio のプロジェクト。手で直したのは 3 か所: `AndroidManifest.xml`（縦向き固定 `screenOrientation="portrait"`・振動の権限 `VIBRATE`）・`MainActivity.java`（端末の文字の大きさを効かせない `textZoom` 100）・`res/values/styles.xml`（状態バーと下のバーの色 `#121213`） |

Capacitor 9 は Node 24 以上が要る（このパソコンは Node 22）ので、Node 22 で動く 8 にした。

## 道具を入れる（人が行う。1 回だけ）

このパソコンには Android Studio と JDK が入っていない（2026-12-11 に確かめた）。

1. **Android Studio** を入れる: https://developer.android.com/studio から Windows 用を落として入れる（既定のまま進める）。
   最初の起動の「Setup Wizard」で **Standard** を選ぶと、Android SDK（`C:\Users\0ihud\AppData\Local\Android\Sdk`）と、
   Android Studio に付いている JDK（JBR。`C:\Program Files\Android\Android Studio\jbr`）が入る。別に JDK を入れなくてよい
2. Android Studio の **Settings → Languages & Frameworks → Android SDK** で、**SDK Platforms** の **Android 16（API 36）** と、
   **SDK Tools** の **Android SDK Build-Tools**・**Android SDK Platform-Tools** に印があることを見る（無ければ印を付けて Apply）
3. PowerShell で使えるように、環境変数を足す（ユーザーの環境変数。入れた後に PowerShell を開き直す）:
   ```
   [Environment]::SetEnvironmentVariable("JAVA_HOME", "C:\Program Files\Android\Android Studio\jbr", "User")
   [Environment]::SetEnvironmentVariable("ANDROID_HOME", "$env:LOCALAPPDATA\Android\Sdk", "User")
   ```

## 組み立てる（人が流す。PowerShell で）

最初に Node のパスを足す（この PC では Node が PATH に入っていない。その窓の中だけ効く）:

```
$env:Path = "C:\Users\0ihud\tools\node-v22.23.3-win-x64;" + $env:Path
cd C:\ゲーム\make10
python make10.py app
cd app
npm.cmd ci
npx.cmd cap sync android
cd android
.\gradlew.bat assembleDebug
```

- できたもの: `app\android\app\build\outputs\apk\debug\app-debug.apk`（署名なしの試しの版。Git に入れない）
- 端末に入れる: 端末の「開発者向けオプション」で USB デバッグを入れて USB でつなぎ、`npx.cmd cap run android`（`app\` の中で）。
  または Android Studio で `app\android` を開いて ▶（Run）。エミュレーターでもよい
- `docs/index.html` を直したら、毎回 `python make10.py app` → `npx.cmd cap sync android` から流し直す（`www/` も Android の中の写しも、元の直しを自分では追わない）

## 試しの版で見ること（人が行う）

APP-PLAN 4 章の表。縦向きのまま回らない・状態バーと下のバーが黒で字が明るい・上の段が状態バーに潜っていないか（潜るなら第 2 段で safe area を足す）・
戻るボタン（ヒントの確認を閉じる → 問題の画面からホーム → ホームで「もう一度タップでゲームを終了します」→ もう一度で終わる）・
端末の文字の大きさを最大にしても、アプリの中の字が変わらない・振動・効果音・ネットを切っても遊べる（みんなの結果だけ出ない）

## 鍵（署名）

**署名の鍵（`*.jks`・`*.keystore`）と、その合い言葉を書いたファイル（`keystore.properties`）は、リポジトリに入れない**（`.gitignore` で守っている）。
鍵は Android Studio の「Build → Generate Signed App Bundle」で作り、**リポジトリの外**（たとえば `C:\Users\0ihud\keys\`）に置いて、控えを別の場所にも取る。
鍵や合い言葉は Claude Code に渡さない。Play App Signing を使うので、ここで作るのは「アップロード用の鍵」（APP-PLAN 9 章の 6）。
