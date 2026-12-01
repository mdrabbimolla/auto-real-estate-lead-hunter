package com.autoleadhunter.app;

import android.app.Activity;
import android.app.AlertDialog;
import android.os.Bundle;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.view.View;
import android.webkit.WebChromeClient;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebResourceRequest;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import android.text.InputType;
import android.net.Uri;

public class MainActivity extends Activity {
    private WebView web;
    private SharedPreferences prefs;
    private static final String KEY_URL = "backend_url";

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("lead_hunter", MODE_PRIVATE);
        String saved = prefs.getString(KEY_URL, "");
        if (saved.isEmpty()) showSetup(); else openApp(saved);
    }

    private void showSetup() {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setPadding(48, 72, 48, 48);
        layout.setBackgroundColor(Color.rgb(246,248,251));
        TextView title = new TextView(this);
        title.setText("Auto Real Estate Lead Hunter");
        title.setTextSize(24);
        title.setTextColor(Color.rgb(16,36,58));
        layout.addView(title);
        TextView info = new TextView(this);
        info.setText("অ্যাপ চালাতে তোমার নিরাপদ HTTPS সার্ভার ঠিকানা প্রয়োজন। সার্ভার তৈরি হলে এখানে URL বসিয়ে Connect চাপবে।");
        info.setTextSize(16);
        info.setPadding(0,24,0,24);
        layout.addView(info);
        EditText input = new EditText(this);
        input.setSingleLine(true);
        input.setHint("https://your-app.example.com");
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        input.setText(prefs.getString(KEY_URL, ""));
        layout.addView(input);
        Button connect = new Button(this);
        connect.setText("Connect");
        layout.addView(connect);
        TextView note = new TextView(this);
        note.setText("শুধু নিজের বিশ্বাসযোগ্য HTTPS সার্ভার ব্যবহার করবে। Password বা Token এখানে লিখবে না।");
        note.setPadding(0,24,0,0);
        layout.addView(note);
        setContentView(layout);
        connect.setOnClickListener(v -> {
            String url = input.getText().toString().trim();
            Uri parsed = Uri.parse(url);
            if (!"https".equalsIgnoreCase(parsed.getScheme()) || parsed.getHost() == null || parsed.getUserInfo() != null) {
                Toast.makeText(this, "সঠিক HTTPS URL দাও", Toast.LENGTH_LONG).show();
                return;
            }
            prefs.edit().putString(KEY_URL, url.replaceAll("/+$", "")).apply();
            openApp(prefs.getString(KEY_URL, ""));
        });
    }

    private void openApp(String url) {
        web = new WebView(this);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowContentAccess(false);
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                Uri base = Uri.parse(url);\n                if ("https".equalsIgnoreCase(uri.getScheme()) && uri.getHost() != null && uri.getHost().equalsIgnoreCase(base.getHost()) && uri.getPort() == base.getPort()) return false;
                return true;
            }
        });
        setContentView(web);
        web.loadUrl(url);
    }

    @Override public void onBackPressed() {
        if (web != null && web.canGoBack()) web.goBack();
        else new AlertDialog.Builder(this).setMessage("সার্ভার ঠিকানা পরিবর্তন করবে?")
            .setPositiveButton("Change URL", (d,w) -> { prefs.edit().remove(KEY_URL).apply(); showSetup(); })
            .setNegativeButton("Exit", (d,w) -> super.onBackPressed()).show();
    }
}
