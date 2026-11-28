from functools import lru_cache

from flwr.app import Context, Message, MetricRecord, RecordDict
from flwr.clientapp import ClientApp
from flwr_datasets import FederatedDataset
from flwr_datasets.partitioner import IidPartitioner

from .histogram import FEATURES, local_histograms

app = ClientApp()


@lru_cache(maxsize=1)
def iris_federation(num_partitions: int) -> FederatedDataset:
    return FederatedDataset(
        dataset="scikit-learn/iris",
        partitioners={"train": IidPartitioner(num_partitions=num_partitions)},
        seed=42,
    )


@app.query()
def query(msg: Message, context: Context) -> Message:
    partition_id = int(context.node_config["partition-id"])
    num_partitions = int(context.node_config["num-partitions"])
    partition = iris_federation(num_partitions).load_partition(partition_id, "train")
    frame = partition.select_columns(list(FEATURES)).to_pandas()
    metrics = MetricRecord(local_histograms(frame))
    return Message(RecordDict({"query_results": metrics}), reply_to=msg)
