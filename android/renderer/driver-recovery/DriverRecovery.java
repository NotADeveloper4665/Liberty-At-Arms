package com.libertyrecomp;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.util.Log;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.UUID;
import org.json.JSONException;
import org.json.JSONObject;

final class DriverRecovery {
    private static final String TAG = "LibertyDriver";
    private static final String ROW = "liberty-driver-recovery";
    private static final String CUSTOM_CHOICE = "com.libertyrecomp.custom_vulkan_choice";
    private static final String TOKEN = "com.libertyrecomp.custom_vulkan_attempt";
    private static final String PENDING = "pending";
    private static final String FAILED = "failed";
    private static final String INITIALIZED = "initialized";
    private static final String PRESENTED = "presented";

    private static SharedPreferences prefs(Context context) {
        return context.getSharedPreferences("renderer-options", Context.MODE_PRIVATE);
    }

    private static File root(Context context) {
        return new File(context.getFilesDir(), "driver-attempt");
    }

    private static boolean validToken(String value) {
        return value != null && value.matches("[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}");
    }

    private static void write(Context c, String token, String mode, String phase, String detail) {
        if (!validToken(token)) return;
        File dir = root(c);
        try {
            Files.createDirectories(dir.toPath());
            File temp = File.createTempFile("attempt-", ".tmp", dir);
            try {
                JSONObject json = new JSONObject()
                    .put("mode", mode)
                    .put("phase", phase)
                    .put("detail", detail == null ? "" : detail.substring(0, Math.min(detail.length(), 600)));
                Files.write(temp.toPath(), json.toString().getBytes(StandardCharsets.UTF_8));
                Files.move(temp.toPath(), new File(dir, token).toPath(),
                           StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            } finally {
                Files.deleteIfExists(temp.toPath());
            }
        } catch (IOException | JSONException error) {
            Log.w(TAG, "Could not update custom driver launch state", error);
        }
    }

    private static JSONObject read(Context c, String token) {
        if (!validToken(token)) return new JSONObject();
        try {
            File f = new File(root(c), token);
            if (!f.isFile() || f.length() > 4096) return new JSONObject();
            return new JSONObject(new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8));
        } catch (IOException | JSONException error) {
            return new JSONObject();
        }
    }

    static void resetImportedSelection(Context launcher) {
        // A ZIP imported under the same display name replaces the previous bytes.
        if (!prefs(launcher).edit().remove(TOKEN).commit()) {
            Log.w(TAG, "Could not invalidate previous driver test state");
        }
    }

    static void prepare(LauncherActivity launcher, Intent target) {
        String mode = target.getStringExtra(CUSTOM_CHOICE);
        if (mode == null || !mode.startsWith("custom:")
                || !mode.equals(launcher.currentDriverModeForRecovery())) return;
        File[] previous = root(launcher).listFiles();
        if (previous != null) {
            for (File file : previous) {
                if (validToken(file.getName()) || (file.getName().startsWith("attempt-")
                        && file.getName().endsWith(".tmp"))) file.delete();
            }
        }
        final String token = UUID.randomUUID().toString();
        if (!prefs(launcher).edit().putString(TOKEN, token).commit()) return;
        target.putExtra(TOKEN, token);
        write(launcher, token, mode, PENDING, null);
    }

    static void probeResult(Activity game, String status, String reason) {
        Intent intent = game.getIntent();
        if (intent == null) return;
        String token = intent.getStringExtra(TOKEN);
        String mode = intent.getStringExtra(CUSTOM_CHOICE);
        if (!validToken(token) || mode == null) return;
        try {
            JSONObject result = new JSONObject(status);
            if (!"custom".equals(result.optString("mode"))) return;
            boolean okay = reason == null && result.optBoolean("ok", false);
            write(game, token, mode, okay ? INITIALIZED : FAILED, reason);
        } catch (JSONException | RuntimeException error) {
            Log.w(TAG, "Could not read custom driver probe result", error);
        }
    }

    static void presented(Activity game, String label) {
        if (label == null || !label.startsWith("Custom Vulkan | ")) return;
        Intent intent = game.getIntent();
        if (intent == null) return;
        String token = intent.getStringExtra(TOKEN);
        String mode = intent.getStringExtra(CUSTOM_CHOICE);
        if (validToken(token) && mode != null) write(game, token, mode, PRESENTED, label);
    }

    static void add(LauncherActivity launcher, LinearLayout parent) {
        LinearLayout row = new LinearLayout(launcher);
        row.setOrientation(LinearLayout.VERTICAL);
        row.setTag(ROW);
        row.setVisibility(View.GONE);
        TextView note = new TextView(launcher);
        note.setTextColor(Color.WHITE);
        note.setTextSize(13);
        row.addView(note);
        Button system = new Button(launcher);
        system.setText("Use System Vulkan");
        system.setOnClickListener(view -> launcher.useSystemVulkanForRecovery());
        row.addView(system, new LinearLayout.LayoutParams(-1, -2));
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1, -2);
        params.topMargin = Math.round(6 * launcher.getResources().getDisplayMetrics().density);
        parent.addView(row, params);
    }

    static void refresh(LauncherActivity launcher) {
        ViewGroup row = launcher.getWindow().getDecorView().findViewWithTag(ROW);
        if (row == null) return;
        String mode = launcher.currentDriverModeForRecovery();
        if (mode == null || !mode.startsWith("custom:")) {
            row.setVisibility(View.GONE);
            return;
        }
        final String token = prefs(launcher).getString(TOKEN, "");
        JSONObject state = read(launcher, token);
        String phase = mode.equals(state.optString("mode")) ? state.optString("phase") : "";
        String label;
        switch (phase) {
            case FAILED:
                String detail = state.optString("detail").replaceAll("[\\p{Cc}]+", " ").trim();
                if (detail.length() > 180) detail = detail.substring(0, 177) + "...";
                label = "Custom driver failed to initialize."
                        + (detail.isEmpty() ? "" : "\n" + detail);
                break;
            case INITIALIZED:
                label = "Custom driver initialized; no game frame confirmed.";
                break;
            case PENDING:
                label = "Custom launch requested; no startup result or game frame confirmed.";
                break;
            case PRESENTED:
                label = "Custom driver submitted a game frame on the last launch.\n"
                        + state.optString("detail");
                break;
            default:
                label = "Driver ZIP imported; not yet tested.";
        }
        ((TextView) row.getChildAt(0)).setText(label);
        row.setVisibility(View.VISIBLE);
    }
}
