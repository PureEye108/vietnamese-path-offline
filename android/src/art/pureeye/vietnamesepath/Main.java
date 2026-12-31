package art.pureeye.vietnamesepath;

import android.Manifest;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.view.WindowManager;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ServiceWorkerClient;
import android.webkit.ServiceWorkerController;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import java.io.ByteArrayInputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.HashMap;
import java.util.Map;

/**
 * Vietnamese Path as an app. It shows https://vietnamese.pureeye.art, so it always has the newest lessons.
 * The page, the texts and the voices of the first level lie inside the app (folder assets): they are used when there is no internet,
 * and the voices are never downloaded a second time. More levels: the page "Learn without internet" gets them from GitHub.
 */
public class Main extends Activity {
    static final String HOST = "vietnamese.pureeye.art", PACKS = "pureeye108.github.io", HOME = "https://" + HOST + "/#/home";
    static final int MIC = 1, SAVE = 2;
    WebView web;
    FrameLayout box;
    View film;
    WebChromeClient.CustomViewCallback filmEnd;
    PermissionRequest asked;
    String text = "";
    ConnectivityManager.NetworkCallback watch;
    static boolean fresh; // start on the first page again, not on the page that broke
    volatile boolean broken; // the phone says "connected", but the site does not answer: then the page comes from inside the app

