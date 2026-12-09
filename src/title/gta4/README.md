# GTA IV title integration

This directory is reserved for original GTA IV-specific glue for the Xbox 360 recompilation. Put revision-aware startup, title hooks, and title-specific workarounds here once verified. Keep generic Xbox kernel/XAM services, graphics, audio, and input in the shared sibling subsystems. Android lifecycle, permissions, and launcher packaging belong in `android/`.

No GTA IV guest code is linked yet. Put inputs and generated title code in ignored `local/gta4/`, not in this directory. See [revision and boot gates](../../../docs/gta4/bring-up.md).
