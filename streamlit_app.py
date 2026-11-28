import logging

import pandas as pd
import streamlit as st
from graphviz import Digraph

from pandas_example.dashboard import RUN_LOCK, simulate

st.set_page_config(page_title="Flower Dashboard — Iris", page_icon="🌸", layout="wide")
st.title("🌸 Analitik Iris dengan Flower")
st.write("Satu server menggabungkan histogram dari tiga klien tanpa menerima pengukuran mentah.")
st.caption("Demo Flower dalam satu proses · Pandas · Iris")


def topology(nodes, event):
    graph = Digraph(graph_attr={"bgcolor": "transparent", "pad": "0.2"})
    graph.attr("node", shape="box", style="rounded,filled", fontname="sans-serif", fontcolor="#182035")
    graph.attr("edge", fontname="sans-serif", fontsize="11")
    graph.node("server", "Server", fillcolor="#ddd6fe")
    for node in (1, 2, 3):
        responding = event["type"] == "reply" and event["node"] == node
        graph.node(str(node), f"Klien {node}\nPartisi {node}", fillcolor="#ccfbf1" if responding else "#f1f5f9")
        if responding:
            graph.edge("server", str(node), dir="back", label="Histogram", color="#059669", fontcolor="#059669", penwidth="2.5")
        elif event["type"] == "query" and node in nodes:
            graph.edge("server", str(node), label="Kueri", color="#7c3aed", fontcolor="#7c3aed", penwidth="2.5")
        else:
            graph.edge("server", str(node), dir="none", style="dashed", color="#a1a1aa")
    return graph


def describe(event):
    if event["type"] == "query":
        clients = ", ".join(str(node) for node in event["nodes"])
        return f"Server → Klien {clients}: kueri histogram"
    if event["type"] == "reply":
        return f"Klien {event['node']} → Server: histogram {event['rows']} baris"
    return f"Server menggabungkan histogram dari {event['rows']} baris"


with st.form("simulation"):
    left, right = st.columns(2)
    rounds = left.selectbox("Jumlah putaran", range(1, 6), index=2)
    clients = right.selectbox("Klien dipilih per putaran", range(1, 4), index=2)
    started = st.form_submit_button("Jalankan simulasi", type="primary")

if started:
    st.session_state.pop("result", None)
    st.session_state.pop("view_round", None)
    for key in list(st.session_state):
        if key.startswith("step_"):
            del st.session_state[key]
    with st.spinner("Memuat Iris dan menjalankan kueri…"):
        try:
            with RUN_LOCK:
                st.session_state.result = simulate(rounds, clients)
        except Exception:
            logging.exception("Simulasi Flower gagal")
            st.error("Simulasi gagal. Coba lagi atau periksa log aplikasi dan akses ke Hugging Face.")

result = st.session_state.get("result")
if not result:
    st.graphviz_chart(topology([], {"type": "idle"}))
    st.info("Jalankan simulasi untuk melihat pertukaran pesan dan hasil agregasi.")
    st.stop()

st.success("Simulasi selesai")
selected_round = st.selectbox("Lihat putaran", range(1, result["rounds"] + 1), key="view_round")
events = [event for event in result["events"] if event["round"] == selected_round]
network, activity = st.columns([3, 2])
with network:
    st.subheader("Topologi federasi")
    step = st.selectbox("Tahap interaksi", range(len(events)), format_func=lambda i: describe(events[i]), key=f"step_{selected_round}")
    st.graphviz_chart(topology(events[0]["nodes"], events[step]))
with activity:
    st.subheader("Log interaksi")
    for i, event in enumerate(events, start=1):
        st.write(f"{i}. {describe(event)}")

aggregate = events[-1]
st.subheader(f"Histogram global · {aggregate['rows']} baris")
edges = result["edges"]
bins = [f"{left:.2f}–{right:.2f}" for left, right in zip(edges, edges[1:])]
features = {"SepalLengthCm": "Panjang sepal", "SepalWidthCm": "Lebar sepal"}
for column, (key, title) in zip(st.columns(2), features.items()):
    with column:
        st.markdown(f"**{title}**")
        chart = pd.DataFrame({"Interval (cm)": bins, "Frekuensi": aggregate["histograms"][key]})
        st.bar_chart(chart, x="Interval (cm)", y="Frekuensi")
