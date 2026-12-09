# RDR Mobile native review and comparison with GTA IV Android

## Scope and evidence

This is a read-only review of the supplied Android ARM64 RDR Mobile 1.58.63226194 sample. Its package is `com.rockstargames.rdr`, but the supplied archive was re-signed by a third party, so it is not authenticated as an untouched Rockstar release. The inspected `librdr.so` has build ID `c5bc51edce7e48b9160306eda5a5486b` and SHA-256 `3f80845edec32a663c42a8570e3131446813e695076c4bc96e2142c190bc22f3`. It lacks a full debug symbol table but retains many useful dynamic symbols.

Methods: enumerate the outer and inner ZIP directories, check visible file headers, inspect the Android activity, then examine the ARM64 graphics functions, PLT call targets, relocations, and a reachable texture-format switch table. This traces compiled paths and conditions; it cannot show which branches a specific phone takes, how frequently they run, or what causes a measured stall. Nothing was installed or executed. The code, raw disassembly, assets and package stay local.

| Claim | Evidence grade |
| --- | --- |
| A path exists and a caller reaches it under some conditions | Verified by instructions, call sites or direct function-pointer relocations |
| An asset category or format is present | Verified only at the level inspected: ZIP entry, visible container header, or Vulkan format mapping |
| A Pixel actually selected a path, produced a frame at a particular cadence, or gained performance | Not measured in this review |

## What RDR actually does in the binary

### Presentation, pacing and lifecycle

