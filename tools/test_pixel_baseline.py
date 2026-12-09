import unittest
from unittest.mock import patch

from pixel_baseline import Capture, PENDING, get_layer, measure, parse_latency

LAYER = "SurfaceView[com.libertyrecomp/com.libertyrecomp.LibertyActivity](BLAST)#4"
OTHER = "SurfaceView[com.example/com.example.Main](BLAST)#5"
SECOND = LAYER[:-1] + "8"


def dump(*stamps, refresh=16_666_667):
    return f"{refresh}\r\n" + "".join(f"1\t{x}\t2\r\n" for x in stamps)


class PixelBaselineTest(unittest.TestCase):
    def test_uses_only_actual_column_and_discards_placeholders(self):
        self.assertEqual(parse_latency(dump(PENDING, 0, 99, 100, 99)), (16_666_667, {99, 100}))

    def test_rejects_unavailable_or_malformed_history(self):
        for bad in ("", "unsupported", dump(PENDING, 0), "16666667\n1 foo 3"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_latency(bad)

    def test_never_counts_old_or_overlap_twice(self):
        c = Capture(dump(10, 20, 30))
        c.add(dump(20, 30, 40))
        c.add(dump(30, 40, 50, 60))
        self.assertEqual(c.presents, {40, 50, 60})

    def test_rejects_eviction_refresh_change_and_reset(self):
        for bad in (dump(40, 50), dump(20, 40, refresh=8_333_333), dump(10, 20)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Capture(dump(10, 20, 30)).add(bad)

    def test_only_exact_game_layer(self):
        self.assertEqual(get_layer(OTHER + "\n" + LAYER), LAYER)
        with self.assertRaises(ValueError):
            get_layer(OTHER + "\n" + LAYER + "\n" + SECOND)
        self.assertEqual(get_layer(LAYER + "\n" + SECOND, SECOND), SECOND)
        with self.assertRaises(ValueError):
            get_layer(LAYER + "\n" + OTHER, OTHER)

    def test_passive_baseline_without_old_frames_or_title_estimate_mix(self):
        class FakeAdb:
            def __init__(self):
                self.dumps = iter([
                    dump(100_000_000, 133_333_333),
                    dump(133_333_333, 166_666_666, 199_999_999, 233_333_332),
                    dump(233_333_332, 266_666_665),
                ])
                self.titles = iter([{"old": 99.}, {"old": 99., "new": 24.}])
                self.calls = []

            def run(self, *args):
                if args != ("get-state",):
                    raise AssertionError(args)
                return "device"

            def shell(self, *args):
                self.calls.append(args)
                if args == ("dumpsys", "SurfaceFlinger", "--list"):
                    return LAYER
                if args == ("dumpsys", "SurfaceFlinger", "--latency", LAYER):
                    return next(self.dumps)
                raise AssertionError(args)

            def thermal(self):
                return 1

            def title_events(self):
                return next(self.titles)

        adb = FakeAdb()
        with patch("pixel_baseline.time.sleep"), patch(
            "pixel_baseline.time.monotonic", side_effect=(0., 0., .5, 1.)
        ):
            stamps, report = measure(adb, 1., 500, 30, None, "cold", title_log=True)
        self.assertEqual(stamps, [166_666_666, 199_999_999, 233_333_332, 266_666_665])
        self.assertEqual(report["mean_fps"], 30.)
        self.assertEqual(report["title_submission_fps_samples"], [24.])
        self.assertEqual(report["thermal_status_start"], 1)


if __name__ == "__main__":
    unittest.main()
