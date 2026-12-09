# Fast-driving radio chop: audio queue and device diagnostics

The maintainer still heard radio chop during high-speed driving after the [first audio recovery changes](../../docs/gta4/audio-and-driver-recovery.md). This build addresses a reproduced queue contention defect, not a verified Pixel root cause.

- The game's mixer submits blocks to `SDLAudioDriver::SubmitFrame`. SDL's stream callback previously held that queue's mutex across PCM conversion, the call to `SDL_PutAudioStreamData`, logging and producer credit release. A slow SDL write blocked publishing the game's next block, even though the FIFO did not need to be locked during that write. On the producer side, the old debug queue-depth read also happened outside the mutex.
- The patch keeps the mutex only around borrowing/recycling or publishing a block. Conversion, SDL writes, reporting and credit release are outside it. A dequeued guest block returns exactly one credit even on SDL enqueue failure. Silence returns no guest credit. The existing SDL stream lock still serializes its callback and stream flush.
- The native regression builds the real callback bodies with an injected blocking SDL write. The old implementation prevents the simulated producer from acquiring the queue lock. The new one allows publishing the next block while the write is held, then consumes that block in FIFO order and returns its credit. It also tests silence and failed writes. This proves the contention fix; it does not simulate the Pixel's audio device.
- The AAudio backend already filled silence when its own output ring ran short, but its underflow log was compiled out. The patch counts those missed frames in the native callback and emits a rate-limited warning on the SDL feeder thread. It does not alter AAudio buffering, output mode or timing. An SDL ring underflow is not the same as an Android hardware xrun.

## Reproduce on the Pixel

With the same station, route, speakers/headphones, **System Vulkan**, and **Stable 30**, launch with **Play (Debug Log)**. Note when the radio skips and whether engine sounds or the picture hitch too. Keep pinning, Swappy, and texture-cache state unchanged between runs.

- `audio-guest-starvation`: the SDL stream asked for data but the guest queue was empty; review guest mixer, XMA scheduling and source data.
- `audio-device-underflow`: SDL's AAudio feeder did not have enough data ready for the native callback; review the output feeder and runnable-thread delays.
- Neither event, with radio-only chop: trace radio source/decode before touching host buffering. Silence in a log does not prove the absence of a hardware underrun. The device marker is specific to the AAudio backend.

Apply the two patches over the pinned Android checkout after the first audio recovery patch. Run `python3 test-sdl-queue-progress.py /path/to/sdl_audio_driver.cpp` on the old and new source. Android NDK r29 rebuilt SDL3 and ReXGlue, and exact-APK ABI, JNI exports, 16 KiB alignment and matching signer checks passed. Only the two audio libraries were replaced; renderer, launcher, textures and game content were unchanged. Pixel playback remains unverified.
