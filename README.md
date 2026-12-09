# Liberty-At-Arms

Liberty-At-Arms is an unofficial Android ARM64 fork of [ZMOD-Liberty](https://github.com/prollynotzjay/ZMOD-Liberty) for the Xbox 360 version of **Grand Theft Auto IV**. The patched Android build appears as **GTA:IV**. Its distinguishing change is that it uses **Android's native system Vulkan loader** for ARM Mali instead of bundling a Vulkan loader proxy or a replacement graphics driver.

## Why use system Vulkan on Mali?

ZMOD's **System** setting still goes through its [bundled `libvulkan.so` proxy](https://github.com/prollynotzjay/ZMOD-Liberty/blob/mali-dimensity-8400/docs/android/PORTING.md#3-the-gpu-driver). On the Pixel 9a used for this project, the original port and ZMOD both crashed in that startup path, while a separate Vulkan utility could detect the phone's Mali GPU normally.

The Liberty-At-Arms patch removes the APK's Vulkan proxy and uses [Android's public Vulkan library](https://developer.android.com/games/develop/vulkan/native-engine-support) directly. A small native check queries the real GPU and its Vulkan features before the game starts. It does not install Turnip or another custom GPU driver. The project maintainer reported better behavior on a **Pixel 9a (Mali-G715 MC7)**. That is an initial device result, not a guarantee for every Mali GPU, Android build, or driver.

## Upstream and current status

The Android baseline is [ZMOD Experimental_5 (Mali alpha 1.5.1)](https://github.com/prollynotzjay/ZMOD-Liberty/releases/tag/Experimental_5), which builds on [LibertyRecompAndroid](https://github.com/vaduur/LibertyRecompAndroid) and [Liberty Recompiled](https://github.com/OZORDI/LibertyRecomp). Those projects supply the recompiled game runtime and renderer; this fork changes how the Android build reaches the system Vulkan driver.

The currently tested APK was made by patching that pinned ZMOD release. **This public repository does not yet rebuild that APK end to end from source.** The CMake targets here are asset-free development checks, not a playable GTA IV APK. The [PowerPC smoke test](docs/gta4/ppc-smoke.md) remains a separate toolchain experiment, not the Android port's build path.

## Bring your own files

Supply your own lawfully obtained Xbox 360 GTA IV disc image and a matching title update. The initial target is the **USA base game with Title Update 8 for Media ID `6AC07221`**. Keep original game files and generated title output local. Do not add ISO, XEX/XEXP, RPF, original shaders, or title-derived code/binaries to this repository, its Actions artifacts, or its releases. This project is not affiliated with Rockstar Games, Take-Two, or Microsoft.

The MIT license here covers the independently written starter code. ZMOD-derived work keeps the applicable upstream licenses, credits, and notices; it is not relicensed as MIT.

## How the port works

Read the [GTA IV Android runtime map](docs/gta4/android-runtime.md) for the active recompilation pipeline, Android boot, rendering and audio paths, and the evidence required before performance changes.

## Development checks

Build and run the asset-free Linux checks:

```sh
cmake -S . -B build/core -G Ninja -DLIBERTY_GRAPHICS=OFF
cmake --build build/core
ctest --test-dir build/core --output-on-failure
```

See the [Android development notes](android/README.md), [PowerPC test instructions](docs/gta4/ppc-smoke.md), and [title revision notes](docs/gta4/bring-up.md) for the existing probes. The next port milestone is a reproducible source build of the system-Vulkan APK, followed by on-device checks for startup, rendering, controls, audio, and sustained performance.
