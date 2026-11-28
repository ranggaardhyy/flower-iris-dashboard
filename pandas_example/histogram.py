from collections.abc import Iterable, Mapping

import numpy as np
import pandas as pd

FEATURES = ("SepalLengthCm", "SepalWidthCm")
BIN_EDGES = tuple(np.linspace(2.0, 10.0, 10).tolist())


def local_histograms(frame: pd.DataFrame) -> dict[str, int | list[int]]:
    metrics: dict[str, int | list[int]] = {"row_count": len(frame)}
    for feature in FEATURES:
        counts, _ = np.histogram(frame[feature].to_numpy(), bins=BIN_EDGES)
        if counts.sum() != len(frame):
            raise ValueError(f"{feature} contains missing or out-of-range values")
        metrics[feature] = counts.tolist()
    return metrics


def aggregate_histograms(
    reports: Iterable[Mapping[str, object]],
) -> tuple[int, dict[str, list[int]]]:
    total_rows = 0
    bin_count = len(BIN_EDGES) - 1
    totals = {feature: [0] * bin_count for feature in FEATURES}
    for report in reports:
        rows = report.get("row_count")
        if type(rows) is not int or rows < 0:
            raise ValueError("Invalid row count")
        for feature in FEATURES:
            counts = report.get(feature)
            if (
                not isinstance(counts, list)
                or len(counts) != bin_count
                or any(type(count) is not int or count < 0 for count in counts)
                or sum(counts) != rows
            ):
                raise ValueError(f"Invalid histogram for {feature}")
            totals[feature] = [a + b for a, b in zip(totals[feature], counts)]
        total_rows += rows
    return total_rows, totals
