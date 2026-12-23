package app.make10;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.service.chooser.ChooserResult;
import android.util.Log;

import androidx.activity.result.ActivityResult;
import androidx.annotation.RequiresApi;
import androidx.core.content.ContextCompat;
import androidx.core.content.IntentCompat;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.CapacitorPlugin;

import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;

/**
 * Android の共有の画面を出し、「選んだか・閉じただけか」をページへ返す（DAILY-SPEC 8 章）。
 * ページは Capacitor.Plugins.ShareSheet.share({title, text, dialogTitle}) で呼ぶ。返事は {shared: true / false}。
 * 断る（reject）のは共有の画面を出せなかったときだけ。ページはそのとき @capacitor/share → コピーの順に戻る。
 *
 * @capacitor/share では足りないわけ（2026-12-24 に SCG20・Android 16 で確かめた）:
 * コピーは成功でも名前が空、LINE を選んで送らずに戻ると名前を捨てて「Share canceled」になり、閉じただけと見分けられない。
 *
 * 見分け方（どれか 1 つで「共有した」）:
 * 1. Android 15（API 35）から: 共有の画面の知らせ ChooserResult が、アプリを選んだ（SELECTED_COMPONENT）かコピー（COPY）
 * 2. 選んだアプリの名前（EXTRA_CHOSEN_COMPONENT）が届いた
 * 3. 名前は無いが、共有の画面が完了（RESULT_OK）で終わった（古い Android のコピー・知らせが来なかったとき）
 * 閉じた・開いたままホームへ出たときは RESULT_CANCELED で、知らせも来ない。
 *
 * 状態（session）はメインスレッドだけで触る。
 */
@CapacitorPlugin(name = "ShareSheet")
public class ShareSheetPlugin extends Plugin {
    private static final String TAG = "ShareSheet";
    private static final String KEY_NONCE = "nonce";
    /** 閉じたという結果が先に来たとき、遅れて届く知らせを待つ時間。待つ間に画面に出るものは無い */
    private static final long NOTICE_WAIT_MS = 1000;

    /** 共有 1 回ぶん。知らせは nonce が合うものだけを受け取るので、前の共有の知らせは次の共有に効かない */
    private static final class Session {
        final String nonce = UUID.randomUUID().toString();
        final PluginCall call;
        boolean chosen;        // 知らせで、アプリを選んだかコピーしたと分かった
        boolean resultIn;      // 共有の画面の結果が来た
        int resultCode;
        long resultAt;

        Session(PluginCall call) {
            this.call = call;
        }
    }

    private final Handler main = new Handler(Looper.getMainLooper());
    private BroadcastReceiver receiver;
    private Session session;

    private String action() {
        return getContext().getPackageName() + ".SHARE_CHOSEN";
    }

