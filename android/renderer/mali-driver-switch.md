# System Vulkan and experimental Mali drivers

**Status:** design and source audit. The current GTA:IV APK does not load imported drivers. Do not label the existing importer as a driver switch.

## What the current APK does

The launcher inherited an importer from ZMOD that can unpack a ZIP and save a `custom:NAME` selection. The shipped `DriverBridge.initialize` ignores that selection and loads `libzmod_system_probe.so`. The probe links to Android's platform loader and reports system devices. The native game's entry is separate: ReXGlue's `VulkanInstance::Create` opens the platform Vulkan library, and `VulkanProvider::Create` uses that instance for the native GTA IV renderer. Changing the probe, displayed driver name, or Java preference alone cannot change what renders the game.

Pinned upstream entry points: [driver bridge](https://github.com/prollynotzjay/ZMOD-Liberty/blob/844795875e22a2dcd953f9b2862961102d7c8528/os/android/app/src/main/java/com/libertyrecomp/DriverBridge.java), [packaged proxy source](https://github.com/prollynotzjay/ZMOD-Liberty/blob/844795875e22a2dcd953f9b2862961102d7c8528/os/android/native/driver_proxy.cpp), [Vulkan instance](https://github.com/prollynotzjay/ZMOD-Liberty/blob/844795875e22a2dcd953f9b2862961102d7c8528/glue/rexglue-sdk-main/src/ui/vulkan/vulkan_instance.cpp). The bundled proxy is the startup path this fork removed; do not put it back as the default.

## Before making a loader change

1. Identify the exact maintainer release and ZIP hash. Inspect the manifest, ARM64 library, dependencies, loader ABI and Android presentation requirements without loading it. A ZIP intended for one emulator can depend on that emulator's loader or presentation glue. A Pixel-tuned name or a Vulkan version alone is not compatibility evidence.
2. Restrict the first trial to one known candidate. [MaliSX2](https://github.com/bmdhacks/malisx2) and [PanVK for Android kbase](https://github.com/zenithblue-oss/panvk-kbase-android) are relevant upstream implementations; this is not evidence that any particular build works on Pixel 9a with GTA IV. Turnip is an Adreno driver, not a Mali candidate.
3. First prove a small test app on the stock Pixel 9a. In a disposable process record the requested and actual driver identity, create a Vulkan instance and device, and present a frame to an Android surface. Verify the features and extensions actually used by the pinned renderer. Enumeration alone will not catch a bad swapchain, image allocation or missing renderer feature. No root, modified system libraries, or phone-wide driver replacement.
4. If the probe passes, feed the selected runtime through ReXGlue's instance/device dispatch from the start of the game process. Do not mix handles or function pointers between loaders. Keep the existing system path unchanged and launch candidates only by explicit opt-in. Do not enable Swappy for the first candidate comparison since it adds another change to presentation.
5. Keep recovery in the launcher. If the custom process crashes or cannot present, report that failure and make **Use system Vulkan** available before relaunch. Test real load, real fallback in a fresh game process, and an identical-scene comparison before calling the switch supported. The active driver must be visible in the launch report, rather than inferred from the ZIP picker.

See the [runtime map](../../docs/gta4/android-runtime.md) for the baseline and performance evidence requirements.
