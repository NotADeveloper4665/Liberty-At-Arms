# Asset-free PowerPC execution smoke test

This is real static recompilation of a small, project-authored PowerPC instruction stream. It does not open an XEX, load GTA IV, or require SDL/Vulkan. XenonRecomp reads a synthetic big-endian ELF32 and emits C++. The executable checks big-endian guest load/store bytes, a CTR call through the generated guest function map, stack/link-register preservation, and a synthetic import thunk that calls the host kernel's byte comparison. Inputs cover all bytes equal, a mismatch followed by matching bytes, and no bytes equal. The expected import behavior is based on [Xenia's Xbox implementation](https://github.com/xenia-project/xenia/blob/master/src/xenia/kernel/xboxkrnl/xboxkrnl_rtl.cc), not a measurement on a physical Xbox.

The fixture does not prove real XEX import resolution, PowerPC vector/floating-point behavior, Android package startup, graphics, or phone compatibility. The synthetic import address is not an Xbox ordinal. The pinned upstream tool emits an ARM64 inline-assembly width warning in the FP context; this integer fixture does not execute that path.

## Reproduce on Linux x86_64

Requires Git, Clang, CMake 3.25+, Python 3.10+, and a host C++ toolchain. From the repository root:

```bash
git clone https://github.com/hedge-dev/XenonRecomp build/vendor/XenonRecomp
export XENON="$PWD/build/vendor/XenonRecomp"
git -C "$XENON" checkout ddd128bcca99fe8bfbb99bea583c972351fa6ace
git -C "$XENON" submodule update --init --recursive
CC=clang CXX=clang++ cmake -S "$XENON" -B build/xenon-host -DCMAKE_BUILD_TYPE=Release
cmake --build build/xenon-host --target XenonRecomp --parallel
export XENON_TOOL="$PWD/build/xenon-host/XenonRecomp/XenonRecomp"

CC=clang CXX=clang++ cmake -S . -B build/ppc-linux -DCMAKE_BUILD_TYPE=Release \
  -DLIBERTY_GRAPHICS=OFF -DLIBERTY_PPC_SMOKE=ON \
  -DLIBERTY_XENON_SOURCE="$XENON" -DLIBERTY_XENON_RECOMP="$XENON_TOOL"
cmake --build build/ppc-linux --parallel
ctest --test-dir build/ppc-linux --output-on-failure
```

XenonRecomp itself runs on the Linux host in both builds. Clang is required for the checked-in upstream ABI and its emitted function aliases; do not build the translator with GCC for this fixture. Third-party sources are built locally, not vendored here.

## Android ARM64 CPU-only run

With an installed Android NDK (verified with r27d) and `qemu-aarch64` on the Linux host:

```bash
cmake -S . -B build/ppc-android -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-28 -DANDROID_STL=c++_static \
  -DCMAKE_CROSSCOMPILING_EMULATOR="$(command -v qemu-aarch64)" \
  -DLIBERTY_PPC_SMOKE_STATIC_ANDROID=ON \
  -DLIBERTY_GRAPHICS=OFF -DLIBERTY_PPC_SMOKE=ON \
  -DLIBERTY_XENON_SOURCE="$XENON" -DLIBERTY_XENON_RECOMP="$XENON_TOOL"
cmake --build build/ppc-android --parallel
ctest --test-dir build/ppc-android --output-on-failure --no-tests=error
```

QEMU user-mode runs the static NDK/Bionic ARM64 executable on Linux. It is not a full Android environment or a substitute for an on-device test. This is a command-line test binary, not an APK. The platform baseline for SDL3/Vulkan packaging is separate.
