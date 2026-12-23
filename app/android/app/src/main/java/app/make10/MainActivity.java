package app.make10;

import android.os.Bundle;
import android.webkit.WebSettings;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        // 広告の番号を組み立ての型から渡す部品（AdConfigPlugin。GAME-SPEC 10 章）。super.onCreate より前に登録する
        registerPlugin(AdConfigPlugin.class);
        // 共有の画面を出し、選んだか閉じただけかを返す部品（DAILY-SPEC 8 章）
        registerPlugin(ShareSheetPlugin.class);
        super.onCreate(savedInstanceState);
        // 端末の「文字の大きさ」の設定を、アプリの中の字に効かせない（textZoom を 100 に固定。APP-PLAN 4 章）。
        // 本編は 1.3 倍までは崩れないが、2 倍で崩れる（最終テスト C-4）
        WebSettings settings = getBridge().getWebView().getSettings();
        settings.setTextZoom(100);
    }
}
