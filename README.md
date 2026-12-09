# Liberty-At-Arms

An unofficial attempt to port the **Xbox 360 version of Grand Theft Auto IV** to **Android ARM64**, using reverse engineering and ahead-of-time PowerPC-to-C++ recompilation. This is not a recovery of Rockstar’s original source code. Linux x86_64 and ARM64 are development and debugging hosts. The existing baseline builds host-side shims, a synthetic runtime test, an optional SDL3/Vulkan probe, and an asset-free [translated PowerPC smoke test](docs/gta4/ppc-smoke.md). It does **not** run GTA IV yet.

[GTA IV Beta 0.2](docs/android-reference.md) is the product reference for Android. *Red Dead Redemption*’s mobile release is the **quality benchmark** for setup, controls, stability, and performance, not a game target.

## Bring your own files

This is an independent project, not endorsed by Rockstar Games, Take-Two, or Microsoft. Supply your own lawfully obtained and dumped Xbox 360 GTA IV game files and any matching title update, where permitted. This project contains and distributes no game assets, ISO, XEX/XEXP, extracted RPF, original shaders, or generated title-derived C++/SPIR-V. Do not post them in commits, release artifacts, Actions uploads, logs, or issues. Keep input/output under ignored `local/`, preferably with original dumps outside the checkout. `.gitignore` is a guardrail, not a publication filter; review `git diff --cached` before pushing. The MIT license covers this original starter, not the game, generated title output, or third-party projects.

## Architecture

```text
 LOCAL ONLY                                      HOST RUNTIME
 matching XEX -> XenonAnalyse / XenonRecomp -> generated PPC C++
                                                   |
                                             PPC ABI adapter (fixture only)
                                                   |
                                  guest memory, handles, kernel/XAM imports
                                                   |
 local Xenos shader -> XenosRecomp -> HLSL -> DXC SPIR-V -> Vulkan backend (planned)
                                                   |
                                    SDL3 platform, input and audio
```

