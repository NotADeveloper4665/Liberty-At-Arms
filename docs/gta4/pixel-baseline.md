# Pixel 9a performance baseline

This is a passive capture, not a tuning change. The Pixel must already be
connected and authorized for ADB; the game must be in the foreground. The
test doesn't reset any game settings, write any files to the phone, clear
logcat, or clear SurfaceFlinger's history. If no compatible trace is
available, it fails rather than substituting title FPS for displayed FPS.

## A matched cold/warm run

- Use the same APK, save, short stretch of road and camera view. Keep
  System Vulkan, the regular host pacer (Swappy off), and the existing
  Pixel 9a Stable 30 settings. Leave dynamic resolution off.
- Keep the display's refresh mode, charging state, diagnostics, effects
  and graphics settings fixed. Do not clear shader caches or saves.
  Record whether the shader cache was already warm. Label cold/warm based
  on the actual test conditions, not just the filename.
- Collect 10 seconds at the start, warm up with roughly 15 minutes of
  comparable gameplay, return to the same place and collect again.
  Record any loading screen, level transition or interruption separately.

From the repository root on an authorized test workstation:

```sh
python3 tools/pixel_baseline.py --label cold --title-log --csv cold.csv
# Drive and warm up, then repeat the same section of the route.
python3 tools/pixel_baseline.py --label warm --title-log --csv warm.csv
python3 tools/mobile_frame_pacing.py cold.csv warm.csv
python3 -B -m unittest discover -s tools -p 'test_pixel_baseline.py'
```

Nothing is uploaded. If multiple phones are already connected, use
`--serial` to select the test phone; if multiple eligible game layers
are active, the tool requires you to specify an exact `--layer`. Optional
`--title-log` reads only matching engine-rate records from the running game
process and prints rates, not raw logs. Title FPS is an engine submission
estimate, not an actual-present timestamp. Android thermal status is best
effort; `null` means unavailable. The tool stores pre/post status codes
but does not read GPU clock or collect a per-stage trace.

## Interpreting a valid capture

The tool samples the second column of each single-layer SurfaceFlinger
latency dump, the **actual-present** timestamps. It excludes placeholders,
pre-capture frames and repeated rows. A refresh change or missing overlap
invalidates the capture. If game-layer present timing isn't provided on
this Android build, use a supported system trace and verify its actual
display-present events rather than estimating from queue submissions.

Look at p95/p99 intervals and the percentage exceeding the 30 FPS period
plus the documented tolerance, not just average FPS. If displayed cadence
worsens but title FPS holds, inspect the presenter and display path first.
If both fall, compare thermal status and then measure CPU/GPU/streaming
stages before touching pacing. These are pointers for the next measurement,
not diagnoses. A short sample that does not span the whole drive cannot
prove sustained performance.
