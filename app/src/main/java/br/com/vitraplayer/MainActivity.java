package br.com.vitraplayer;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.UiModeManager;
import android.content.Context;
import android.content.res.Configuration;
import android.content.pm.PackageManager;
import android.view.inputmethod.InputMethodManager;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.ActivityInfo;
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
import android.widget.HorizontalScrollView;
import android.media.AudioManager;
import java.util.concurrent.TimeUnit;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.ImageView;
import android.widget.Toast;

import androidx.annotation.OptIn;
import androidx.media3.common.MediaItem;
import androidx.media3.common.C;
import androidx.media3.common.Format;
import androidx.media3.common.Tracks;
import androidx.media3.common.TrackSelectionOverride;
import androidx.media3.common.TrackSelectionParameters;
import androidx.media3.common.PlaybackException;
import androidx.media3.common.Player;
import androidx.media3.common.util.UnstableApi;
import androidx.media3.exoplayer.ExoPlayer;
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory;
import androidx.media3.datasource.DefaultHttpDataSource;
import androidx.media3.ui.PlayerView;

import org.json.JSONObject;
import org.json.JSONArray;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Set;
import java.util.ArrayList;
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
    private final ArrayList<NativeItem> nativeItems = new ArrayList<>();
    private int nativeIndex = -1;
    private String nativeKind = "";
    private WebView playerOverlay;
    private PlayerView playerView;
    private String nativeRatio = "contain";
    private volatile String playerSnapshot = "{\"paused\":true,\"current\":0,\"duration\":0,\"volume\":1}";
    private volatile String playerContext = "{}";
    private final Runnable snapshotTick = new Runnable() { public void run() {
        if (player == null || nativePlayerLayer == null) return;
        try { JSONObject data = new JSONObject(); data.put("paused", !player.isPlaying());
            data.put("current", Math.max(0,player.getCurrentPosition())/1000.0);
            long duration=player.getDuration(); data.put("duration",duration>0?duration/1000.0:0);
            data.put("volume", getSystemVolume());
            Format format = player.getVideoFormat();
            int height = format != null && format.height > 0 ? format.height : player.getVideoSize().height;
            data.put("videoHeight", Math.max(0, height)); playerSnapshot=data.toString();
        } catch (Exception ignored) {} main.postDelayed(this, 500);
    }};
    private static final class NativeItem {
        final Uri uri; final String title, ref;
        NativeItem(Uri uri, String title, String ref) { this.uri=uri; this.title=title; this.ref=ref; }
    }
    private final ExecutorService network = Executors.newFixedThreadPool(4);
    private final Handler main = new Handler(Looper.getMainLooper());
    private volatile boolean destroyed;
    private static final int MAX_TEXT_BYTES = 16 * 1024 * 1024;
    private final ConcurrentHashMap<Integer, FutureTask<Void>> networkTasks = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<Integer, HttpURLConnection> activeConnections = new ConcurrentHashMap<>();
    private final Set<Integer> cancelledFetches = Collections.newSetFromMap(new ConcurrentHashMap<Integer, Boolean>());
    private int safeLeft, safeTop, safeRight, safeBottom;
    private boolean tvLayout;
    private volatile boolean remoteNavigationDetected;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE);
        tvLayout = isTelevision();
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
        // Cover the WebView's initial white/black frame with the supplied launch artwork.
        ImageView splash = new ImageView(this);
        splash.setImageResource(br.com.vitraplayer.R.drawable.vitra_splash);
        splash.setScaleType(ImageView.ScaleType.CENTER_CROP);
        splash.setContentDescription("VITRA-PLAYER");
        root.addView(splash, new FrameLayout.LayoutParams(-1, -1));
        splash.postDelayed(() -> { if (root != null) root.removeView(splash); }, 1100);
    }

    // Immersive playback uses the actual window size, not a fixed phone resolution.
    // Swiping from an edge can temporarily reveal the Android system bars.
    private void setPlayerImmersive(boolean immersive) {
        View decor = getWindow().getDecorView();
        int layoutFlags = View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION;
        if (Build.VERSION.SDK_INT >= 30) {
            decor.setSystemUiVisibility(layoutFlags);
            android.view.WindowInsetsController controller = getWindow().getInsetsController();
            if (controller != null) {
                if (immersive) {
                    controller.setSystemBarsBehavior(android.view.WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                    controller.hide(WindowInsets.Type.systemBars());
                } else {
                    controller.show(WindowInsets.Type.systemBars());
                }
            }
        } else {
            decor.setSystemUiVisibility(immersive ? layoutFlags | View.SYSTEM_UI_FLAG_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY : layoutFlags);
        }
        if (root != null) root.requestApplyInsets();
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus && nativePlayerLayer != null) setPlayerImmersive(true);
    }

    private void updateSafeInsets(WindowInsets insets) {
        int left, top, right, bottom;
        if (Build.VERSION.SDK_INT >= 30) {
            android.graphics.Insets bars = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
            left = bars.left; top = bars.top; right = bars.right; bottom = bars.bottom;
        } else {
            if (nativePlayerLayer != null) {
                // LAYOUT_STABLE can report the old bar sizes even when immersive hides them.
                // The cutout is added below; transient bars overlay content briefly on swipe.
                left = top = right = bottom = 0;
            } else {
                left = insets.getStableInsetLeft(); top = insets.getStableInsetTop();
                right = insets.getStableInsetRight(); bottom = insets.getStableInsetBottom();
            }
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
        updatePlayerOverlayInsets();
        sendSafeInsets();
    }

    private boolean isTelevision() {
        UiModeManager mode = (UiModeManager) getSystemService(Context.UI_MODE_SERVICE);
        return (mode != null && mode.getCurrentModeType() == Configuration.UI_MODE_TYPE_TELEVISION)
                || getPackageManager().hasSystemFeature(PackageManager.FEATURE_LEANBACK)
                || !getPackageManager().hasSystemFeature(PackageManager.FEATURE_TOUCHSCREEN)
                || remoteNavigationDetected;
    }

    private void updatePlayerOverlayInsets() {
        if (playerOverlay == null) return;
        FrameLayout.LayoutParams params = (FrameLayout.LayoutParams) playerOverlay.getLayoutParams();
        if (params == null) return;
        float density = getResources().getDisplayMetrics().density;
        int tvHorizontal = tvLayout && nativePlayerLayer != null ? Math.round(nativePlayerLayer.getWidth() * .05f) : 0;
        int tvVertical = tvLayout && nativePlayerLayer != null ? Math.round(nativePlayerLayer.getHeight() * .05f) : 0;
        params.setMargins(Math.max(tvHorizontal, Math.round(safeLeft*density)),
                Math.max(tvVertical, Math.round(safeTop*density)),
                Math.max(tvHorizontal, Math.round(safeRight*density)),
                Math.max(tvVertical, Math.round(safeBottom*density)));
        playerOverlay.setLayoutParams(params);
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
        if (Build.VERSION.SDK_INT >= 26) webView.setDefaultFocusHighlightEnabled(false);
        // A TV WebView may inherit text magnification or a legacy viewport configuration.
        // The HTML scales its own 16:9 stage, so browser zoom/overview must not scale it again.
        WebSettings settings = webView.getSettings();
        settings.setUseWideViewPort(true);
        settings.setLoadWithOverviewMode(false);
        settings.setTextZoom(100);
        settings.setSupportZoom(false);
        settings.setBuiltInZoomControls(false);
        if ((getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0) {
            WebView.setWebContentsDebuggingEnabled(true);
        }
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
        @JavascriptInterface public boolean isTelevisionDevice() { return isTelevision(); }
        @JavascriptInterface public void setTvLayout(boolean enabled) {
            runOnUiThread(() -> { tvLayout = enabled; updatePlayerOverlayInsets(); });
        }
        @JavascriptInterface public void openKeyboard() {
            runOnUiThread(() -> {
                if (webView == null) return;
                InputMethodManager imm = (InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE);
                if (imm != null) { imm.restartInput(webView); imm.showSoftInput(webView, InputMethodManager.SHOW_IMPLICIT); }
            });
        }
        @JavascriptInterface public void closeKeyboard() {
            runOnUiThread(() -> {
                if (webView == null) return;
                InputMethodManager imm = (InputMethodManager) getSystemService(Context.INPUT_METHOD_SERVICE);
                if (imm != null) imm.hideSoftInputFromWindow(webView.getWindowToken(), 0);
            });
        }
        @JavascriptInterface
        public void setPlayerContext(String json) {
            try {
                JSONObject context = new JSONObject(json);
                if (json.length() >= 100000) return;
                playerContext=json;
                runOnUiThread(() -> {
                    if (playerOverlay == null || nativeIndex < 0 || nativeIndex >= nativeItems.size()) return;
                    if (!nativeItems.get(nativeIndex).ref.equals(context.optString("channelId"))) return;
                    playerOverlay.evaluateJavascript("if(window.VitraPrimeUpdateContext)window.VitraPrimeUpdateContext(" + context.toString() + ")", null);
                });
            } catch (Exception ignored) {}
        }
        @JavascriptInterface
        public void play(String address, String title) {
            Uri uri = checkedNetworkUri(address);
            if (uri == null) {
                runOnUiThread(() -> notifyUser("Endereço de vídeo inválido: use HTTP ou HTTPS."));
                return;
            }
            runOnUiThread(() -> openNativePlayer(uri, title));
        }

        @JavascriptInterface
        public void playPlaylist(String json, int selected, String kind) {
            try {
                JSONArray data = new JSONArray(json);
                if (data.length() == 0 || data.length() > 10000 || selected < 0 || selected >= data.length()) return;
                ArrayList<NativeItem> items = new ArrayList<>();
                for (int i=0; i<data.length(); i++) {
                    JSONObject obj = data.getJSONObject(i);
                    Uri uri = checkedNetworkUri(obj.optString("url"));
                    if (uri == null) return;
                    items.add(new NativeItem(uri, obj.optString("title"), obj.optString("ref")));
                }
                runOnUiThread(() -> {
                    NativeItem first = items.get(selected);
                    openNativePlayer(first.uri, first.title);
                    nativeItems.clear(); nativeItems.addAll(items); nativeIndex=selected;
                    nativeKind = "series".equals(kind) ? "series" : "channel";
                    refreshPlayerOverlay();
                });
            } catch (Exception ignored) {
                runOnUiThread(() -> notifyUser("Não foi possível abrir a lista de reprodução."));
            }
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

    private ExoPlayer createPlayer() {
        DefaultHttpDataSource.Factory http = new DefaultHttpDataSource.Factory()
                .setConnectTimeoutMs(15000).setReadTimeoutMs(30000).setAllowCrossProtocolRedirects(true);
        return new ExoPlayer.Builder(this).setMediaSourceFactory(new DefaultMediaSourceFactory(this).setDataSourceFactory(http)).build();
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
            root.addView(miniLayer, position);
            miniPlayer = createPlayer();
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
        try { JSONObject context=new JSONObject(playerContext);context.put("title",title==null?"":title);playerContext=context.toString(); } catch (Exception ignored) {}
        nativePlayerLayer = new FrameLayout(this);
        nativePlayerLayer.setBackgroundColor(Color.BLACK);
        playerView = new PlayerView(this);
        playerView.setUseController(false);
        player = createPlayer();
        player.setHandleAudioBecomingNoisy(true);
        playerView.setPlayer(player);
        nativePlayerLayer.addView(playerView, new FrameLayout.LayoutParams(-1, -1));
        applyNativeRatio("fill");
        nativePlayerLayer.addOnLayoutChangeListener((view, l, t, r, b, ol, ot, oright, ob) -> {
            if (r-l!=oright-ol || b-t!=ob-ot) {
                if ("43".equals(nativeRatio)) applyNativeRatio("43");
                updatePlayerOverlayInsets();
            }
        });
        playerOverlay = new WebView(this);
        if (Build.VERSION.SDK_INT >= 26) playerOverlay.setDefaultFocusHighlightEnabled(false);
        playerOverlay.setBackgroundColor(Color.TRANSPARENT);
        playerOverlay.getSettings().setJavaScriptEnabled(true);
        playerOverlay.getSettings().setMediaPlaybackRequiresUserGesture(false);
        playerOverlay.getSettings().setAllowFileAccess(true);
        playerOverlay.getSettings().setAllowFileAccessFromFileURLs(false);
        playerOverlay.getSettings().setAllowUniversalAccessFromFileURLs(false);
        playerOverlay.addJavascriptInterface(new PrimePlaybackBridge(), "VitraPlayback");
        playerOverlay.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return !"file:///android_asset/primeon-player.html".equals(request.getUrl().toString());
            }
            @Override public void onPageFinished(WebView view, String url) { refreshPlayerOverlay(); }
        });
        FrameLayout.LayoutParams overlayParams = new FrameLayout.LayoutParams(-1,-1);
        float density = getResources().getDisplayMetrics().density;
        overlayParams.setMargins(Math.round(safeLeft*density),Math.round(safeTop*density),
                Math.round(safeRight*density),Math.round(safeBottom*density));
        nativePlayerLayer.addView(playerOverlay, overlayParams);
        playerOverlay.loadUrl("file:///android_asset/primeon-player.html");

        player.addListener(new Player.Listener() {
            @Override
            public void onPlayerError(PlaybackException error) {
                notifyUser("Não foi possível reproduzir. Verifique rede, formato ou codec do aparelho.");
            }
            @Override public void onPlaybackStateChanged(int state) {
                if (state == Player.STATE_ENDED && "series".equals(nativeKind)) changeNativeItem(1);
            }
        });
        root.addView(nativePlayerLayer, new FrameLayout.LayoutParams(-1, -1));
        setPlayerImmersive(true);
        webView.setVisibility(View.INVISIBLE);
        player.setMediaItem(MediaItem.fromUri(uri));
        player.prepare();
        player.play();
        main.removeCallbacks(snapshotTick); main.post(snapshotTick);
        playerOverlay.requestFocus();
    }

    private JSONObject playerData() {
        JSONObject data;
        try { data=new JSONObject(playerContext); } catch (Exception e) { data=new JSONObject(); }
        try {
            data.put("mode", "series".equals(nativeKind)?"series":"channel".equals(nativeKind)?"live":data.optString("mode","movie"));
            JSONArray items=new JSONArray();
            for (NativeItem item:nativeItems) { JSONObject obj=new JSONObject(); obj.put("title",item.title); items.put(obj); }
            data.put("items",items); data.put("index",Math.max(nativeIndex,0));
            if (nativeIndex>=0 && nativeIndex<nativeItems.size()) data.put("title",nativeItems.get(nativeIndex).title);
        } catch (Exception ignored) {}
        return data;
    }
    private void refreshPlayerOverlay() {
        if (playerOverlay!=null) playerOverlay.evaluateJavascript("if(window.VitraPrimeStart)window.VitraPrimeStart("+playerData().toString()+")", null);
    }
    private void changeNativeItem(int delta) { selectNativeItem(nativeIndex+delta); }
    private void selectNativeItem(int index) {
        if (player==null || index<0 || index>=nativeItems.size()) return;
        nativeIndex=index; NativeItem item=nativeItems.get(index);
        try { JSONObject c=new JSONObject(playerContext);c.put("title",item.title);c.put("program","");c.put("epg",new JSONArray());playerContext=c.toString(); } catch (Exception ignored) {}
        player.setMediaItem(MediaItem.fromUri(item.uri)); player.prepare(); player.play();
        refreshPlayerOverlay();
        if (webView!=null) webView.evaluateJavascript("if(window.vitraNativeItemChanged)window.vitraNativeItemChanged("
                +JSONObject.quote(nativeKind)+","+JSONObject.quote(item.ref)+");",null);
    }
    private double getSystemVolume() {
        AudioManager audio=(AudioManager)getSystemService(AUDIO_SERVICE);
        return audio==null?1:(double)audio.getStreamVolume(AudioManager.STREAM_MUSIC)/Math.max(1,audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC));
    }
    private String collectTracks(String type) {
        JSONArray result=new JSONArray(); if(player==null)return result.toString();
        int trackType="audio".equals(type)?C.TRACK_TYPE_AUDIO:"subtitles".equals(type)?C.TRACK_TYPE_TEXT:C.TRACK_TYPE_VIDEO;
        int groupIndex=0;
        for(Tracks.Group group:player.getCurrentTracks().getGroups()) {
            if(group.getType()==trackType) for(int i=0;i<group.length;i++) {
                if(!group.isTrackSupported(i))continue;
                Format f=group.getTrackFormat(i);String label=f.label;
                if(label==null||label.isEmpty()) label=trackType==C.TRACK_TYPE_VIDEO?(f.height>0?f.height+"p":"Vídeo"):(f.language==null?"Faixa":f.language);
                if(trackType==C.TRACK_TYPE_VIDEO&&f.bitrate>0)label+=" · "+f.bitrate/1000+" kb/s";
                try {JSONObject item=new JSONObject();item.put("id",groupIndex+":"+i);item.put("label",label);item.put("selected",group.isTrackSelected(i));result.put(item);}catch(Exception ignored){}
            }
            groupIndex++;
        }
        return result.toString();
    }
    private void applyNativeRatio(String value) {
        if (playerView == null || nativePlayerLayer == null) return;
        nativeRatio=value;
        FrameLayout.LayoutParams params=new FrameLayout.LayoutParams(-1,-1,Gravity.CENTER);
        if ("43".equals(value)) {
            int width=nativePlayerLayer.getWidth(), height=nativePlayerLayer.getHeight();
            if (width>0 && height>0) {
                params.width=Math.min(width, Math.round(height*4f/3f));
                params.height=Math.min(height, Math.round(params.width*3f/4f));
            }
        }
        playerView.setLayoutParams(params);
        playerView.setResizeMode("cover".equals(value)?androidx.media3.ui.AspectRatioFrameLayout.RESIZE_MODE_ZOOM:
                "fill".equals(value)?androidx.media3.ui.AspectRatioFrameLayout.RESIZE_MODE_FILL:
                androidx.media3.ui.AspectRatioFrameLayout.RESIZE_MODE_FIT);
    }

    private final class PrimePlaybackBridge {
        @JavascriptInterface public boolean isTvLayout(){return tvLayout;}
        @JavascriptInterface public String snapshot(){return playerSnapshot;}
        @JavascriptInterface public void close(){runOnUiThread(()->closeNativePlayer());}
        @JavascriptInterface public void play(){runOnUiThread(()->{if(player!=null)player.play();});}
        @JavascriptInterface public void pause(){runOnUiThread(()->{if(player!=null)player.pause();});}
        @JavascriptInterface public void seek(double seconds){if(Double.isNaN(seconds)||Double.isInfinite(seconds))return;runOnUiThread(()->{if(player!=null)player.seekTo((long)(Math.max(0,seconds)*1000));});}
        @JavascriptInterface public void speed(double speed){if(speed<.25||speed>3)return;runOnUiThread(()->{if(player!=null)player.setPlaybackSpeed((float)speed);});}
        @JavascriptInterface public void selectItem(int index){runOnUiThread(()->selectNativeItem(index));}
        @JavascriptInterface public void ratio(String value){runOnUiThread(()->applyNativeRatio(value));}
        @JavascriptInterface public double getVolume(){return getSystemVolume();}
        @JavascriptInterface public void setVolume(double value){AudioManager a=(AudioManager)getSystemService(AUDIO_SERVICE);if(a!=null)a.setStreamVolume(AudioManager.STREAM_MUSIC,(int)(Math.max(0,Math.min(1,value))*a.getStreamMaxVolume(AudioManager.STREAM_MUSIC)),0);}
        @JavascriptInterface public double getBrightness(){float v=getWindow().getAttributes().screenBrightness;return v<0?0.7:v;}
        @JavascriptInterface public void setBrightness(double value){runOnUiThread(()->{WindowManager.LayoutParams p=getWindow().getAttributes();p.screenBrightness=(float)Math.max(.01,Math.min(1,value));getWindow().setAttributes(p);});}
        @JavascriptInterface public String tracks(String type){try{FutureTask<String> task=new FutureTask<>(()->collectTracks(type));runOnUiThread(task);return task.get(2,TimeUnit.SECONDS);}catch(Exception e){return "[]";}}
        @JavascriptInterface public void selectTrack(String type,String id){runOnUiThread(()->{
            if(player==null)return;int t="audio".equals(type)?C.TRACK_TYPE_AUDIO:"subtitles".equals(type)?C.TRACK_TYPE_TEXT:C.TRACK_TYPE_VIDEO;
            TrackSelectionParameters.Builder b=player.getTrackSelectionParameters().buildUpon().clearOverridesOfType(t).setTrackTypeDisabled(t,"off".equals(id));
            if(!"off".equals(id)&&!"auto".equals(id)){try{String[] parts=id.split(":");int g=Integer.parseInt(parts[0]),i=Integer.parseInt(parts[1]);Tracks.Group group=player.getCurrentTracks().getGroups().get(g);if(group.getType()!=t||!group.isTrackSupported(i))return;b.setOverrideForType(new TrackSelectionOverride(group.getMediaTrackGroup(),i));}catch(Exception e){return;}}
            player.setTrackSelectionParameters(b.build());
        });}
    }

    private void closeNativePlayer() {
        boolean wasOpen = nativePlayerLayer != null;
        nativeItems.clear(); nativeIndex=-1; nativeKind="";
        playerSnapshot="{\"paused\":true,\"current\":0,\"duration\":0,\"videoHeight\":0}";
        main.removeCallbacks(snapshotTick);
        if (playerOverlay != null) { playerOverlay.stopLoading(); playerOverlay.removeJavascriptInterface("VitraPlayback"); if(nativePlayerLayer!=null)nativePlayerLayer.removeView(playerOverlay); playerOverlay.destroy(); playerOverlay=null; }
        playerView=null; nativeRatio="contain";
        if (player != null) {
            player.release();
            player = null;
        }
        if (nativePlayerLayer != null) {
            root.removeView(nativePlayerLayer);
            nativePlayerLayer = null;
        }
        if (wasOpen) setPlayerImmersive(false);
        if (webView != null) {
            webView.setVisibility(View.VISIBLE);
            webView.requestFocus();
            if (wasOpen) webView.evaluateJavascript("if(window.vitraRestorePlayerFocus)window.vitraRestorePlayerFocus();", null);
        }
        resumeMiniIfVisible();
    }

    private void notifyUser(String message) {
        Toast.makeText(this, message, Toast.LENGTH_LONG).show();
    }

    @Override
    public boolean dispatchKeyEvent(KeyEvent event) {
        int key = event.getKeyCode();
        // Some Android projectors report a phone UI despite using a remote.
        if (!remoteNavigationDetected && event.getAction() == KeyEvent.ACTION_DOWN
                && (key == KeyEvent.KEYCODE_DPAD_UP || key == KeyEvent.KEYCODE_DPAD_DOWN
                || key == KeyEvent.KEYCODE_DPAD_LEFT || key == KeyEvent.KEYCODE_DPAD_RIGHT
                || key == KeyEvent.KEYCODE_DPAD_CENTER)) {
            remoteNavigationDetected = true;
            if (webView != null) webView.evaluateJavascript("if(window.vitraRemoteDetected)window.vitraRemoteDetected();", null);
        }
        // WebView versions differ in whether TV remotes map the center button to Enter.
        if (customView == null && nativePlayerLayer == null && tvLayout && webView != null
                && event.getKeyCode() == KeyEvent.KEYCODE_DPAD_CENTER) {
            if (event.getAction() == KeyEvent.ACTION_DOWN || event.getAction() == KeyEvent.ACTION_UP) {
                boolean down = event.getAction() == KeyEvent.ACTION_DOWN;
                webView.evaluateJavascript("if(window.vitraRemoteEnter)window.vitraRemoteEnter("
                        + down + "," + (event.getRepeatCount() > 0) + ")", null);
            }
            return true;
        }
        if (customView == null && event.getKeyCode() == KeyEvent.KEYCODE_DPAD_CENTER) {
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
        else if (nativePlayerLayer != null && playerOverlay != null) playerOverlay.evaluateJavascript("if(window.VitraPrimeBack)window.VitraPrimeBack();", null);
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
