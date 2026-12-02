package com.f10wey.pcremote;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageInstaller;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.net.wifi.WifiManager;
import android.app.DownloadManager;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.speech.RecognizerIntent;
import android.webkit.ValueCallback;
import android.os.Bundle;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class MainActivity extends Activity {
    private static final String LAUNCHER = "file:///android_asset/launcher.html";
    private static final int DISCOVERY_PORT = 8766;
    private static final String UPDATE_REPO = "f10wey/pc-remote";
    private static final String ACTION_INSTALL = "com.f10wey.pcremote.INSTALL_STATUS";

    private final BroadcastReceiver installReceiver = new BroadcastReceiver() {
        @Override
        public void onReceive(Context ctx, Intent intent) {
            int st = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, -999);
            if (st == PackageInstaller.STATUS_PENDING_USER_ACTION) {
                Intent confirm = intent.getParcelableExtra(Intent.EXTRA_INTENT);
                if (confirm != null) {
                    confirm.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    startActivity(confirm);
                }
            } else if (st != PackageInstaller.STATUS_SUCCESS) {
                String m = intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE);
                Toast.makeText(MainActivity.this, "Обновление не установлено" + (m != null ? ": " + m : ""),
                        Toast.LENGTH_LONG).show();
                callJs("onUpdateProgress", "-1");
            }
        }
    };

    private WebView web;
    private SharedPreferences prefs;
    private boolean fullscreen = false;
    private boolean keepOn = true;

    private static final int REQ_VOICE = 11, REQ_FILE = 12;
    private ValueCallback<Uri[]> fileCallback;

    // ---- аэромышь: гироскоп ----
    private SensorManager sensors;
    private float gx, gy, gz;
    private long lastTs, lastSend;
    private final SensorEventListener gyroListener = new SensorEventListener() {
        @Override
        public void onSensorChanged(SensorEvent e) {
            if (lastTs != 0) {
                float dt = (e.timestamp - lastTs) / 1e9f;
                if (dt > 0 && dt < 0.1f) {
                    gx += e.values[0] * dt;
                    gy += e.values[1] * dt;
                    gz += e.values[2] * dt;
                }
            }
            lastTs = e.timestamp;
            long now = System.currentTimeMillis();
            if (now - lastSend >= 12) {
                lastSend = now;
                final String js = "window.onGyro && window.onGyro(" + gx + "," + gy + "," + gz + ")";
                gx = gy = gz = 0;
                web.evaluateJavascript(js, null);
            }
        }

        @Override
        public void onAccuracyChanged(Sensor sensor, int accuracy) {
        }
    };

    private void setGyro(boolean on) {
        if (sensors == null) sensors = (SensorManager) getSystemService(Context.SENSOR_SERVICE);
        if (sensors == null) return;
        sensors.unregisterListener(gyroListener);
        if (on) {
            Sensor g = sensors.getDefaultSensor(Sensor.TYPE_GYROSCOPE);
            if (g == null) {
                Toast.makeText(this, "В телефоне нет гироскопа", Toast.LENGTH_SHORT).show();
                return;
            }
            lastTs = 0;
            sensors.registerListener(gyroListener, g, SensorManager.SENSOR_DELAY_GAME);
        }
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = getSharedPreferences("pcremote", MODE_PRIVATE);

        web = new WebView(this);
        web.setBackgroundColor(0xFF0F1115);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (fileCallback != null) fileCallback.onReceiveValue(null);
                fileCallback = cb;
                Intent i = new Intent(Intent.ACTION_GET_CONTENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("*/*");
                i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);
                try {
                    startActivityForResult(Intent.createChooser(i, "Выбери файлы"), REQ_FILE);
                } catch (Exception e) {
                    fileCallback = null;
                    return false;
                }
                return true;
            }
        });
        web.setDownloadListener((url, ua, disposition, mime, len) ->
                startDownload(url, android.webkit.URLUtil.guessFileName(url, disposition, mime)));
        web.setWebViewClient(new WebViewClient() {
            @Override
            public void onPageStarted(WebView view, String url, Bitmap favicon) {
                // экран не гаснет, пока открыт пульт
                boolean remote = url != null && url.startsWith("http");
                applyKeepOn(remote && keepOn);
                if (!remote) {
                    applyFullscreen(false);
                    setRequestedOrientation(android.content.pm.ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED);
                }
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest req, WebResourceError err) {
                if (req.isForMainFrame()) {
                    Toast.makeText(MainActivity.this,
                            "Компьютер не отвечает. Он включён и PC Remote запущен?",
                            Toast.LENGTH_LONG).show();
                    view.loadUrl(LAUNCHER);
                    view.postDelayed(view::clearHistory, 500);
                }
            }
        });
        web.addJavascriptInterface(new Bridge(), "Android");
        setContentView(web);

        IntentFilter f = new IntentFilter(ACTION_INSTALL);
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(installReceiver, f, Context.RECEIVER_NOT_EXPORTED);
        else registerReceiver(installReceiver, f);

        if (savedInstanceState != null) web.restoreState(savedInstanceState);
        else web.loadUrl(LAUNCHER);
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == REQ_VOICE) {
            String text = "";
            if (res == RESULT_OK && data != null) {
                java.util.ArrayList<String> r = data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
                if (r != null && !r.isEmpty()) text = r.get(0);
            }
            callJs("onVoice", JSONObject.quote(text));
        } else if (req == REQ_FILE && fileCallback != null) {
            Uri[] result = null;
            if (res == RESULT_OK && data != null) {
                if (data.getClipData() != null) {
                    int n = data.getClipData().getItemCount();
                    result = new Uri[n];
                    for (int i = 0; i < n; i++) result[i] = data.getClipData().getItemAt(i).getUri();
                } else if (data.getData() != null) {
                    result = new Uri[]{data.getData()};
                }
            }
            fileCallback.onReceiveValue(result);
            fileCallback = null;
        }
    }

    private void startDownload(String url, String name) {
        try {
            DownloadManager dm = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
            DownloadManager.Request r = new DownloadManager.Request(Uri.parse(url));
            r.setTitle(name);
            r.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            r.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, "PC Remote/" + name);
            dm.enqueue(r);
            Toast.makeText(this, "Скачиваю в «Загрузки/PC Remote»", Toast.LENGTH_SHORT).show();
        } catch (Exception e) {
            Toast.makeText(this, "Не удалось скачать: " + e.getMessage(), Toast.LENGTH_LONG).show();
        }
    }

    private void showNotification(String title, String text) {
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS}, 21);
            return;
        }
        if (Build.VERSION.SDK_INT >= 26) {
            nm.createNotificationChannel(new NotificationChannel("pc", "Уведомления с ПК", NotificationManager.IMPORTANCE_HIGH));
        }
        android.app.Notification.Builder b = Build.VERSION.SDK_INT >= 26
                ? new android.app.Notification.Builder(this, "pc")
                : new android.app.Notification.Builder(this);
        Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        b.setSmallIcon(android.R.drawable.stat_notify_chat)
                .setContentTitle(title)
                .setContentText(text)
                .setStyle(new android.app.Notification.BigTextStyle().bigText(text))
                .setAutoCancel(true)
                .setContentIntent(PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_IMMUTABLE));
        nm.notify((int) (System.currentTimeMillis() % 100000), b.build());
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    public void onBackPressed() {
        String url = web.getUrl();
        if (url != null && url.startsWith("http")) {
            // сначала даём странице закрыть свой полноэкранный режим
            web.evaluateJavascript("(window.onAndroidBack && window.onAndroidBack()) ? 1 : 0", r -> {
                if (!"1".equals(r)) goHome();
            });
        } else {
            super.onBackPressed();
        }
    }

    private void goHome() {
        web.loadUrl(LAUNCHER);
        web.postDelayed(web::clearHistory, 500);
    }

    private void applyKeepOn(boolean on) {
        if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }

    @SuppressWarnings("deprecation")
    private void applyFullscreen(boolean on) {
        fullscreen = on;
        android.view.Window w = getWindow();
        if (Build.VERSION.SDK_INT >= 28) {
            WindowManager.LayoutParams lp = w.getAttributes();
            lp.layoutInDisplayCutoutMode = on
                    ? WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
                    : WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_DEFAULT;
            w.setAttributes(lp);
        }
        if (Build.VERSION.SDK_INT >= 30) {
            android.view.WindowInsetsController c = w.getInsetsController();
            if (c == null) return;
            int types = android.view.WindowInsets.Type.statusBars() | android.view.WindowInsets.Type.navigationBars();
            if (on) {
                c.setSystemBarsBehavior(android.view.WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                c.hide(types);
            } else {
                c.show(types);
            }
        } else {
            android.view.View d = w.getDecorView();
            d.setSystemUiVisibility(on
                    ? android.view.View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                      | android.view.View.SYSTEM_UI_FLAG_FULLSCREEN
                      | android.view.View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                    : android.view.View.SYSTEM_UI_FLAG_VISIBLE);
        }
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus && fullscreen) applyFullscreen(true);
    }

    @Override
    protected void onDestroy() {
        try {
            unregisterReceiver(installReceiver);
        } catch (Exception ignored) {
        }
        super.onDestroy();
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (sensors != null) sensors.unregisterListener(gyroListener);
        web.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }

    private void callJs(String fn, String jsonArg) {
        runOnUiThread(() -> web.evaluateJavascript(
                "window." + fn + " && window." + fn + "(" + jsonArg + ")", null));
    }

    /** Методы, доступные из JavaScript как window.Android.* */
    class Bridge {
        @JavascriptInterface
        public String getSaved() {
            return prefs.getString("saved", "[]");
        }

        @JavascriptInterface
        public void setSaved(String json) {
            prefs.edit().putString("saved", json).apply();
        }

        @JavascriptInterface
        public void open(String url) {
            try {
                Uri u = Uri.parse(url);
                prefs.edit()
                        .putString("last_base", u.getScheme() + "://" + u.getHost() + ":" + u.getPort())
                        .putString("last_pin", u.getQueryParameter("pin"))
                        .apply();
                RemoteWidget.refreshAll(MainActivity.this);
            } catch (Exception ignored) {
            }
            runOnUiThread(() -> web.loadUrl(url));
        }

        /** Сохраняет ключ и канал для доступа из интернета в запись ПК (по id). */
        @JavascriptInterface
        public void saveRemote(String json) {
            try {
                JSONObject r = new JSONObject(json);
                JSONArray arr = new JSONArray(prefs.getString("saved", "[]"));
                for (int i = 0; i < arr.length(); i++) {
                    JSONObject pc = arr.getJSONObject(i);
                    if (r.optString("id").equals(pc.optString("id"))) {
                        pc.put("key", r.optString("key"));
                        pc.put("topic", r.optString("topic"));
                    }
                }
                prefs.edit().putString("saved", arr.toString()).apply();
            } catch (Exception ignored) {
            }
        }

        /** Ищет адрес ПК в интернете через канал ntfy. Результат в window.onRemote(key, {url,...}|null). */
        @JavascriptInterface
        public void remoteLookup(String key, String topic, String id) {
            new Thread(() -> {
                JSONObject res = new JSONObject();
                try {
                    String body;
                    try {
                        body = httpGet("https://ntfy.sh/" + topic + "/json?poll=1&since=12h");
                    } catch (Exception e) {
                        res.put("error", "нет интернета или ntfy.sh недоступен");
                        callJs("onRemote", JSONObject.quote(key) + "," + res);
                        return;
                    }
                    String url = null;
                    for (String line : body.split("\n")) {
                        try {
                            JSONObject ev = new JSONObject(line);
                            if (!"message".equals(ev.optString("event"))) continue;
                            JSONObject msg = new JSONObject(ev.optString("message"));
                            if (id.isEmpty() || id.equals(msg.optString("id"))) url = msg.optString("url", null);
                        } catch (Exception ignored) {
                        }
                    }
                    if (url == null) {
                        res.put("error", "ПК не включил доступ из интернета (или выключен)");
                    } else {
                        try {
                            JSONObject info = new JSONObject(httpGet(url + "/info"));
                            if ("pcremote".equals(info.optString("app"))) {
                                info.put("url", url);
                                res = info;
                            } else {
                                res.put("error", "по адресу туннеля не PC Remote");
                            }
                        } catch (Exception e) {
                            res.put("error", "ПК не отвечает через интернет (выключен или уснул?)");
                        }
                    }
                } catch (Exception e) {
                    try { res.put("error", "ошибка: " + e.getMessage()); } catch (Exception ignored) { }
                }
                callJs("onRemote", JSONObject.quote(key) + "," + res);
            }).start();
        }

        @JavascriptInterface
        public void gyro(boolean on) {
            runOnUiThread(() -> setGyro(on));
        }

        @JavascriptInterface
        public void voice() {
            runOnUiThread(() -> {
                Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
                i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
                i.putExtra(RecognizerIntent.EXTRA_PROMPT, "Говори — текст напечатается на ПК");
                try {
                    startActivityForResult(i, REQ_VOICE);
                } catch (Exception e) {
                    Toast.makeText(MainActivity.this, "Голосовой ввод недоступен (нужно приложение Google)", Toast.LENGTH_LONG).show();
                    callJs("onVoice", "\"\"");
                }
            });
        }

        @JavascriptInterface
        public void download(String url, String name) {
            runOnUiThread(() -> startDownload(url, name));
        }

        @JavascriptInterface
        public void notify(String title, String text) {
            runOnUiThread(() -> showNotification(title, text));
        }

        @JavascriptInterface
        public void vibrate(int ms) {
            Vibrator v = (Vibrator) getSystemService(Context.VIBRATOR_SERVICE);
            if (v == null || !v.hasVibrator()) return;
            if (Build.VERSION.SDK_INT >= 26) {
                v.vibrate(VibrationEffect.createOneShot(Math.max(1, ms), VibrationEffect.DEFAULT_AMPLITUDE));
            } else {
                v.vibrate(ms);
            }
        }

        @JavascriptInterface
        public void copy(String text) {
            runOnUiThread(() -> {
                android.content.ClipboardManager cm =
                        (android.content.ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                if (cm != null) cm.setPrimaryClip(android.content.ClipData.newPlainText("PC", text));
                Toast.makeText(MainActivity.this, "Скопировано", Toast.LENGTH_SHORT).show();
            });
        }

        /** Wake-on-LAN: «магический пакет» на широковещательные адреса. */
        @JavascriptInterface
        public void wake(String mac) {
            new Thread(() -> {
                boolean ok = sendMagicPacket(mac);
                runOnUiThread(() -> Toast.makeText(MainActivity.this,
                        ok ? "Сигнал включения отправлен" : "Не удалось отправить сигнал",
                        Toast.LENGTH_SHORT).show());
            }).start();
        }

        @JavascriptInterface
        public void setFullscreen(boolean on) {
            runOnUiThread(() -> applyFullscreen(on));
        }

        @JavascriptInterface
        public void setOrientation(String mode) {
            runOnUiThread(() -> setRequestedOrientation("landscape".equals(mode)
                    ? android.content.pm.ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
                    : android.content.pm.ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED));
        }

        @JavascriptInterface
        public void keepScreenOn(boolean on) {
            keepOn = on;
            runOnUiThread(() -> applyKeepOn(on));
        }

        @JavascriptInterface
        public void home() {
            runOnUiThread(MainActivity.this::goHome);
        }

        @JavascriptInterface
        public String appVersion() {
            return currentVersionName() + " (" + currentVersionCode() + ")";
        }

        /** Проверяет GitHub Releases. Если есть новее — window.onUpdate({version,url,notes}). */
        @JavascriptInterface
        public void checkUpdate() {
            new Thread(() -> {
                try {
                    JSONObject rel = new JSONObject(httpGet(
                            "https://api.github.com/repos/" + UPDATE_REPO + "/releases/latest"));
                    String tag = rel.optString("tag_name", "0");
                    String digits = tag.substring(tag.lastIndexOf('.') + 1).replaceAll("\\D", "");
                    long latest = digits.isEmpty() ? 0 : Long.parseLong(digits);
                    if (latest <= currentVersionCode()) return;
                    JSONArray assets = rel.optJSONArray("assets");
                    String url = null;
                    for (int i = 0; assets != null && i < assets.length(); i++) {
                        JSONObject a = assets.getJSONObject(i);
                        if (a.optString("name").endsWith(".apk")) url = a.optString("browser_download_url");
                    }
                    if (url == null) return;
                    JSONObject o = new JSONObject();
                    o.put("version", latest);
                    o.put("url", url);
                    o.put("notes", rel.optString("body", ""));
                    callJs("onUpdate", o.toString());
                } catch (Exception ignored) {
                }
            }).start();
        }

        /** Скачивает APK и запускает установку. Прогресс — window.onUpdateProgress(0..100, -1 = ошибка). */
        @JavascriptInterface
        public void installUpdate(String url) {
            new Thread(() -> {
                HttpURLConnection c = null;
                try {
                    c = (HttpURLConnection) new URL(url).openConnection();
                    c.setRequestProperty("User-Agent", "pcremote");
                    c.setConnectTimeout(15000);
                    c.setReadTimeout(30000);
                    long total = c.getContentLength();
                    PackageInstaller pi = getPackageManager().getPackageInstaller();
                    PackageInstaller.SessionParams params =
                            new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
                    if (total > 0) params.setSize(total);
                    int id = pi.createSession(params);
                    try (PackageInstaller.Session session = pi.openSession(id)) {
                        try (java.io.OutputStream out = session.openWrite("app.apk", 0, total > 0 ? total : -1);
                             java.io.InputStream in = c.getInputStream()) {
                            byte[] buf = new byte[65536];
                            long done = 0;
                            int n, lastPct = -1;
                            while ((n = in.read(buf)) > 0) {
                                out.write(buf, 0, n);
                                done += n;
                                if (total > 0) {
                                    int pct = (int) (done * 100 / total);
                                    if (pct != lastPct) {
                                        lastPct = pct;
                                        callJs("onUpdateProgress", String.valueOf(pct));
                                    }
                                }
                            }
                            session.fsync(out);
                        }
                        Intent i = new Intent(ACTION_INSTALL).setPackage(getPackageName());
                        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
                        if (Build.VERSION.SDK_INT >= 31) flags |= PendingIntent.FLAG_MUTABLE;
                        PendingIntent p = PendingIntent.getBroadcast(MainActivity.this, id, i, flags);
                        session.commit(p.getIntentSender());
                    }
                } catch (Exception e) {
                    callJs("onUpdateProgress", "-1");
                    runOnUiThread(() -> Toast.makeText(MainActivity.this,
                            "Ошибка загрузки обновления: " + e.getMessage(), Toast.LENGTH_LONG).show());
                } finally {
                    if (c != null) c.disconnect();
                }
            }).start();
        }

        @JavascriptInterface
        public void toast(String text) {
            runOnUiThread(() -> Toast.makeText(MainActivity.this, text, Toast.LENGTH_SHORT).show());
        }

        /** Ищет компьютеры: широковещательный запрос + прямой запрос к уже известным IP.
         *  Результат придёт в window.onDiscover([{id,name,port,ip}, ...]). */
        @JavascriptInterface
        public void discover(String knownIpsJson) {
            new Thread(() -> callJs("onDiscover", runDiscovery(knownIpsJson).toString())).start();
        }

        /** Проверка одного адреса через HTTP /info. Результат в window.onProbe(key, info|null). */
        @JavascriptInterface
        public void probe(String key, String host, int port) {
            new Thread(() -> {
                String res = "null";
                HttpURLConnection c = null;
                try {
                    c = (HttpURLConnection) new URL("http://" + host + ":" + port + "/info").openConnection();
                    c.setConnectTimeout(1500);
                    c.setReadTimeout(1500);
                    if (c.getResponseCode() == 200) {
                        java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
                        java.io.InputStream in = c.getInputStream();
                        byte[] chunk = new byte[1024];
                        int n;
                        while ((n = in.read(chunk)) > 0 && bo.size() < 65536) bo.write(chunk, 0, n);
                        JSONObject o = new JSONObject(bo.toString("UTF-8"));
                        if ("pcremote".equals(o.optString("app"))) {
                            o.put("ip", host);
                            res = o.toString();
                        }
                    }
                } catch (Exception ignored) {
                } finally {
                    if (c != null) c.disconnect();
                }
                callJs("onProbe", JSONObject.quote(key) + "," + res);
            }).start();
        }
    }

    private long currentVersionCode() {
        try {
            android.content.pm.PackageInfo p = getPackageManager().getPackageInfo(getPackageName(), 0);
            return Build.VERSION.SDK_INT >= 28 ? p.getLongVersionCode() : p.versionCode;
        } catch (Exception e) {
            return 0;
        }
    }

    private String currentVersionName() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (Exception e) {
            return "?";
        }
    }

    private static String httpGet(String url) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setRequestProperty("User-Agent", "pcremote");
        c.setRequestProperty("Accept", "application/vnd.github+json");
        c.setConnectTimeout(10000);
        c.setReadTimeout(15000);
        try (java.io.InputStream in = c.getInputStream()) {
            java.io.ByteArrayOutputStream bo = new java.io.ByteArrayOutputStream();
            byte[] b = new byte[8192];
            int n;
            while ((n = in.read(b)) > 0) bo.write(b, 0, n);
            return bo.toString("UTF-8");
        } finally {
            c.disconnect();
        }
    }

    private List<InetAddress> broadcastAddresses() {
        List<InetAddress> out = new ArrayList<>();
        try {
            out.add(InetAddress.getByName("255.255.255.255"));
            for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!ni.isUp() || ni.isLoopback()) continue;
                for (InterfaceAddress ia : ni.getInterfaceAddresses()) {
                    if (ia.getBroadcast() != null) out.add(ia.getBroadcast());
                }
            }
        } catch (Exception ignored) {
        }
        return out;
    }

    private boolean sendMagicPacket(String mac) {
        String hex = mac.replaceAll("[^0-9a-fA-F]", "");
        if (hex.length() != 12) return false;
        byte[] macBytes = new byte[6];
        for (int i = 0; i < 6; i++) macBytes[i] = (byte) Integer.parseInt(hex.substring(i * 2, i * 2 + 2), 16);
        byte[] pkt = new byte[6 + 16 * 6];
        for (int i = 0; i < 6; i++) pkt[i] = (byte) 0xFF;
        for (int i = 6; i < pkt.length; i += 6) System.arraycopy(macBytes, 0, pkt, i, 6);
        boolean sent = false;
        try (DatagramSocket sock = new DatagramSocket()) {
            sock.setBroadcast(true);
            for (int round = 0; round < 3; round++) {
                for (InetAddress a : broadcastAddresses()) {
                    for (int port : new int[]{9, 7}) {
                        try {
                            sock.send(new DatagramPacket(pkt, pkt.length, a, port));
                            sent = true;
                        } catch (Exception ignored) {
                        }
                    }
                }
                Thread.sleep(100);
            }
        } catch (Exception ignored) {
        }
        return sent;
    }

    private JSONArray runDiscovery(String knownIpsJson) {
        Map<String, JSONObject> found = new LinkedHashMap<>();
        WifiManager.MulticastLock lock = null;
        DatagramSocket sock = null;
        try {
            WifiManager wm = (WifiManager) getApplicationContext().getSystemService(Context.WIFI_SERVICE);
            if (wm != null) {
                lock = wm.createMulticastLock("pcremote");
                lock.acquire();
            }
            List<InetAddress> targets = broadcastAddresses();
            try {
                JSONArray known = new JSONArray(knownIpsJson);
                for (int i = 0; i < known.length(); i++) {
                    String ip = known.optString(i);
                    if (!ip.isEmpty()) targets.add(InetAddress.getByName(ip));
                }
            } catch (Exception ignored) {
            }

            sock = new DatagramSocket();
            sock.setBroadcast(true);
            sock.setSoTimeout(200);
            byte[] msg = "PCREMOTE_DISCOVER".getBytes(StandardCharsets.US_ASCII);
            byte[] buf = new byte[2048];
            long start = System.currentTimeMillis();
            int rounds = 0;
            while (System.currentTimeMillis() - start < 1600) {
                long elapsed = System.currentTimeMillis() - start;
                if (rounds < 3 && elapsed >= rounds * 500L) {
                    for (InetAddress t : targets) {
                        try {
                            sock.send(new DatagramPacket(msg, msg.length, t, DISCOVERY_PORT));
                        } catch (Exception ignored) {
                        }
                    }
                    rounds++;
                }
                try {
                    DatagramPacket p = new DatagramPacket(buf, buf.length);
                    sock.receive(p);
                    JSONObject o = new JSONObject(new String(p.getData(), 0, p.getLength(), StandardCharsets.UTF_8));
                    if (!"pcremote".equals(o.optString("app"))) continue;
                    o.put("ip", p.getAddress().getHostAddress());
                    found.put(o.optString("id", o.optString("ip")), o);
                } catch (SocketTimeoutException ignored) {
                } catch (Exception ignored) {
                }
            }
        } catch (Exception ignored) {
        } finally {
            if (sock != null) sock.close();
            if (lock != null && lock.isHeld()) lock.release();
        }
        JSONArray arr = new JSONArray();
        for (JSONObject o : found.values()) arr.put(o);
        return arr;
    }
}