- The Android game activity subclasses `NativeActivity`, has native lifecycle/low-memory callbacks, and implements Android's thermal status listener interface. The native thermal callback passes the level to the platform state setter. This verifies a thermal input, not a particular graphics response. GTA IV instead starts Android's SDL activity and enters its ReXGlue-based host through `SDL_main`.
- RDR's native display code **calls** AGDK Swappy, not just links it. A version symbol identifies **2.1.2** in the sample. A conditional block in swapchain creation initializes Swappy, sets the window, disables auto swap-interval selection and auto pipeline mode, and sets an initial interval of **33,333,333 ns** (30 FPS). Display-thread and swap-buffers paths each have conditional Swappy submission and a direct Vulkan path. The direct path was identified through a relocation to `vkQueuePresentKHR`; teardown calls the Swappy destroy entry. Both presentation functions also have calls to the engine's own timing wait; this does not establish that every wait runs on every frame. There is no measured Pixel path or evidence that RDR is globally locked to 30 FPS. [Android Frame Pacing docs](https://developer.android.com/games/sdk/frame-pacing/).
- GTA IV has a different handoff: translated guest submits game output, the native renderer publishes it, and the presenter has a mailbox, an optional producer wait and a host scheduler. RDR's timing calls do not show that this arrangement should be replaced. The already-reported Pixel 9a reduction with our Swappy experiment is a stronger reason to keep it off than the RDR binary is a reason to enable it.

### Graphics presets, resolution and upscaling

- RDR's boot flow calls a quality-preset application routine, and the graphics options layer applies graphics settings on preset selection. Rockstar confirms **Performance** and **Fidelity** modes on supported devices; the review does not assign either one to every Android GPU or establish its exact resolution. [Rockstar graphics-mode support](https://support.rockstargames.com/articles/4NCHWpHnBC2LIgZX6ymvcx/graphics-mode-for-red-dead-redemption-on-android-ios).
- RDR's render frame calls its dynamic-resolution update. The implementation calls a GPU-time cache, compares scales, and has branches that resize render targets. It also signals multiple dependent systems, including post-processing, lights, shadows, grass and trees. This verifies a GPU-time-informed update path and coordinated target changes, not universal enablement or the effective scale limits on a given phone.
- RDR's temporal post-processing has a call path into **SGSR v2**, with a resource-reinitialization branch. That is a substantially different path from turning down GTA IV's fixed output-size cap or enabling an existing spatial filter. [Qualcomm's SGSR 2 reference](https://github.com/SnapdragonGameStudios/snapdragon-gsr/tree/main/sgsr/v2) describes it as temporal and optimized for Adreno. The sample does not show a benefit on Mali or which profiles use it. Dynamic resolution remains excluded from GTA:IV's plan.

### Textures, game packs and GPU uploads

- RDR's Vulkan texture format switch has reachable return cases for the core **ASTC** LDR block-format range and several **BC/DXT** formats. This supersedes the earlier negative result from the narrow ASTC string scan. The device also has a Vulkan texture-format support function. Format mappings are not proof that a particular shipped texture uses ASTC, which variant is selected for a particular phone, or that every device samples every mapped format. [Khronos format definitions](https://registry.khronos.org/vulkan/specs/latest/man/html/VkFormat.html).
- Texture creation calls the Vulkan upload enqueue path. Frame begin calls the commit path; that path tries to acquire the upload mutex and then submits queued upload work. This is a real batching design, not evidence of zero-copy or zero stalls.
- The supplied archive has **one base APK and six asset splits**. Visible headers identify **139 RPF6 containers** distributed among Android-specific data, game, audio and regional packs. The splits also include video entries and Android/iOS/Windows-labeled pack pairs; the review did not assume what their inner payload stores. Their outer ZIP entries are stored rather than deflated; that says nothing about the compression inside an RPF. Native asset-pack file open code branches to an Android asset stream or a POSIX path. RDR's packaged mobile assets are not interchangeable with GTA IV's Xbox resource archives.

### Pipeline caches and performance hints

- RDR initializes a Vulkan pipeline cache from a filesystem-backed path. The create routine calls its file loader and resolves `vkCreatePipelineCache`; the save routine queries `vkGetPipelineCacheData` and has a filesystem write path. There are callers from device suspension and Android shutdown. This verifies disk persistence paths, not a guaranteed cache hit or which shaders were precompiled at install time. Vulkan pipeline cache blobs are implementation-specific. [Khronos pipeline-cache specification](https://docs.vulkan.org/spec/latest/chapters/pipelines.html#pipelines-cache).
- RDR's Android audio initialization directly opens an **Oboe** stream. Its AAudio callback entry/exit calls an ADPF wrapper; that wrapper resolves power-hint APIs dynamically and reports work duration. This is firmer and narrower than saying RDR's gameplay renderer uses that wrapper. I did not prove a render-thread hint policy in the sample. OpenSL ES code is present as well; the device route selected at runtime was not observed. [Android Performance Hint API](https://developer.android.com/games/optimize/adpf/performance-hint-api).

## The RAGE difference that matters for our port

The name RAGE does not make these two builds interchangeable. In this comparison, RDR is a packaged native mobile port with its own display, audio and asset-packing paths. GTA:IV runs **statically recompiled Xbox 360 title code** through ReXGlue, native renderer hooks, guest memory and synchronization semantics, and the user's Xbox title resources. RDR's mobile asset pipeline can choose formats before distribution; GTA:IV sees the existing Xbox formats and often has to adapt them locally. Shared names and engine lineage do not prove compatible resource layouts, renderer code, scheduler settings, or that this Android executable was built from any particular Switch binary.

| RDR observation | What GTA:IV already does | Worth using? |
| --- | --- | --- |
| Batched uploads; ASTC and BC format mapping | Native renderer batches uploads and tests BC sampled/transfer support. On its fallback path, guest texture preparation can wait for CPU block conversion and then upload larger decoded data. | **Measure first.** Compare conversion time and upload bytes against actual long presents on a city drive. Only if they correlate in a warm run, test a bounded cache of converted, user-supplied static textures. Preserve mip chains, color space, normal maps and fallback behavior. Do not assume ASTC is the fix. |
| Persistent pipeline cache | Native renderer already restores and validates a Vulkan cache keyed to title and device/driver identity, saves atomically and has recipe replay/prewarm. | **Measure hits, misses and wait time.** Improve the existing cache if the evidence warrants it; don't add a second one or copy another driver's blob. |
| GPU-time-informed scaling and temporal upscaling | Stable 30 uses a fixed output-size policy and the port already has upscaler options and thermal controls. | **Leave dynamic resolution out.** If sustained stalls prove GPU-bound, A/B an existing lower fixed output setting against Stable 30 before adding a shader or controller. |
| Thermal input and audio callback hints | Our game has its own title-frame ADPF session and thermal draw-distance guard; audio uses the SDL path. | **Don't duplicate the scheduler or swap the audio backend.** Measure thermal state and guest starvation versus device underruns first. |
| Conditional Swappy with a direct present path | System Vulkan and normal pacing are the working Pixel baseline; our Swappy toggle reduced reported FPS. | **Keep System and normal pacing.** An Android 30 FPS constant is not a tuning recipe. |

GTA IV source anchors are relative to the pinned ZMOD checkout: `glue/rexglue-sdk-main/src/graphics/gta4_native/graphics_system.cpp` (BC capability and conversion, upload batching, prewarm, cache persistence), `src/graphics/gta4_native/native_performance_samples.cpp` in that SDK (conversion/upload/pipeline counters), and SDK `gta4-recomp/src/android/android_performance_hint.cpp` / `android_power.cpp` (hints and thermal guard). See the [GTA IV runtime map](android-runtime.md) for the guest, renderer and presentation boundaries.

## Next evidence to collect

Use the [Pixel baseline sampler](pixel-baseline.md) on **System Vulkan, Stable 30, Swappy off**, on the same route cold and warm. Then align long displayed intervals with existing texture preparation and upload-byte counters, pipeline misses/compile waits, GPU time and thermal state. A clean cold-to-warm improvement points to cache/prewarm; warm upload-linked spikes point to static texture conversion; sustained GPU time without either points to graphics cost. These are hypotheses to check, not findings from the RDR APK. The review does not establish RDR's on-device timing, specific assets' GPU formats, exact device-profile thresholds, or causality for GTA:IV's hitches.
