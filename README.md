# Liberty-At-Arms

An asset-free, open-source C++20 compatibility-layer project targeting the Xbox 360 edition of *Red Dead Redemption*. The first target is Android ARM64; Linux x86_64 and ARM64 provide faster debugging. Phase 1 builds host-side shims, a synthetic runtime test, and an optional SDL3/Vulkan instance-and-surface probe. It does **not** run the game yet.

## Bring your own files

This is an independent project, not endorsed by Rockstar Games, Take-Two, or Microsoft. Supply your own lawfully obtained and dumped game and any matching title update, where permitted. This project contains and distributes no game assets, ISO, XEX/XEXP, extracted RPF, original shaders, or generated title-derived C++/SPIR-V. Do not post them in commits, release artifacts, Actions uploads, logs, or issues. Keep input/output under ignored `local/`, preferably with original dumps outside the checkout. `.gitignore` is a guardrail, not a publication filter; review `git diff --cached` before pushing. The MIT license covers this original starter, not the game, generated title output, or third-party projects.

## Architecture

```text
 LOCAL ONLY                                      HOST RUNTIME
 matching XEX -> XenonAnalyse / XenonRecomp -> generated PPC C++
                                                   |
                                             PPC ABI adapter (planned)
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
- Kernel/XAM functions in Phase 1 are host-facing helpers, **not Xbox import signatures**. The host mmap supplies virtual bytes, not guest physical addresses or DMA. The host thread is joinable, not a guest kernel object. The user is a synthetic local identity, not an Xbox account. The content broker opens relative regular files from a trusted root; it is not a sandbox against an attacker who can mutate or mount that root.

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

## First local mapping pass

```bash
mkdir -p local/recomp/generated
cp -n tools/recomp_configs/rdr1_xex_template.toml local/recomp/rdr1.toml
# Place your own effective XEX at local/recomp/default.xex first.
sha256sum local/recomp/default.xex
XenonAnalyse local/recomp/default.xex local/recomp/jump_tables.toml
# Validate switches and resolve helper addresses in the private config before generation.
XenonRecomp local/recomp/rdr1.toml /absolute/path/to/XenonRecomp/XenonUtils/ppc_context.h
```

Use absolute guest VAs, never file offsets. Check the generated image and executable ranges against the exact effective image. Validate jump targets and order against the dispatch and confirm save/restore routines, fall-through labels, and return paths. Start with one exact revision; do not reuse maps across updates without revalidating. Inspect unresolved-branch diagnostics instead of treating exit zero as translation success.

## Milestones

1. **Host foundation:** build/test the asset-free runtime; validate the SDL/Vulkan probe separately on Linux, Mali and Adreno.
2. **Guest execution:** synthetic PPC ABI tests for big-endian memory, register/stack rules, handles, guest VA-to-host translation and import return values. Prove Linux ARM64 and Android ARM64 before title startup.
3. **Rendering:** synthetic Xenos-style traces first. Keep a conservative Vulkan 1.1 renderer baseline; query format capabilities and optional features, use descriptors with correct lifetimes and all shader-used bindings valid, and make layout transitions and dependencies explicit. Validate SPIR-V and enable Vulkan validation layers in development. Start eDRAM with explicit backing storage and tested tile addressing, resolves, and ordered copies; do not assume desktop ROV/interlock, transient attachments, or tile-local behavior on Mali. Compare offscreen image hashes on Mali-G715, Adreno and desktop; record device/driver-specific deviations before enabling fast paths.
4. **Title bring-up:** run local-only boot diagnostics on one known revision, implement imports from observed evidence, then add input/audio, renderer correctness, and Android lifecycle tests. Publish source and synthetic tests only.
