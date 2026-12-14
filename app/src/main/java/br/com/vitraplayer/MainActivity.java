package br.com.vitraplayer;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.View;
import android.view.TextureView;
import android.view.WindowManager;
import android.view.WindowInsets;
import android.view.DisplayCutout;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.TextView;
import android.widget.Toast;

import androidx.annotation.OptIn;
import androidx.media3.common.MediaItem;
import androidx.media3.common.PlaybackException;
import androidx.media3.common.Player;
import androidx.media3.common.util.UnstableApi;
import androidx.media3.exoplayer.ExoPlayer;
import androidx.media3.ui.PlayerView;

import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Set;
import java.util.Collections;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.FutureTask;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** The WebView only loads the packaged UI. Media3 plays streams requested by that UI. */
@OptIn(markerClass = UnstableApi.class)
public final class MainActivity extends Activity {
    private static final String START_URL = "file:///android_asset/index.html";
    private static final int FILE_CHOOSER_REQUEST = 1001;
    private FrameLayout root;
    private WebView webView;
    private View customView;
    private WebChromeClient.CustomViewCallback customViewCallback;
    private ValueCallback<Uri[]> fileCallback;
    private FrameLayout nativePlayerLayer;
    private ExoPlayer player;
    private FrameLayout miniLayer;
    private ExoPlayer miniPlayer;
    private String miniAddress;
    private final ExecutorService network = Executors.newFixedThreadPool(4);
    private final Handler main = new Handler(Looper.getMainLooper());
    private volatile boolean destroyed;
    private static final int MAX_TEXT_BYTES = 16 * 1024 * 1024;
    private final ConcurrentHashMap<Integer, FutureTask<Void>> networkTasks = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<Integer, HttpURLConnection> activeConnections = new ConcurrentHashMap<>();
    private final Set<Integer> cancelledFetches = Collections.newSetFromMap(new ConcurrentHashMap<Integer, Boolean>());
    private int safeLeft, safeTop, safeRight, safeBottom;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        // Draw the background behind transparent system bars while keeping controls inside safe insets.
        getWindow().setStatusBarColor(Color.TRANSPARENT);
        getWindow().setNavigationBarColor(Color.TRANSPARENT);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        if (Build.VERSION.SDK_INT >= 29) {
            getWindow().setStatusBarContrastEnforced(false);
            getWindow().setNavigationBarContrastEnforced(false);
        }
        if (Build.VERSION.SDK_INT >= 28) {
            WindowManager.LayoutParams p = getWindow().getAttributes();
            p.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(p);
        }
        root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        root.setOnApplyWindowInsetsListener((view, insets) -> {
            updateSafeInsets(insets);
            return insets;
        });
        setContentView(root);
        configureWebView();
    }

    private void updateSafeInsets(WindowInsets insets) {
        int left, top, right, bottom;
        if (Build.VERSION.SDK_INT >= 30) {
            android.graphics.Insets bars = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
            left = bars.left; top = bars.top; right = bars.right; bottom = bars.bottom;
        } else {
            left = insets.getStableInsetLeft(); top = insets.getStableInsetTop();
            right = insets.getStableInsetRight(); bottom = insets.getStableInsetBottom();
            if (Build.VERSION.SDK_INT >= 28) {
                DisplayCutout cutout = insets.getDisplayCutout();
                if (cutout != null) {
                    left = Math.max(left, cutout.getSafeInsetLeft()); top = Math.max(top, cutout.getSafeInsetTop());
                    right = Math.max(right, cutout.getSafeInsetRight()); bottom = Math.max(bottom, cutout.getSafeInsetBottom());
                }
            }
        }
        float density = getResources().getDisplayMetrics().density;
        safeLeft = Math.round(left / density); safeTop = Math.round(top / density);
        safeRight = Math.round(right / density); safeBottom = Math.round(bottom / density);
        sendSafeInsets();
    }

    private void sendSafeInsets() {
        if (webView == null || destroyed) return;
        webView.evaluateJavascript("if(window.vitraSetInsets)window.vitraSetInsets(" + safeLeft + ","
                + safeTop + "," + safeRight + "," + safeBottom + ");", null);
    }

    private void configureWebView() {
        webView = new WebView(this);
        webView.setBackgroundColor(Color.BLACK);
        webView.setFocusable(true);
        webView.setFocusableInTouchMode(true);
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setAllowFileAccess(true); // Required for the packaged android_asset URL.
        settings.setAllowContentAccess(true); // User-selected documents from the system picker.
        // Do not turn local HTML into an unrestricted file/cross-origin reader.
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        webView.addJavascriptInterface(new PlayerBridge(), "VitraAndroid");
        webView.setWebViewClient(new LocalWebViewClient());
        webView.setWebChromeClient(new LocalChromeClient());
        root.addView(webView, new FrameLayout.LayoutParams(-1, -1));
        webView.loadUrl(START_URL);
        webView.requestFocus();
    }

    private final class LocalWebViewClient extends WebViewClient {
        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            return !isPackagedPage(request.getUrl());
        }

        @SuppressWarnings("deprecation")
        @Override
        public boolean shouldOverrideUrlLoading(WebView view, String url) {
            return !isPackagedPage(Uri.parse(url));
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            super.onPageFinished(view, url);
            sendSafeInsets();
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            super.onReceivedError(view, request, error);
            if (request.isForMainFrame()) {
                notifyUser("Não foi possível abrir o HTML local do aplicativo. Reinstale o APK completo.");
            }
        }
    }

    private boolean isPackagedPage(Uri uri) {
        return uri != null && "file".equalsIgnoreCase(uri.getScheme())
                && ("/android_asset/index.html".equals(uri.getPath()))
                && (uri.getAuthority() == null || uri.getAuthority().isEmpty());
    }

    private final class LocalChromeClient extends WebChromeClient {
        @Override
        public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback,
                                         FileChooserParams parameters) {
            if (fileCallback != null) fileCallback.onReceiveValue(null);
            fileCallback = callback;
            try {
                startActivityForResult(parameters.createIntent(), FILE_CHOOSER_REQUEST);
                return true;
            } catch (ActivityNotFoundException | SecurityException e) {
                fileCallback = null;
                callback.onReceiveValue(null);
                notifyUser("Nenhum seletor de arquivos disponível neste aparelho.");
                return true;
            }
        }

        @Override
        public void onShowCustomView(View view, CustomViewCallback callback) {
            if (customView != null) {
                callback.onCustomViewHidden();
                return;
            }
            customView = view;
            customViewCallback = callback;
            root.addView(view, new FrameLayout.LayoutParams(-1, -1));
            webView.setVisibility(View.GONE);
        }

        @Override
        public void onHideCustomView() {
            hideCustomView();
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == FILE_CHOOSER_REQUEST && fileCallback != null) {
            ValueCallback<Uri[]> callback = fileCallback;
            fileCallback = null;
            callback.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(resultCode, data));
        }
    }

    private void hideCustomView() {
        if (customView == null) return;
        root.removeView(customView);
        customView = null;
        webView.setVisibility(View.VISIBLE);
        webView.requestFocus();
        if (customViewCallback != null) customViewCallback.onCustomViewHidden();
        customViewCallback = null;
    }

    private final class PlayerBridge {
        @JavascriptInterface
        public void play(String address, String title) {
            Uri uri = checkedNetworkUri(address);
            if (uri == null) {
                runOnUiThread(() -> notifyUser("Endereço de vídeo inválido: use HTTP ou HTTPS."));
                return;
            }
            runOnUiThread(() -> openNativePlayer(uri, title));
        }

        /** CSS-pixel coordinates are from getBoundingClientRect in the packaged WebView. */
        @JavascriptInterface
        public void playMini(String address, double x, double y, double width, double height) {
            Uri uri = checkedNetworkUri(address);
            if (uri == null || (Double.isNaN(x) || Double.isInfinite(x)) || (Double.isNaN(y) || Double.isInfinite(y))
                    || (Double.isNaN(width) || Double.isInfinite(width)) || (Double.isNaN(height) || Double.isInfinite(height)) || width <= 0 || height <= 0) return;
            runOnUiThread(() -> openMini(uri, address, x, y, width, height));
        }

        @JavascriptInterface
        public void stopMini() { runOnUiThread(MainActivity.this::closeMini); }

        @JavascriptInterface
        public void clearWebCache() {
            runOnUiThread(() -> { if (!destroyed && webView != null) webView.clearCache(true); });
        }

        @JavascriptInterface
        public void fetchText(String address, int id) {
            if (checkedNetworkUri(address) == null) {
                deliverText(id, 0, "", "Endereço inválido: use HTTP ou HTTPS.");
                return;
            }
            cancelledFetches.remove(id);
            FutureTask<Void> task = new FutureTask<>(() -> {
                try { fetchTextInBackground(address, id); }
                finally { networkTasks.remove(id); }
                return null;
            });
            networkTasks.put(id, task);
            try { network.execute(task); }
            catch (RuntimeException e) {
                networkTasks.remove(id);
                deliverText(id, 0, "", "Não foi possível iniciar a conexão.");
            }
        }

        @JavascriptInterface
        public void cancelFetch(int id) {
            cancelledFetches.add(id);
            main.postDelayed(() -> cancelledFetches.remove(id), 120000);
            FutureTask<Void> task = networkTasks.remove(id);
            if (task != null) task.cancel(true);
            HttpURLConnection connection = activeConnections.remove(id);
            if (connection != null) connection.disconnect();
        }

        @JavascriptInterface
        public void openExternal(String address) {
            Uri uri = checkedNetworkUri(address);
            if (uri == null) {
                runOnUiThread(() -> notifyUser("Endereço de vídeo inválido: use HTTP ou HTTPS."));
                return;
            }
            runOnUiThread(() -> {
                try {
                    Intent intent = new Intent(Intent.ACTION_VIEW);
                    intent.setDataAndType(uri, "video/*");
                    startActivity(Intent.createChooser(intent, "Abrir vídeo com"));
                } catch (ActivityNotFoundException | SecurityException e) {
                    notifyUser("Nenhum player externo compatível foi encontrado.");
                }
            });
        }
    }

    /** HTTP text is fetched by the app rather than by a file-origin XHR. This supports
     * Xtream/M3U/XMLTV servers without CORS headers, without enabling universal file access. */
    private void fetchTextInBackground(String address, int id) {
        HttpURLConnection connection = null;
        try {
            String current = address;
            for (int redirects = 0; redirects <= 5; redirects++) {
                if (Thread.currentThread().isInterrupted()) return;
                if (checkedNetworkUri(current) == null) throw new IllegalArgumentException();
                connection = (HttpURLConnection) new URL(current).openConnection();
                activeConnections.put(id, connection);
                if (Thread.currentThread().isInterrupted()) return;
                connection.setInstanceFollowRedirects(false);
                connection.setConnectTimeout(20000);
                connection.setReadTimeout(60000);
                connection.setUseCaches(false);
                connection.setRequestProperty("Accept", "application/json, application/xml, text/plain, */*");
                int status = connection.getResponseCode();
                if (status >= 300 && status < 400) {
                    String location = connection.getHeaderField("Location");
                    if (location == null || redirects == 5) throw new IllegalArgumentException();
                    current = new URL(new URL(current), location).toString();
                    activeConnections.remove(id, connection);
                    connection.disconnect();
                    connection = null;
                    continue;
                }
                if (status < 200 || status >= 300) {
                    deliverText(id, status, "", "");
                    return;
                }
                try (InputStream in = connection.getInputStream();
                     ByteArrayOutputStream out = new ByteArrayOutputStream()) {
                    byte[] buffer = new byte[8192];
                    int read;
                    while ((read = in.read(buffer)) != -1) {
                        if (Thread.currentThread().isInterrupted()) return;
                        if (out.size() + read > MAX_TEXT_BYTES) {
                            deliverText(id, 0, "", "Lista ou EPG excede o limite de 16 MB.");
                            return;
                        }
                        out.write(buffer, 0, read);
                    }
                    deliverText(id, status, new String(out.toByteArray(), StandardCharsets.UTF_8), "");
                    return;
                }
            }
        } catch (Exception e) {
            // Do not log URLs: Xtream URLs can contain usernames and passwords.
            deliverText(id, 0, "", "Falha de rede, TLS ou redirecionamento. Confira o servidor e a conexão.");
        } finally {
            if (connection != null) {
                activeConnections.remove(id, connection);
                connection.disconnect();
            }
        }
    }

    private void deliverText(int id, int status, String body, String error) {
        if (destroyed) return;
        // Yield to input/Back between chunks; huge XMLTV responses must not monopolize the UI thread.
        class Delivery implements Runnable {
            int offset = 0;
            @Override public void run() {
                if (destroyed || webView == null || cancelledFetches.contains(id)) return;
                if (offset < body.length()) {
                    int end = Math.min(offset + 32 * 1024, body.length());
                    if (end < body.length() && Character.isHighSurrogate(body.charAt(end - 1))) end--;
                    String chunk = body.substring(offset, end);
                    offset = end;
                    webView.evaluateJavascript("window.vitraNativeFetchChunk(" + id + ","
                            + JSONObject.quote(chunk) + ");", null);
                    main.post(this);
                } else {
                    webView.evaluateJavascript("window.vitraNativeFetchResult(" + id + "," + status + ",null,"
                            + JSONObject.quote(error) + ");", null);
                }
            }
        }
        main.post(new Delivery());
    }

    private Uri checkedNetworkUri(String address) {
        if (address == null || address.length() > 8192) return null;
        Uri uri = Uri.parse(address);
        String scheme = uri.getScheme();
        return scheme != null && (scheme.equalsIgnoreCase("http") || scheme.equalsIgnoreCase("https"))
                && uri.getHost() != null && !uri.getHost().isEmpty() ? uri : null;
    }

    private void openMini(Uri uri, String address, double x, double y, double width, double height) {
        if (destroyed || webView == null || nativePlayerLayer != null || customView != null) return;
        float density = getResources().getDisplayMetrics().density;
        int w = Math.max(1, Math.round((float) width * density));
        int h = Math.max(1, Math.round((float) height * density));
        FrameLayout.LayoutParams position = new FrameLayout.LayoutParams(w, h);
        position.leftMargin = Math.round((float) x * density);
        position.topMargin = Math.round((float) y * density);
        if (miniPlayer == null || !address.equals(miniAddress)) {
            closeMini();
            miniAddress = address;
            miniLayer = new FrameLayout(this);
            GradientDrawable background = new GradientDrawable();
            background.setColor(Color.BLACK);
            background.setCornerRadius(10 * density);
            miniLayer.setBackground(background);
            miniLayer.setClipToOutline(true);
            miniLayer.setFocusable(false);
            miniLayer.setClickable(false);
            TextureView texture = new TextureView(this);
            texture.setFocusable(false);
            miniLayer.addView(texture, new FrameLayout.LayoutParams(-1, -1));
            TextView live = new TextView(this);
            live.setText("AO VIVO");
            live.setTextColor(Color.BLACK);
            live.setTextSize(11);
            live.setPadding(Math.round(6*density), Math.round(2*density), Math.round(6*density), Math.round(2*density));
            GradientDrawable badge = new GradientDrawable();
            badge.setColor(Color.WHITE);
            badge.setCornerRadius(5*density);
            live.setBackground(badge);
            FrameLayout.LayoutParams badgePosition = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.END);
            badgePosition.setMargins(0, Math.round(6*density), Math.round(6*density), 0);
            miniLayer.addView(live, badgePosition);
            root.addView(miniLayer, position);
            miniPlayer = new ExoPlayer.Builder(this).build();
            miniPlayer.setHandleAudioBecomingNoisy(true);
            miniPlayer.setVolume(1f);
            miniPlayer.setVideoTextureView(texture);
            miniPlayer.addListener(new Player.Listener() {
                @Override public void onPlayerError(PlaybackException error) {
                    if (!destroyed) notifyUser("Não foi possível abrir o canal no mini player. Verifique a rede e o formato.");
                }
            });
            miniPlayer.setMediaItem(MediaItem.fromUri(uri));
            miniPlayer.prepare();
            miniPlayer.play();
        } else if (miniLayer != null) {
            miniLayer.setLayoutParams(position);
        }
    }

    private void closeMini() {
        if (miniPlayer != null) { miniPlayer.release(); miniPlayer = null; }
        if (miniLayer != null) { root.removeView(miniLayer); miniLayer = null; }
        miniAddress = null;
    }

    private void resumeMiniIfVisible() {
        if (!destroyed && webView != null && nativePlayerLayer == null && customView == null) {
            webView.evaluateJavascript("if(window.vitraResumeMini)window.vitraResumeMini();", null);
        }
    }

    private void openNativePlayer(Uri uri, String title) {
        closeMini();
        closeNativePlayer();
        nativePlayerLayer = new FrameLayout(this);
        nativePlayerLayer.setBackgroundColor(Color.BLACK);
        PlayerView playerView = new PlayerView(this);
        playerView.setUseController(true);
        playerView.setControllerShowTimeoutMs(5000);
        playerView.setFocusable(true);
        playerView.setContentDescription("Controles de reprodução");
        player = new ExoPlayer.Builder(this).build();
        player.setHandleAudioBecomingNoisy(true);
        playerView.setPlayer(player);
        nativePlayerLayer.addView(playerView, new FrameLayout.LayoutParams(-1, -1));

        TextView heading = new TextView(this);
        heading.setText(title == null ? "" : title);
        heading.setTextColor(Color.WHITE);
        heading.setTextSize(18);
        heading.setShadowLayer(5, 0, 1, Color.BLACK);
        heading.setMaxLines(1);
        FrameLayout.LayoutParams titleLayout = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.CENTER_HORIZONTAL);
        titleLayout.setMargins(120, 24, 120, 0);
        nativePlayerLayer.addView(heading, titleLayout);

        Button close = new Button(this);
        close.setText("VOLTAR");
        close.setTextColor(Color.WHITE);
        close.setBackgroundTintList(android.content.res.ColorStateList.valueOf(Color.DKGRAY));
        close.setOnClickListener(v -> closeNativePlayer());
        FrameLayout.LayoutParams closeLayout = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.START);
        closeLayout.setMargins(20, 16, 0, 0);
        nativePlayerLayer.addView(close, closeLayout);

        player.addListener(new Player.Listener() {
            @Override
            public void onPlayerError(PlaybackException error) {
                notifyUser("Não foi possível reproduzir. Verifique rede, formato ou codec do aparelho.");
            }
        });
        root.addView(nativePlayerLayer, new FrameLayout.LayoutParams(-1, -1));
        webView.setVisibility(View.INVISIBLE);
        player.setMediaItem(MediaItem.fromUri(uri));
        player.prepare();
        player.play();
        playerView.requestFocus();
        playerView.showController();
    }

    private void closeNativePlayer() {
        if (player != null) {
            player.release();
            player = null;
        }
        if (nativePlayerLayer != null) {
            root.removeView(nativePlayerLayer);
            nativePlayerLayer = null;
        }
        if (webView != null) {
            webView.setVisibility(View.VISIBLE);
            webView.requestFocus();
        }
        resumeMiniIfVisible();
    }

    private void notifyUser(String message) {
        Toast.makeText(this, message, Toast.LENGTH_LONG).show();
    }

    @Override
    public boolean dispatchKeyEvent(KeyEvent event) {
        // WebView versions differ in whether TV remotes map the center button to Enter.
        if (nativePlayerLayer == null && customView == null && event.getKeyCode() == KeyEvent.KEYCODE_DPAD_CENTER) {
            KeyEvent enter = new KeyEvent(event.getDownTime(), event.getEventTime(), event.getAction(),
                    KeyEvent.KEYCODE_ENTER, event.getRepeatCount(), event.getMetaState());
            return super.dispatchKeyEvent(enter);
        }
        return super.dispatchKeyEvent(event);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (customView != null) hideCustomView();
        else if (nativePlayerLayer != null) closeNativePlayer();
        else if (webView != null) webView.evaluateJavascript("if(window.vitraNativeBack) window.vitraNativeBack();", null);
        else super.onBackPressed();
    }

    @Override
    protected void onPause() {
        closeMini();
        if (player != null) player.pause();
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        resumeMiniIfVisible();
    }

    @Override
    protected void onDestroy() {
        destroyed = true;
        main.removeCallbacksAndMessages(null);
        cancelledFetches.clear();
        for (FutureTask<Void> task : networkTasks.values()) task.cancel(true);
        networkTasks.clear();
        // Disconnect sockets away from the UI thread; a provider may be unresponsive.
        HttpURLConnection[] connections = activeConnections.values().toArray(new HttpURLConnection[0]);
        activeConnections.clear();
        new Thread(() -> { for (HttpURLConnection connection : connections) connection.disconnect(); }).start();
        network.shutdownNow();
        if (fileCallback != null) {
            fileCallback.onReceiveValue(null);
            fileCallback = null;
        }
        hideCustomView();
        closeMini();
        closeNativePlayer();
        if (webView != null) {
            webView.removeJavascriptInterface("VitraAndroid");
            root.removeView(webView);
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}
