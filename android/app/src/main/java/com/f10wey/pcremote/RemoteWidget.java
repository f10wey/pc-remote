package com.f10wey.pcremote;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;
import android.widget.RemoteViews;
import android.widget.Toast;

import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;

/** Виджет на главном экране: медиа, громкость, блокировка ПК без открытия приложения. */
public class RemoteWidget extends AppWidgetProvider {
    static final String ACTION = "com.f10wey.pcremote.WIDGET_CMD";

    private static final int[] IDS = {R.id.w_prev, R.id.w_play, R.id.w_next, R.id.w_vdown, R.id.w_vup, R.id.w_lock};
    private static final String[] CMDS = {
            "t=key&k=media_previous", "t=key&k=media_play_pause", "t=key&k=media_next",
            "t=key&k=media_volume_down", "t=key&k=media_volume_up", "t=power&a=lock"};

    @Override
    public void onUpdate(Context ctx, AppWidgetManager mgr, int[] ids) {
        for (int id : ids) mgr.updateAppWidget(id, views(ctx));
    }

    static void refreshAll(Context ctx) {
        AppWidgetManager mgr = AppWidgetManager.getInstance(ctx);
        int[] ids = mgr.getAppWidgetIds(new ComponentName(ctx, RemoteWidget.class));
        for (int id : ids) mgr.updateAppWidget(id, views(ctx));
    }

    static RemoteViews views(Context ctx) {
        RemoteViews v = new RemoteViews(ctx.getPackageName(), R.layout.widget);
        for (int i = 0; i < IDS.length; i++) {
            Intent in = new Intent(ctx, RemoteWidget.class).setAction(ACTION).putExtra("cmd", CMDS[i]);
            v.setOnClickPendingIntent(IDS[i], PendingIntent.getBroadcast(ctx, i, in,
                    PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        }
        Intent open = new Intent(ctx, MainActivity.class);
        v.setOnClickPendingIntent(R.id.w_app, PendingIntent.getActivity(ctx, 100, open, PendingIntent.FLAG_IMMUTABLE));
        return v;
    }

    @Override
    public void onReceive(Context ctx, Intent intent) {
        super.onReceive(ctx, intent);
        if (!ACTION.equals(intent.getAction())) return;
        SharedPreferences p = ctx.getSharedPreferences("pcremote", Context.MODE_PRIVATE);
        String base = p.getString("last_base", null), pin = p.getString("last_pin", "");
        String cmd = intent.getStringExtra("cmd");
        if (base == null || cmd == null) {
            Toast.makeText(ctx, "Сначала подключись к ПК в приложении", Toast.LENGTH_SHORT).show();
            return;
        }
        final PendingResult pr = goAsync();
        new Thread(() -> {
            boolean ok = false;
            HttpURLConnection c = null;
            try {
                c = (HttpURLConnection) new URL(base + "/api/cmd?pin=" + URLEncoder.encode(pin, "UTF-8") + "&" + cmd).openConnection();
                c.setConnectTimeout(2500);
                c.setReadTimeout(2500);
                ok = c.getResponseCode() == 200;
            } catch (Exception ignored) {
            } finally {
                if (c != null) c.disconnect();
            }
            if (!ok) {
                new Handler(Looper.getMainLooper()).post(() ->
                        Toast.makeText(ctx, "ПК не отвечает", Toast.LENGTH_SHORT).show());
            }
            pr.finish();
        }).start();
    }
}
