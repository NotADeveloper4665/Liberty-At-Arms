# GTA IV on Android: packaging boundary

The top-level CMake project builds the native `libmain.so` via the NDK when graphics are enabled. That is not an installable APK and does not execute GTA IV. Android ARM64 is the shipping target; Linux builds are developer tools. See the [GTA IV bring-up plan](../docs/gta4/bring-up.md).

For a device smoke test, use the [official SDL3 Android skeleton](https://wiki.libsdl.org/SDL3/README-android) from the same SDL revision used natively. Configure the app module's externalNativeBuild CMake path to the Liberty-At-Arms top-level `CMakeLists.txt`; pass `-DLIBERTY_SDL_SOURCE_DIR=<absolute-path-to-that-SDL-checkout>`, set the ABI filter to `arm64-v8a`, and set minSdk to at least 28. Keep SDLActivity and its Java sources and package its required native libraries (`libSDL3.so` when shared, `libmain.so`, and `libc++_shared.so` when using that STL). Do not ship the example SDL app native target alongside our `main` target.

The authorized Android content path must be app-accessible. If using Storage Access Framework later, pass a duplicated file descriptor from `ContentResolver` or import user-selected data to app-private storage. A document URI is not a POSIX path. No broad storage permission or root access is required by this Phase 1 code.
