# How the GTA IV Android port works

**Scope:** the Liberty-At-Arms APK labeled **GTA:IV**, based on [ZMOD Experimental_5, commit `8447958`](https://github.com/prollynotzjay/ZMOD-Liberty/tree/844795875e22a2dcd953f9b2862961102d7c8528). This is a map of the active build, not a claim that we recovered Rockstar's original C++ or built an independent port from scratch. The [asset-free PowerPC smoke test](ppc-smoke.md) is separate.

## From Xbox code to a running Android game

```text
Build time, upstream:
  matching Xbox 360 title image + ReXGlue manifest and analysis config
      -> generated PowerPC translations and guest-address/function registration
      -> NDK ARM64 libmain.so (translated title + GTA IV glue/hooks)
             + librexruntime.so (Xbox compatibility runtime + presentation)
             + SDL3, renderer plugins, installer and other support libraries

At launch, on the phone:
  LauncherActivity -> LibertyActivity in the :game process
      -> game folders, arguments, environment and Android Vulkan
      -> SDL_main -> GTA4App -> ReXApp -> ReXGlue Runtime
      -> guest memory, imports, files, renderer, input and audio
      -> load the title image, prepare and resume its initial guest thread
```

### 1. Static recompilation, not source recovery

The active entry is [`gta4-recomp/gta4_manifest.toml`](https://github.com/prollynotzjay/ZMOD-Liberty/blob/844795875e22a2dcd953f9b2862961102d7c8528/glue/rexglue-sdk-main/gta4-recomp/gta4_manifest.toml). Its input is `assets/default_v8.xex`, it includes `gta4_config.toml`, and it writes to `generated/`. Those config files are tied to an exact title revision. For our bring-your-own-files target, use the USA base game and its matching TU8; see [title revision notes](bring-up.md). Do not mix images or graft old function addresses onto another revision.

ReXGlue's host-side code generator translates PowerPC operations into C++ and emits registration data for translated procedures. Some calls can be direct; dynamic guest branches still need to resolve a guest address to a host function. The translated code runs as ARM64 machine code compiled by the NDK, while retaining Xbox register/context and guest memory semantics. The runtime is still needed: Android does not natively implement Xbox kernel services, XAM, Xbox filesystem paths, or the guest ABI.

The [Android CMake target](https://github.com/prollynotzjay/ZMOD-Liberty/blob/844795875e22a2dcd953f9b2862961102d7c8528/glue/rexglue-sdk-main/gta4-recomp/CMakeLists.txt) consumes `generated/sources.cmake` and links generated sources with the GTA IV app and hooks into `libmain.so`. Start here, not at the legacy `LibertyRecompLib/ppc` output or the independent XenonRecomp fixture. Shader handling is a separate renderer problem; regenerating PPC code does not fix a Vulkan shader, synchronization or presentation bug.

### 2. Android boot and the ownership boundary

- **Launcher:** `LauncherActivity` handles install UI, settings and launch. The native installer is a separate `libliberty_install.so`. The game is launched in a separate process so a fresh driver choice can take effect.
- **Game activity:** `LibertyActivity.prepareEnvironment()` runs before SDL startup. It sets paths, loads `env.txt` and combines `args.txt` with the launcher graphics/overlay settings. The Stable 30 preset uses this existing path. Our toggle's explicit on/off selection is sent with the launch intent and applied *after* `env.txt`; an untouched toggle leaves the manual setting alone.
- **Vulkan selection:** upstream ZMOD can load its bundled Vulkan proxy even when configured for System. Our APK omits that proxy and uses a small platform-linked probe for startup checks; the renderer runs against Android's system Vulkan loader and phone driver. This is not a replacement Mali driver or a new graphics backend.
- **Native boot:** inspect SDK-side `gta4-recomp/src/main.cpp` (registers `GTA4App`), `src/ui/windowed_app_main_sdl.cpp` (SDL entry), `src/ui/rex_app.cpp` and `src/system/runtime.cpp`. `Runtime::Setup(PPCImageInfo, ...)` initializes and fills the guest-address dispatch table. The app loads the title image through the runtime, prepares its initial guest thread, then resumes it. The installed title resources remain necessary even though the executable instructions are already translated.
- **What we assembled:** the first system-Vulkan build and Pixel preset were patches to the pinned release APK, not end-to-end source builds. The Swappy variant rebuilt `librexruntime.so` from pinned source plus [our patch](../../android/renderer/swappy.md) with the matching NDK r29, keeping the original game library and plugins. The [toggle update](../../android/renderer/swappy-toggle/README.md) only changed DEX. A runtime compiled with r30 linked locally but failed the existing APK's C++ symbol check; it was not shipped. A successful build or a signed APK is not an Android gameplay test.

## Frame path: where to investigate a slowdown

All SDK paths here are relative to `glue/rexglue-sdk-main/` in the pinned source.

| Stage | Owner and evidence |
| --- | --- |
| Title produces the next frame | `gta4-recomp/src/android/android_frame_wait_hook.cpp` observes title submissions and pending frames. The sleep hook yields when the title is at its pending-frame limit. The `title-fps` log and title overlay measure submissions, not screen flips. |
| Translate and publish game output | `gta4-recomp/src/gta4_app.cpp::OnPreSetup` defaults to `gta4-native` if no backend was selected. `src/graphics/gta4_native/graphics_system.cpp` submits renderer work and passes `gta4_frame_limit` to the common presenter in `GuestOutputProvenance`. |
| Hand off to host | `src/ui/presenter.cpp` publishes into a mailbox and, when producer backpressure applies, the producing thread can wait on the publication gate. This gate and the guest pending-frame wait are distinct from the host deadline scheduler. A delay in presentation can therefore feed back into production. |
| Queue or display the frame | Normal `Presenter::PaintAndPresent` configures the host deadline scheduler and the Vulkan backend calls `vkQueuePresentKHR`. With Swappy initialized on a supported FIFO swapchain, the patch bypasses that scheduler and its timing feedback and uses `SwappyVk_queuePresent` at a fixed 30 FPS interval. It does **not** remove the mailbox, publication gate or guest pending-frame wait. A Vulkan queue return is not proof that Android displayed a new frame. |

**Pixel 9a finding:** the maintainer reported lower FPS with Swappy on. Default to the existing Vulkan pace on that device. We have no timestamp comparison or verified activation log for that run, so the root cause is unknown. The source does **not** establish two independent 30 FPS timers fighting: the frame-limit cvar feeds the host scheduler, while the upstream pending-frame check and publication backpressure remain. A slowdown at the new queue-present path that propagates up through the handoff is one hypothesis, not a finding.

### Audio is a separate path

`src/audio/audio_system.cpp` drives guest audio callbacks using a worker and per-client credits; XMA decode is in `src/audio/xma_decoder.cpp`. `src/audio/sdl/sdl_audio_driver.cpp` queues guest blocks, converts/downmixes them for SDL, and fills silence when the guest queue is empty. The Android low-latency AAudio option is off by default. The log line containing `blocks were silence (no guest frame ready)` counts guest-side starvation, not Android device underruns.

The source shows a second, non-interruptible 500 ms sleep after an idle/timed wait, and an SDL enqueue failure path that recycles a real block without returning its producer credit. Either warrants a focused reproduction before changing buffers, worker scheduling or the backend. Neither has been established as the cause heard on the Pixel.

## Evidence required before changing timing or performance again

1. **Trace the active path first.** Name the pinned source, APK, actual driver/backend and settings and the function or wait a proposed change would touch. Do not transfer a tuning decision from another game just because both games use RAGE.
2. **Measure the unchanged baseline.** Same save, short route, resolution, cap, display mode, and thermal state. Capture title submission intervals, displayed intervals, and where available presenter handoff wait, time around the actual Vulkan/Swappy call and GPU completion. Use the same trace settings for both cases. Report the average, p95/p99 intervals and missed 30 FPS windows; report thermal and shader-cache state with them. For audio, correlate an audible gap with starvation counts and, if available, device underruns. Do not treat absence of an audio log as proof of clean playback.
3. **Use existing probes before adding knobs.** The launcher has **Play (Debug Log)**. Upstream `os/android/scripts/fps.sh` samples SurfaceFlinger's game layer. `frame_timeline.sh` is a short connected-device trace helper; it writes `live_cvars.txt`, so preserve any existing overrides before running it. Check each probe's time base and what event it measures. For our own cadence summaries see [presentation research and the CSV tool](presentation-research.md).
4. **Make one reversible change against the baseline.** Start with a specific hypothesis and what result would falsify it. Compile/link, APK alignment/signature and source tests are prerequisites. Run the same scene on the target phone, compare displayed frame times and sustained behavior, and keep the old default if the change worsens them. No phone trace means no performance claim.
5. **Keep the asset boundary.** Keep title images, extracted files, generated title translations, game libraries and device traces local by default. Commit source patches, test fixtures that contain no game content, and findings with private data removed.

For upstream packaging details see the pinned [Android build guide](https://github.com/prollynotzjay/ZMOD-Liberty/blob/844795875e22a2dcd953f9b2862961102d7c8528/docs/android/BUILDING.md). The guide stages native libraries before Gradle packages the APK; our public repository is not yet an end-to-end build of the privately tested variant.
