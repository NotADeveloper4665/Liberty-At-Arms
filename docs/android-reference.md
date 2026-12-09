# Android reference: GTA IV Beta 0.2

**Decision:** Use [Ayanokoji-io GTA IV Beta 0.2][beta] as the Android
experience reference for our own Xbox 360 **GTA IV → Android ARM64** port.
Red Dead Redemption’s mobile release is the quality benchmark only. The
Android beta is not our source dependency.

The [asset list][assets] has an APK plus GitHub-generated archives. The
[tagged commit][tag] changes a README, and the linked repository does not
publish a buildable Android/runtime source tree or a license for that beta.
We have not verified its exact upstream revision, APK contents, or device
behavior. Do not install the beta in project CI, unpack it into this project,
or treat its changes as available source.

For code and design review, use the separately published
[LibertyRecompAndroid porting notes][port] and [source build guide][build].
These are evidence for the architecture, not proof that Beta 0.2 was built
from that tree. Any source adoption requires verifying the exact component,
revision, license and notices first. This decision adds no imported source
and makes no license change.

## What to carry over for GTA IV

| Area | Liberty-At-Arms requirement |
| --- | --- |
| Launcher and input | Make missing and wrong-revision content actionable before starting native code. Aim for controller hot-plug and optional on-screen controls; use original assets and layout. |
| Local setup | Keep the public APK and hosted CI asset-free. Select user-owned Xbox 360 GTA IV files through Android's document picker. Read with authorized file descriptors or stage into app-private storage. Keep game content, saves, and cache separate. |
| PowerPC and runtime | Build codegen on the host and run a synthetic PPC fixture against its matching runtime on Linux and Android. Then designate one GTA IV revision and log unsupported imports, indirect targets and service behavior. Verify any address or hook against our exact image and do not import generated outputs. |
| GPU | Start with the system Vulkan driver. Record vendor, driver, API, extensions and feature bits; do not treat Turnip as a Mali option. Validate a synthetic draw and eDRAM resolve on stock Mali separately from Adreno. Report a missing required feature instead of silently drawing a black frame. |
| Lifecycle and audio | Test surface recreation after pause/resume and benchmark audio underruns under graphics load. Do not copy title-specific scheduling tweaks without measurements. |

The [open Android port's device notes][devices] describe limited stock Mali
testing on a Pixel 7, separate from its Adreno work. They are not validation
for the Pixel 9a or for our own GTA IV port.

**First acceptance gate:** the launcher starts an asset-free Android ARM64
build, executes the synthetic guest fixture, and reports a useful error if
content is absent. Separately test stock Vulkan feature negotiation, then a
synthetic frame. Leave title boot and hardware parity unverified until there
is evidence from the exact revision and device.

[beta]: https://github.com/Ayanokoji-io/GTA-IV/releases/tag/gta
[assets]: https://github.com/Ayanokoji-io/GTA-IV/releases/expanded_assets/gta
[tag]: https://github.com/Ayanokoji-io/GTA-IV/commit/433f6e647145d07d8295e01ecbc298006500b0c2
[port]: https://github.com/vaduur/LibertyRecompAndroid/blob/main/docs/android/PORTING.md
[build]: https://github.com/vaduur/LibertyRecompAndroid/blob/main/docs/android/BUILDING.md
[devices]: https://github.com/vaduur/LibertyRecompAndroid#device-requirements
