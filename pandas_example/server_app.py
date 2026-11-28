import random
import time
from collections.abc import Callable
from logging import INFO, WARNING

from flwr.app import Context, Message, MessageType, RecordDict
from flwr.common.logger import log
from flwr.serverapp import Grid, ServerApp

from .histogram import BIN_EDGES, aggregate_histograms

app = ServerApp()


def wait_for_nodes(grid: Grid) -> list[int]:
    deadline = time.monotonic() + 60
    while True:
        node_ids = list(grid.get_node_ids())
        if len(node_ids) >= 2:
            return node_ids
        if time.monotonic() >= deadline:
            raise RuntimeError("At least two Flower nodes must be connected")
        time.sleep(1)


@app.main()
def main(grid: Grid, context: Context) -> None:
    run_rounds(grid, context)


def run_rounds(
    grid: Grid,
    context: Context,
    on_result: Callable[[int, int, dict[str, list[int]]], None] | None = None,
) -> None:
    rounds = int(context.run_config["num-server-rounds"])
    fraction = float(context.run_config["fraction-sample"])
    if rounds < 1 or not 0 < fraction <= 1:
        raise ValueError("Use num-server-rounds >= 1 and 0 < fraction-sample <= 1")

    log(INFO, "Histogram bin edges (cm): %s", [round(edge, 3) for edge in BIN_EDGES])
    for round_id in range(1, rounds + 1):
        available = wait_for_nodes(grid)
        selected = random.sample(available, max(1, int(fraction * len(available))))
        messages = [
            Message(
                content=RecordDict(),
                message_type=MessageType.QUERY,
                dst_node_id=node_id,
                group_id=str(round_id),
                ttl=180.0,
            )
            for node_id in selected
        ]
        replies = grid.send_and_receive(messages, timeout=180.0)
        reports = []
        for reply in replies:
            if reply.has_error():
                log(WARNING, "Node %s: %s", reply.metadata.src_node_id, reply.error.reason)
            else:
                reports.append(reply.content.metric_records["query_results"])
        if not reports:
            raise RuntimeError(f"Round {round_id}: no successful client replies")
        rows, histograms = aggregate_histograms(reports)
        log(INFO, "Round %s/%s: %s/%s clients, %s rows", round_id, rounds, len(reports), len(selected), rows)
        for feature, counts in histograms.items():
            log(INFO, "%s: %s", feature, counts)
        if on_result is not None:
            on_result(round_id, rows, histograms)
