# Mobile texture pack storage

The Linux/Android C++20 storage layer for the [first-run texture pack design](../../../docs/gta4/mobile-texture-pack.md). This component is not yet called by the Android APK. It does not unpack archives, decode textures, or modify the original game.

The future preparation worker and renderer must use an identical canonical source-block sequence and 12-word shape, matching the DXT conversion path's source format, channel/layout flags, dimensions, pitch and mip. The record filename should be derived from both shape and source bytes so different interpretations of the same source bytes don't compete for a slot. The caller supplies a verified installed-content ID (including title update), a converter revision, and a dedicated per-install cache directory in private app storage.

- On prepare, check `Contains` before decoding, and call `Put` only with exact native converter output. A writer lock enforces the payload budget across producers. Finished files survive cancellation; an incomplete temporary file is never readable as a hit. Stop between records when cancellation is requested.
- At runtime, `Copy` requires identity, revision, layout, exact source bytes, output length, and a payload checksum to match. A miss leaves the destination untouched so normal decoding can proceed. A 64-bit filename key alone is not trusted.
- Only the preparation process writes. The size cap counts record bytes, not filesystem allocation overhead. The pack is disposable and must remain local; it is not an APK asset or a replacement Xbox archive.

## Validation

```sh
c++ -std=c++20 -Wall -Wextra -Wconversion -Werror -O2 \
  test_texture_pack.cpp -o /tmp/liberty-test-texture-pack
/tmp/liberty-test-texture-pack
```

The test exercises writes, exact readback after reopening, collisions, changed install/converter, corruption and interrupted-write recovery, fallback without altering output, concurrent writers, size limits, and symlink rejection using synthetic bytes. It does not establish game texture parity.

## Integration gate

The pinned ZMOD installer exposes a validated archive extraction path through `gta4_rpf_extractor.h` and Android JNI. It produces installed game files, not renderer-ready texture descriptors. Select a nested static texture dictionary from the installed base game on the T1600, map its metadata and guest block addressing to the existing native converter, and verify byte equality against an in-engine capture of the same resource before wiring a first-launch button. Leave unsupported or unproven entries to the existing runtime path. Use the renderer's current decoder, not a second implementation.
