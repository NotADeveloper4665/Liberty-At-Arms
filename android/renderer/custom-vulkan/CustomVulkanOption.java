package com.libertyrecomp;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.system.ErrnoException;
import android.system.Os;
import android.util.Log;
import java.io.File;
import java.io.IOException;
import org.json.JSONException;
import org.json.JSONObject;

final class CustomVulkanOption {
    private static final String TAG = "LibertyDriver";
    private static final String ENV = "REX_ANDROID_CUSTOM_VULKAN";
    private static final String EXTRA = "com.libertyrecomp.custom_vulkan_choice";

    private static String failure(String reason) {
        return "{\"ok\":false,\"mode\":\"custom\",\"error\":" + JSONObject.quote(reason) + "}";
    }

    static void recordChoice(Context context, String mode) {
        if (!context.getSharedPreferences("renderer-options", Context.MODE_PRIVATE)
                .edit().putString(EXTRA, mode).commit()) {
            Log.e(TAG, "Could not save the driver choice; custom Vulkan will not be selected");
        }
    }

    static void prepareLaunch(Context launcher, Intent target) {
        String mode = launcher.getSharedPreferences("renderer-options", Context.MODE_PRIVATE)
                .getString(EXTRA, "");
        if (mode.startsWith("custom:")) target.putExtra(EXTRA, mode);
    }

    // null means the original system path must be used. Never auto-load a
    // leftover choice from the earlier release where custom ZIPs were ignored.
    static String initialize(Context context, String mode) {
        try {
            Os.setenv(ENV, "0", true);
            if (!(context instanceof Activity) || mode == null || !mode.startsWith("custom:")) return null;
            Intent intent = ((Activity) context).getIntent();
            if (intent == null || !mode.equals(intent.getStringExtra(EXTRA))) return null;

            File dir = DriverBridge.prepareCustom(context, mode.substring("custom:".length()).trim());
            String library = DriverBridge.customLibrary(dir);
            System.loadLibrary("liberty_custom_vulkan");
            String status = DriverBridge.nativeCustomInit(context.getApplicationInfo().nativeLibraryDir,
                    dir.getAbsolutePath(), library, true, false);
            if (!new JSONObject(status).optBoolean("ok", false)) {
                return failure(new JSONObject(status).optString("error", "Driver initialization failed")
                        + ". Select System and relaunch to recover.");
            }
            Os.setenv(ENV, "1", true);
            return status;
        } catch (IOException | ErrnoException | JSONException | RuntimeException | LinkageError problem) {
            Log.e(TAG, "Custom Vulkan initialization failed", problem);
            String detail = problem.getMessage();
            return failure((detail == null ? problem.getClass().getSimpleName() : detail)
                    + ". Select System and relaunch to recover.");
        }
    }
}
