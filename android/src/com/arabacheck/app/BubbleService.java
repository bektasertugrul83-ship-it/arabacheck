package com.arabacheck.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.drawable.GradientDrawable;
import android.hardware.display.DisplayManager;
import android.hardware.display.VirtualDisplay;
import android.media.Image;
import android.media.ImageReader;
import android.media.projection.MediaProjection;
import android.media.projection.MediaProjectionManager;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.util.DisplayMetrics;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.TextView;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;
import java.nio.ByteBuffer;
import java.util.ArrayList;

/**
 * ArabaCheck baloncuğu: diğer uygulamaların (ör. sahibinden) üzerinde duran küçük düğme.
 * Kullanıcı dokununca o anki ekranı yakalar (kullanıcının onay verdiği ekran yansıtma ile) — bu,
 * kullanıcının kendi ekran görüntüsünü almasıyla aynıdır; hiçbir siteye istek gönderilmez.
 * "Analiz et" ile yakalanan ekranlar ArabaCheck'e aktarılır.
 */
public class BubbleService extends Service {
    public static final String ACTION_START = "com.arabacheck.bubble.START";
    public static final String ACTION_STOP = "com.arabacheck.bubble.STOP";
    /** Ekran yakalama oturumu açıkken baloncuğu yeniden göster (yeniden izin sormadan). */
    public static final String ACTION_SHOW = "com.arabacheck.bubble.SHOW";
    public static final String EXTRA_CODE = "code";
    public static final String EXTRA_DATA = "data";
    private static final String CHANNEL = "bubble";
    private static final int NOTIF_ID = 7;
    private static final String NAVY = "#081530";
    public static volatile boolean running = false;
    /** Ekran yakalama oturumu açık mı (baloncuk gizli olsa bile). Uygulama kapanınca biter. */
    public static volatile boolean ready = false;

    private WindowManager wm;
    private View bubble;
    private TextView badge, pill;
    private WindowManager.LayoutParams bubbleLp, pillLp;
    private MediaProjection projection;
    private VirtualDisplay display;
    private ImageReader reader;
    private int width, height;
    private final ArrayList<String> captures = new ArrayList<>();
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean capturing;

