"""Local dashboard for the Flower Iris quickstart."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlsplit

from flwr.app import Context, Message, RecordDict
from flwr.supercore.task_identity import TaskIdentity

from .client_app import app as client_app
from .histogram import BIN_EDGES
from .server_app import run_rounds

STATIC = Path(__file__).with_name("static")
RUN_LOCK = Lock()
CLIENTS = (1, 2, 3)


class LocalGrid:
    """Deliver the app's Flower Messages in process and record their journey."""

    def __init__(self, config, events):
        self.events = events
        self.clients = {
            node: Context(1, node, {"partition-id": i, "num-partitions": len(CLIENTS)}, RecordDict(), config)
            for i, node in enumerate(CLIENTS)
        }

    def get_node_ids(self):
        return self.clients.keys()

    def send_and_receive(self, messages: list[Message], *, timeout: float) -> list[Message]:
        if not messages:
            return []
        round_id = int(messages[0].metadata.group_id)
        nodes = sorted(msg.metadata.dst_node_id for msg in messages)
        self.events.append({"type": "query", "round": round_id, "nodes": nodes})
        replies = []
        for msg in sorted(messages, key=lambda msg: msg.metadata.dst_node_id):
            node = msg.metadata.dst_node_id
            reply = client_app(msg, self.clients[node])
            replies.append(reply)
            metrics = reply.content.metric_records["query_results"]
            self.events.append({"type": "reply", "round": round_id, "node": node, "rows": metrics["row_count"]})
        return replies


def simulate(rounds: int, client_count: int) -> dict:
    if not 1 <= rounds <= 5 or client_count not in CLIENTS:
        raise ValueError("Gunakan 1–5 putaran dan 1–3 klien aktif.")
    config = {"num-server-rounds": rounds, "fraction-sample": client_count / len(CLIENTS)}
    events = []
    grid = LocalGrid(config, events)
    context = Context(1, 0, {}, RecordDict(), config)

    def record_result(round_id, rows, histograms):
        events.append({"type": "aggregate", "round": round_id, "rows": rows, "histograms": histograms})

    TaskIdentity.task_id = 1
    TaskIdentity.run_id = context.run_id
    TaskIdentity.node_id = context.node_id
    run_rounds(grid, context, on_result=record_result)
    return {"rounds": rounds, "edges": BIN_EDGES, "events": events}


class DashboardHandler(BaseHTTPRequestHandler):
    def respond(self, status, data, media):
        self.send_response(status)
        self.send_header("Content-Type", media)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, payload):
        self.respond(status, json.dumps(payload).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        path = urlsplit(self.path).path
        assets = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"), "/app.js": ("app.js", "text/javascript")}
        if path not in assets:
            self.send_error(404)
            return
        name, media = assets[path]
        self.respond(200, (STATIC / name).read_bytes(), f"{media}; charset=utf-8")

    def do_POST(self):
        url = urlsplit(self.path)
        if url.path != "/api/run":
            self.send_error(404)
            return
        args = parse_qs(url.query)
        try:
            rounds = int(args.get("rounds", ["3"])[0])
            clients = int(args.get("clients", ["3"])[0])
            if not 1 <= rounds <= 5 or clients not in CLIENTS:
                raise ValueError
        except ValueError:
            self.send_json(400, {"error": "Gunakan 1–5 putaran dan 1–3 klien aktif."})
            return
        try:
            with RUN_LOCK:
                result = simulate(rounds, clients)
        except Exception as exc:
            self.log_error("Simulation failed: %r", exc)
            self.send_json(500, {"error": "Simulasi gagal. Pastikan dataset Iris bisa diunduh dan periksa log terminal."})
            return
        self.send_json(200, result)


def main():
    address = ("127.0.0.1", 8000)
    with ThreadingHTTPServer(address, DashboardHandler) as server:
        print(f"Flower Dashboard: http://{address[0]}:{address[1]}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
