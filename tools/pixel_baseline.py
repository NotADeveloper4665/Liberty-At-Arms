"""Record actual SurfaceFlinger presents for an already running GTA:IV session."""
import argparse
import csv
import json
import math
import re
import shlex
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from mobile_frame_pacing import quantify

PACKAGE = "com.libertyrecomp"
PENDING = (1 << 63) - 1
TITLE_EVENT = re.compile(r"\btitle-fps:\s*([0-9]+(?:\.[0-9]+)?)\s*\(game frames submitted per second\)")
THERMAL = re.compile(r"^\s*Thermal Status:\s*(\d+)\s*$", re.MULTILINE)


def get_layer(dump, requested=None):
    prefix = f"SurfaceView[{PACKAGE}/"
    layers = sorted({line.strip() for line in dump.splitlines()
                     if line.strip().startswith(prefix) and "(BLAST)" in line})
    if requested is not None:
        if requested not in layers:
            raise ValueError("--layer must be a current GTA:IV SurfaceView BLAST layer")
        return requested
    if len(layers) != 1:
        details = "\n".join(layers)
        raise ValueError(f"expected one GTA:IV game layer, found {len(layers)}"
                         + (f"; select the visible one with --layer:\n{details}" if details
                            else "; bring the running game to the foreground"))
    return layers[0]


def parse_latency(dump):
    lines = dump.splitlines()
    try:
        refresh = int(lines[0])
        if not 0 < refresh <= 1_000_000_000:
            raise ValueError
    except (IndexError, ValueError):
        raise ValueError("SurfaceFlinger did not return a valid refresh period") from None
    rows = set()
    for line in lines[1:]:
        cols = line.split()
        if not cols:
            continue
        if len(cols) != 3 or not all(col.isdecimal() and col.isascii() for col in cols):
            raise ValueError("unexpected SurfaceFlinger latency output")
        actual = int(cols[1])
        if 0 < actual < PENDING:
            rows.add(actual)
    if not rows:
        raise ValueError("no actual-present timestamps; SurfaceFlinger cannot provide a baseline")
    return refresh, rows


class Capture:
    """Require overlap so eviction or a reset cannot turn into fake long frames."""
    def __init__(self, initial_dump):
        self.refresh, self.previous = parse_latency(initial_dump)
        self.watermark = max(self.previous)
        self.presents = set()

    def add(self, dump):
        refresh, current = parse_latency(dump)
        if refresh != self.refresh:
            raise ValueError("display refresh changed during capture; rerun with a fixed display mode")
        if not self.previous & current:
            raise ValueError("SurfaceFlinger samples did not overlap; rerun with --poll-ms 250")
        if max(current) < max(self.previous):
            raise ValueError("SurfaceFlinger frame history reversed; rerun with one game session")
        self.presents.update(stamp for stamp in current if stamp > self.watermark)
        self.previous = current


class Adb:
    def __init__(self, binary, serial):
        self.prefix = [binary] + (["-s", serial] if serial else [])

    def run(self, *args):
        return subprocess.run(self.prefix + list(args), text=True, encoding="utf-8",
                              errors="replace", capture_output=True, timeout=5, check=True).stdout

    def shell(self, *args):
        # adb passes a command string to the remote shell; preserve layer names exactly.
        return self.run("shell", shlex.join(args))

    def thermal(self):
        try:
            status = THERMAL.search(self.shell("dumpsys", "thermalservice"))
        except (subprocess.SubprocessError, OSError):
            return None
        return int(status.group(1)) if status else None

    def title_events(self):
        try:
            pid = self.shell("pidof", PACKAGE + ":game").strip()
            if not pid.isascii() or not pid.isdecimal():
                return {}
            dump = self.run("logcat", "-d", "--pid", pid, "-v", "monotonic",
                            "-s", "LibertyRecomp:W")
            return {line: float(match.group(1)) for line in dump.splitlines()
                    if (match := TITLE_EVENT.search(line))}
        except (subprocess.SubprocessError, OSError):
            return {}


def measure(adb, seconds, poll_ms, fps, requested_layer, label, title_log=False):
    state = adb.run("get-state").strip()
    if state != "device":
        raise ValueError("ADB does not see one already-authorized device")
    layer = get_layer(adb.shell("dumpsys", "SurfaceFlinger", "--list"), requested_layer)
    def read():
        return adb.shell("dumpsys", "SurfaceFlinger", "--latency", layer)

    thermal_start = adb.thermal()
    before_title = adb.title_events() if title_log else {}
    capture = Capture(read())
    utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
    end = time.monotonic() + seconds
    while True:
        remaining = end - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(remaining, poll_ms / 1000))
        capture.add(read())
    after_title = adb.title_events() if title_log else {}
    get_layer(adb.shell("dumpsys", "SurfaceFlinger", "--list"), layer)
    thermal_end = adb.thermal()
    stamps = sorted(capture.presents)
    result = quantify(stamps, target_fps=fps)
    result.update(label=label, captured_utc=utc, layer=layer,
                  display_period_ms=round(capture.refresh / 1e6, 3),
                  thermal_status_start=thermal_start, thermal_status_end=thermal_end)
    if title_log:
        result["title_submission_fps_samples"] = [
            rate for line, rate in after_title.items() if line not in before_title
        ]
        result["title_note"] = ("Engine estimates reported during sampling; not presented FPS. "
                                "An empty list means no usable title-fps log events.")
    if result["captured_seconds"] < seconds * 0.8:
        result["coverage_warning"] = ("Presented timestamps span less than 80% of the requested "
                                      "window; inspect start/finish stalls before comparing.")
    return stamps, result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--adb", default="adb", help="path to installed ADB executable")
    p.add_argument("--serial", help="select an already-authorized ADB device")
    p.add_argument("--layer", help="select exact game layer when multiple are present")
    p.add_argument("--seconds", type=float, default=10)
    p.add_argument("--poll-ms", type=int, default=500)
    p.add_argument("--fps", type=float, default=30)
    p.add_argument("--label", choices=("cold", "warm"), required=True)
    p.add_argument("--title-log", action="store_true", help="include title-fps samples if logged")
    p.add_argument("--csv", type=Path, help="write local present_ns CSV (must not already exist)")
    args = p.parse_args()
    if not math.isfinite(args.seconds) or not 2 <= args.seconds <= 60:
        p.error("--seconds must be from 2 to 60")
    if not 100 <= args.poll_ms <= 500:
        p.error("--poll-ms must be from 100 to 500")
    if not math.isfinite(args.fps) or not 0 < args.fps <= 1000:
        p.error("--fps must be positive and no greater than 1000")
    try:
        stamps, result = measure(Adb(args.adb, args.serial), args.seconds, args.poll_ms, args.fps,
                                 args.layer, args.label, args.title_log)
        if args.csv:
            with args.csv.open("x", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(["present_ns"])
                writer.writerows([stamp] for stamp in stamps)
    except subprocess.CalledProcessError as error:
        p.exit(2, f"ADB command failed: {(error.stderr or '').strip() or error.returncode}\n")
    except (subprocess.TimeoutExpired, OSError, ValueError) as error:
        p.exit(2, f"No baseline: {error}\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
