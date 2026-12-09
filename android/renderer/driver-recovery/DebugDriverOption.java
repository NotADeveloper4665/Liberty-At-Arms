package com.libertyrecomp;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.system.ErrnoException;
import android.system.Os;
import android.util.Log;
import android.view.Gravity;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.Switch;
import android.widget.TextView;
import android.widget.Toast;

final class DebugDriverOption {
    private static final String KEY = "debug_driver";
    private static final String EXTRA = "com.libertyrecomp.debug_driver";

    private static SharedPreferences prefs(Context launcher) {
        return launcher.getSharedPreferences("renderer-options", Context.MODE_PRIVATE);
    }

    static void add(Activity launcher, LinearLayout parent) {
        SharedPreferences prefs = prefs(launcher);
        Switch toggle = new Switch(launcher);
        toggle.setText("Debug driver");
        toggle.setChecked(prefs.getBoolean(KEY, false));
        toggle.setMinimumHeight(dp(launcher, 48));
        parent.addView(toggle, new LinearLayout.LayoutParams(-1, -2));
        toggle.setOnCheckedChangeListener(new android.widget.CompoundButton.OnCheckedChangeListener() {
            private boolean reverting;
            @Override public void onCheckedChanged(android.widget.CompoundButton button, boolean checked) {
                if (reverting) return;
                if (!prefs.edit().putBoolean(KEY, checked).commit()) {
                    reverting = true;
                    button.setChecked(!checked);
                    reverting = false;
                    Toast.makeText(launcher, "Could not save Debug driver", Toast.LENGTH_SHORT).show();
                    return;
                }
                Toast.makeText(launcher, "Debug driver " + (checked ? "on" : "off")
                        + " for the next launch", Toast.LENGTH_SHORT).show();
            }
        });
    }

    static void prepareLaunch(Context launcher, Intent intent) {
        intent.putExtra(EXTRA, prefs(launcher).getBoolean(KEY, false));
    }

    static void apply(Activity game) {
        try {
            Intent intent = game.getIntent();
            Os.setenv("REX_ANDROID_DEBUG_DRIVER",
                    intent != null && intent.getBooleanExtra(EXTRA, false) ? "1" : "0", true);
        } catch (ErrnoException error) {
            Log.w("LibertyDriver", "Could not apply Debug driver", error);
        }
    }

    static void show(Activity game, String active) {
        game.runOnUiThread(() -> {
            // Keep status I/O off the native renderer thread.
            DriverRecovery.presented(game, active);
            Intent intent = game.getIntent();
            if (intent == null || !intent.getBooleanExtra(EXTRA, false)) return;
            if (game.isFinishing() || game.isDestroyed()) return;
            TextView label = new TextView(game);
            label.setText(active);
            label.setTextSize(12);
            label.setTextColor(Color.WHITE);
            label.setBackgroundColor(0xD9000000);
            label.setGravity(Gravity.CENTER);
            label.setPadding(dp(game, 8), dp(game, 4), dp(game, 8), dp(game, 4));
            label.setFocusable(false);
            label.setClickable(false);
            FrameLayout.LayoutParams params = new FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT,
                    Gravity.TOP | Gravity.CENTER_HORIZONTAL);
            params.topMargin = dp(game, 8);
            game.addContentView(label, params);
        });
    }

    private static int dp(Context context, int amount) {
        return Math.round(amount * context.getResources().getDisplayMetrics().density);
    }
}
