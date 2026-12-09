# Experimental Android Swappy path

This patch targets [ZMOD Experimental_5](https://github.com/prollynotzjay/ZMOD-Liberty/releases/tag/Experimental_5), commit `844795875e22a2dcd953f9b2862961102d7c8528`. It is a patch to source, not an APK or a replacement Vulkan loader. Apply it on top of the Android system-Vulkan variant. It is off by default and it does not change internal resolution.

## Behavior

When enabled, Swappy handles the host presentation timeline for a successfully initialized FIFO Android swapchain on the graphics/compute queue, with working Google display timing support. In that case, the old host deadline scheduler and Google timing metadata are bypassed. This avoids stacking two host pacers. The guest target stays unchanged. Direct Vulkan remains the fallback before the swapchain is accepted by Swappy; failures after submission follow the existing renderer recovery logic without presenting a second time on the same semaphore. Swappy resources are retired before the corresponding swapchain.

## Build and opt in

1. In a private checkout of the exact ZMOD commit, check and apply `swappy-zmod-experimental5.patch` with `git apply --check` and `git apply`. On a Linux host, `swappy-linux-host-dxc.patch` also adds the optional `LIBERTY_ANDROID_HOST_DXC` executable path for the upstream shader build.
2. Unpack Google's [AGDK frame-pacing 2.1.3 AAR](https://dl.google.com/dl/android/maven2/androidx/games/games-frame-pacing/2.1.3/games-frame-pacing-2.1.3.aar), SHA-256 `a9f83e0cf47d694ed2cea0ae995d5cf7411060d9d4b680610430d03d6b20ea27`. Set `LIBERTY_ANDROID_SWAPPY_AAR_DIR` to the unpacked directory for **both** CMake and Gradle. An empty path compiles it out.
3. In the compiled experiment, set the game's frame target to 30 FPS, add `REX_ANDROID_SWAPPY_30=1` to its existing Android `env.txt`, and restart the game. Remove that setting and restart to run the direct path. This first mode is fixed at 30 FPS; don't use it to test other caps.
4. Check for `VulkanPresenter: Android Swappy 30=true` in the runtime log. If it says false, the renderer stayed on direct Vulkan; that is not a positive Swappy test.

Verified: patch application against the exact release and Android ARM64 Clang syntax checks of the three modified presenter/device units with real AGDK headers. The optional SDK smoke program also linked against the real ARM64 archive with API 29 and 16 KiB LOAD alignment. These checks do not replace a full app link or a Pixel device test. Verify one active pacing owner, suspend/resume, swapchain recreation, and direct fallback on-device before enabling it by default. Compare performance with [the present-cadence tool](../../docs/gta4/presentation-research.md).

Upstream references: [Android Swappy Vulkan integration](https://developer.android.com/games/sdk/frame-pacing/vulkan/add-functions), [ZMOD Android build guide](https://github.com/prollynotzjay/ZMOD-Liberty/blob/Experimental_5/docs/android/BUILDING.md). Upstream [ZMOD](licenses/ZMOD-COPYING) and [ReXGlue](licenses/ReXGlue-LICENSE) license texts are retained. The AAR, generated title output, game assets, and APKs are not included.