    private int dp(int v) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics());
    }

    @Override
    public IBinder onBind(Intent intent) { return null; }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent == null) return START_NOT_STICKY;
        if (ACTION_STOP.equals(intent.getAction())) { stopSelf(); return START_NOT_STICKY; }
        if (ACTION_SHOW.equals(intent.getAction())) {
            if (projection == null) { stopSelf(); return START_NOT_STICKY; }
            if (bubble == null) showBubble();
            running = true;
            notifyState(false);
            return START_NOT_STICKY;
        }
        if (!ACTION_START.equals(intent.getAction())) return START_NOT_STICKY;

        // Android 14: ekran yansıtma, ön plan hizmeti "mediaProjection" türüyle başladıktan sonra alınmalı
        Notification n = buildNotification();
        if (Build.VERSION.SDK_INT >= 29) startForeground(NOTIF_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION);
        else startForeground(NOTIF_ID, n);

        int code = intent.getIntExtra(EXTRA_CODE, 0);
        Intent data = intent.getParcelableExtra(EXTRA_DATA);
        if (projection == null && data != null) {
            MediaProjectionManager mpm = (MediaProjectionManager) getSystemService(Context.MEDIA_PROJECTION_SERVICE);
            try {
                projection = mpm.getMediaProjection(code, data);
            } catch (Exception e) {
                projection = null;
            }
            if (projection == null) {
                Toast.makeText(this, "Ekran yakalama izni alınamadı.", Toast.LENGTH_LONG).show();
                stopSelf();
                return START_NOT_STICKY;
            }
            projection.registerCallback(new MediaProjection.Callback() {
                @Override
                public void onStop() { handler.post(BubbleService.this::stopSelf); }
            }, handler);
            setupCapture();
        }
        if (bubble == null) showBubble();
        running = true;
        ready = true;
        clearOldCaptures();
        return START_NOT_STICKY;
    }

    private void notifyState(boolean hidden) {
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        nm.notify(NOTIF_ID, buildNotification(hidden));
    }

    private Notification buildNotification() { return buildNotification(false); }

    private Notification buildNotification(boolean hidden) {
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        if (Build.VERSION.SDK_INT >= 26 && nm.getNotificationChannel(CHANNEL) == null) {
            NotificationChannel ch = new NotificationChannel(CHANNEL, "ArabaCheck baloncuğu", NotificationManager.IMPORTANCE_LOW);
            ch.setDescription("Baloncuk açıkken gösterilir");
            nm.createNotificationChannel(ch);
        }
        int piFlags = PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0);
        PendingIntent stop = PendingIntent.getService(this, 1, new Intent(this, BubbleService.class).setAction(ACTION_STOP), piFlags);
        PendingIntent open = PendingIntent.getActivity(this, 2, new Intent(this, MainActivity.class), piFlags);
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CHANNEL) : new Notification.Builder(this);
        b.setSmallIcon(android.R.drawable.ic_menu_camera)
                .setContentTitle(hidden ? "ArabaCheck hazır" : "ArabaCheck baloncuğu açık")
                .setContentText(hidden ? "Yeni ilan için uygulamada Baloncuğu başlat'a basın; izin tekrar sorulmaz."
                        : "İlanı açın, baloncuğa dokunun. Ekran yalnızca dokununca yakalanır.")
                .setContentIntent(open)
                .setOngoing(true)
                .addAction(new Notification.Action.Builder(null, "Kapat", stop).build());
        return b.build();
    }

    private void setupCapture() {
        DisplayMetrics dm = new DisplayMetrics();
        wm = (WindowManager) getSystemService(Context.WINDOW_SERVICE);
        if (Build.VERSION.SDK_INT >= 30) {
            android.graphics.Rect r = wm.getCurrentWindowMetrics().getBounds();
            width = r.width(); height = r.height();
            dm = getResources().getDisplayMetrics();
        } else {
            wm.getDefaultDisplay().getRealMetrics(dm);
            width = dm.widthPixels; height = dm.heightPixels;
        }
        // Bellek ve hız için en fazla ~1440 px genişlik
        float sc = Math.min(1f, 1440f / width);
        width = Math.round(width * sc); height = Math.round(height * sc);
        reader = ImageReader.newInstance(width, height, PixelFormat.RGBA_8888, 2);
        // Android 14'te bir yansıtma için sanal ekran yalnızca bir kez oluşturulabilir: oturum boyunca açık tutulur
        display = projection.createVirtualDisplay("ArabaCheck", width, height, dm.densityDpi,
                DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR, reader.getSurface(), null, handler);
    }

    private void showBubble() {
        if (wm == null) wm = (WindowManager) getSystemService(Context.WINDOW_SERVICE);
        int type = Build.VERSION.SDK_INT >= 26 ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY : WindowManager.LayoutParams.TYPE_PHONE;

        // Baloncuk: lacivert daire içinde uygulama simgesi + yakalanan ekran sayısı
        FrameLayout box = new FrameLayout(this);
        ImageView icon = new ImageView(this);
        icon.setImageResource(getApplicationInfo().icon);
        GradientDrawable circle = new GradientDrawable();
        circle.setShape(GradientDrawable.OVAL);
        circle.setColor(Color.parseColor(NAVY));
        circle.setStroke(dp(3), Color.WHITE);
        icon.setBackground(circle);
        icon.setPadding(dp(8), dp(8), dp(8), dp(8));
        icon.setElevation(dp(8));
        box.addView(icon, new FrameLayout.LayoutParams(dp(60), dp(60), Gravity.CENTER));
        badge = new TextView(this);
        badge.setTextColor(Color.WHITE);
        badge.setTextSize(12);
        badge.setGravity(Gravity.CENTER);
        GradientDrawable bb = new GradientDrawable();
        bb.setShape(GradientDrawable.OVAL);
        bb.setColor(Color.parseColor("#16B07A"));
        badge.setBackground(bb);
        badge.setElevation(dp(10));
        badge.setVisibility(View.GONE);
        box.addView(badge, new FrameLayout.LayoutParams(dp(22), dp(22), Gravity.TOP | Gravity.END));
        bubble = box;

        bubbleLp = new WindowManager.LayoutParams(dp(68), dp(68), type,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
                PixelFormat.TRANSLUCENT);
        bubbleLp.gravity = Gravity.TOP | Gravity.START;
        bubbleLp.x = getResources().getDisplayMetrics().widthPixels - dp(80);
        bubbleLp.y = getResources().getDisplayMetrics().heightPixels / 3;
        bubble.setOnTouchListener(new DragTap());
        wm.addView(bubble, bubbleLp);

        // "Analiz et" düğmesi: ilk yakalamadan sonra baloncuğun yanında görünür
        pill = new TextView(this);
        pill.setTextColor(Color.WHITE);
        pill.setTextSize(15);
        pill.setPadding(dp(16), dp(10), dp(16), dp(10));
        GradientDrawable pb = new GradientDrawable();
        pb.setColor(Color.parseColor(NAVY));
        pb.setCornerRadius(dp(22));
        pb.setStroke(dp(2), Color.WHITE);
        pill.setBackground(pb);
        pill.setElevation(dp(8));
        pill.setOnClickListener(v -> deliver());
        pillLp = new WindowManager.LayoutParams(WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.WRAP_CONTENT, type,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT);
        pillLp.gravity = Gravity.TOP | Gravity.START;
        pill.setVisibility(View.GONE);
        wm.addView(pill, pillLp);
        Toast.makeText(this, "Baloncuk hazır: ilan uygulamanızda ilanı açıp baloncuğa dokunun.", Toast.LENGTH_LONG).show();
    }

    /** Sürükle, dokun (ekranı yakala), uzun bas (kapat). */
    private class DragTap implements View.OnTouchListener {
        private float sx, sy; private int ox, oy; private boolean moved; private long down;
        private final Runnable longPress = () -> { if (!moved) { Toast.makeText(BubbleService.this, "Baloncuk kapatıldı", Toast.LENGTH_SHORT).show(); stopSelf(); } };

        @Override
        public boolean onTouch(View v, MotionEvent e) {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    sx = e.getRawX(); sy = e.getRawY(); ox = bubbleLp.x; oy = bubbleLp.y; moved = false; down = System.currentTimeMillis();
                    handler.postDelayed(longPress, 800);
                    return true;
                case MotionEvent.ACTION_MOVE:
                    float dx = e.getRawX() - sx, dy = e.getRawY() - sy;
                    if (Math.abs(dx) > dp(8) || Math.abs(dy) > dp(8)) { moved = true; handler.removeCallbacks(longPress); }
                    if (moved) { bubbleLp.x = ox + (int) dx; bubbleLp.y = oy + (int) dy; wm.updateViewLayout(bubble, bubbleLp); placePill(); }
                    return true;
                case MotionEvent.ACTION_UP:
                    handler.removeCallbacks(longPress);
                    if (!moved && System.currentTimeMillis() - down < 800) capture();
                    return true;
                case MotionEvent.ACTION_CANCEL:
                    handler.removeCallbacks(longPress);
                    return true;
            }
            return false;
        }
    }

    private void placePill() {
        if (pill == null || pill.getVisibility() != View.VISIBLE) return;
        int sw = getResources().getDisplayMetrics().widthPixels;
        pill.measure(View.MeasureSpec.UNSPECIFIED, View.MeasureSpec.UNSPECIFIED);
        int pw = pill.getMeasuredWidth();
        boolean right = bubbleLp.x > sw / 2;
        pillLp.x = right ? bubbleLp.x - pw - dp(6) : bubbleLp.x + dp(72);
        pillLp.y = bubbleLp.y + dp(14);
        wm.updateViewLayout(pill, pillLp);
    }

    private void capture() {
        if (capturing || reader == null) return;
        capturing = true;
        bubble.setVisibility(View.INVISIBLE);
        pill.setVisibility(View.INVISIBLE);
        // Baloncuk gizlendikten sonra yeni kare gelsin
        handler.postDelayed(() -> grab(0), 280);
    }

    private void grab(int attempt) {
        Image img = null;
        try { img = reader.acquireLatestImage(); } catch (Exception ignored) { }
        if (img == null) {
            if (attempt < 4) { handler.postDelayed(() -> grab(attempt + 1), 150); return; }
            finishCapture(false);
            return;
        }
        boolean ok = false;
        try {
            Image.Plane p = img.getPlanes()[0];
            ByteBuffer buf = p.getBuffer();
            int ps = p.getPixelStride(), rs = p.getRowStride();
            Bitmap full = Bitmap.createBitmap(rs / ps, img.getHeight(), Bitmap.Config.ARGB_8888);
            full.copyPixelsFromBuffer(buf);
            Bitmap bmp = Bitmap.createBitmap(full, 0, 0, Math.min(img.getWidth(), full.getWidth()), img.getHeight());
            File dir = new File(getCacheDir(), "captures");
            if (!dir.exists()) dir.mkdirs();
            File f = new File(dir, "ekran-" + System.currentTimeMillis() + ".jpg");
            try (FileOutputStream out = new FileOutputStream(f)) { bmp.compress(Bitmap.CompressFormat.JPEG, 90, out); }
            if (bmp != full) bmp.recycle();
            full.recycle();
            if (captures.size() >= 6) captures.remove(0);
            captures.add(f.getAbsolutePath());
            ok = true;
        } catch (Exception ignored) {
        } finally {
            img.close();
        }
        finishCapture(ok);
    }

    private void finishCapture(boolean ok) {
        capturing = false;
        bubble.setVisibility(View.VISIBLE);
        if (!ok) { Toast.makeText(this, "Ekran yakalanamadı, tekrar deneyin.", Toast.LENGTH_SHORT).show(); if (!captures.isEmpty()) pill.setVisibility(View.VISIBLE); return; }
        int n = captures.size();
        badge.setText(String.valueOf(n));
        badge.setVisibility(View.VISIBLE);
        pill.setText("Analiz et (" + n + ")  ›");
        pill.setVisibility(View.VISIBLE);
        placePill();
        Toast.makeText(this, n == 1 ? "Ekran alındı. Gerekirse kaydırıp tekrar dokunun." : n + " ekran alındı.", Toast.LENGTH_SHORT).show();
    }

    private void deliver() {
        if (captures.isEmpty()) return;
        Intent i = new Intent(this, MainActivity.class);
        i.putStringArrayListExtra(MainActivity.EXTRA_CAPTURES, new ArrayList<>(captures));
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        startActivity(i);
        captures.clear();
        // Ekranlar aktarıldı: baloncuk gizlenir. Yakalama oturumu uygulama kapanana kadar açık kalır,
        // böylece sonraki ilanda "Ekranınız paylaşılsın mı?" yeniden sorulmaz.
        hideBubble();
        running = false;
        notifyState(true);
    }

    private void hideBubble() {
        try { if (bubble != null) wm.removeView(bubble); } catch (Exception ignored) { }
        try { if (pill != null) wm.removeView(pill); } catch (Exception ignored) { }
        bubble = null; pill = null; badge = null;
    }

    /** Önceki oturumlardan kalan yakalamaları sil (yalnızca uygulamanın kendi önbelleği). */
    private void clearOldCaptures() {
        File dir = new File(getCacheDir(), "captures");
        File[] fs = dir.listFiles();
        if (fs == null) return;
        long cut = System.currentTimeMillis() - 30 * 60 * 1000L;
        for (File f : fs) if (f.lastModified() < cut && !captures.contains(f.getAbsolutePath())) f.delete();
    }

    /** ArabaCheck son uygulamalar listesinden kaydırılıp kapatılınca baloncuk da kapanır. */
    @Override
    public void onTaskRemoved(Intent rootIntent) {
        stopSelf();
        super.onTaskRemoved(rootIntent);
    }

    @Override
    public void onDestroy() {
        running = false;
        ready = false;
        handler.removeCallbacksAndMessages(null);
        try { if (bubble != null) wm.removeView(bubble); } catch (Exception ignored) { }
        try { if (pill != null) wm.removeView(pill); } catch (Exception ignored) { }
        if (display != null) display.release();
        if (reader != null) reader.close();
        if (projection != null) projection.stop();
        super.onDestroy();
    }
}
