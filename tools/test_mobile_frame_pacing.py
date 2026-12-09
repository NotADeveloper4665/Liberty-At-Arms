import unittest
from mobile_frame_pacing import quantify

class PresentCadenceTest(unittest.TestCase):
    def test_equal_average_distinguishes_cadence(self):
        steady = quantify([round(i*1e9/30) for i in range(121)])
        jittery = quantify([i//2*66_666_667 + (i%2)*16_666_667 for i in range(121)])
        self.assertEqual(steady["mean_fps"], jittery["mean_fps"])
        self.assertEqual(steady["over_target_percent"], 0)
        self.assertEqual(jittery["over_target_percent"], 50)
        self.assertEqual(jittery["p95_interval_ms"], 50)

    def test_no_false_misses_for_rounding(self):
        result = quantify([0, 33_333_334, 66_666_668, 100_000_002], tolerance_ms=0.001)
        self.assertEqual(result["over_target_intervals"], 0)

    def test_rejects_incomplete_or_bad_traces(self):
        for timestamps in ([0, 0, 1], [0, 1], [0, 3, 2]):
            with self.assertRaises(ValueError):
                quantify(timestamps)
        with self.assertRaises(ValueError):
            quantify([0, 1, 2], tolerance_ms=40)

if __name__ == "__main__":
    unittest.main()