    @Override
    public void onCreate(Bundle saved) {
        super.onCreate(saved);
        box = new FrameLayout(this);
        box.setBackgroundColor(Color.WHITE);
        web = new WebView(this);
        box.addView(web, new FrameLayout.LayoutParams(-1, -1));
        setContentView(box);
        // the page keeps clear of the clock, the camera hole, the buttons and the keyboard
        box.setOnApplyWindowInsetsListener((v, w) -> {
            if (film != null) {
                v.setPadding(0, 0, 0, 0);
            } else if (Build.VERSION.SDK_INT >= 30) {
                Insets i = w.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(i.left, i.top, i.right, i.bottom);
            } else {
                v.setPadding(w.getSystemWindowInsetLeft(), w.getSystemWindowInsetTop(), w.getSystemWindowInsetRight(), w.getSystemWindowInsetBottom());
            }
            return Build.VERSION.SDK_INT >= 30 ? WindowInsets.CONSUMED : w.consumeSystemWindowInsets();
        });
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportMultipleWindows(false);
        s.setUserAgentString(s.getUserAgentString() + " VNPathApp/1");
        web.setBackgroundColor(Color.rgb(232, 241, 237));
        web.addJavascriptInterface(new Bridge(), "VPApp");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                return own(r);
            }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (r.isForMainFrame() && HOST.equals(r.getUrl().getHost()) && !broken) {
                    broken = true;
                    v.post(() -> v.loadUrl(HOME));
                }
            }

            @Override
            public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
                fresh = true;
                recreate(); // the phone took the memory away or the page broke: open it again instead of closing the app
                return true;
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                // only the course itself opens here; every other address, also a tap that leaves the YouTube player, opens in its own app
                if (HOST.equals(u.getHost()) && !String.valueOf(u.getPath()).startsWith("/api/")) {
                    return false;
                }
                if (r.isForMainFrame()) {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, u));
                    } catch (Exception e) {
                        // no app for this address
                    }
                }
                return r.isForMainFrame(); // the player of YouTube inside the page may load
            }
        });
        // the page's own helper for learning without internet asks for files too
        ServiceWorkerController.getInstance().setServiceWorkerClient(new ServiceWorkerClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebResourceRequest r) {
                return own(r);
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(PermissionRequest p) {
                runOnUiThread(() -> microphone(p));
            }

            @Override
            public void onShowCustomView(View v, CustomViewCallback c) {
                film = v;
                filmEnd = c;
                box.addView(v, new FrameLayout.LayoutParams(-1, -1));
                web.setVisibility(View.GONE);
                getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
                box.requestApplyInsets();
            }

            @Override
            public void onHideCustomView() {
                endFilm();
            }
        });
        ConnectivityManager m = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
        if (m != null) {
            m.registerDefaultNetworkCallback(watch = new ConnectivityManager.NetworkCallback() {
                @Override
                public void onCapabilitiesChanged(Network n, NetworkCapabilities c) {
                    if (c.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)) {
                        broken = false; // real internet again
                    }
                }
            });
        }
        // a reminder file or another download goes to the browser
        web.setDownloadListener((url, agent, disposition, type, length) -> {
            if (url.startsWith("https://")) {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
            }
        });
        if (fresh || saved == null || web.restoreState(saved) == null) {
            fresh = false;
            web.loadUrl(HOME);
        }
    }

    // ---------- files inside the app ----------
    boolean online() {
        if (broken) {
            return false;
        }
        ConnectivityManager m = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
        NetworkCapabilities c = m == null || m.getActiveNetwork() == null ? null : m.getNetworkCapabilities(m.getActiveNetwork());
        return c != null && c.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET);
    }

    /** Voices of the first level: always from the app. The page itself: from the app only when there is no internet. Everything else: null, the normal way. */
    WebResourceResponse own(WebResourceRequest r) {
        Uri u = r.getUrl();
        String p = u.getPath(), h = u.getHost();
        if (p == null || p.contains("..") || !"GET".equals(r.getMethod())) {
            return null;
        }
        if (PACKS.equals(h)) {
            String name = p.substring(p.lastIndexOf('/') + 1);
            return name.endsWith(".bin") || !online() ? asset("packs/" + name) : null;
        }
        if (!HOST.equals(h) || p.startsWith("/api/") || p.startsWith("/off/") || online()) {
            return null;
        }
        WebResourceResponse a = asset("site" + (p.equals("/") ? "/index.html" : p));
        return a != null ? a : new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", new HashMap<>(), new ByteArrayInputStream(new byte[0]));
    }

    WebResourceResponse asset(String path) {
        try {
            InputStream in = getAssets().open(path);
            String ext = path.substring(path.lastIndexOf('.') + 1), mime = TYPES.containsKey(ext) ? TYPES.get(ext) : "application/octet-stream";
            boolean words = mime.startsWith("text/") || mime.contains("json") || mime.contains("svg");
            Map<String, String> head = new HashMap<>();
            head.put("access-control-allow-origin", "*");
            head.put("cache-control", "no-store");
            return new WebResourceResponse(mime, words ? "utf-8" : null, 200, "OK", head, in);
        } catch (Exception e) {
            return null;
        }
    }

    static final Map<String, String> TYPES = new HashMap<>();

    static {
        String[] t = {"html", "text/html", "css", "text/css", "js", "text/javascript", "json", "application/json", "webmanifest", "application/manifest+json", "webp", "image/webp", "png", "image/png", "jpg", "image/jpeg", "svg", "image/svg+xml", "woff2", "font/woff2", "mp3", "audio/mpeg"};
        for (int i = 0; i < t.length; i += 2) {
            TYPES.put(t[i], t[i + 1]);
        }
    }

    // ---------- microphone ----------
    void microphone(PermissionRequest p) {
        boolean voice = false;
        for (String x : p.getResources()) {
            voice |= PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(x);
        }
        if (!voice || !HOST.equals(p.getOrigin().getHost())) {
            p.deny();
        } else if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            p.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
        } else {
            asked = p;
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, MIC);
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] names, int[] answers) {
        if (code == MIC && asked != null) {
            if (answers.length > 0 && answers[0] == PackageManager.PERMISSION_GRANTED) {
                asked.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
            } else {
                asked.deny();
            }
            asked = null;
        }
    }

    // ---------- own texts as a file ----------
    class Bridge {
        /** The page gives a text that the learner wrote; the phone asks where to put it. */
        @JavascriptInterface
        public void save(String name, String words) {
            text = words;
            Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("text/plain").putExtra(Intent.EXTRA_TITLE, name.replaceAll("[^\\w.-]", "_"));
            runOnUiThread(() -> {
                try {
                    startActivityForResult(i, SAVE);
                } catch (Exception e) {
                    startActivity(Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, words), null));
                }
            });
        }
    }

    @Override
    protected void onActivityResult(int code, int result, Intent d) {
        super.onActivityResult(code, result, d);
        if (code == SAVE && result == RESULT_OK && d != null && d.getData() != null) {
            try (OutputStream o = getContentResolver().openOutputStream(d.getData())) {
                o.write(text.getBytes("UTF-8"));
            } catch (Exception e) {
                // the place chosen does not accept files
            }
        }
    }

    void endFilm() {
        if (film == null) {
            return;
        }
        box.removeView(film);
        film = null;
        web.setVisibility(View.VISIBLE);
        filmEnd.onCustomViewHidden();
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
        box.requestApplyInsets();
    }

    // ---------- the phone's own buttons ----------
    @Override
    public void onBackPressed() {
        String u = web.getUrl();
        if (film != null) {
            endFilm();
        } else if (web.canGoBack() && u != null && !u.endsWith("#/home")) {
            web.goBack();
        } else {
            moveTaskToBack(true);
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    protected void onPause() {
        super.onPause();
        web.onPause();
        CookieManager.getInstance().flush();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }

    @Override
    protected void onDestroy() {
        if (watch != null) {
            ((ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE)).unregisterNetworkCallback(watch);
        }
        ((ViewGroup) web.getParent()).removeView(web);
        web.destroy();
        super.onDestroy();
    }
}
