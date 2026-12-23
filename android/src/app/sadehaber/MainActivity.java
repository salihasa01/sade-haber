package app.sadehaber;

import android.app.Activity;
import android.app.UiModeManager;
import android.content.res.Configuration;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import java.io.ByteArrayInputStream;

/** Siteyi gösterir; haberin aslını JavaScript kapalı ve reklam sunucuları engelli ikinci bir pencerede açar. */
public class MainActivity extends Activity {
    private static final String[] REKLAM = {
        "doubleclick.net", "googlesyndication.com", "googletagservices.com", "googletagmanager.com", "google-analytics.com",
        "googleadservices.com", "adservice.google.com", "taboola.com", "outbrain.com", "criteo.com", "criteo.net", "adnxs.com",
        "amazon-adsystem.com", "rubiconproject.com", "pubmatic.com", "openx.net", "smartadserver.com", "teads.tv", "admatic.com.tr",
        "adform.net", "gemius.pl", "scorecardresearch.com", "facebook.net", "hotjar.com", "chartbeat.com", "mgid.com",
        "seedtag.com", "onesignal.com", "virgul.com", "yandex.ru", "adhood.com", "reklamstore.com", "medianova.tv"
    };
    private WebView ana, haber;
    private boolean tv;

    @Override protected void onCreate(Bundle durum) {
        super.onCreate(durum);
        UiModeManager m = (UiModeManager) getSystemService(UI_MODE_SERVICE);
        tv = m != null && m.getCurrentModeType() == Configuration.UI_MODE_TYPE_TELEVISION;
        final String site = getString(R.string.site);
        final Uri siteUri = Uri.parse(site);

        ana = new WebView(this);
        WebSettings a = ana.getSettings();
        a.setJavaScriptEnabled(true);
        a.setDomStorageEnabled(true);
        a.setUserAgentString(a.getUserAgentString() + " SadeHaberApp");
        ortak(a);
        ana.setBackgroundColor(Color.rgb(16, 23, 29));
        ana.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if (siteUri.getHost().equals(u.getHost())) return false;
                haberAc(u);
                return true;
            }
        });

        haber = new WebView(this);
        ortak(haber.getSettings());
        haber.getSettings().setJavaScriptEnabled(false);
        haber.setVisibility(View.GONE);
        haber.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return !"https".equals(r.getUrl().getScheme());
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                String h = r.getUrl().getHost();
                if (h != null) for (String e : REKLAM) if (h.equals(e) || h.endsWith("." + e))
                    return new WebResourceResponse("text/plain", "utf-8", new ByteArrayInputStream(new byte[0]));
                return null;
            }
        });

        FrameLayout f = new FrameLayout(this);
        int dolu = ViewGroup.LayoutParams.MATCH_PARENT;
        f.addView(ana, new FrameLayout.LayoutParams(dolu, dolu));
        f.addView(haber, new FrameLayout.LayoutParams(dolu, dolu));
        setContentView(f);
        ana.loadUrl(site + (tv ? "?tv=1" : ""));
        ana.requestFocus();
    }

    private static void ortak(WebSettings s) {
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
    }

    private void haberAc(Uri u) {
        if (!"https".equals(u.getScheme())) return;
        haber.loadUrl(u.toString());
        haber.setVisibility(View.VISIBLE);
        haber.requestFocus();
    }

    private void haberKapat() {
        haber.stopLoading();
        haber.setVisibility(View.GONE);
        haber.loadUrl("about:blank");
        ana.requestFocus();
    }

    /** Televizyonda haber açıkken yukarı/aşağı tuşları sayfayı kaydırır. */
    @Override public boolean dispatchKeyEvent(KeyEvent e) {
        if (tv && haber.getVisibility() == View.VISIBLE) {
            int k = e.getKeyCode();
            if (k == KeyEvent.KEYCODE_DPAD_DOWN || k == KeyEvent.KEYCODE_DPAD_UP) {
                if (e.getAction() == KeyEvent.ACTION_DOWN) {
                    int adim = haber.getHeight() / 3;
                    boolean asagi = k == KeyEvent.KEYCODE_DPAD_DOWN;
                    if (haber.canScrollVertically(asagi ? 1 : -1))
                        haber.scrollTo(haber.getScrollX(), Math.max(0, haber.getScrollY() + (asagi ? adim : -adim)));
                }
                return true;
            }
        }
        return super.dispatchKeyEvent(e);
    }

    @Override public void onBackPressed() {
        if (haber.getVisibility() == View.VISIBLE) { haberKapat(); return; }
        ana.evaluateJavascript("!!(window.geriTusu&&window.geriTusu())", sonuc -> { if (!"true".equals(sonuc)) finish(); });
    }

    @Override protected void onPause() { super.onPause(); ana.onPause(); haber.onPause(); }
    @Override protected void onResume() { super.onResume(); ana.onResume(); haber.onResume(); }
    @Override protected void onDestroy() { ana.destroy(); haber.destroy(); super.onDestroy(); }
}
