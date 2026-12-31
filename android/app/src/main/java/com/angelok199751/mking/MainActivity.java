package com.angelok199751.mking;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

public class MainActivity extends Activity {
    private static final int MATCH = ViewGroup.LayoutParams.MATCH_PARENT;
    private static final int BG_COLOR = Color.parseColor("#1B2A22");

    private FrameLayout root;
    private WebView webView;
    private View customView;
    private WebChromeClient.CustomViewCallback customViewCallback;
    private volatile boolean gameFullscreen = false;

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        requestWindowFeature(Window.FEATURE_NO_TITLE);
        getWindow().setStatusBarColor(BG_COLOR);
        getWindow().setNavigationBarColor(BG_COLOR);

        root = new FrameLayout(this);
        root.setBackgroundColor(BG_COLOR);

        webView = new WebView(this);
        webView.setBackgroundColor(BG_COLOR);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(true);
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);
        settings.setBuiltInZoomControls(false);
        settings.setDisplayZoomControls(false);
        settings.setSupportZoom(false);
        settings.setMediaPlaybackRequiresUserGesture(false);

        webView.addJavascriptInterface(new AndroidHost(), "AndroidHost");
        webView.setWebViewClient(new WebViewClient());
        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onShowCustomView(View view, CustomViewCallback callback) {
                if (customView != null) {
                    callback.onCustomViewHidden();
                    return;
                }
                customView = view;
                customViewCallback = callback;
                webView.setVisibility(View.GONE);
                root.addView(view, new FrameLayout.LayoutParams(MATCH, MATCH));
                applySystemBars(true);
            }

            @Override
            public void onHideCustomView() {
                exitCustomView();
            }
        });

        root.addView(webView, new FrameLayout.LayoutParams(MATCH, MATCH));
        setContentView(root);
        webView.loadUrl("file:///android_asset/index.html");
    }

    /** Мост для кнопки «Экран» на странице игры. */
    private class AndroidHost {
        @JavascriptInterface
        public boolean isFullscreen() {
            return gameFullscreen;
        }

        @JavascriptInterface
        public void setFullscreen(final boolean enabled) {
            // Сразу обновляем состояние, чтобы последующий вызов isFullscreen() из JS был актуальным.
            gameFullscreen = enabled;
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    if (gameFullscreen == enabled) {
                        applySystemBars(enabled || customView != null);
                    }
                }
            });
        }
    }

    private void exitCustomView() {
        if (customView == null) return;
        root.removeView(customView);
        customView = null;
        if (customViewCallback != null) {
            customViewCallback.onCustomViewHidden();
            customViewCallback = null;
        }
        webView.setVisibility(View.VISIBLE);
        applySystemBars(gameFullscreen);
    }

    private void applySystemBars(boolean immersive) {
        Window window = getWindow();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            WindowInsetsController controller = window.getInsetsController();
            if (immersive) {
                window.setDecorFitsSystemWindows(false);
                if (controller != null) {
                    controller.hide(WindowInsets.Type.systemBars());
                    controller.setSystemBarsBehavior(
                        WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                }
            } else {
                window.setDecorFitsSystemWindows(true);
                if (controller != null) {
                    controller.show(WindowInsets.Type.systemBars());
                }
            }
        } else {
            View decor = window.getDecorView();
            if (immersive) {
                decor.setSystemUiVisibility(
                    View.SYSTEM_UI_FLAG_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                    | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                    | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
            } else {
                decor.setSystemUiVisibility(View.SYSTEM_UI_FLAG_VISIBLE);
            }
        }
    }

    @Override
    public void onBackPressed() {
        if (customView != null) {
            exitCustomView();
            return;
        }
        if (gameFullscreen) {
            gameFullscreen = false;
            applySystemBars(false);
            if (webView != null) {
                webView.evaluateJavascript(
                    "if (typeof updateFullscreenButton === 'function') updateFullscreenButton();",
                    null);
            }
            return;
        }
        if (webView != null) {
            // Сначала закрываем открытые окна игры (подсмотр, победа, темы), иначе выходим.
            webView.evaluateJavascript(
                "(function(){var ids=['peek-modal','win-modal','theme-panel'];"
                    + "for(var i=0;i<ids.length;i++){var el=document.getElementById(ids[i]);"
                    + "if(el&&!el.classList.contains('hidden')){"
                    + "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));"
                    + "return 'handled';}}return 'exit';})()",
                new ValueCallback<String>() {
                    @Override
                    public void onReceiveValue(String value) {
                        if (!"\"handled\"".equals(value)) finish();
                    }
                });
            return;
        }
        super.onBackPressed();
    }

    @Override
    protected void onDestroy() {
        exitCustomView();
        if (webView != null) {
            webView.loadUrl("about:blank");
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}
