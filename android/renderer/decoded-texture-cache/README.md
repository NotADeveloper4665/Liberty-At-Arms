# Experimental decoded texture RAM cache

**Graphics & Controls → Performance → Decoded texture cache** is off by default. Select **On**, save changes, and relaunch. It uses the renderer plugin's init-only `gta4_native_decoded_texture_cache` option. This is a GTA IV change; it contains no RDR implementation or game assets.

The native renderer already checks its resource cache before decoding. This patch targets eligible 2D CPU DXT conversions that reach the decoder again, such as after a texture resource is recreated. It skips known dirty textures, virtual and GPU-produced resources, fonts, 3D, arrays and cubemaps. It gathers only the blocks read by the ordinary converter, in logical row order, and decodes from the same snapshot on a miss. A hit compares the full compressed block bytes in addition to the hash and format/shape key. The existing upload path and draw commands do not change.

The LRU caps stored compressed and decoded bytes at 32 MiB and entries at 128. Individual candidates are capped at 512 KiB encoded and 2 MiB decoded, and small conversions are skipped. No disk writes or Vulkan image handles. The capture speed/byte limits are initial experiment bounds, not a performance recommendation.

Run the synthetic test after applying the patch to the pinned ZMOD tree:

```sh
c++ -std=c++20 -O2 -Wall -Wextra -Werror \
  -I /path/to/zmod/glue/rexglue-sdk-main/src/graphics/gta4_native \
  android/renderer/decoded-texture-cache/test_decoded_texture_cache.cpp -o /tmp/texture-cache-test
/tmp/texture-cache-test
```

The test covers misses without copying, forced hash collision, different shape, exact output copying, LRU promotion/eviction, duplicates, byte budget, disabled storage and counters. Apply `add-cache-setting.py` with the recovery launcher decoded under `decoded/`; rebuild `classes2.dex`. Build `rexgpu-gta4-native` with the baseline Android NDK r29 and verify its ABI against the working APK before replacing the plugin. Keep the previous runtime, custom driver binaries, and title resources unchanged.

For the real check, use [the Pixel baseline procedure](../../../docs/gta4/pixel-baseline.md) on System Vulkan and Stable 30, Swappy off. Compare separate cache-off and cache-on runs, including a repeated warm section within each process. Inspect `gta4-texture-decode-cache` logs (first eligible lookup, then every 128) for hits/misses, evictions, retained bytes, lookup time including gather/copy, and time spent decoding misses. No records can mean no eligible conversions or native informational logging not enabled. Judge the result by displayed frame times, not just cache hits. A hit saves repeat CPU decode work but does not reduce upload bytes, and the cold path has extra work; there is no confirmed Pixel performance gain.
