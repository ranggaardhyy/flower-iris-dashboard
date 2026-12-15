# Flower Quickstart: Pandas dan Iris

Contoh analitik federatif yang diadaptasi dari [Flower Hub](https://flower.ai/apps/flwrlabs/quickstart-pandas). Aplikasi ini tidak melatih model. Tiap klien menggunakan partisi IID dari [dataset Iris](https://huggingface.co/datasets/scikit-learn/iris) untuk menghitung histogram panjang dan lebar sepal. Klien mengirim sembilan frekuensi per kolom dan jumlah baris, bukan pengukuran mentah. Server menjumlahkan frekuensi per interval yang sama.

## Dashboard interaktif

Dashboard lokal menampilkan **1 server dan 3 klien**, animasi kueri/balasan, log interaksi, dan histogram hasil agregasi. Ini adalah UI demo yang memanggil `ClientApp` dan `ServerApp` Flower secara in-process; ia tidak mengklaim sebagai Flower SuperGrid Console. Dashboard diperlukan karena Flower open-source lokal tidak menyediakan UI topologi browser bawaan, sedangkan Flower SuperGrid Console adalah layanan hosted untuk federation di SuperGrid.

```powershell
cd flower-iris-dashboard  # sesuaikan dengan nama folder hasil clone
.\.venv\Scripts\python.exe -m pandas_example.dashboard
```

Buka <http://127.0.0.1:8000>. Pilih jumlah putaran dan klien, lalu tekan **Jalankan simulasi**. Dashboard mengambil Iris dari Hugging Face saat pertama kali dijalankan. Jika ingin mengganti port, ubah `address` di `pandas_example/dashboard.py`.

## Versi Streamlit

Dari folder proyek, instal dependensi dan jalankan:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Flower Dashboard berjalan sebagai antarmuka web Streamlit. Simulasi tetap memakai Flower Message API, `ClientApp`, dan logika putaran yang sama dengan `ServerApp`. Setelah simulasi selesai, pilih putaran dan tahap interaksi untuk menyorot kueri atau balasan pada diagram. Hasil ditampilkan per putaran. Ini bukan Flower SuperGrid Console.

Untuk deploy di [Streamlit Community Cloud](https://share.streamlit.io/), pilih repo ini, branch `main`, dan main file path `streamlit_app.py`. Pilih Python 3.12 di **Advanced settings**. Dependensi diinstal dari `requirements.txt`; tidak diperlukan secrets. Aplikasi mengambil dataset Iris publik dari Hugging Face.

## Jalankan simulasi Flower asli

Jika `.venv` belum tersedia, buat dengan Python 3.12. Dari PowerShell:

```powershell
cd flower-iris-dashboard  # sesuaikan dengan nama folder hasil clone
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e '.[simulation]'
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
flwr run . --stream
```

Jika `.venv` sudah disiapkan, cukup jalankan dua baris terakhir dari folder proyek. Folder `Scripts` harus ada di PATH terminal karena Flower menjalankan `flower-superlink` sebagai proses terpisah. Pengunduhan awal dataset memerlukan internet. Mode simulasi memakai Ray; jika Ray bermasalah di Windows, gunakan WSL2: jalankan `python3 -m venv .venv-wsl`, `source .venv-wsl/bin/activate`, `python -m pip install -e '.[simulation]'`, lalu `flwr run . --stream` dari folder proyek.

Saat diuji di Windows, SuperLink lokal gagal dengan kesalahan database `no such table: fab`. Dashboard lokal tidak memakai SuperLink, jadi tetap dapat digunakan. Untuk mencoba runtime Flower penuh, gunakan WSL2.

## Hasil dan konfigurasi

Secara default, server menjalankan tiga putaran dan meminta hasil dari semua klien. Jika tiga klien berhasil menjawab, log menampilkan `3/3 clients, 150 rows` pada tiap putaran. Angka 150 adalah total baris yang dianalisis pada satu putaran, bukan total kumulatif. Histogram masing-masing kolom juga berjumlah 150. Batas interval (dalam cm) dicetak sebelum hasil putaran pertama.

```powershell
flwr run . --run-config 'num-server-rounds=5 fraction-sample=0.5' --stream
```

`fraction-sample` adalah bagian klien yang dipilih secara acak tiap putaran (`0 < fraction-sample <= 1`), dibulatkan ke bawah dengan minimum satu. Jika hanya sebagian klien menjawab, histogram mencakup partisi yang berhasil menjawab saja.

## Proposal penelitian

[Dokumen proposal](docs/proposal/Proposal-Flower-Dashboard.docx) tersedia dalam format Word (.docx) dan [PDF](docs/proposal/Proposal-Flower-Dashboard.pdf); sumber Markdown ada di [proposal.md](docs/proposal/proposal.md). Proposal memuat 10 bagian—latar belakang, research gap, novelty, kerangka matematis, arsitektur, literature review dan meta analysis, serta metrik evaluasi—dengan 30 referensi jurnal Scopus Q1 terverifikasi (2023–2026). Lampiran A mencantumkan ISSN, SJR 2025, dan kuartil setiap jurnal.

## Diagram sistem

Lihat [indeks diagram Flower Dashboard](docs/diagrams/README.md) untuk 10 diagram (UML, DFD, ERD, dan arsitektur) dalam format SVG, beserta sumber PlantUML/Graphviz.

## Uji lokal

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
