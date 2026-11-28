import unittest

import pandas as pd

from pandas_example.histogram import FEATURES, aggregate_histograms, local_histograms


class HistogramTests(unittest.TestCase):
    def test_partitioned_histogram_matches_full_histogram(self):
        frame = pd.DataFrame({FEATURES[0]: [4.3, 5.1, 7.9], FEATURES[1]: [2.0, 3.5, 4.4]})
        full = local_histograms(frame)
        rows, counts = aggregate_histograms(
            [local_histograms(frame.iloc[:1]), local_histograms(frame.iloc[1:])]
        )
        self.assertEqual(rows, 3)
        self.assertEqual(counts, {feature: full[feature] for feature in FEATURES})
        self.assertEqual(counts[FEATURES[0]], [0, 0, 1, 1, 0, 0, 1, 0, 0])
        self.assertEqual(counts[FEATURES[1]], [1, 1, 1, 0, 0, 0, 0, 0, 0])

    def test_invalid_report_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Invalid histogram"):
            aggregate_histograms([{"row_count": 1, FEATURES[0]: [0] * 9}])

    def test_out_of_range_measurement_is_rejected(self):
        frame = pd.DataFrame({FEATURES[0]: [10.1], FEATURES[1]: [3.0]})
        with self.assertRaisesRegex(ValueError, "out-of-range"):
            local_histograms(frame)
