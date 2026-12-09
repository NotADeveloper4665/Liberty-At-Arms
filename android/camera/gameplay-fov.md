# Android gameplay camera field of view

The stock Android value is raised by 5 horizontal degrees in the main gameplay view. The underlying camera stores a vertical angle; the setting converts using the effective display aspect. Both the projection builder and first-bind consistency check use the same calculation. The original angle stays authored, so the offset cannot accumulate.

The adjustment is gated by the recognized full-size display camera, the local player state, loading, pause, cutscene activity/preparation, online mode, and the retail aim action. Secondary viewports (phone, radar, reflections, shadows) are excluded by the existing camera hook. No control, audio, frame pacing, draw distance, or rendering preset changes are included. Set `--gta4_gameplay_fov_extra=0` in the title's custom arguments for the previous camera width. Desktop defaults to zero.

## Source and tests

Apply `gameplay-fov.patch` from the pinned Android upstream checkout root. The host test compiles with `g++ -std=c++23 -I /path/to/gta4-recomp/src test-gameplay-fov.cpp`. It checks the horizontal offset at common aspect ratios, no change in excluded contexts, input validation and bounds. The existing aspect geometry regression passed, and the patched camera translation unit compiled with Android release flags on the T1600. In-game camera transitions and any extra frame cost still need a Pixel check.
