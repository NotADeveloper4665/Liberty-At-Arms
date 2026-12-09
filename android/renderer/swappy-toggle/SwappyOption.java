package com.libertyrecomp;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.system.ErrnoException;
import android.system.Os;
import android.util.Log;
import android.widget.LinearLayout;
import android.widget.Switch;
import android.widget.Toast;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;

final class SwappyOption {
    private static final String KEY = "REX_ANDROID_SWAPPY_30";
    private static final String EXTRA = "com.libertyrecomp.swappy_30";
    private static final String TAG = "LibertyRecomp";

    private static SharedPreferences settings(Context context) {
        return context.getSharedPreferences("renderer-options", Context.MODE_PRIVATE);
    }

    // Mirrors the environment file's last-assignment-wins behavior.
    static boolean manualValue(Reader input) throws IOException {
        BufferedReader lines = new BufferedReader(input);
        boolean enabled = false;
        for (String line; (line = lines.readLine()) != null;) {
            line = line.replace("\uFEFF", "").trim();
            int equal = line.indexOf('=');
            if (equal > 0 && !line.startsWith("#") && KEY.equals(line.substring(0, equal).trim())) {
                enabled = "1".equals(line.substring(equal + 1).trim());
            }
        }
        return enabled;
    }

    static void add(Activity launcher, LinearLayout parent) {
        SharedPreferences settings = settings(launcher);
        boolean enabled = false;
        if (settings.contains(KEY)) {
            enabled = settings.getBoolean(KEY, false);
        } else {
            File root = launcher.getExternalFilesDir(null);
            File env = new File(root != null ? root : launcher.getFilesDir(), "env.txt");
            if (env.isFile()) {
                try (Reader reader = new InputStreamReader(new FileInputStream(env), StandardCharsets.UTF_8)) {
                    enabled = manualValue(reader);
                } catch (IOException error) {
                    Log.w(TAG, "Could not read legacy Swappy option", error);
                }
            }
        }

        Switch toggle = new Switch(launcher);
        toggle.setText("Swappy frame pacing (30 FPS)");
        toggle.setTextOn("On");
        toggle.setTextOff("Off");
        toggle.setChecked(enabled);
        toggle.setMinimumHeight(Math.round(48 * launcher.getResources().getDisplayMetrics().density));
        parent.addView(toggle, new LinearLayout.LayoutParams(-1, -2));
        toggle.setOnCheckedChangeListener(new android.widget.CompoundButton.OnCheckedChangeListener() {
            private boolean reverting;
            @Override public void onCheckedChanged(android.widget.CompoundButton button, boolean checked) {
                if (reverting) return;
                // Explicit Off also overrides a legacy env.txt opt-in, without rewriting that file.
                if (!settings.edit().putBoolean(KEY, checked).commit()) {
                    reverting = true;
                    button.setChecked(!checked);
                    reverting = false;
                    Toast.makeText(launcher, "Could not save Swappy setting", Toast.LENGTH_SHORT).show();
                    return;
                }
                Toast.makeText(launcher, checked ? "Swappy on for the next launch. Use a 30 FPS cap."
                        : "Swappy off for the next launch.", Toast.LENGTH_SHORT).show();
            }
        });
    }

    static void prepareLaunch(Activity launcher, Intent intent) {
        SharedPreferences settings = settings(launcher);
        if (settings.contains(KEY)) intent.putExtra(EXTRA, settings.getBoolean(KEY, false));
    }

    static void apply(Activity game) {
        Intent intent = game.getIntent();
        if (intent == null || !intent.hasExtra(EXTRA)) return;
        try {
            Os.setenv(KEY, intent.getBooleanExtra(EXTRA, false) ? "1" : "0", true);
        } catch (ErrnoException failure) {
            Log.w(TAG, "Could not apply Swappy setting", failure);
        }
    }
}
