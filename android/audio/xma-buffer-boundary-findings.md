# GTA IV XMA input buffer boundary findings

The Pixel 9a symptom is intermittent radio chop during fast driving. The installed test APK fixed a lock contention path downstream; this investigation followed the upstream Xbox audio decoder. It found a reproducible packet selection defect but did not reproduce the audible symptom on a phone.

## Reproduced on T1600

The staged ReXGlue `src/audio/xma_context.cpp` looks up the continuation packet for a split XMA frame. When the requested packet index crosses the current input slot, `GetNextPacket` returns the base of the alternate slot regardless of the remaining index, and without checking the alternate slot's packet count. With two packets in the current slot, logical packet 3 must select packet 1 in the alternate slot, not packet 0. The exact production helper was compiled with synthetic 2 KiB packets carrying marker bytes. It picked the wrong packet for logical index 3 and returned packet 0 when asked for an out-of-range packet. A candidate calculation subtracting the current slot count, validating the result against the alternate slot count, and applying the byte offset passed both tests and preserved same-slot, packet-zero, and not-ready behavior. This isolates packet selection, not the whole decoder.

The closely related [Skate 3 port's XMA source](https://github.com/darchap/Skate3-Port/blob/v1.3.4-rc1/third_party/rexglue-sdk/src/audio/xma_context.cpp) uses a slot-and-packet handle for this lookup, including the carried index and a bounds check. Its split-frame patch for the legacy decoder is not a drop-in fix for this GTA IV decoder.

## Recommended repair to test first

Have split-frame assembly and cursor advancement use the same validated slot/index result. A corrective pointer alone is insufficient: the post-decode fallback also reads the first packet of the alternate slot rather than accounting for the logical successor. Compare both joined payload and successor cursor with an equivalent two-packet stream in one slot.

Distinguish a not-yet-published alternate slot from invalid metadata. The current split-length-header path switches away and loses the partial bytes if no successor is available. The split-body path instead records a decode error. For a legitimately late refill, keep the partial frame data in decoder-owned storage if the guest must recycle the previous slot, complete it once the guest publishes the expected continuation, and discard pending state on clear, release, or a new stream generation. Do not block the mixer waiting for I/O or pass a padded partial frame to FFmpeg. Verify late input, invalid offsets, loops, clear/reuse, and both buffer directions in synthetic tests before shipping. Check on the Pixel that the radio and effects remain continuous under the same route; the T1600 lookup test proves a defect, not that the symptom is caused by this defect.
