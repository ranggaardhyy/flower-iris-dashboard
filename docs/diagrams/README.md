# Diagram Flower Dashboard — Analitik Iris

Kesepuluh jenis diagram ini mendokumentasikan **dashboard lokal**. Tiga klien adalah tiga node logis dengan konteks dan partisi berbeda, tetapi berbagi satu `ClientApp` dalam proses Python yang sama. Browser memutar ulang peristiwa setelah menerima respons JSON lengkap, bukan menerima stream langsung dari klien.

| No. | Diagram | Yang diperlihatkan |
| --- | --- | --- |
| 1 | [Use Case](svg/01-use-case.svg) | Pengguna mengatur simulasi, menjalankan, dan melihat hasil. |
| 2 | [Activity](svg/02-activity.svg) | Validasi, pemilihan klien, komputasi lokal, agregasi, dan pemutaran hasil. |
| 3 | [State Machine](svg/03-state-machine.svg) | Perubahan status satu eksekusi dari sudut pandang dashboard. |
| 4 | [Class](svg/04-class.svg) | Handler HTTP, kisi lokal, tipe Flower, dan dependensi modul. |
| 5 | [Object](svg/05-object.svg) | Contoh satu putaran berhasil: tiga klien × 50 baris = 150 baris. |
| 6 | [Deployment](svg/06-deployment.svg) | Browser, proses Python di `127.0.0.1:8000`, cache lokal, dan sumber Iris. |
| 7 | [Sequence](svg/07-sequence.svg) | Urutan permintaan HTTP dan pertukaran pesan Flower dalam satu simulasi. |
| 8 | DFD: [Konteks](svg/08-dfd-konteks.svg) · [Level 1](svg/08-dfd-level-1.svg) | Batas sistem dan aliran data dari konfigurasi hingga hasil. |
| 9 | [ERD](svg/09-erd.svg) | Hubungan konseptual antara simulasi, putaran, klien, kueri, balasan, dan agregat. |
| 10 | [Arsitektur](svg/10-arsitektur.svg) | Lima lapisan, tiga klien logis, siklus pesan, dan batas privasi. |

**Catatan:** ERD bukan rancangan database yang sudah diimplementasikan. Data mentah Iris digunakan untuk menghitung histogram di sisi klien logis; agregator hanya menerima frekuensi per bin dan jumlah baris. Dalam demo lokal, hal ini merupakan pemisahan alur data, bukan isolasi proses atau jaminan privasi formal.

Diagram 10 dipakai sebagai Gambar 8.1 pada [proposal penelitian](../proposal/proposal.md). Sumbernya adalah Graphviz DOT, bukan PlantUML.

Sumber PlantUML untuk diagram 1–9 ada di [`source/`](source/). Untuk merender ulang seluruh SVG PlantUML, jalankan dari direktori ini di PowerShell:

```powershell
Get-ChildItem source -Filter *.puml | ForEach-Object {
    java -jar plantuml.jar -charset UTF-8 -tsvg -o ../svg $_.FullName
}
```

Diagram arsitektur dirender dari `source/10-arsitektur.dot` menggunakan Graphviz melalui [Kroki](https://kroki.io/):

```powershell
curl.exe -sS -o "docs\diagrams\svg\10-arsitektur.svg" `
  -X POST -H "Content-Type: text/plain; charset=utf-8" `
  --data-binary "@docs\diagrams\source\10-arsitektur.dot" `
  https://kroki.io/graphviz/svg
```

Jalankan perintah tersebut dari folder `quickstart-pandas` (bukan dari folder ini), atau sesuaikan path-nya.
