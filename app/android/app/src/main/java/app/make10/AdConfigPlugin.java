package app.make10;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * 広告の番号を、組み立ての型（debug / release）からページへ渡す（GAME-SPEC 10 章）。
 * 値は build.gradle の buildTypes の buildConfigField。debug は Google の試し用の広告ユニット、release だけが本物。
 * ページは Capacitor.Plugins.AdConfig.get() で読む（Web には無い）。
 */
@CapacitorPlugin(name = "AdConfig")
public class AdConfigPlugin extends Plugin {
    @PluginMethod
    public void get(PluginCall call) {
        JSObject ret = new JSObject();
        ret.put("test", BuildConfig.AD_TEST);
        ret.put("banner", BuildConfig.AD_BANNER);
        ret.put("reward", BuildConfig.AD_REWARD);
        call.resolve(ret);
    }
}
