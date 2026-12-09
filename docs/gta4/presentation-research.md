# Mobile port reference: presentation, thermal hints, and scaling

**Follow-up:** the [native code and asset review](rdr-mobile-native-review.md) supersedes the initial string scan. It verifies Swappy call sites, ASTC format mappings, GPU-time-driven scaling code and cache paths, and compares them with the actual GTA:IV renderer. Keep Swappy off on the Pixel baseline.

This is an independent engineering comparison. The RDR observations are from read-only metadata inspection of the Android ARM64 1.58.63226194 sample supplied for local research. Its APK was signed by a third-party distributor; the exact official build is not authenticated. A string or symbol is evidence that a name is present, not evidence of which code runs, which device enables it, or how Rockstar configured it. No proprietary binaries, decompiled code, assets, or original configuration data are part of this repository.

| Area | RDR sample evidence | Current GTA:IV comparison | What to do |
| --- | --- | --- | --- |
| Frame pacing | Its native library contains the public Vulkan Swappy names for swapchain initialization, presentation, swap interval, auto interval, and swapchain teardown. It also contains Google Vulkan display timing names. | The patched ZMOD runtime contains Vulkan present and Google display timing names; the sampled libraries did not contain those Swappy entry-point names. Both could have device-specific paths. | Measure actual display presents first. If presentation is uneven with render headroom, prototype Android AGDK Swappy behind an opt-in switch, using public APIs. |
| CPU and thermal policy | The sample contains the Android Performance Hint actual-work-duration API name. This does not identify the sessions, threads, or budgets. | GTA:IV's native main library already contains actual-work-duration and target-duration API names, thermal headroom, and its heat guard setting. | Instrument the existing hint path before introducing a duplicate controller. Compare sustained frame times, not maximum clock or peak FPS. |
| Dynamic resolution | The sample contains dynamic-resolution and resolution-scale labels. It does not establish when they are enabled, their bounds, or their controller. | The Pixel 9a preset explicitly selects 720p and a reflection guard. Those do not constitute adaptive resolution. | Only trial dynamic internal resolution if measurements show GPU misses. Keep HUD and touch geometry at stable output size; use a bounded, hysteretic controller and test reflections, depth resolves, and UI. |
| Texture compression | No positive texture implementation evidence from the narrow marker scan. A missing format name does not prove a format is unused. | ZMOD already parallelizes texture conversion. | Measure cache and upload stalls during a city drive before choosing a GPU format or a preprocessing/cache change. |

Sources: [Rockstar's mobile graphics modes](https://support.rockstargames.com/articles/4NCHWpHnBC2LIgZX6ymvcx/graphics-mode-for-red-dead-redemption-on-android-ios), [Android Swappy Vulkan integration](https://developer.android.com/games/sdk/frame-pacing/vulkan/add-functions), [Android game performance guidance](https://developer.android.com/games/optimize/vitals/slow-session), and [ZMOD upstream release notes](https://github.com/prollynotzjay/ZMOD-Liberty/releases).

## First implementation: measure present cadence

`tools/mobile_frame_pacing.py` measures actual presentation intervals. It reports mean FPS, median and p95/p99 intervals, late-interval share, and worst interval. A 30 FPS average with alternating 16.7/50 ms gaps is not a steady 30 FPS. At the default 30 FPS target, an interval over 33.33 ms plus the 2 ms measurement tolerance counts as long. Use true actual-present timestamps from one game surface; do not substitute frame submission or GPU completion timestamps.

The analyzer expects a CSV headed `present_ns` with one increasing timestamp per presented frame. When the device exposes the game's layer through SurfaceFlinger, first identify that layer with `adb shell dumpsys SurfaceFlinger --list`. A single-layer `adb shell dumpsys SurfaceFlinger --latency '<exact layer name>'` dump normally has a refresh-period header and records of desired present, actual present, and frame ready, in that order. Android's [FrameTracker source](https://android.googlesource.com/platform/frameworks/native/+/refs/heads/main/services/surfaceflinger/FrameTracker.cpp) is the reference for the format. Export the second column, excluding zero and pending timestamps:

```sh
awk 'BEGIN {print "present_ns"}
     NF==3 && $2 ~ /^[0-9]+$/ && $2!="0" && $2!="9223372036854775807" {print $2}' \
     surface-latency.txt > present.csv
python3 tools/mobile_frame_pacing.py cold.csv warm.csv
python3 -B -m unittest discover -s tools -p test_mobile_frame_pacing.py
```

A SurfaceFlinger latency dump is a **short rolling window**, not a 15-minute trace. Take matched snapshots during a cold run and again after a 15-minute warm-up, or use a validated longer capture. If the driver supplies no actual-present records, report an unavailable trace rather than a frame-rate result. Test the same route and settings on the Pixel 9a. Compare p95/p99 and the long-interval rate before enabling a new pacing mode. For Swappy, validate swapchain recreation, suspend/resume, 60 Hz and high-refresh displays, and direct present fallback before shipping. None of these device gates has passed yet for a new pacing mode.
