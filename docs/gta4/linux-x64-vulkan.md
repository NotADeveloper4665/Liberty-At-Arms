# Native Linux x86-64 / Vulkan bring-up

This branch tracks a desktop test build separately from the ZMOD-based Android APK. The baseline is the [Liberty Recompiled desktop tree at c44f296](https://github.com/OZORDI/LibertyRecomp/tree/c44f296857d19a8a19a6a36eae98db9a45fe3f9d). We build that tree in a separate local directory and use its native desktop Plume Vulkan renderer with the system Vulkan driver. Do not copy the Android loader, ARM64 libraries, Mali defaults or ASTC packs into this build.

## Build and run

Install the toolchain and desktop library development prerequisites from the [upstream build guide](https://github.com/OZORDI/LibertyRecomp/blob/c44f296857d19a8a19a6a36eae98db9a45fe3f9d/docs/BUILDING.md). Fedora needs Clang and LLD, CMake, Ninja, Vulkan headers and loader, NASM, and development packages for the desktop window, audio and file-picker backends. Use separate checkouts outside any game-asset directory:

```sh
git clone --depth 1 --branch linux-x64-vulkan https://github.com/NotADeveloper4665/Liberty-At-Arms.git liberty-desktop
git clone --no-checkout https://github.com/OZORDI/LibertyRecomp.git liberty-upstream
git -C liberty-upstream checkout --detach c44f296857d19a8a19a6a36eae98db9a45fe3f9d
bash liberty-desktop/tools/linux-x64.sh probe
bash liberty-desktop/tools/linux-x64.sh build liberty-upstream
bash liberty-desktop/tools/linux-x64.sh run liberty-upstream
```

The setup helper populates pinned dependencies in the upstream checkout before configuring. A first build can be much longer than an incremental one. Launch from your graphical session. The launcher sets separate XDG data, config, cache and state directories under `~/.local/share/liberty-at-arms-linux` by default; it doesn't overwrite an existing desktop or Android install. Use a different absolute `LIBERTY_LINUX_PROFILE` for a fresh test. The first launch uses upstream's installer with your own matching Xbox 360 USA disc image and Title Update 8 (Media ID 6AC07221). Game files, logs and saves remain local; don't put game-derived material in this repo or releases.

## Verification gates

- **GPU:** L7490 Fedora 44: Intel UHD 620 (KBL GT2), Mesa Vulkan API 1.4.354. Presented 120 frames of the installed Vulkan cube over Wayland using the Intel ICD, not software. This is not a GTA IV render test.
- **Game executable:** configure and link the pinned x86-64 target, then inspect missing shared objects and launch in the isolated profile.
- **Game:** confirm matching local disc/TU installation, actual Intel Vulkan initialization, a rendered in-game frame, then input, audio playback and a save/reload. Record observed blockers rather than claiming success from a build or menu alone.
- **Shared changes:** after a clean desktop baseline, review and port applicable audio/caching/streaming fixes individually. Keep Android pacing, Mali workarounds and texture conversion out of the desktop baseline.

## Local Fedora RPM

Once the Linux build links, run `bash liberty-desktop/tools/linux-rpm.sh liberty-upstream ./local-rpms` with Fedora's rpm-build, patchelf, binutils, and desktop-file-utils available. Install the resulting local x86-64 package with DNF and launch **Liberty-At-Arms (GTA IV)** from the application menu. The package stages the executable and its linked RexGlue libraries in a private directory. Fedora supplies the system Vulkan loader and other system libraries. The package uses the same separate desktop profile described above. Keep the title-derived binaries local; this branch publishes only the RPM recipe.