    @Override
    public void load() {
        receiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                onNotice(intent);
            }
        };
        // NOT_EXPORTED: ほかのアプリからは受け取らない（知らせは自分の PendingIntent で、自分のアプリとして届く）
        ContextCompat.registerReceiver(getContext(), receiver, new IntentFilter(action()), ContextCompat.RECEIVER_NOT_EXPORTED);
    }

    @PluginMethod
    public void share(PluginCall call) {
        main.post(() -> open(call));
    }

    private void open(PluginCall call) {
        if (session != null) {
            if (session.resultIn) {
                finish(session);          // 前の共有の画面は閉じている（知らせを待っていただけ）。先に決めてから新しく開く
            } else {
                answer(call, false);      // まだ開いている（2 度押し）。何もしない
                return;
            }
        }
        String text = call.getString("text");
        if (text == null || receiver == null) {
            call.reject("Cannot open the share sheet");
            return;
        }
        Session s = new Session(call);
        try {
            Intent send = new Intent(Intent.ACTION_SEND);
            send.setType("text/plain");
            send.putExtra(Intent.EXTRA_TEXT, text);
            send.putExtra(Intent.EXTRA_SUBJECT, call.getString("title", ""));

            // 共有の画面が中身（選んだもの）を書き足すので MUTABLE。宛先は自分のアプリに限る
            Intent notice = new Intent(action()).setPackage(getContext().getPackageName()).putExtra(KEY_NONCE, s.nonce);
            int flags = PendingIntent.FLAG_UPDATE_CURRENT;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                flags |= PendingIntent.FLAG_MUTABLE;
            }
            // 番号を毎回変える。同じ番号だと、前の共有の PendingIntent の nonce まで新しいものに替わる
            PendingIntent pi = PendingIntent.getBroadcast(getContext(), ThreadLocalRandom.current().nextInt(), notice, flags);

            // API 35 からは EXTRA_CHOOSER_RESULT_INTENT_SENDER、それより前は EXTRA_CHOSEN_COMPONENT_INTENT_SENDER に入る
            Intent chooser = Intent.createChooser(send, call.getString("dialogTitle", ""), pi.getIntentSender());
            session = s;
            startActivityForResult(call, chooser, "onSheetResult");
        } catch (RuntimeException e) {
            session = null;
            bridge.releaseCall(call);
            call.reject("Cannot open the share sheet");
        }
    }

    /** 共有の画面からの知らせ（アプリを選んだ・コピーした） */
    private void onNotice(Intent intent) {
        Session s = session;
        if (s == null || !s.nonce.equals(intent.getStringExtra(KEY_NONCE))) {
            return;
        }
        boolean named = IntentCompat.getParcelableExtra(intent, Intent.EXTRA_CHOSEN_COMPONENT, ComponentName.class) != null;
        int type = Build.VERSION.SDK_INT >= 35 ? chooserType(intent) : -1;
        if (named || type == 0 || type == 1) {        // 0 = SELECTED_COMPONENT・1 = COPY
            s.chosen = true;
        }
        if (BuildConfig.DEBUG) {
            Log.d(TAG, "notice type=" + type + " named=" + named
                + (s.resultIn ? " after result " + (SystemClock.elapsedRealtime() - s.resultAt) + "ms" : " before result"));
        }
        if (s.resultIn && s.chosen) {
            finish(s);
        }
    }

    @RequiresApi(35)
    private static int chooserType(Intent intent) {
        ChooserResult r = intent.getParcelableExtra(Intent.EXTRA_CHOOSER_RESULT, ChooserResult.class);
        return r == null ? ChooserResult.CHOOSER_RESULT_UNKNOWN : r.getType();
    }

    /**
     * 共有の画面の結果。別のアプリにいる間にこのアプリが閉じられていたら、session は無く、call も無いか元のページのもので、返す相手がいない。
     * そのときは何もしない（数えない）
     */
    @ActivityCallback
    private void onSheetResult(PluginCall call, ActivityResult result) {
        Session s = session;
        if (s == null || s.call != call) {
            if (call != null) {
                bridge.releaseCall(call);
            }
            return;
        }
        s.resultIn = true;
        s.resultCode = result.getResultCode();
        s.resultAt = SystemClock.elapsedRealtime();
        if (BuildConfig.DEBUG) {
            Log.d(TAG, "result code=" + s.resultCode + " chosen=" + s.chosen);
        }
        if (s.chosen || s.resultCode == Activity.RESULT_OK) {
            finish(s);
        } else {
            main.postDelayed(() -> finish(s), NOTICE_WAIT_MS);
        }
    }

    /** 1 回の共有に、返事は 1 回だけ */
    private void finish(Session s) {
        if (session != s) {
            return;
        }
        session = null;
        bridge.releaseCall(s.call);
        answer(s.call, s.chosen || s.resultCode == Activity.RESULT_OK);
    }

    private static void answer(PluginCall call, boolean shared) {
        JSObject ret = new JSObject();
        ret.put("shared", shared);
        call.resolve(ret);
    }

    @Override
    protected void handleOnDestroy() {
        main.removeCallbacksAndMessages(null);
        session = null;
        if (receiver != null) {
            getContext().unregisterReceiver(receiver);
            receiver = null;
        }
        super.handleOnDestroy();
    }
}
