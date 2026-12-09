# Android performance tiers: Pixel 9a and Red Dead Redemption

## Pixel 9a — Stable 30

In the Android launcher, open **Graphics & Controls → Pixel 9a - Stable 30**, then press **Save changes** before launching. The preset is optional. It changes these graphics settings and leaves shadows, population, draw distance, controls, and existing game data alone:

| Setting | Value |
| --- | --- |
| Render target | 720p, native rendering (FSR off) |
| Frame limit | 30 FPS |
| Reflection anti-aliasing | Off; this does not turn reflections off |
| Reflection frame guard | On; update environment reflections every other frame when below target |
| Heat guard | On; allow ZMOD's thermal response |

The pinned ZMOD Mali APK already ships with reflection and heat guards enabled in its default arguments. The preset makes those choices explicit and reproducible, including for installs with older settings. No FPS increase has been measured on a physical Pixel 9a yet. The goal is fewer missed 33.3 ms frame deadlines after the phone warms up, not a claimed peak FPS.

The [launcher patch](../../android/patches/add_pixel_9a_preset.py) targets the existing **ZMOD Experimental_5** launcher smali only. Use Apktool 3.0.3 to decode a local copy of the patched system-Vulkan APK with `d -r`, pass `smali_classes2/com/libertyrecomp` inside the decoded directory to the script, then rebuild with Apktool. Carry only the rebuilt `classes2.dex` into the local APK, remove old signature entries, zipalign native libraries to 16 KiB, and sign with the same local key as the installed patched APK. Verify that the manifest, resources, native libraries, and other payloads are unchanged. Do not commit or upload the decoded APK or title-derived files.

## What Rockstar documents for Red Dead Redemption mobile

- [Rockstar's Android support list](https://support.rockstargames.com/articles/5VamcWitbDNFnFUjSBMMLq/red-dead-redemption-android-device-support) sets a Snapdragon 888-class minimum and lists supported Snapdragon and Dimensity chipsets. It does not list Google Tensor. This is a supported hardware envelope, not a claim that the port runs on every Android device.
- [Rockstar's graphics mode documentation](https://support.rockstargames.com/articles/4NCHWpHnBC2LIgZX6ymvcx/graphics-mode-for-red-dead-redemption-on-android-ios) lists **Fidelity** and **Performance** modes on a narrower group of supported devices. [Mobile title update notes](https://support.rockstargames.com/articles/7BaLDwwyoLr6L2DhkeESDh/red-dead-redemption-mobile-title-update-notes-ios-android) likewise gate HDR to compatible devices.
- Those sources don't disclose per-device resolution, frame-rate budgets, dynamic resolution algorithms, or renderer changes. Don't attribute those techniques to the mobile port without evidence.

**What to borrow:** start with device/driver combinations we can verify. Keep a conservative preset and enable higher settings only where there is tested headroom. For the Pixel 9a, repeat the same driving route once cold and again after 15 minutes, comparing the baseline with the preset. Record the driver, render resolution, long frames (over 33.3 ms), and 1% lows if available. If reflection changes do not help, isolate resolution (GPU workload) and population (CPU workload) separately before adding more defaults.
