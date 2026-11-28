import logging
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from pandas_example.dashboard import CLIENTS, RUN_LOCK, simulate


st.set_page_config(page_title="Flower Dashboard — Iris Lab", page_icon="🌸", layout="wide")
st.html(f"<style>{Path(__file__).with_name('streamlit_style.css').read_text(encoding='utf-8')}</style>")


def topology(event):
    kind = event["type"]
    paths = []
    cards = []
    for node, x in zip(CLIENTS, (110, 300, 490)):
        query = kind == "query" and node in event["nodes"]
        reply = kind == "reply" and node == event["node"]
        color = "#7149c8" if query else "#007e69" if reply else "#c7bdd6"
        fill = "#efe5ff" if query else "#e0f5eb" if reply else "#fffdfd"
        status = "Menerima kueri" if query else "Mengirim histogram" if reply else f"Partisi {node}"
        route = f"M300 85 V115 H{x} V150" if not reply else f"M{x} 150 V115 H300 V85"
        marker = ' marker-end="url(#arrow-query)"' if query else ' marker-end="url(#arrow-reply)"' if reply else ""
        dash = "" if query or reply else ' stroke-dasharray="5 6"'
        paths.append(f'<path d="{route}" stroke="{color}" stroke-width="{3 if marker else 2}" fill="none"{dash}{marker}/>')
        cards.append(f'<rect x="{x-82}" y="156" width="164" height="61" rx="14" fill="{fill}" stroke="{color}"/>'
                     f'<text x="{x}" y="181" class="node-title">Klien {node}</text>'
                     f'<text x="{x}" y="202" class="node-detail">{status}</text>')
    server_status = {"query": "Kueri histogram", "reply": "Menerima balasan", "aggregate": "Agregasi selesai"}.get(kind, "Menunggu simulasi")
    return f'''<div class="iris-network"><svg viewBox="0 0 600 232" role="img" aria-label="Topologi satu server dan tiga klien: {server_status}">
      <defs>
        <marker id="arrow-query" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0 0L7 4L0 8Z" fill="#7149c8"/></marker>
        <marker id="arrow-reply" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0 0L7 4L0 8Z" fill="#007e69"/></marker>
      </defs>
      {''.join(paths)}
      <rect x="207" y="19" width="186" height="61" rx="14" fill="#2c1d48"/>
      <text x="300" y="45" class="node-title server-title">Server Flower</text>
      <text x="300" y="66" class="node-detail server-detail">{server_status}</text>
      {''.join(cards)}
      </svg><div class="iris-legend"><span><i></i>Kueri ke klien</span><span><i></i>Histogram ke server</span></div></div>'''


def describe(event):
    if event["type"] == "query":
        clients = ", ".join(str(node) for node in event["nodes"])
        return f"Server → Klien {clients}: kueri histogram"
    if event["type"] == "reply":
        return f"Klien {event['node']} → Server: histogram {event['rows']} baris"
    return f"Server menggabungkan histogram dari {event['rows']} baris"


def histogram_chart(counts, edges, color, maximum):
    chart = pd.DataFrame({"Bawah": edges[:-1], "Atas": edges[1:], "Frekuensi": counts})
    chart["Interval"] = [f"{left:.2f}–{right:.2f} cm" for left, right in zip(edges, edges[1:])]
    return alt.Chart(chart).mark_bar(color=color, cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        x=alt.X("Bawah:Q", title="Ukuran (cm)", scale=alt.Scale(domain=[edges[0], edges[-1]]), axis=alt.Axis(tickMinStep=1)),
        x2="Atas:Q",
        y=alt.Y("Frekuensi:Q", title="Jumlah baris", scale=alt.Scale(domain=[0, maximum])),
        tooltip=["Interval:N", "Frekuensi:Q"],
    ).properties(height=210)


st.html('''<div class="iris-hero">
  <div class="iris-kicker">FLOWER DASHBOARD <span> / </span> IRIS LAB</div>
  <h1>Satu dataset. Tiga klien.</h1>
  <p>Ikuti cara Flower menggabungkan histogram panjang dan lebar sepal Iris tanpa mengirim pengukuran mentah ke server.</p>
  <div class="iris-tags"><span>Flower Message API</span><span>Pandas</span><span>150 sampel Iris</span></div>
  <div class="iris-bloom" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
</div>''')

with st.form("simulation"):
    st.markdown("#### Konfigurasi simulasi")
    left, right = st.columns(2)
    rounds = left.selectbox("Jumlah putaran", range(1, 6), index=2)
    clients = right.selectbox("Klien dipilih per putaran", range(1, 4), index=2)
    started = st.form_submit_button("Jalankan simulasi", type="primary", icon=":material/play_arrow:")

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
    with st.container(border=True):
        st.subheader("Topologi federasi")
        st.caption("Tiga klien logis, masing-masing dengan satu partisi Iris.")
        st.html(topology({"type": "idle"}))
        st.info("Jalankan simulasi untuk melihat alur kueri, balasan klien, dan hasil agregasi.")
    st.stop()

st.caption("SIMULASI SELESAI · HASIL PER PUTARAN")
selected_round = st.selectbox("Lihat putaran", range(1, result["rounds"] + 1), key="view_round")
events = [event for event in result["events"] if event["round"] == selected_round]
aggregate = events[-1]
metrics = st.columns(3)
metrics[0].metric("Putaran", f"{selected_round} / {result['rounds']}", border=True)
metrics[1].metric("Klien membalas", f"{sum(event['type'] == 'reply' for event in events)} / {len(CLIENTS)}", border=True)
metrics[2].metric("Baris dirangkum", aggregate["rows"], border=True)

network, activity = st.columns([3, 2])
with network.container(border=True):
    st.subheader("Topologi federasi")
    step = st.selectbox("Tahap interaksi", range(len(events)), format_func=lambda i: describe(events[i]), key=f"step_{selected_round}")
    st.html(topology(events[step]))
with activity.container(border=True):
    st.subheader("Log interaksi")
    labels = {"query": "Kueri", "reply": "Balasan", "aggregate": "Agregat"}
    log = ''.join(
        f'<li class="{event["type"]}{" current" if i == step else ""}"'
        f'{" aria-current=\"step\"" if i == step else ""}>'
        f'<span>{i + 1:02} · {labels[event["type"]]}</span>{describe(event)}</li>'
        for i, event in enumerate(events)
    )
    st.html(f'<ol class="iris-log">{log}</ol>')

st.subheader("Histogram global")
st.caption(f"Putaran {selected_round} · {aggregate['rows']} baris. Kedua grafik menggunakan skala frekuensi yang sama.")
maximum = max(max(counts) for counts in aggregate["histograms"].values())
for column, (key, title, color) in zip(st.columns(2), [
    ("SepalLengthCm", "Panjang sepal", "#7950cc"),
    ("SepalWidthCm", "Lebar sepal", "#008471"),
]):
    with column.container(border=True):
        st.markdown(f"**{title}**")
        st.altair_chart(histogram_chart(aggregate["histograms"][key], result["edges"], color, maximum))

st.caption("Flower · Pandas · Dataset Iris | Demo dalam satu proses Python")
