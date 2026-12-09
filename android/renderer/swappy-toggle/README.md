# Swappy launcher switch

The opt-in **Graphics & Controls → Swappy frame pacing (30 FPS)** switch saves immediately. It forwards the explicit setting to the game process on its next launch, after reading `env.txt`. Before the first change, the launcher displays any existing manual opt-in and the game continues to respect it. Once set, either switch position overrides only Swappy; the launcher does not rewrite the environment file or change the frame cap. Use the separate **Pixel 9a – Stable 30** preset for the 30 FPS cap.

This source is for our private Experimental_5-derived Swappy build. Apply `patch-hooks.py` from a workspace with the Pixel preset's decoded launcher in `smali-build`. Assemble the modified `classes2.dex`; compile `SwappyOption.java` against Android SDK 35 for Java 8 and dex it at min API 29; add the helper as `classes4.dex` to an APK already containing our Swappy renderer. The baseline must have exactly the original three DEX files. Align, sign, and verify the output using your own authorized local signing key. Leave all native libraries and other ZIP entries unchanged.

`OptionTest.java` exercises the manual option parser without a device. Android installation and on-device presentation still require testing.
