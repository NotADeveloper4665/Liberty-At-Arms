# First-run mobile texture pack

Status: design, not an implemented installer feature. The existing decoded texture cache is a separate in-memory experiment.

## User flow

Offer **Prepare mobile textures** after successful base-game/Title Update installation and on the first launch of an eligible existing installation. Read the verified installed game files, not the original ISO path, so existing users do not have to reinstall or find the disc image again. Offer **Play now**; preparation can be skipped, cancelled, or resumed in the launcher. Don't transcode during gameplay. Show estimated storage, progress, and a way to delete the pack without touching originals or saves. No network, new storage permissions, or bundled game content.

## First implementation

- Keep the original archives mounted as the source of truth. Use a local sidecar pack, not a modified Xbox archive and not an RDR asset pack.
- Prove the existing installer/asset reader can enumerate a known subset of static 2D texture resources and derive the same source identity and interpretation as the runtime. Reuse the proven GTA IV block decoder and Xbox layout handling. Do not assume every archive entry can be converted from its filename; runtime-generated or modified resources stay out. Start with a small known set and a synthetic fixture, not the entire city. Use trace data to choose the real hot set.
- Write exactly the native-converted bytes for the first parity benchmark. This avoids a second lossy encode but may cost disk and does not save upload bandwidth. Measure pack lookup/read vs. the work it replaces; keep the default path if the disk read costs more than converting. Treat GPU-compressed ASTC as a second experiment only for formats that the actual Vulkan device reports as supported for sampling and the uploader can load. Require visual checks for mip levels, color space, opacity, and normal maps. No global format switch based on GPU name.
- Index by installed content identity (base build/TU, plus asset content identity), full texture layout and interpretation, target format and converter version. Verify byte lengths, offsets and integrity before exposing a hit. Invalidate incompatible entries rather than reusing them after an update. On miss/corruption/incompatible device, use the same original runtime converter. Keep the shader cache separate.
- Estimate free space before work, enforce a hard size budget, checkpoint finished entries, and publish the index only after validated writes. After interruption, resume or discard incomplete work without blocking Play. Neither clean-up nor a failed conversion modifies source files.

## Ship gate

Use asset-free fixtures for parity against runtime output, wrong update and format rejection, corrupt/truncated entries, insufficient space, cancellation/resume, and fallback. Then compare pack off/on on the same Pixel 9a drive at the same settings, both cold and warm. Measure install cost and disk footprint, hit rate, decode and upload time, and displayed p95/p99 frame times. Ship as opt-in only if it removes measured hitches without a visual or startup regression. Leave audio, models, world layout, and the full archive repack outside this first milestone.

References: [runtime map](android-runtime.md), [existing RAM cache](../../android/renderer/decoded-texture-cache/README.md), [RDR mobile analysis](rdr-mobile-native-review.md).