- [XenonRecomp](https://github.com/hedge-dev/XenonRecomp) and XenonAnalyse perform host-side translation and analysis. They do not supply the game runtime. Pin a commit before collecting revision-specific maps.
- [XenosRecomp](https://github.com/hedge-dev/XenosRecomp) translates supported shaders to HLSL. Compile HLSL to SPIR-V separately with [DXC](https://github.com/microsoft/DirectXShaderCompiler) and validate it with [SPIRV-Tools](https://github.com/KhronosGroup/SPIRV-Tools). It neither implements Xenos command processing nor guarantees all title shaders translate.
- [ReXGlue SDK](https://github.com/rexglue/rexglue-sdk) has its own toolchain/runtime contracts. Compare using its native codegen against a pinned XenonRecomp-to-runtime adapter before choosing. Do not link XenonRecomp output against ReXGlue as though the PPC contexts and imports already match.
- Most kernel/XAM functions in Phase 1 are host-facing helpers, **not Xbox import signatures**. A synthetic ABI test binds only one real kernel operation, byte comparison. The host mmap supplies virtual bytes, not guest physical addresses or DMA. The host thread is joinable, not a guest kernel object. The user is a synthetic local identity, not an Xbox account. The content broker opens relative regular files from a trusted root; it is not a sandbox against an attacker who can mutate or mount that root.

## Linux

Use CMake 3.25+, Ninja and a C++20 compiler with `std::jthread`. The headless build needs no SDL3, Vulkan, or game files.

```bash
cmake -S . -B build/core -G Ninja -DLIBERTY_GRAPHICS=OFF
cmake --build build/core
ctest --test-dir build/core --output-on-failure
```

For the window probe, install SDL3 development files (3.2+) and the Vulkan headers and loader for the target CPU. Use a Vulkan-capable desktop session. An external SDL3 checkout can be passed with `-DLIBERTY_SDL_SOURCE_DIR=/absolute/path/to/SDL`.

```bash
cmake -S . -B build/gpu -G Ninja -DLIBERTY_GRAPHICS=ON
cmake --build build/gpu
./build/gpu/liberty_probe
```

## Android NDK ARM64

Use NDK r28 or newer, a separate pinned SDL3 checkout, and the NDK's Vulkan headers/loader stub. This builds the SDLActivity-compatible native library, not an APK; see [Android packaging](android/README.md). Build on Linux with CMake/Ninja and keep the Android build folder separate from desktop.

```bash
export ANDROID_NDK_HOME=/absolute/path/to/android-sdk/ndk/YOUR_INSTALLED_NDK_VERSION
export SDL3_SOURCE=/absolute/path/to/SDL
cmake -S . -B build/android-arm64 -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-28 \
  -DANDROID_STL=c++_shared -DLIBERTY_GRAPHICS=ON \
  -DLIBERTY_SDL_SOURCE_DIR="$SDL3_SOURCE" -DBUILD_TESTING=OFF
cmake --build build/android-arm64
```

Replace the sample NDK path before running. For Android packaging check both ELF segment alignment and APK alignment with the [16 KB page-size guide](https://developer.android.com/guide/practices/page-sizes). A successful build is not a driver or device test.

## First GTA IV mapping pass

See [GTA IV revision and boot gates](docs/gta4/bring-up.md). The XenonRecomp file below is a starter for that tool only, not a ReXGlue manifest or a working title map.

```bash
mkdir -p local/gta4/recomp/generated
cp -n tools/recomp_configs/gta4_xex_template.toml local/gta4/recomp/gta4.toml
# Place your own effective XEX at local/gta4/recomp/default.xex first.
sha256sum local/gta4/recomp/default.xex
XenonAnalyse local/gta4/recomp/default.xex local/gta4/recomp/jump_tables.toml
# Validate switches and resolve helper addresses in the private config before generation.
XenonRecomp local/gta4/recomp/gta4.toml /absolute/path/to/XenonRecomp/XenonUtils/ppc_context.h
```

Use absolute guest VAs, never file offsets. Check the generated image and executable ranges against the exact effective image. Validate jump targets and order against the dispatch and confirm save/restore routines, fall-through labels, and return paths. Start with one exact revision; do not reuse maps across updates without revalidating. Inspect unresolved-branch diagnostics instead of treating exit zero as translation success.

## Source layout

- `src/title/gta4/`: GTA IV-specific boot and hook boundary; hardware and console services stay generic.
- `src/{kernel,xam,gpu,audio,input}/`: shared Xbox/host seams.
- `tools/recomp_configs/gta4_xex_template.toml`: unresolved, revision-neutral GTA IV starter.
- `docs/gta4/` and `android/`: title validation and Android packaging plans.
- `local/gta4/`: ignored local inputs, generated outputs, and traces.

## Milestones

1. **Host foundation:** build/test the asset-free runtime; validate the SDL/Vulkan probe separately on Linux, Mali and Adreno.
2. **Guest execution:** synthetic PPC ABI tests for big-endian memory, register/stack rules, handles, guest VA-to-host translation and import return values. Prove Linux ARM64 and Android ARM64 before title startup.
3. **Rendering:** synthetic Xenos-style traces first. Keep a conservative Vulkan 1.1 renderer baseline; query format capabilities and optional features, use descriptors with correct lifetimes and all shader-used bindings valid, and make layout transitions and dependencies explicit. Validate SPIR-V and enable Vulkan validation layers in development. Start eDRAM with explicit backing storage and tested tile addressing, resolves, and ordered copies; do not assume desktop ROV/interlock, transient attachments, or tile-local behavior on Mali. Compare offscreen image hashes on Mali-G715, Adreno and desktop; record device/driver-specific deviations before enabling fast paths.
4. **GTA IV bring-up:** run local-only boot diagnostics on one known Xbox 360 base-game revision and matching update. Prove a boot, first correct frame, and playable controls/audio before expanding compatibility. Android acceptance also covers permission-scoped setup, save persistence, pause/resume, and a measured sustained frame-time and thermal baseline on stock Mali and Adreno. Publish source and synthetic tests only.
