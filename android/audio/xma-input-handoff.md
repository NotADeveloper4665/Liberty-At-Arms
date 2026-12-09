# XMA input handoff repair

Apply xma-input-handoff.patch from the Android upstream checkout root. Run the asset-free host regression with `python3 android/audio/test-xma-handoff.py /path/to/glue/rexglue-sdk-main`. The script compiles the real decoder packet assembly, cursor and reset methods against synthetic inputs, with FFmpeg and guest memory stubbed. It checks bytes sent to the decoder, not decoded PCM or playback.

The same tests failed 15 of 19 cases on the old source and all 19 passed after the fix on T1600. Cases cover both buffer directions, a split header or body, continuation in packet 0 or packet 1, input already present or arriving late, old slot reuse, rejection of an out-of-bounds continuation, reset, and a late split loop end followed by rewind. The Android ARM64 runtime built with NDK r29. APK archive/signature/ABI checks passed. No Pixel gameplay validation yet.

The patch keeps the prefix in per-context decoder storage, carries the correct packet index, and does not submit to FFmpeg until the frame is complete. It does not change Android audio buffers, thread priorities, graphics, or launch settings.