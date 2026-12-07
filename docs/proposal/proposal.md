# Flower Dashboard: Purwarupa Visual Analytics Federatif untuk Agregasi Histogram Iris Berbasis Flower Message API

**Proposal Penelitian**

| | |
| --- | --- |
| Objek studi | `ranggaardhyy/flower-iris-dashboard` |
| Repositori | <https://github.com/ranggaardhyy/flower-iris-dashboard> |
| Demo | <https://ranggaardhyy-flower-iris-dashboard-streamlit-app-vlvh7r.streamlit.app/> |
| Jenis artefak | Perangkat lunak riset (*design science artifact*) |
| Bidang | Federated analytics, visual analytics, rekayasa perangkat lunak |
| Tanggal | 7 Desember 2026 |

> **Ringkasan.** Penelitian ini merancang, mengimplementasikan, dan mengevaluasi **Flower Dashboard**, yaitu purwarupa visual analytics federatif lokal untuk agregasi histogram dataset Iris. Berbeda dari demo *federated learning* yang berpusat pada kurva akurasi model, artefak ini mengekspos siklus **kueri–balasan–agregasi** pada tingkat pesan Flower yang sesungguhnya: `ServerApp` memilih klien, mengirim `Message` bertipe `QUERY`, `ClientApp` menghitung histogram lokal, dan agregator menjumlahkan frekuensi per bin. Tiga klien diperlakukan sebagai peran logis dalam satu proses Python dengan partisi IID 50 baris; hanya jumlah baris dan 18 frekuensi per klien yang melintasi batas privasi logis. Penelitian menggunakan *design science research* dengan empat pertanyaan: (i) bagaimana merancang artefak yang *faithful* terhadap API Flower namun dapat dijalankan dengan satu perintah; (ii) sejauh mana agregasi mempertahankan eksaktitas; (iii) bagaimana biaya komunikasi dan permukaan *disclosure* berubah; (iv) bagaimana usability dan pemahaman alur dapat diukur. Evaluasi mencakup uji eksaktitas, pengukuran latensi dan payload, audit skema pesan, studi usability, dan checklist dashboard. Luaran berupa artefak *open-source*, *design principles*, dan protokol evaluasi yang dapat direproduksi.

---

## 1. Latar Belakang Masalah

### 1.1 Dari data terpusat ke analitik terdistribusi

Data ilmiah, klinis, dan pendidikan tumbuh dalam silo organisasi yang berbeda. Mengumpulkannya ke satu lokasi sering kali tidak mungkin atau tidak diinginkan karena batasan regulasi, kepentingan komersial, dan risiko kebocoran. *Federated learning* (FL) muncul sebagai paradigma yang memindahkan komputasi ke data, bukan data ke komputasi: beberapa klien melatih model secara lokal dan hanya bertukar pembaruan model melalui koordinator [1]. Dalam varian terdesentralisasi, koordinator tunggal bahkan dihilangkan sehingga klien berbagi pembaruan secara *peer-to-peer* [2].

Namun, literatur FL sangat didominasi oleh pelatihan model. Padahal banyak pertanyaan analitik tidak memerlukan model: menghitung distribusi, rata-rata, kuantil, atau histogram sudah cukup untuk mendukung keputusan. Kelas persoalan ini disebut *federated analytics* (FA), yaitu penghitungan statistik dan kueri analitik atas data yang tetap berada di sumbernya [3]. Pergeseran dari *model-centric* ke *analytics-centric* penting karena mengubah antarmuka, jaminan privasi, dan metrik keberhasilan yang relevan.

Tantangan teknisnya tidak hilang. Heterogenitas data, jumlah sampel, dan kemampuan perangkat membuat agregasi tidak lagi sederhana [1], [4]. Distribusi non-IID dapat membuat model atau statistik global tidak stabil [4]. Evaluasi pun tidak cukup berhenti pada akurasi: generalisasi, *robustness*, dan *fairness* perlu dilaporkan secara terpisah [5]. Survei sistematis memperlihatkan bahwa bidang ini terus berkembang cepat, tetapi masih terkonsentrasi pada aspek algoritmik [6]. Kebutuhan komputasi di tepi jaringan dan visi 6G menambah tekanan agar analitik federatif berjalan hemat sumber daya [7]. Integrasi dengan teknik *privacy-preserving computation*—*differential privacy*, *secure multi-party computation*, dan *homomorphic encryption*—menjadi arus utama untuk menutup celah privasi [8].

### 1.2 Privasi bukan properti otomatis

Salah satu miskonsepsi yang paling sering muncul adalah anggapan bahwa FL otomatis privat karena data mentah tidak dikirim. Literatur keamanan menunjukkan sebaliknya. Serangan *model poisoning* dapat merusak integritas agregat meskipun data tidak pernah berpindah [9]. *Differential privacy* (DP) dapat ditambahkan, tetapi menimbulkan trade-off antara utilitas dan jaminan formal; sebagai contoh, FL terpersonalisasi dengan DP dan jaminan konvergensi menunjukkan bahwa privasi dan kualitas model harus dirancang bersama [10]. Pada aliran data kontinu, sampling dan publikasi statistik dengan DP memerlukan mekanisme jendela geser agar anggaran privasi tidak habis [11].

*Fairness* dan privasi juga saling berinteraksi: melindungi atribut sensitif dapat mempersulit audit keadilan, sedangkan mengungkap atribut tersebut menambah risiko [12]. Serangan *backdoor* pada FL nirkabel memperlihatkan bahwa kanal komunikasi dan proses agregasi merupakan permukaan serangan tersendiri [13]. Yang paling menusuk, serangan *gradient inversion* berhasil merekonstruksi informasi visual dari pembaruan gradien, sehingga klaim “data tidak dikirim” tidak otomatis berarti “informasi tidak bocor” [14].

Kompleksitas bertambah ketika data terpartisi secara vertikal (fitur berbeda pada pihak berbeda) [15], ketika strategi agregasi dipilih [16], dan ketika klien harus dipilih secara adil dan efisien [17]. Aplikasi medis memperlihatkan konsekuensi nyata: FL menjanjikan kolaborasi lintas rumah sakit, tetapi tata kelola, heterogenitas, dan validasi klinis tetap menjadi hambatan [18].

### 1.3 Domain aplikasi yang menuntut transparansi

Kebutuhan transparansi paling terasa pada domain berisiko tinggi. Pada *Internet of Medical Things*, data fisiologis harus dianalisis tanpa meninggalkan perangkat atau penyedia layanan [19]. Pada data industri, privasi dan keamanan big data melibatkan rantai pasok yang panjang dan aktor yang saling tidak percaya [20]. Pada pencitraan medis, FL memungkinkan pelatihan lintas institusi, tetapi kualitas dan privasi citra harus diaudit [21]. Pada saat yang sama, ketidakadilan distribusi manfaat dapat memperburuk kesenjangan, sehingga FL yang sadar keadilan diperlukan [22].

Di semua domain ini, pertanyaan “apa sebenarnya yang dikirim ke server?” bukan detail teknis, melainkan pertanyaan tata kelola. Tanpa jawaban yang dapat diverifikasi, klaim privasi berubah menjadi *privacy washing*.

### 1.4 Dari model-centric ke human-centric visualization

Komunitas visual analytics telah lama menekankan bahwa sistem analitik perlu mendukung *sensemaking*, bukan sekadar menampilkan angka. PhenoFlow menunjukkan bagaimana agen LLM dan visualisasi interaktif membantu ahli mengeksplorasi dataset stroke yang besar dan kompleks [23]. ProvenanceWidgets memperlihatkan bahwa elemen kontrol antarmuka dapat sekaligus melacak dan menampilkan asal-usul analitik, sehingga pengguna dapat memahami bagaimana suatu hasil terbentuk [24]. Curio mengusulkan kerangka *dataflow* untuk analitik visual kolaboratif di perkotaan, dengan penekanan pada koordinasi antar-analis dan repositori artefak [25].

Pada domain pendidikan, checklist untuk merancang, mengimplementasikan, dan mengevaluasi *learning analytics dashboard* (LAD) telah tersedia [26]. Studi empiris menunjukkan bahwa dashboard yang dirancang dengan baik dapat meningkatkan keterlibatan mahasiswa [27], sedangkan penelitian terbaru menunjukkan bahwa agen AI generatif dan *scaffolding* dapat meningkatkan pemahaman mahasiswa terhadap visualisasi analitik pembelajaran [28]. Temuan ini relevan karena dashboard federatif juga merupakan artefak sosioteknis: keberhasilannya tidak hanya ditentukan oleh kebenaran komputasi, tetapi juga oleh apakah pengguna memahami apa yang mereka lihat.

### 1.5 Platform nyata dan kesenjangan bukti

Federated analytics sudah dipakai pada skala produksi. Platform global untuk data dunia nyata di bidang kesehatan menunjukkan bahwa kueri federatif lintas institusi dapat dioperasikan untuk penelitian [29]. Di sisi jaringan, FA dipandang sebagai kemampuan penting untuk 6G karena memungkinkan telemetri dan analitik tanpa sentralisasi data [30].

Namun, platform semacam itu bersifat tertutup, mahal, dan sulit dijadikan objek pembelajaran. Di sisi lain, demo akademik sering kali berupa *notebook* atau skrip yang tidak memperlihatkan alur pesan, tidak memiliki antarmuka, dan tidak dapat direproduksi di laptop mahasiswa. Kesenjangan inilah yang menjadi titik tolak penelitian ini: **bagaimana merancang artefak lokal yang tetap menggunakan semantik pesan Flower yang sesungguhnya, tetapi cukup ringan untuk dijalankan, diamati, dan dievaluasi secara ilmiah?**

### 1.6 Objek studi dan fakta awal

Objek studi adalah repositori `flower-iris-dashboard`, sebuah dashboard Streamlit yang menjalankan simulasi analitik federatif atas dataset Iris. Artefak ini tidak melatih model. Tiga klien logis—masing-masing memegang partisi IID 50 baris—menghitung histogram panjang dan lebar sepal, lalu mengirim jumlah baris dan sembilan frekuensi per fitur ke server. Server menjumlahkan frekuensi pada batas bin yang sama.

Beberapa fakta awal yang sudah terukur pada prototipe dirangkum pada Tabel 1.1. Angka-angka ini berfungsi sebagai *baseline* untuk evaluasi, bukan sebagai klaim generalisasi.

**Tabel 1.1 Fakta awal artefak (pengukuran pada mesin pengembangan)**

| Aspek | Nilai | Catatan |
| --- | --- | --- |
| Klien logis | 3 | Satu `ClientApp`, tiga `Context` berbeda |
| Baris per klien | 50 | Partisi IID dari *split* latih Iris |
| Baris per putaran | 150 | 3 × 50, bukan kumulatif |
| Fitur | 2 | `SepalLengthCm`, `SepalWidthCm` |
| Bin | 9 | `BIN_EDGES = linspace(2.0, 10.0, 10)` |
| Uji unit | 3 | Eksaktitas, validasi laporan, validasi rentang |
| Latensi 3 putaran | ≈0,0153 s (median 5 ulangan) | In-process, cache dataset panas, tanpa jaringan |
| Balasan logis | ≈93 B per klien | Proyeksi JSON record metrik, bukan byte pada kabel |
| Total balasan | ≈279 B untuk 3 klien | 3 × 93 B |
| CSV mentah | ≈1.434 B | 3 partisi × 50 baris × 2 fitur |
| Reduksi payload logis | ≈80,5% | 1 − 279/1.434 |

> **Catatan metodologis.** Latensi diukur setelah dataset berada di cache dan tanpa serialisasi jaringan. Payload dihitung dari serialisasi JSON record metrik untuk keperluan antarmuka, bukan dari ukuran Protobuf pada kabel. Keduanya harus dibaca sebagai *proxy* yang konsisten, bukan sebagai benchmark produksi.

### 1.7 Rumusan masalah

Berdasarkan latar belakang di atas, penelitian ini merumuskan empat pertanyaan:

- **RQ1 (Desain).** Bagaimana merancang dashboard analitik federatif lokal yang mempertahankan semantik `Message`, `ClientApp`, dan `ServerApp` Flower, tetapi dapat dijalankan dengan satu perintah tanpa broker, cloud, atau proses terpisah?
- **RQ2 (Kebenaran).** Sejauh mana agregasi histogram mempertahankan eksaktitas dan integritas ketika seluruh klien berpartisipasi, dan apa yang berubah ketika hanya sebagian klien dipilih?
- **RQ3 (Efisiensi dan disclosure).** Bagaimana biaya komunikasi dan permukaan *disclosure* artefak dibandingkan dengan pengiriman data mentah, serta di mana batas klaim privasinya?
- **RQ4 (Usability dan pemahaman).** Bagaimana pengguna mempersepsikan dan memahami alur kueri–balasan–agregasi ketika berinteraksi dengan dashboard, dan sejauh mana artefak dapat direproduksi di lingkungan yang berbeda?

## 2. Pentingnya Masalah Diselesaikan

### 2.1 Nilai ilmiah: dari klaim ke bukti yang dapat diperiksa

FL dan FA menghasilkan banyak klaim arsitektural: “data tidak pernah meninggalkan klien”, “agregasi aman”, “sistem dapat diskalakan”. Klaim semacam itu hanya dapat dinilai jika ada artefak yang memperlihatkan pesan apa yang dikirim, field apa yang diterima server, dan bagaimana hasil agregat terbentuk. Tanpa transparansi pada tingkat pesan, peneliti lain hanya dapat menilai makalah dari deskripsi, bukan dari perilaku sistem.

Penelitian ini penting karena menjadikan **batas data** sebagai objek yang dapat diamati, bukan sekadar objek yang diklaim. Setiap balasan klien memiliki skema yang eksplisit—`row_count` dan dua vektor frekuensi—sehingga auditor dapat menjawab pertanyaan: apakah ada nilai mentah yang melintasi batas? Apakah jumlah frekuensi konsisten dengan jumlah baris? Apakah agregat dapat dilacak ke putaran dan klien tertentu?

### 2.2 Nilai praktis: debugging dan audit sistem federatif

Sistem federatif sulit di-*debug* karena kegagalan dapat berasal dari data, klien, jaringan, atau agregator. Log teks jarang cukup untuk memahami urutan kejadian. Dashboard yang menampilkan topologi, log peristiwa, dan hasil per putaran mempersingkat jarak antara gejala dan akar masalah. Ketika satu klien gagal menjawab, pengguna dapat melihat klien mana yang tidak mengirim balasan, berapa baris yang hilang, dan bagaimana agregat berubah. Kemampuan ini relevan untuk praktisi yang membangun sistem federatif di organisasi dengan data sensitif [8], [29].

### 2.3 Nilai pendidikan: menghadirkan konsep abstrak

Bagi mahasiswa dan peneliti baru, FL sering diajarkan sebagai diagram konseptual: ada server, ada klien, ada model global. Konsep seperti *client sampling*, *message passing*, *aggregation*, dan *data minimization* tetap abstrak sampai mahasiswa melihatnya terjadi. Artefak ini menyediakan *threshold experience*: pengguna memilih jumlah klien, melihat kueri menyebar, melihat balasan kembali, dan melihat histogram berubah. Karena menggunakan objek Flower yang nyata, pengalaman tersebut tidak berhenti sebagai animasi, tetapi terhubung ke API yang akan mereka gunakan dalam kode.

Checklist LAD menekankan pentingnya tujuan pembelajaran, umpan balik, dan evaluasi yang eksplisit [26]. Dashboard federatif dapat mengadopsi prinsip yang sama: setiap tampilan harus memiliki tujuan, setiap angka harus dapat ditelusuri, dan setiap klaim harus diuji. Studi tentang efektivitas LAD [27] serta peran *scaffolding* dan agen AI [28] menunjukkan bahwa desain antarmuka memiliki dampak nyata terhadap pemahaman, bukan hanya terhadap estetika.

### 2.4 Nilai tata kelola: minimisasi data yang dapat diaudit

Prinsip minimisasi data menuntut agar hanya data yang diperlukan untuk tujuan tertentu yang diproses. Pada histogram federatif, data yang diperlukan server hanyalah frekuensi per bin dan jumlah baris. Artefak ini menunjukkan bahwa prinsip tersebut dapat diwujudkan pada tingkat skema pesan: server tidak memiliki field untuk nilai mentah. Meskipun demikian, minimisasi bukan jaminan privasi formal. Histogram tetap dapat membocorkan informasi, terutama pada bin dengan frekuensi rendah atau ketika penyerang memiliki pengetahuan latar. Karena itu, penelitian ini secara eksplisit memisahkan **minimisasi data** (yang diimplementasikan) dari **jaminan privasi formal** (yang belum diimplementasikan) dan merumuskan DP sebagai ekstensi pada Bagian 7.

### 2.5 Tabel pemangku kepentingan

**Tabel 2.1 Pemangku kepentingan dan konsekuensi jika masalah tidak diselesaikan**

| Pemangku kepentingan | Kebutuhan | Jika masalah tidak diselesaikan |
| --- | --- | --- |
| Peneliti FL/FA | Memeriksa perilaku pesan dan agregasi | Klaim arsitektural sulit direplikasi; diskusi berhenti pada level konseptual |
| Pendidik | Artefak konkret untuk mengajarkan FA | Konsep *message passing* dan *data minimization* tetap abstrak |
| Praktisi | Debug dan audit alur data | Kesalahan konfigurasi dan kebocoran skema tidak terdeteksi dini |
| Auditor/tata kelola | Melihat field yang melintasi batas | Klaim privasi tidak dapat diverifikasi secara independen |
| Pengembang framework | Umpan balik ergonomi API | Friksi integrasi tidak terdokumentasi |

---

## 3. Research Gaps

### 3.1 G1 — Bias model-centric dalam literatur dan alat

Dari 30 artikel yang dikodifikasi pada Bagian 9, 18 di antaranya adalah survei/review/posisi, 5 metode, 3 sistem, 2 studi empiris, 1 platform, dan 1 checklist. Tidak ada satu pun yang menyajikan dashboard interaktif yang (i) menggunakan `Message` Flower nyata, (ii) menghitung statistik federatif, dan (iii) menyertakan *provenance* per klien. Literatur tentang FL umumnya membahas model, sedangkan literatur tentang FA membahas taksonomi dan teknik [3], bukan antarmuka pengguna. Ini adalah celah pertama: **FA kurang dilayani oleh artefak human-facing**.

### 3.2 G2 — Hambatan infrastruktur untuk reproduksi

Demo FL yang “realistis” biasanya membutuhkan SuperLink, Ray, beberapa proses, atau cloud. Di Windows, ketergantungan pada proses terpisah dan basis data internal dapat menjadi sumber kegagalan yang tidak terkait dengan materi pembelajaran. Akibatnya, mahasiswa menghabiskan waktu untuk memperbaiki lingkungan, bukan untuk memahami konsep. Artefak yang dapat dijalankan dalam satu proses Python—tetapi tetap memakai objek framework yang nyata—menawarkan jalan tengah yang belum banyak dieksplorasi.

### 3.3 G3 — Mock vs objek nyata

Banyak visualisasi pendidikan menggunakan pesan tiruan atau animasi yang tidak terhubung ke API framework. Pendekatan ini mudah dibuat, tetapi menyembunyikan detail penting: tipe pesan, `group_id`, `reply_to`, `RecordDict`, `MetricRecord`, dan penanganan error. Akibatnya, pengguna dapat memahami “cerita” federasi tetapi tidak dapat memetakannya ke kode. Celahnya adalah **fidelity implementasi**: seberapa jauh artefak mempertahankan semantik API sambil tetap sederhana?

### 3.4 G4 — Batas privasi yang tidak terlihat

Survei privasi FL membahas DP, MPC, dan HE [8], [10]–[14], tetapi pembahasan tersebut jarang diterjemahkan menjadi indikator yang dapat dilihat pengguna. Dashboard biasanya menampilkan akurasi, bukan skema data. Padahal pertanyaan “field apa yang dikirim?” adalah pertanyaan pertama yang diajukan auditor. Celahnya adalah **observability of the privacy boundary**: belum ada artefak yang menampilkan, secara eksplisit dan dapat diuji, bahwa hanya statistik ringkas yang melintasi batas.

### 3.5 G5 — Evaluasi dashboard federatif yang lemah

Checklist LAD menyediakan kerangka evaluasi yang matang [26], dan studi empiris menunjukkan pentingnya mengukur keterlibatan serta pemahaman [27], [28]. Namun, dashboard FL/FA jarang dievaluasi dengan kerangka tersebut. Evaluasi sering berhenti pada “demo berjalan” atau “grafik tampil”. Celahnya adalah **protokol evaluasi campuran** yang menggabungkan kebenaran komputasi, efisiensi, audit privasi, usability, dan reproduksibilitas.

### 3.6 Ringkasan gap dan posisi penelitian

**Tabel 3.1 Research gap, bukti, dan cara penelitian ini menjawabnya**

| Gap | Bukti | Konsekuensi | Dijawab oleh |
| --- | --- | --- | --- |
| G1 Model-centric | 18/30 korpus berupa survei; 3 sistem | FA jarang punya artefak human-facing | RQ1, RQ4 |
| G2 Infrastruktur berat | Demo FL lazim memakai proses/cloud | Sulit direproduksi di laptop | RQ1, RQ4 |
| G3 Mock vs nyata | Animasi sering tidak memakai objek framework | Pemahaman tidak transfer ke kode | RQ1, RQ2 |
| G4 Batas privasi tak terlihat | Privasi dibahas di level protokol | Klaim sulit diaudit | RQ3 |
| G5 Evaluasi lemah | Checklist LAD belum dipakai luas | Klaim usability tidak berbasis bukti | RQ4 |

Dengan demikian, kontribusi penelitian ini bukan algoritma baru, melainkan **integrasi yang belum ada**: artefak lokal yang memakai objek Flower nyata, mengekspos batas data, menyediakan provenance, dan dievaluasi dengan protokol campuran.

---

## 4. Motivasi dan Tujuan Penelitian

### 4.1 Motivasi

Motivasi utama penelitian ini bersifat ganda. Secara **intelektual**, ada ketegangan menarik antara kesederhanaan demo dan kompleksitas sistem federatif nyata. Demo yang terlalu sederhana kehilangan fidelity; sistem yang terlalu realistis kehilangan keterbacaan. Pertanyaan desainnya adalah: di mana titik keseimbangan yang menghasilkan pemahaman tanpa menyesatkan?

Secara **praktis**, artefak ini lahir dari kebutuhan untuk mengajar dan menguji analitik federatif di lingkungan terbatas. Pengembangannya menunjukkan bahwa Flower dapat dipakai sebagai *library* in-process, bukan hanya sebagai runtime terdistribusi. Temuan ini membuka kemungkinan penggunaan Flower untuk prototipe cepat, pengujian unit, dan materi pembelajaran.

Secara **metodologis**, penelitian ini ingin menunjukkan bahwa artefak perangkat lunak dapat dievaluasi secara rigorous tanpa harus menjadi produk komersial. Kebenaran histogram, ukuran payload, skema pesan, waktu penyelesaian tugas, dan skor SUS adalah metrik yang dapat diukur, dilaporkan dengan interval kepercayaan, dan direproduksi.

### 4.2 Tujuan penelitian

- **O1 — Desain.** Merancang arsitektur dashboard yang memisahkan presentasi, orkestrasi, komunikasi, klien logis, dan data, dengan batas privasi yang eksplisit.
- **O2 — Implementasi.** Membangun artefak yang menggunakan `Message`, `ClientApp`, `ServerApp`, `Context`, `RecordDict`, dan `MetricRecord` Flower secara nyata, serta dapat dijalankan dengan satu perintah.
- **O3 — Formalisasi dan verifikasi.** Merumuskan model matematis histogram federatif, membuktikan eksaktitas pada partisipasi penuh, dan menganalisis estimator sampling serta batas payload.
- **O4 — Pengukuran.** Mengukur latensi, throughput, ukuran payload, reduksi data, dan permukaan *disclosure* dibandingkan pengiriman mentah.
- **O5 — Evaluasi manusia.** Mengukur usability, beban kognitif, keberhasilan tugas, dan pemahaman alur dengan instrumen tervalidasi.
- **O6 — Reproduksi dan sintesis.** Menguji reproduksibilitas di beberapa lingkungan dan merumuskan *design principles* yang dapat dipakai ulang.

### 4.3 Hipotesis kerja

Hipotesis berikut bersifat direktif, bukan klaim final:

- **H1.** Pada partisipasi penuh dan laporan yang valid, agregat histogram sama persis dengan histogram yang dihitung atas gabungan partisi (akurasi 100%).
- **H2.** Payload logis artefak lebih kecil dari CSV mentah dengan reduksi minimal 70%.
- **H3.** Skema balasan tidak mengandung nilai pengukuran mentah (0 field).
- **H4.** Skor SUS pengguna berada pada atau di atas rata-rata industri (≥ 68).
- **H5.** Tingkat keberhasilan tugas pengguna ≥ 90% pada tugas membaca alur dan membandingkan putaran.
- **H6.** Tingkat keberhasilan reproduksi pada lingkungan bersih ≥ 95%.

### 4.4 Ruang lingkup dan non-tujuan

**Termasuk ruang lingkup:** satu proses Python, tiga klien logis, dataset Iris, dua fitur, histogram sembilan bin, antarmuka Streamlit dan HTTP lokal, serta evaluasi pada pengguna dewasa.

**Di luar ruang lingkup:** pelatihan model, data non-IID, FL vertikal, jaringan lintas perangkat nyata, implementasi DP atau *secure aggregation*, jaminan privasi formal, skalabilitas ribuan klien, dan kesesuaian regulasi tertentu. Artefak ini juga **bukan** Flower SuperGrid Console dan tidak menggantikan konsol operasional Flower.

### 4.5 Luaran yang diharapkan

1. Artefak perangkat lunak *open-source* yang dapat dijalankan dan diuji.
2. Model matematis dan bukti eksaktitas agregasi.
3. Protokol evaluasi campuran yang mencakup metrik teknis, privasi, usability, dan reproduksibilitas.
4. *Design principles* untuk dashboard analitik federatif lokal.
5. Dataset evaluasi (hasil pengukuran dan kode analisis) yang dapat direproduksi.

## 5. Novelty Penelitian

### 5.1 Posisi terhadap karya sebelumnya

Kebaruan penelitian ini perlu dinyatakan secara jujur. Artefak ini **tidak** mengusulkan algoritma agregasi baru, model privasi baru, atau teori FL baru. Kebaruannya bersifat **kombinatorial dan implementatif**: menggabungkan objek Flower yang nyata, analitik federatif non-model, provenance visual, batas data yang eksplisit, dan protokol evaluasi campuran dalam satu artefak lokal yang dapat direproduksi.

**Tabel 5.1 Perbandingan posisi**

| Pendekatan | Objek nyata | FA non-model | Lokal/1 proses | Batas data eksplisit | Provenance per klien | Evaluasi campuran |
| --- | --- | --- | --- | --- | --- | --- |
| Flower SuperGrid Console | Ya | Tergantung aplikasi | Tidak (hosted) | Tidak ditonjolkan | Terbatas | Tidak dilaporkan |
| Dashboard FL umum | Sering tiruan | Tidak | Bervariasi | Tidak | Tidak | Jarang |
| LAD [26]–[28] | Tidak relevan | Tidak | Bervariasi | Tidak relevan | Ya | Ya |
| Visual analytics [23]–[25] | Tidak relevan | Tidak | Bervariasi | Tidak relevan | Ya | Ya |
| **Flower Dashboard (studi ini)** | **Ya** | **Ya** | **Ya** | **Ya** | **Ya** | **Ya** |

Klaim “Ya” pada tabel di atas berlaku untuk artefak yang ditinjau, bukan untuk seluruh literatur. Dalam korpus 30 artikel yang dikodifikasi, tidak ditemukan artefak yang memenuhi keenam kolom sekaligus.

### 5.2 Design principles

Berdasarkan pengembangan prototipe dan tinjauan literatur, penelitian ini merumuskan tujuh prinsip desain:

- **P1 — Real-object fidelity.** Gunakan `Message`, `ClientApp`, `ServerApp`, `Context`, dan `RecordDict` yang nyata. Jangan mengganti semantik framework dengan mock yang tidak dapat dipetakan ke kode.
- **P2 — One-command locality.** Artefak harus dapat dijalankan pada satu mesin dengan satu perintah, tanpa broker, cloud, atau proses terpisah.
- **P3 — Boundary visibility.** Tampilkan secara eksplisit field apa yang melintasi batas klien–server dan field apa yang tidak pernah dikirim.
- **P4 — Provenance by default.** Setiap agregat harus dapat dilacak ke putaran, klien, dan balasan yang menyusunnya.
- **P5 — Reproducibility as a feature.** Kunci versi dependensi, seed partisi, dan dokumentasikan perintah serta output yang diharapkan.
- **P6 — Evaluability.** Sediakan hook (`on_result`) dan keluaran mesin-terbaca agar kebenaran, latensi, dan payload dapat diukur tanpa membaca log manual.
- **P7 — Honest claims.** Bedakan minimisasi data dari jaminan privasi formal; cantumkan batasan simulasi pada antarmuka dan dokumentasi.

### 5.3 Pernyataan kebaruan

Kebaruan penelitian ini adalah:

1. **Artefak**: dashboard analitik federatif lokal yang memakai objek Flower nyata untuk kueri histogram, bukan pelatihan model.
2. **Desain interaksi**: penyorotan bersama antara topologi, log peristiwa, dan hasil agregat, sehingga pengguna dapat menelusuri satu putaran langkah demi langkah.
3. **Batas data yang dapat diaudit**: skema balasan yang hanya berisi jumlah baris dan frekuensi per bin, dengan validasi invarian jumlah.
4. **Protokol evaluasi**: kombinasi uji eksaktitas, pengukuran payload/latensi, audit skema, studi usability, dan uji reproduksibilitas.
5. **Paket reproduksi**: kode, diagram, dan dokumentasi yang memungkinkan peneliti lain mengulang evaluasi.

### 5.4 Yang tidak diklaim

Penelitian ini **tidak** mengklaim: (i) privasi formal, karena tidak ada DP atau *secure aggregation*; (ii) skalabilitas, karena hanya tiga klien dalam satu proses; (iii) generalisasi ke data non-IID atau fitur heterogen; (iv) superioritas algoritmik; (v) kesiapan produksi. Klaim yang diajukan dibatasi pada desain, kebenaran agregasi, efisiensi payload pada skala demo, usability, dan reproduksibilitas.

---

## 6. Kontribusi Penelitian

### 6.1 Kontribusi teoretis

Penelitian ini merumuskan histogram federatif sebagai operator linier atas partisi data dan menunjukkan kondisi eksaktitasnya. Formalisasi ini tampak sederhana, tetapi penting untuk membedakan tiga hal yang sering tercampur: (i) eksaktitas untuk subset klien yang dipilih, (ii) estimasi tak bias untuk populasi melalui Horvitz–Thompson, dan (iii) jaminan privasi melalui DP. Pemisahan ini memberikan kerangka konseptual yang dapat dipakai untuk menilai klaim sistem FA secara lebih presisi.

### 6.2 Kontribusi metodologis

Penelitian ini mengusulkan protokol evaluasi campuran untuk dashboard federatif yang mencakup:

- **Kebenaran**: uji unit, uji properti, dan perbandingan dengan histogram referensi.
- **Efisiensi**: latensi, throughput, dan ukuran payload.
- **Privasi**: audit skema, analisis permukaan *disclosure*, dan uji rekonstruksi.
- **Usability**: SUS, NASA-TLX, keberhasilan tugas, dan wawancara.
- **Reproduksibilitas**: uji lintas lingkungan dan pemeriksaan hash keluaran.

Protokol ini dapat diadaptasi untuk artefak FA lain, bahkan yang tidak memakai Flower.

### 6.3 Kontribusi praktis

Artefak yang dihasilkan dapat dipakai untuk:

- Mengajar konsep FA dan *message passing* tanpa infrastruktur berat.
- Menguji perubahan konfigurasi (jumlah klien, jumlah putaran) secara cepat.
- Menjadi *template* bagi peneliti yang ingin membangun dashboard serupa.
- Menjadi *testbed* untuk menambahkan DP atau *secure aggregation* di masa depan.

### 6.4 Kontribusi pedagogis

Dashboard menyediakan jembatan antara diagram konseptual dan kode. Pengguna dapat melihat bahwa `Message` membawa `RecordDict`, bahwa `ClientApp.query` mengembalikan balasan dengan `reply_to`, dan bahwa agregator memvalidasi invarian sebelum menjumlahkan. Dengan demikian, artefak ini berpotensi mengurangi miskonsepsi bahwa FL “hanya” tentang model.

### 6.5 Kontribusi *open science*

Seluruh kode, diagram, dan dokumentasi tersedia di repositori publik. Lisensi, versi dependensi, dan perintah reproduksi dicantumkan. Peneliti lain dapat membuka *issue*, mengusulkan perbaikan, atau memakai artefak sebagai *baseline*.

**Tabel 6.1 Matriks kontribusi**

| Kontribusi | Bukti/artefak | Penerima manfaat |
| --- | --- | --- |
| Formalisasi histogram federatif | Persamaan (7.1)–(7.21), Proposisi 1–2 | Peneliti FA |
| Protokol evaluasi campuran | Bagian 10, Tabel 10.1–10.2 | Peneliti dan reviewer |
| Artefak lokal | Repositori, `streamlit_app.py`, `pandas_example/` | Pendidik dan praktisi |
| Design principles | P1–P7, Bagian 5.2 | Perancang dashboard |
| Paket reproduksi | README, diagram, perintah uji | Komunitas open source |

## 7. Mathematical Framework

### 7.1 Notasi

**Tabel 7.1 Notasi utama**

| Simbol | Arti |
| --- | --- |
| \(N\) | Jumlah klien logis (\(N=3\)) |
| \(F\) | Jumlah fitur (\(F=2\)) |
| \(B\) | Jumlah bin (\(B=9\)) |
| \(\mathcal{D}_k\) | Partisi data klien \(k\) |
| \(n_k\) | Jumlah baris pada klien \(k\) (\(n_k=50\)) |
| \(e_0<\dots<e_B\) | Batas bin, \(e_0=2{,}0\) cm, \(e_B=10{,}0\) cm |
| \(h_{k,j,b}\) | Frekuensi fitur \(j\) pada bin \(b\) untuk klien \(k\) |
| \(H_{j,b}\) | Agregat populasi untuk fitur \(j\), bin \(b\) |
| \(S_r\) | Himpunan klien yang dipilih pada putaran \(r\) |
| \(m_r\) | \(\lvert S_r\rvert\) |
| \(\pi_k\) | Probabilitas inklusi klien \(k\) |
| \(P_k\) | Ukuran payload balasan klien \(k\) |
| \(\varepsilon\) | Anggaran privasi diferensial |

### 7.2 Model data dan partisi

Dataset dinyatakan sebagai

$$
\mathcal{D}=\{(x_i,y_i)\}_{i=1}^{n},\qquad x_i\in\mathbb{R}^{F},
$$

dengan \(n=150\). Dataset dipartisi menjadi

$$
\mathcal{D}=\bigcup_{k=1}^{N}\mathcal{D}_k,\qquad
\mathcal{D}_k\cap\mathcal{D}_l=\varnothing\ (k\neq l),\qquad
n_k=|\mathcal{D}_k|,\qquad
n=\sum_{k=1}^{N}n_k.
$$

Pada artefak ini, partisi dibentuk oleh `IidPartitioner(num_partitions=3, seed=42)` dari *split* latih Iris, sehingga \(n_k=50\) untuk setiap \(k\). Sifat IID ini adalah pilihan desain untuk mengisolasi efek agregasi; hasilnya tidak dapat digeneralisasi ke data non-IID [4].

### 7.3 Operator histogram lokal

Untuk fitur \(j\in\{1,\dots,F\}\) dan bin \(b\in\{1,\dots,B\}\), histogram lokal didefinisikan sebagai

$$
h_{k,j,b}=\sum_{i\in\mathcal{D}_k}\mathbf{1}\!\left[e_{b-1}\le x_{i,j}<e_{b}\right],
\qquad b<B,
\tag{7.1}
$$

dan untuk bin terakhir,

$$
h_{k,j,B}=\sum_{i\in\mathcal{D}_k}\mathbf{1}\!\left[e_{B-1}\le x_{i,j}\le e_{B}\right].
\tag{7.2}
$$

Implementasi menggunakan `numpy.histogram` dengan `BIN_EDGES` yang seragam:

$$
e_b=2{,}0+b\cdot\frac{10{,}0-2{,}0}{9},\qquad b=0,\dots,9.
\tag{7.3}
$$

Karena setiap pengukuran harus masuk tepat satu bin, berlaku invarian

$$
\sum_{b=1}^{B}h_{k,j,b}=n_k,\qquad \forall j.
\tag{7.4}
$$

Invarian (7.4) bukan sekadar properti matematis; ia dipakai sebagai **kontrol integritas** pada `local_histograms` dan `aggregate_histograms`. Jika jumlah frekuensi tidak sama dengan jumlah baris, laporan ditolak. Dengan demikian, nilai yang hilang atau berada di luar rentang tidak dapat lolos secara diam-diam.

### 7.4 Agregasi dan eksaktitas

Agregat populasi didefinisikan sebagai

$$
H_{j,b}=\sum_{k=1}^{N}h_{k,j,b}.
\tag{7.5}
$$

Agregator saat ini menghitung

$$
\hat{H}_{j,b}^{(r)}=\sum_{k\in S_r}h_{k,j,b}.
\tag{7.6}
$$

**Proposisi 1 (eksaktitas pada partisipasi penuh).** *Jika \(S_r=\{1,\dots,N\}\) dan setiap laporan valid menurut (7.4), maka \(\hat{H}_{j,b}^{(r)}=H_{j,b}\) untuk semua \(j,b\).*

*Bukti.* Substitusi (7.5) ke (7.6) menghasilkan identitas. Penjumlahan bilangan bulat bersifat asosiatif dan komutatif, sehingga urutan balasan tidak memengaruhi hasil. Validasi memastikan tidak ada frekuensi negatif, tidak ada panjang vektor yang salah, dan tidak ada baris yang hilang. \(\square\)

Proposisi 1 berlaku pada tingkat **nilai**, bukan pada tingkat **provenans**. Dua konfigurasi yang berbeda dapat menghasilkan agregat yang sama; karena itu dashboard menyimpan peristiwa per klien dan per putaran, bukan hanya angka akhir.

Perlu ditegaskan bahwa validasi yang ada bersifat **sintaktik**, bukan **Byzantine-robust**. Klien yang mengirim vektor konsisten tetapi palsu tetap dapat lolos. Pertahanan terhadap klien jahat memerlukan mekanisme tambahan seperti yang dibahas pada literatur *poisoning* dan *backdoor* [9], [13].

### 7.5 Partisipasi sebagian dan estimator Horvitz–Thompson

Ketika \(m_r<N\), persamaan (7.6) tidak lagi merupakan estimasi populasi; ia adalah **total eksak untuk subset yang dipilih**. Dashboard melaporkan “baris dirangkum”, bukan “baris populasi”, sehingga labelnya konsisten dengan semantik tersebut.

Jika tujuan penelitian adalah estimasi populasi, maka pemilihan klien harus dipandang sebagai sampling. Dengan *simple random sampling without replacement* (SRSWOR) berukuran \(m\) dari \(N\), probabilitas inklusi adalah

$$
\pi_k=\frac{m}{N},\qquad k=1,\dots,N.
\tag{7.7}
$$

Estimator Horvitz–Thompson untuk total bin adalah

$$
\hat{H}_{j,b}^{\mathrm{HT}}
=\sum_{k\in S_r}\frac{h_{k,j,b}}{\pi_k}
=\frac{N}{m}\sum_{k\in S_r}h_{k,j,b}.
\tag{7.8}
$$

**Proposisi 2 (ketaktbiasan HT).** *Jika setiap klien dipilih dengan probabilitas \(\pi_k>0\), maka*

$$
\mathbb{E}\!\left[\hat{H}_{j,b}^{\mathrm{HT}}\right]=H_{j,b}.
\tag{7.9}
$$

*Bukti.* Gunakan indikator inklusi \(I_k\) dengan \(\mathbb{E}[I_k]=\pi_k\). Maka

$$
\mathbb{E}\!\left[\sum_{k=1}^{N}\frac{I_k h_{k,j,b}}{\pi_k}\right]
=\sum_{k=1}^{N}\frac{\mathbb{E}[I_k]\,h_{k,j,b}}{\pi_k}
=\sum_{k=1}^{N}h_{k,j,b}=H_{j,b}.
\ \square
$$

Varians estimator di bawah SRSWOR adalah

$$
\mathrm{Var}\!\left(\hat{H}_{j,b}^{\mathrm{HT}}\right)
=\frac{N^{2}(1-m/N)}{m}\,S_{j,b}^{2},
\qquad
S_{j,b}^{2}=\frac{1}{N-1}\sum_{k=1}^{N}\left(h_{k,j,b}-\bar{h}_{j,b}\right)^{2},
\tag{7.10}
$$

dengan \(\bar{h}_{j,b}=H_{j,b}/N\). Estimator varians tak biasnya adalah

$$
\widehat{\mathrm{Var}}
=\frac{N^{2}(1-m/N)}{m}\,s_{j,b}^{2},
\qquad
s_{j,b}^{2}=\frac{1}{m-1}\sum_{k\in S_r}\left(h_{k,j,b}-\bar{h}_{S,j,b}\right)^{2}.
\tag{7.11}
$$

Untuk \(N=3\), sifat ini memiliki konsekuensi praktis. Jika \(m=3\), varians nol dan hasilnya eksak. Jika \(m=1\), estimasi tidak stabil dan varians tidak dapat diestimasi dari satu titik sampel. Jika \(m=2\), estimasi mungkin, tetapi interval kepercayaan sangat lebar. Karena itu, penelitian ini melaporkan **kedua besaran**: total subset (7.6) dan estimasi HT (7.8), dengan label yang berbeda.

### 7.6 Biaya komunikasi dan batas payload

Misalkan satu balasan memuat satu bilangan bulat jumlah baris dan \(F\cdot B\) bilangan bulat frekuensi. Dengan batas \(n_k\le n_{\max}\), setiap bilangan dapat dikodekan dengan

$$
w=\left\lceil\log_2(n_{\max}+1)\right\rceil
\tag{7.12}
$$

bit. Batas bawah informasi per balasan adalah

$$
P_k^{\min}=w\,(1+FB)\ \text{bit}.
\tag{7.13}
$$

Untuk \(n_{\max}=50\), \(F=2\), \(B=9\), diperoleh \(w=6\) dan \(P_k^{\min}=114\) bit \(\approx 14{,}25\) B. Payload JSON yang teramati (\(\pm 93\) B) kira-kira \(6{,}5\times\) lebih besar karena metadata dan sintaks JSON. Angka ini adalah **proxy logis**, bukan ukuran Protobuf pada kabel.

Reduksi payload didefinisikan sebagai

$$
\rho=1-\frac{\sum_{k\in S_r}P_k}{\sum_{k\in S_r}P_k^{\mathrm{raw}}}.
\tag{7.14}
$$

Dengan \(P_k\approx 93\) B dan \(P_k^{\mathrm{raw}}\approx 478\) B (1.434 B dibagi tiga), diperoleh \(\rho\approx 0{,}805\). Artinya, pada skala demo, balasan federatif membawa sekitar seperlima ukuran CSV mentah. Angka ini tidak boleh ditafsirkan sebagai jaminan privasi: payload kecil tetap dapat membocorkan informasi.

### 7.7 Batas privasi dan ekstensi differential privacy

Himpunan informasi yang melintasi batas klien–server didefinisikan sebagai

$$
\mathcal{T}_k=\{n_k\}\cup\{h_{k,j,b}\}_{j=1,b=1}^{F,B}.
\tag{7.15}
$$

Pengukuran mentah \(x_{i,j}\) tidak termasuk dalam \(\mathcal{T}_k\). Namun, karena \(h_{k,j,b}\) adalah fungsi dari \(x_{i,j}\), ini adalah **minimisasi data**, bukan **non-disclosure**. Penyerang dengan pengetahuan latar dapat menyimpulkan informasi dari pola bin, terutama jika satu bin hanya berisi satu atau dua pengukuran.

Untuk memberikan jaminan formal, penelitian ini merumuskan ekstensi DP. Misalkan dua dataset bertetangga \(\mathcal{D}\sim\mathcal{D}'\) berbeda pada satu klien, dan kontribusi setiap klien dibatasi \(c\) catatan. Untuk vektor histogram \(q(\mathcal{D})=(H_{j,b})\), sensitivitas \(L_1\) adalah

$$
\Delta_1=\max_{\mathcal{D}\sim\mathcal{D}'}\|q(\mathcal{D})-q(\mathcal{D}')\|_1\le c.
\tag{7.16}
$$

Mekanisme Laplace menambahkan noise

$$
\tilde{H}_{j,b}=H_{j,b}+\eta_{j,b},\qquad
\eta_{j,b}\sim\mathrm{Lap}\!\left(\frac{c}{\varepsilon}\right),
\tag{7.17}
$$

sehingga \(\tilde{H}\) memenuhi \(\varepsilon\)-DP. Ekspektasi galat \(L_1\) per bin adalah \(c/\varepsilon\); total atas \(FB\) bin adalah \(FBc/\varepsilon\). Galat kuadratik yang diharapkan adalah \(2FB(c/\varepsilon)^2\). Komposisi sequential atas \(R\) putaran memberikan \(\varepsilon_R=R\varepsilon\); komposisi lanjutan dapat memperbaikinya.

Dua catatan penting. Pertama, DP harus diterapkan **sebelum** data meninggalkan klien, atau melalui agregator tepercaya/*secure aggregation*; menambahkan noise di server setelah menerima hitungan tidak melindungi dari server yang tidak jujur. Kedua, prototipe saat ini **tidak** menerapkan DP maupun *secure aggregation*. Persamaan (7.16)–(7.17) adalah kerangka evaluasi ekstensi, bukan klaim properti sistem.

### 7.8 Kompleksitas

Komputasi lokal memindai setiap baris tepat satu kali per fitur:

$$
T_{\mathrm{local}}=O\!\left(\sum_{k=1}^{N}n_kF\right)=O(nF).
\tag{7.18}
$$

Agregasi menjumlahkan \(m\) laporan, masing-masing \(F\cdot B\) bilangan:

$$
T_{\mathrm{agg}}=O(mFB).
\tag{7.19}
$$

Total:

$$
T=O(nF+mFB).
\tag{7.20}
$$

Dengan \(F=2\) dan \(B=9\), biaya tumbuh linear terhadap jumlah baris. Memori agregat adalah \(O(FB)=O(18)\), sedangkan memori klien adalah \(O(n_kF)\). Untuk \(n=150\), kompleksitas ini tidak menjadi hambatan; hambatan utama bukan komputasi, melainkan I/O dataset dan rendering antarmuka.

### 7.9 Determinisme dan reproduksibilitas

Partisi data deterministik karena menggunakan `seed=42`. Namun, pemilihan klien pada `run_rounds` menggunakan `random.sample` tanpa seed eksplisit. Akibatnya:

- Jika \(m=N=3\), semua klien dipilih dan hasilnya deterministik.
- Jika \(m<3\), klien yang dipilih dapat berbeda antar-jalan, sehingga agregat subset juga berbeda.

Untuk penelitian yang membutuhkan reproduksibilitas penuh, disarankan mengganti `random.sample` dengan `random.Random(seed).sample` atau melakukan enumerasi semua kombinasi untuk \(N=3\). Penelitian ini akan melaporkan hash keluaran

$$
\mathcal{H}=\mathrm{SHA256}\!\left(\mathrm{serialize}(H)\right)
\tag{7.21}
$$

sebagai bukti determinisme pada konfigurasi \(m=N\).

### 7.10 Batas validitas model

Model matematis di atas valid untuk data lengkap, fitur numerik, dan bin yang tidak tumpang tindih. Model **tidak** mencakup nilai hilang, fitur kategorikal, bin adaptif, atau data non-IID. Selain itu, \(N=3\) membuat estimator sampling sangat tidak stabil. Semua klaim harus dibaca dalam batas tersebut.

## 8. Diagram Arsitektur

### 8.1 Gambar arsitektur

![Gambar 8.1 Arsitektur Flower Dashboard: lima lapisan, tiga klien logis, dan batas privasi](../diagrams/svg/10-arsitektur.svg)

*Gambar 8.1. Arsitektur Flower Dashboard. Lapisan presentasi (Streamlit) memanggil orkestrasi (`ServerApp`), yang mengirim `Message` melalui `LocalGrid` ke tiga `ClientApp` logis. Setiap klien membaca partisinya, menghitung histogram lokal, dan mengembalikan hanya jumlah baris serta frekuensi per bin. Sumber: `docs/diagrams/source/10-arsitektur.dot`, dirender dengan Graphviz melalui Kroki.*

### 8.2 Tanggung jawab lapisan

**Tabel 8.1 Lapisan arsitektur dan tanggung jawabnya**

| Lapisan | Komponen utama | Tanggung jawab | Batas/risiko |
| --- | --- | --- | --- |
| 1. Presentasi | `streamlit_app.py`, `streamlit_style.css` | Hero, formulir konfigurasi, topologi SVG, log peristiwa, histogram Altair | Rendering ulang Streamlit; state disimpan di `session_state` |
| 2. Orkestrasi | `run_rounds`, `wait_for_nodes`, `aggregate_histograms` | Validasi konfigurasi, pemilihan klien, loop putaran, agregasi | `random.sample` belum di-seed; validasi sintaktik |
| 3. Komunikasi | `Message`, `RecordDict`, `MetricRecord`, `LocalGrid` | Membawa kueri dan balasan, merekam peristiwa | In-process, tanpa serialisasi jaringan nyata |
| 4. Klien logis | `ClientApp.query`, `Context`, `local_histograms` | Memuat partisi, menghitung histogram, membalas | Tiga peran berbagi satu proses dan satu `ClientApp` |
| 5. Data | `FederatedDataset`, `IidPartitioner`, `BIN_EDGES` | Menyediakan 150 baris dan batas bin | Data IID; bukan data domain nyata |
| Eksternal | Hugging Face Hub | Sumber dataset saat cache kosong | Ketergantungan jaringan pada jalan pertama |

### 8.3 Siklus pesan satu putaran

**Tabel 8.2 Urutan kueri, balasan, dan agregasi**

| Langkah | Aktor | Aksi | Objek/data |
| --- | --- | --- | --- |
| 1 | Pengguna | Menekan “Jalankan simulasi” | `rounds`, `clients` |
| 2 | `simulate` | Menyusun konfigurasi | `fraction-sample = clients / 3` |
| 3 | `run_rounds` | Memvalidasi `rounds` dan `fraction` | `ValueError` jika tidak valid |
| 4 | `wait_for_nodes` | Menunggu minimal dua node | `grid.get_node_ids()` |
| 5 | `run_rounds` | Memilih klien | `random.sample` |
| 6 | `run_rounds` | Membuat `Message` bertipe `QUERY` | `group_id`, `dst_node_id`, `ttl` |
| 7 | `LocalGrid` | Mencatat peristiwa `query` | Daftar node |
| 8 | `ClientApp.query` | Memuat partisi dan memilih dua kolom | `partition-id`, `num-partitions` |
| 9 | `local_histograms` | Menghitung 2 × 9 frekuensi | `numpy.histogram` |
| 10 | `ClientApp.query` | Membalas dengan `MetricRecord` | `row_count`, dua vektor |
| 11 | `LocalGrid` | Mencatat peristiwa `reply` | Node, jumlah baris |
| 12 | `aggregate_histograms` | Memvalidasi dan menjumlahkan | \(m\) laporan |
| 13 | `on_result` | Mencatat peristiwa `aggregate` | Baris, histogram |
| 14 | Streamlit | Menampilkan topologi, log, dan grafik | Putaran terpilih |

### 8.4 Deployment dan runtime

Artefak berjalan dalam satu proses Python. Streamlit bertindak sebagai *front end* dan memanggil `simulate()` melalui `RUN_LOCK` agar dua eksekusi tidak saling menimpa `TaskIdentity`. Tidak ada server HTTP terpisah pada versi Streamlit; versi HTTP lokal menyediakan `ThreadingHTTPServer` di `127.0.0.1:8000` untuk aset dan `POST /api/run`.

Konsekuensi dari pilihan ini:

- **Kelebihan**: satu perintah, tanpa broker, mudah dipasang di laptop, dan dapat di-deploy ke Streamlit Community Cloud.
- **Kekurangan**: tidak menguji serialisasi Protobuf, latensi jaringan, kegagalan node, atau isolasi proses. Hasil performa harus dibaca sebagai *in-process baseline*.

Versi publik tersedia di Streamlit Community Cloud (<https://ranggaardhyy-flower-iris-dashboard-streamlit-app-vlvh7r.streamlit.app/>) dan kode sumbernya di GitHub (<https://github.com/ranggaardhyy/flower-iris-dashboard>).

### 8.5 Batas privasi pada diagram

Garis putus-putus pada Gambar 8.1 menandai dua hal berbeda:

1. **Aliran data**: dari partisi klien ke histogram lokal, lalu ke `Message` balasan.
2. **Batas privasi logis**: hanya \(\mathcal{T}_k=\{n_k,h_{k,1,1},\dots,h_{k,F,B}\}\) yang melintasi klien → server.

Diagram tidak menggambarkan DP atau *secure aggregation* karena keduanya tidak diimplementasikan. Dengan demikian, pembaca tidak boleh menyimpulkan adanya jaminan formal dari gambar tersebut. Bagian 7.7 menjelaskan ekstensi yang diperlukan.

### 8.6 Rasional desain dan trade-off

**Mengapa `LocalGrid`?** `LocalGrid` mempertahankan antarmuka `send_and_receive` yang sama dengan grid Flower, tetapi mengganti transport dengan pemanggilan fungsi langsung. Ini memungkinkan `ServerApp` dan `ClientApp` asli diuji tanpa SuperLink. Trade-off-nya adalah hilangnya realism jaringan.

**Mengapa tiga klien?** Tiga adalah jumlah minimum untuk memperlihatkan pemilihan subset (\(m<3\)), agregasi lebih dari dua laporan, dan perbedaan antar-partisi. Trade-off-nya adalah ketidakstabilan estimator sampling dan tidak adanya skala.

**Mengapa Streamlit?** Streamlit mempercepat iterasi antarmuka dan menyediakan deployment gratis. Trade-off-nya adalah model *rerun* yang dapat membingungkan pengguna dan kontrol state yang terbatas dibandingkan aplikasi React penuh.

**Mengapa histogram?** Histogram adalah statistik non-parametrik yang mudah diverifikasi, memiliki invarian jumlah, dan cukup kaya untuk memperlihatkan agregasi. Trade-off-nya adalah tidak adanya informasi tentang korelasi antar-fitur.

### 8.7 Keterkaitan dengan diagram lain

Diagram use case, activity, state machine, class, object, deployment, sequence, DFD, dan ERD tersedia di [`docs/diagrams/README.md`](../diagrams/README.md). ERD bersifat konseptual dan tidak menggambarkan basis data yang sudah diimplementasikan. Diagram sequence dan deployment melengkapi Gambar 8.1 dengan urutan HTTP dan penempatan proses.

## 9. Literature Review dan Meta Analysis

### 9.1 Protokol tinjauan

Tinjauan ini bukan *systematic review* penuh dengan pendaftaran protokol, melainkan **tinjauan terstruktur-purposif** yang dirancang untuk memetakan lanskap dan mengonfirmasi celah. Protokolnya dirangkum pada Tabel 9.1 agar pembaca dapat menilai keterbatasannya.

**Tabel 9.1 Protokol tinjauan**

| Elemen | Keputusan |
| --- | --- |
| Pertanyaan | Bagaimana pendekatan, artefak, dan praktik evaluasi untuk dashboard analitik federatif? |
| Basis data | Scopus (indeksasi), Crossref dan OpenAlex (metadata), SCImago (kuartil) |
| Jendela | 1 Januari 2023 – 7 Desember 2026 |
| Inklusi | Artikel jurnal *peer-reviewed*, bahasa Inggris, kuartil terbaik Q1 (SCImago 2025), relevan dengan FL/FA/privasi/visual analytics/LAD |
| Eksklusi | Makalah konferensi, *preprint*, non-Q1, DOI tidak ditemukan |
| Unit analisis | Artikel |
| Jumlah akhir | 30 |
| Kodifikasi | Tipe kontribusi, domain, fokus evaluasi, keterbukaan artefak |
| Sintesis | Deskriptif kuantitatif + tematik |
| Batasan | Purposif-terstruktur; tidak mengklaim kelengkapan PRISMA |

Pemilihan 30 artikel dilakukan dengan kriteria di atas, lalu diverifikasi metadata dan kuartilnya satu per satu. Verifikasi kuartil tersedia pada Lampiran A. Kriteria Q1 diberlakukan pada **kuartil terbaik** yang dilaporkan SCImago, karena satu jurnal dapat berada di Q1 pada satu kategori dan Q2 pada kategori lain.

Kodifikasi tipe kontribusi dan dimensi evaluasi dilakukan berdasarkan judul, abstrak, dan metadata bibliografis, bukan pembacaan penuh setiap artikel. Klasifikasi ini karena itu harus dibaca sebagai penilaian awal, bukan sebagai ekstraksi data sistematis.

### 9.2 Profil korpus

**Tabel 9.2 Distribusi tipe kontribusi (\(n=30\))**

| Tipe | \(n\) | Proporsi | 95% Wilson CI | ID |
| --- | ---: | ---: | ---: | --- |
| Survei/review/posisi | 18 | 60,0% | 42,3–75,4% | [1]–[8], [12], [13], [15]–[21], [30] |
| Metode/eksperimen | 5 | 16,7% | 7,3–33,6% | [9]–[11], [14], [22] |
| Sistem/alat | 3 | 10,0% | 3,5–25,6% | [23]–[25] |
| Studi empiris | 2 | 6,7% | 1,8–21,3% | [27], [28] |
| Platform/kasus | 1 | 3,3% | 0,6–16,7% | [29] |
| Checklist/metodologi | 1 | 3,3% | 0,6–16,7% | [26] |

Profil ini menunjukkan ketimpangan yang penting. Enam puluh persen korpus berupa survei, sedangkan artefak sistem hanya 10%. Tidak ada satu pun artikel yang menggabungkan dashboard interaktif, pesan Flower nyata, dan analitik federatif non-model. Klaim ini dibatasi pada korpus, bukan pada seluruh literatur.

### 9.3 Kodifikasi 30 artikel

**Tabel 9.3 Kodifikasi korpus**

| No | Studi | Tahun | Tipe | Fokus utama | Dimensi | Peran dalam proposal |
| ---: | --- | ---: | --- | --- | --- | --- |
| 1 | Ye dkk. | 2023 | Survei | Heterogenitas FL | Taksonomi | Landasan masalah heterogenitas |
| 2 | Martínez Beltrán dkk. | 2023 | Survei | FL terdesentralisasi | Arsitektur | Motivasi topologi tanpa broker |
| 3 | Wang dkk. | 2026 | Survei | Federated analytics | Taksonomi | Dasar FA versus FL |
| 4 | Lu dkk. | 2024 | Survei | Data non-IID | Data/robustness | Justifikasi partisi IID sebagai kontrol |
| 5 | Huang dkk. | 2024 | Survei+benchmark | Generalisasi, robustness, fairness | Evaluasi | Dimensi evaluasi |
| 6 | Liu dkk. | 2024 | Survei | Peta penelitian FL | Taksonomi | Konteks pertumbuhan bidang |
| 7 | Duan dkk. | 2023 | Survei | FL + edge 6G | Efisiensi/skala | Konteks komputasi tepi |
| 8 | Chen dkk. | 2024 | Survei | FL + privacy-preserving computation | Privasi | Batas klaim privasi |
| 9 | Yazdinejad dkk. | 2024 | Metode | Anti-model poisoning | Robustness/privasi | Ancaman integritas |
| 10 | Wei dkk. | 2023 | Metode | Personalized FL + DP | Privasi/konvergensi | DP sebagai ekstensi |
| 11 | Wang dkk. | 2025 | Metode | DP streaming sampling | Privasi/efisiensi | Sampling dan komposisi |
| 12 | Rafi dkk. | 2024 | Survei | Fairness + privacy | Trade-off | Keadilan dan privasi |
| 13 | Wan dkk. | 2024 | Survei | Backdoor FL nirkabel | Robustness/privasi | Ancaman kanal dan agregasi |
| 14 | Hatamizadeh dkk. | 2023 | Eksperimen | Gradient inversion | Privasi/empiris | FL tidak otomatis privat |
| 15 | Liu dkk. | 2024 | Survei | Vertical FL | Data terpartisi fitur | Batas skenario |
| 16 | Qi dkk. | 2024 | Survei | Agregasi model | Agregasi/efisiensi | Dasar agregasi |
| 17 | Fu dkk. | 2023 | Survei | Client selection | Efisiensi/keadilan | Pemilihan klien |
| 18 | Rauniyar dkk. | 2024 | Survei | FL medis | Aplikasi/privasi | Domain kesehatan |
| 19 | Rani dkk. | 2023 | Review | IoMT | Aplikasi/keamanan | Domain kesehatan |
| 20 | Anjum dkk. | 2025 | Review | Industrial big data | Aplikasi/privasi | Domain industri |
| 21 | Guan dkk. | 2024 | Survei | Medical imaging | Aplikasi/privasi | Domain pencitraan |
| 22 | Shi dkk. | 2024 | Metode | Fairness-aware FL | Keadilan/robustness | Metrik keadilan |
| 23 | Kim dkk. | 2025 | Sistem | PhenoFlow | Visual analytics/HCI | Provenance visual |
| 24 | Narechania dkk. | 2025 | Sistem | ProvenanceWidgets | Provenance/HCI | Desain interaksi |
| 25 | Moreira dkk. | 2025 | Sistem | Curio | Visual analytics kolaboratif | Arsitektur visual |
| 26 | Kaliisa dkk. | 2023 | Checklist | LAD | Metodologi evaluasi | Kerangka evaluasi dashboard |
| 27 | Ramaswami dkk. | 2023 | Studi empiris | Efektivitas LAD | Keterlibatan/pembelajaran | Metode evaluasi |
| 28 | Yan dkk. | 2025 | Studi empiris | GenAI + scaffolding | Pemahaman visual analytics | Desain bantuan |
| 29 | Palchuk dkk. | 2023 | Platform | TriNetX global | Platform/kasus | FA dunia nyata |
| 30 | Parra-Ullauri dkk. | 2024 | Survei | FA untuk 6G | Aplikasi/efisiensi | Konteks jaringan |

### 9.4 Sintesis tematik

**Tema 1 — Fondasi dan taksonomi.** Literatur sepakat bahwa FL mencakup spektrum arsitektur yang luas, dari terpusat hingga terdesentralisasi [1], [2], dan bahwa FA adalah kelas persoalan yang berbeda dari pelatihan model [3]. Heterogenitas data dan sistem adalah tantangan struktural [4], [6]. Namun, taksonomi tersebut belum banyak diterjemahkan menjadi artefak yang dapat dijalankan oleh pembaca. *Implikasi*: diperlukan jembatan dari taksonomi ke implementasi.

**Tema 2 — Privasi dan keamanan.** DP, MPC, dan HE adalah mekanisme utama [8], [10]. Serangan menunjukkan bahwa FL tidak otomatis privat [9], [13], [14]. Fairness dan privasi saling bergantung [12]. *Implikasi*: setiap artefak FA harus menyatakan secara eksplisit mekanisme yang dipakai dan yang tidak dipakai. Dashboard yang hanya menampilkan “data tidak dikirim” berisiko menyesatkan.

**Tema 3 — Agregasi dan efisiensi.** Strategi agregasi [16], pemilihan klien [17], dan kompresi komunikasi [7], [30] menentukan biaya dan kualitas. Untuk histogram, agregasi bersifat linier dan eksak, sehingga kebenaran dapat diuji secara ketat—berbeda dari agregasi model yang melibatkan optimasi non-konveks. *Implikasi*: FA menawarkan kesempatan untuk membangun artefak dengan jaminan kebenaran yang lebih kuat daripada dashboard FL pada umumnya.

**Tema 4 — Domain dan tata kelola.** Kesehatan [18], [19], [21], [29] dan industri [20] adalah domain yang paling menuntut transparansi. Platform produksi menunjukkan kelayakan operasional [29], tetapi tidak menyediakan artefak pendidikan yang terbuka. *Implikasi*: ada ruang untuk artefak lokal yang tidak menggantikan platform, tetapi membantu memahami prinsipnya.

**Tema 5 — Visualisasi dan pendidikan.** Provenance dan interaksi adalah kunci sensemaking [23]–[25]. Checklist LAD menyediakan kerangka evaluasi [26], dan studi empiris menunjukkan dampak desain terhadap keterlibatan serta pemahaman [27], [28]. *Implikasi*: dashboard FA harus dievaluasi dengan pengguna, bukan hanya dengan uji unit.

**Tabel 9.4 Sintesis bukti per tema**

| Tema | Sudah mapan | Belum/tidak konsisten | Implikasi untuk studi ini |
| --- | --- | --- | --- |
| Fondasi | Definisi dan taksonomi FL/FA | Jembatan taksonomi → artefak | Gunakan istilah FA secara eksplisit |
| Privasi | DP/MPC/HE dan serangan | Batas data yang terlihat pengguna | Tampilkan skema, jangan klaim formal |
| Agregasi | Agregasi linier dan selection | Provenance per klien pada FA | Simpan peristiwa per putaran |
| Domain | Kebutuhan kesehatan/industri | Artefak lokal yang terbuka | Posisikan sebagai demonstrator |
| Visualisasi | Provenance dan checklist LAD | Evaluasi dashboard FA | Gunakan protokol campuran |

### 9.5 Sintesis kuantitatif

**Tabel 9.5 Frekuensi dimensi evaluasi (multi-label, \(n=30\))**

| Dimensi | \(n\) | ID |
| --- | ---: | --- |
| Privasi/keamanan | 9 | [8]–[14], [19], [20] |
| Efisiensi/komunikasi/skala | 5 | [7], [11], [16], [17], [30] |
| Fairness/robustness | 5 | [5], [9], [12], [13], [22] |
| Aplikasi domain | 5 | [18]–[21], [29] |
| Visualisasi/HCI/pendidikan | 6 | [23]–[28] |
| Taksonomi/survei umum | 6 | [1]–[4], [6], [15] |

Karena satu artikel dapat membahas beberapa dimensi, jumlah kolom \(n\) melebihi 30. Tabel ini bukan *partition*, melainkan *multi-label count*. Pola yang terlihat: privasi adalah dimensi yang paling sering dibahas, sedangkan evaluasi usability dan reproduksibilitas hampir tidak muncul sebagai fokus utama.

### 9.6 Meta-analysis: apa yang dapat dan tidak dapat dipoolkan

Istilah *meta-analysis* dalam proposal ini diberi makna terbatas dan eksplisit: **sintesis kuantitatif deskriptif** atas distribusi tipe kontribusi dan dimensi evaluasi, bukan pooling *effect size*. Alasannya metodologis:

1. Unit analisis heterogen: survei, metode, sistem, studi empiris, platform, dan checklist tidak mengukur konstruk yang sama.
2. Tidak ada *treatment effect* yang seragam; intervensi dan *outcome* berbeda.
3. Studi sistem dan studi empiris terlalu sedikit (\(n=3\) dan \(n=2\)) untuk estimasi heterogenitas yang stabil.
4. Melaporkan \(I^2\) atau *pooled mean difference* akan menyesatkan.

Yang dapat dilaporkan adalah proporsi dengan interval kepercayaan Wilson (Tabel 9.2) dan frekuensi dimensi (Tabel 9.5). Keduanya adalah fakta tentang **korpus**, bukan estimasi tentang **populasi literatur**. Untuk pertanyaan efektivitas, penelitian ini akan menghasilkan data primer sendiri melalui protokol pada Bagian 10.

### 9.7 Peta kesenjangan bukti

**Tabel 9.6 Evidence gap map**

|  | Model-centric | Analytics-centric |
| --- | --- | --- |
| **Infrastruktur/protokol** | Banyak [1]–[18] | Sedikit [3], [29], [30] |
| **Artefak human-facing** | Jarang; di luar korpus | Tidak ditemukan di korpus |

Peta ini memperlihatkan bahwa persimpangan “analytics-centric × human-facing” adalah kuadran yang paling kosong. Studi ini mengisi kuadran tersebut dengan artefak lokal, bukan dengan klaim algoritmik.

### 9.8 Ancaman validitas tinjauan

- **Seleksi.** Korpus dipilih secara purposif dengan kriteria Q1; artikel relevan di Q2 atau prosiding tidak masuk. Hasilnya tidak boleh dibaca sebagai sensus.
- **Bahasa.** Hanya artikel berbahasa Inggris; literatur berbahasa Indonesia atau bahasa lain tidak tercakup.
- **Kodifikasi.** Kodifikasi dilakukan oleh satu peneliti. Untuk memperkuat, 20% sampel akan dikodekan ulang oleh peneliti kedua dan dihitung Cohen's \(\kappa\).
- **Publikasi.** Survei lebih mudah diterbitkan dan lebih sering muncul; ini dapat memperbesar proporsi survei.
- **Kebaruan.** Klaim “tidak ditemukan” dibatasi pada korpus dan tanggal pencarian, bukan pada seluruh literatur yang mungkin terus berkembang.

## 10. Metrik Evaluasi

### 10.1 Pertanyaan evaluasi dan desain umum

Evaluasi dirancang untuk menjawab empat RQ dengan bukti yang dapat dipisahkan. Setiap metrik dipetakan ke pertanyaan, instrumen, dan ambang keberhasilan. Pendekatan yang dipakai adalah *mixed-methods* dengan urutan: (i) verifikasi teknis, (ii) pengukuran kinerja, (iii) audit privasi, (iv) evaluasi manusia, dan (v) uji reproduksi.

**Tabel 10.1 Desain evaluasi**

| Studi | RQ | Unit analisis | Instrumen | Analisis |
| --- | --- | --- | --- | --- |
| E1 Kebenaran | RQ2 | 3 konfigurasi × 30 jalan | Uji unit, uji properti, histogram referensi | Proporsi eksak, CI Wilson |
| E2 Kinerja | RQ3 | 9 konfigurasi × 30 jalan | Timer `perf_counter`, log | Median, IQR, p95, Friedman |
| E3 Komunikasi | RQ3 | 3 konfigurasi × 30 jalan | Audit skema, serialisasi JSON | Rasio payload, CI bootstrap |
| E4 Privasi | RQ3 | 1 skema + 30 jalan | Audit field, analisis interval | Disclosure score, lebar interval |
| E5 Usability | RQ4 | 20–30 partisipan | SUS, NASA-TLX, tugas, wawancara | CI bootstrap, tematik |
| E6 Ahli | RQ1, RQ4 | 5 ahli | Checklist heuristik | Proporsi terpenuhi |
| E7 Reproduksi | RQ4 | 3 lingkungan × 5 jalan | Skrip, hash, log | Tingkat keberhasilan |
| E8 Pembelajaran | RQ4 | 30 mahasiswa (pilot) | Pre/post, kuis pemahaman | *Normalized gain* |

### 10.2 Metrik kebenaran

**Eksaktitas penuh.** Untuk konfigurasi \(S_r=\{1,\dots,N\}\), bandingkan agregat dengan histogram referensi yang dihitung langsung dari gabungan partisi:

$$
E=\frac{1}{FB}\sum_{j=1}^{F}\sum_{b=1}^{B}
\mathbf{1}\!\left[\hat{H}_{j,b}=H_{j,b}\right].
\tag{10.1}
$$

Target: \(E=1{,}0\).

**Galat relatif \(L_1\).** Untuk konfigurasi parsial atau ekstensi DP:

$$
\mathrm{RelL1}
=\frac{\sum_{j,b}\left|\hat{H}_{j,b}-H_{j,b}\right|}
{\sum_{j,b}H_{j,b}}.
\tag{10.2}
$$

**Jarak variasi total.** Untuk distribusi ternormalisasi \(p_{j,b}=H_{j,b}/n\):

$$
\mathrm{TV}(p,\hat{p})
=\frac{1}{2}\sum_{j,b}\left|p_{j,b}-\hat{p}_{j,b}\right|.
\tag{10.3}
$$

**Invarian integritas.** Proporsi laporan yang memenuhi \(\sum_b h_{k,j,b}=n_k\). Target: 100% untuk laporan valid; 100% laporan tidak valid ditolak.

**Uji properti.** Selain tiga uji unit yang ada, penelitian ini akan menambahkan uji berbasis properti: untuk setiap vektor bilangan bulat non-negatif dengan jumlah \(n_k\), agregasi harus mempertahankan total; untuk setiap nilai di luar \([e_0,e_B]\), fungsi harus menolak.

### 10.3 Metrik kinerja

**Latensi.** Ukur waktu dari `simulate()` dipanggil hingga hasil dikembalikan. Laporkan median, IQR, dan persentil ke-95, bukan hanya rata-rata, karena distribusi latensi ekor panjang.

**Throughput.** Jumlah baris per detik:

$$
\Theta=\frac{\sum_{k\in S_r}n_k}{t}.
\tag{10.4}
$$

**Biaya per putaran.** Waktu per putaran dan waktu per klien, untuk memisahkan biaya loading dataset dari biaya agregasi.

**Memori.** *Peak memory* proses sebelum dan sesudah simulasi, diukur dengan `tracemalloc` atau *profiler* sistem.

### 10.4 Metrik komunikasi

**Ukuran payload.** \(P_k\) diukur dari serialisasi JSON record metrik. Karena prototipe in-process tidak memiliki byte pada kabel, angka ini dilaporkan sebagai **proxy logis** dan dibandingkan secara konsisten dengan CSV mentah.

**Reduksi payload.** Gunakan (7.14). Target: \(\rho\ge 0{,}70\).

**Jumlah pesan.** \(2m\) pesan per putaran (kueri dan balasan) untuk \(m\) klien terpilih, ditambah catatan agregat lokal yang tidak dikirim.

**Overhead metadata.** Rasio payload terhadap batas bawah informasi (7.13), untuk menilai efisiensi encoding.

### 10.5 Metrik privasi

**Disclosure score.** Hitung jumlah field yang merupakan pengukuran mentah pada skema balasan:

$$
D=\left|\{f\in\mathrm{schema}(\mathcal{T}_k): f \text{ adalah nilai mentah}\}\right|.
\tag{10.5}
$$

Target: \(D=0\). Ini adalah metrik biner yang dapat diaudit dari kode, bukan dari klaim.

**Lebar interval inferensi.** Dengan \(B=9\) bin pada rentang \([2{,}0,10{,}0]\), setiap pengukuran terlokalisasi pada interval selebar

$$
w_{\mathrm{inf}}=\frac{10{,}0-2{,}0}{9}\approx 0{,}889\ \text{cm}.
\tag{10.6}
$$

Metrik ini jujur: minimisasi data **tidak** menghilangkan kebocoran. Jika satu bin berisi satu pengukuran dan penyerang memiliki pengetahuan latar, interval dapat menyempit lebih jauh.

**Uji rekonstruksi.** Jalankan penyerang *baseline* yang mencoba memetakan balasan ke nilai mentah. Laporkan: (i) proporsi nilai yang dapat direkonstruksi persis (target: 0); (ii) lebar interval rata-rata (target: tidak lebih baik dari \(w_{\mathrm{inf}}\)); (iii) peningkatan akurasi ketika penyerang mengetahui jumlah klien.

**Kualifikasi DP.** Jika ekstensi DP diaktifkan, laporkan \(\varepsilon\), \(\delta\), sensitivitas, dan galat utilitas. Tanpa ekstensi, tuliskan “tidak ada jaminan formal” pada semua keluaran.

### 10.6 Metrik usability dan pemahaman

**SUS.** Kuesioner 10 item dengan skor:

$$
\mathrm{SUS}=2{,}5\left(\sum_{\text{item ganjil}}(x_i-1)+\sum_{\text{item genap}}(5-x_i)\right).
\tag{10.7}
$$

Target: \(\ge 68\) (rata-rata industri), dengan target ambisius \(\ge 75\).

**NASA-TLX.** Enam subskala (beban mental, fisik, temporal, performa, usaha, frustrasi) pada skala 0–100. Laporkan rata-rata dan interval kepercayaan. Semakin rendah semakin baik.

**Keberhasilan tugas.** Proporsi partisipan yang menyelesaikan tugas dengan benar:

1. Menjelaskan mengapa jumlah baris pada satu putaran adalah 150.
2. Menunjukkan klien mana yang mengirim balasan pada putaran tertentu.
3. Memprediksi perubahan histogram ketika jumlah klien dikurangi.
4. Menemukan field yang tidak pernah dikirim ke server.

Target: \(\ge 90\%\) dengan CI Wilson.

**Waktu penyelesaian tugas.** Median waktu per tugas; bandingkan antara pengguna baru dan pengguna yang sudah melihat tutorial.

**Pemahaman.** Untuk studi E8, gunakan *normalized gain*:

$$
g=\frac{\mathrm{post}-\mathrm{pre}}{100-\mathrm{pre}}.
\tag{10.8}
$$

Kategori Hake: rendah (\(g<0{,}3\)), sedang (\(0{,}3\le g<0{,}7\)), tinggi (\(g\ge 0{,}7\)).

### 10.7 Metrik reproduksibilitas

**Tingkat keberhasilan instalasi.** Proporsi lingkungan bersih yang berhasil menjalankan artefak dalam 15 menit, tanpa intervensi manual selain perintah yang didokumentasikan.

**Kesetaraan keluaran.** Hash SHA256 dari agregat (7.21) harus sama untuk konfigurasi \(m=N\) pada lingkungan yang berbeda.

**Determinisme partisi.** Bandingkan hash partisi untuk `seed=42`; harus identik.

**Waktu *time-to-first-result*.** Waktu dari clone hingga histogram pertama tampil, diukur pada tiga lingkungan.

**Cakupan dokumentasi.** Proporsi langkah yang diperlukan yang tercantum di README; target 100%.

### 10.8 Kriteria keberhasilan

**Tabel 10.2 Kriteria keberhasilan dan justifikasinya**

| Dimensi | Metrik | Ambang | Justifikasi |
| --- | --- | ---: | --- |
| Kebenaran | Eksaktitas penuh (10.1) | 1,00 | Agregasi bilangan bulat harus eksak |
| Integritas | Invarian jumlah | 100% | Mencegah baris hilang |
| Komunikasi | Reduksi payload (7.14) | \(\ge 70\%\) | Menunjukkan manfaat FA pada skala demo |
| Kinerja | Median latensi 3 putaran | \(\le 1\) s | Interaktif pada laptop |
| Privasi | Disclosure score (10.5) | 0 | Tidak ada nilai mentah pada skema |
| Privasi | Rekonstruksi persis | 0 | Tidak ada pemulihan nilai mentah |
| Usability | SUS (10.7) | \(\ge 68\) | Ambang rata-rata industri |
| Beban | NASA-TLX | \(\le 50/100\) | Beban moderat |
| Pemahaman | Keberhasilan tugas | \(\ge 90\%\) | Bukti pemahaman alur |
| Reproduksi | Instalasi bersih | \(\ge 95\%\) | Artefak dapat dipakai ulang |
| Ahli | Checklist terpenuhi | \(\ge 80\%\) | Kualitas desain |

### 10.9 Analisis statistik

- **Deskriptif.** Median dan IQR untuk latensi; proporsi dan CI Wilson untuk keberhasilan.
- **Perbandingan konfigurasi.** Friedman test untuk pengukuran berulang (jumlah putaran/klien), dilanjutkan post-hoc Nemenyi bila signifikan; laporkan Kendall's \(W\).
- **Perbandingan berpasangan.** Wilcoxon signed-rank untuk kondisi yang sesuai; laporkan Cliff's \(\delta\).
- **Usability.** Bootstrap 95% CI (10.000 resampel) untuk SUS dan NASA-TLX.
- **Kualitatif.** Analisis tematik untuk wawancara; dua pengode independen; Cohen's \(\kappa\).
- **Koreksi multipel.** Holm–Bonferroni pada keluarga uji yang sama; \(\alpha=0{,}05\).

### 10.10 Ancaman validitas

**Validitas internal.** Cache dataset yang panas, urutan eksekusi, dan *warm-up* JIT/import dapat memengaruhi latensi. Mitigasi: acak urutan kondisi, jeda antar-jalan, dan laporkan median.

**Validitas eksternal.** Iris adalah dataset mainan; tiga klien dan satu proses tidak mewakili sistem produksi. Mitigasi: nyatakan batas klaim dan uji artefak pada data tabular lain sebagai studi tambahan.

**Validitas konstruk.** SUS mengukur persepsi usability, bukan pemahaman. Mitigasi: triangulasi dengan keberhasilan tugas dan kuis pemahaman.

**Validitas kesimpulan.** Ukuran sampel usability 20–30 orang menghasilkan CI yang lebar. Mitigasi: laporkan CI, bukan hanya titik estimasi; gunakan uji non-parametrik.

**Validitas privasi.** Tidak adanya field mentah bukan jaminan privasi. Mitigasi: laporkan lebar interval inferensi dan uji rekonstruksi; jangan menyebut “privat” tanpa kualifikasi.

## Lampiran A. Verifikasi Kuartil Scopus Q1

Verifikasi dilakukan pada **7 Desember 2026** dengan membuka halaman jurnal SCImago dan membaca metadata halaman yang mencantumkan `SJR 2025: <nilai>, best quartile Q1`. Nilai SJR dan kuartil dapat berubah setiap tahun; pembaca disarankan memverifikasi ulang menggunakan ISSN di bawah ini.

**Tabel A.1 Jurnal, ISSN, SJR 2025, dan kuartil terbaik**

| Jurnal | ISSN | SJR 2025 | Kuartil terbaik | Artikel |
| --- | --- | ---: | ---: | --- |
| ACM Computing Surveys | 0360-0300; 1557-7341 | 5,985 | Q1 | [1], [8] |
| Computers & Education | 0360-1315 | 4,434 | Q1 | [28] |
| Future Generation Computer Systems | 0167-739X | 1,484 | Q1 | [16] |
| IEEE Communications Surveys & Tutorials | 1553-877X; 2373-745X | 14,838 | Q1 | [2], [3], [7], [13] |
| IEEE Internet of Things Journal | 2327-4662; 2372-2541 | 2,144 | Q1 | [4], [17], [18] |
| IEEE Network | 0890-8044; 1558-156X | 2,580 | Q1 | [30] |
| IEEE Transactions on Dependable and Secure Computing | 1545-5971; 1941-0018 | 1,758 | Q1 | [11] |
| IEEE Transactions on Information Forensics and Security | 1556-6013; 1556-6021 | 2,193 | Q1 | [9], [10] |
| IEEE Transactions on Knowledge and Data Engineering | 1041-4347; 1558-2191 | 3,025 | Q1 | [15] |
| IEEE Transactions on Medical Imaging | 0278-0062; 1558-254X | 2,501 | Q1 | [14] |
| IEEE Transactions on Neural Networks and Learning Systems | 2162-237X; 2162-2388 | 3,153 | Q1 | [22] |
| IEEE Transactions on Pattern Analysis and Machine Intelligence | 0162-8828; 1939-3539 | 4,829 | Q1 | [5] |
| IEEE Transactions on Visualization and Computer Graphics | 1077-2626; 1941-0506 | 0,978 | Q1 | [23]–[25] |
| Information Fusion | 1566-2535; 1872-6305 | 4,197 | Q1 | [12] |
| International Journal of Educational Technology in Higher Education | 2365-9440 | 7,947 | Q1 | [26] |
| JAMIA Open | 2574-2531 | 1,287 | Q1 | [29] |
| Journal of Learning Analytics | 1929-7750 | 0,911 | Q1 | [27] |
| Journal of Network and Computer Applications | 1084-8045; 1095-8592 | 1,704 | Q1 | [20] |
| Knowledge-Based Systems | 0950-7051 | 1,753 | Q1 | [19] |
| Neurocomputing | 0925-2312; 1872-8286 | 1,465 | Q1 | [6] |
| Pattern Recognition | 0031-3203 | 2,147 | Q1 | [21] |

> **Catatan.** SCImago melaporkan kuartil per kategori subjek. Tabel ini mencantumkan **kuartil terbaik** setiap jurnal. Jurnal yang sama dapat berada di Q2 atau Q3 pada kategori lain. Karena itu, klaim “Q1” dalam proposal ini selalu berarti “Q1 pada setidaknya satu kategori subjek yang dilaporkan SCImago 2025”, bukan “Q1 pada semua kategori”.

## Lampiran B. Reproduksi

### B.1 Lingkungan acuan

| Komponen | Versi |
| --- | --- |
| Sistem operasi | Windows 11 (pengembangan); Ubuntu 24.04 (uji) |
| Python | 3.12.16 |
| `flwr` | 1.45.0 |
| `flwr-datasets` | 0.6.1 |
| `streamlit` | 1.68.0 |
| `pandas` | 2.3.3 |
| `numpy` | 2.5.5 |
| `altair` | 6.4.0 |

### B.2 Perintah

```powershell
cd quickstart-pandas
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Untuk menjalankan tanpa jaringan setelah cache dataset tersedia:

```powershell
$env:HF_HUB_OFFLINE = "1"
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

### B.3 Keluaran yang diharapkan

- Tiga uji unit lulus.
- Simulasi 3 putaran × 3 klien menghasilkan `3/3 clients, 150 rows` per putaran.
- Histogram `SepalLengthCm` berjumlah 150 dan `SepalWidthCm` berjumlah 150.
- Batas bin tercetak sebagai `[2.0, 2.889, 3.778, 4.667, 5.556, 6.444, 7.333, 8.222, 9.111, 10.0]`.

### B.4 Rendering diagram

Sumber arsitektur berada di `docs/diagrams/source/10-arsitektur.dot`. Render ulang dengan Graphviz melalui Kroki:

```powershell
curl.exe -sS -o docs\diagrams\svg\10-arsitektur.svg `
  -X POST -H "Content-Type: text/plain; charset=utf-8" `
  --data-binary "@docs\diagrams\source\10-arsitektur.dot" `
  https://kroki.io/graphviz/svg
```

Diagram lain menggunakan PlantUML dan dapat dirender dengan PlantUML atau Kroki. Indeks lengkap ada di [`docs/diagrams/README.md`](../diagrams/README.md).

### B.5 Catatan reproduksibilitas

- Partisi data deterministik (`seed=42`).
- Pemilihan klien pada `run_rounds` belum di-seed; untuk reproduksi penuh, gunakan `m=N` atau tambahkan seed eksplisit.
- Angka latensi dan payload bergantung pada perangkat dan cache; laporkan sebagai *baseline*, bukan benchmark universal.

## Referensi

[1] M. Ye, X. Fang, B. Du, P. C. Yuen, and D. Tao, "Heterogeneous federated learning: State-of-the-art and research challenges," *ACM Computing Surveys*, vol. 56, no. 3, pp. 1–44, 2023, doi: 10.1145/3625558.

[2] E. T. Martínez Beltrán et al., "Decentralized federated learning: Fundamentals, state of the art, frameworks, trends, and challenges," *IEEE Communications Surveys & Tutorials*, vol. 25, no. 4, pp. 2983–3013, 2023, doi: 10.1109/COMST.2023.3315746.

[3] Z. Wang, H. Ji, Y. Zhu, D. Wang, and Z. Han, "A survey on federated analytics: Taxonomy, enabling techniques, applications and open issues," *IEEE Communications Surveys & Tutorials*, vol. 28, pp. 2457–2496, 2026, doi: 10.1109/COMST.2025.3558755.

[4] Z. Lu, H. Pan, Y. Dai, X. Si, and Y. Zhang, "Federated learning with non-IID data: A survey," *IEEE Internet of Things Journal*, vol. 11, no. 11, pp. 19188–19209, 2024, doi: 10.1109/JIOT.2024.3376548.

[5] W. Huang et al., "Federated learning for generalization, robustness, fairness: A survey and benchmark," *IEEE Transactions on Pattern Analysis and Machine Intelligence*, vol. 46, no. 12, pp. 9387–9406, 2024, doi: 10.1109/TPAMI.2024.3418862.

[6] B. Liu, N. Lv, Y. Guo, and Y. Li, "Recent advances on federated learning: A systematic survey," *Neurocomputing*, vol. 597, Art. no. 128019, 2024, doi: 10.1016/j.neucom.2024.128019.

[7] Q. Duan, J. Huang, S. Hu, R. Deng, Z. Lu, and S. Yu, "Combining federated learning and edge computing toward ubiquitous intelligence in 6G network: Challenges, recent advances, and future directions," *IEEE Communications Surveys & Tutorials*, vol. 25, no. 4, pp. 2892–2950, 2023, doi: 10.1109/COMST.2023.3316615.

[8] J. Chen, H. Yan, Z. Liu, M. Zhang, H. Xiong, and S. Yu, "When federated learning meets privacy-preserving computation," *ACM Computing Surveys*, vol. 56, no. 12, pp. 1–36, 2024, doi: 10.1145/3679013.

[9] A. Yazdinejad, A. Dehghantanha, H. Karimipour, G. Srivastava, and R. M. Parizi, "A robust privacy-preserving federated learning model against model poisoning attacks," *IEEE Transactions on Information Forensics and Security*, vol. 19, pp. 6693–6708, 2024, doi: 10.1109/TIFS.2024.3420126.

[10] K. Wei et al., "Personalized federated learning with differential privacy and convergence guarantee," *IEEE Transactions on Information Forensics and Security*, vol. 18, pp. 4488–4503, 2023, doi: 10.1109/TIFS.2023.3293417.

[11] X. Wang, L. Mo, L. Guo, Z. Lu, Z. Liu, and M. Xue, "Online streaming sampling publication method over sliding windows with differential privacy," *IEEE Transactions on Dependable and Secure Computing*, vol. 22, no. 6, pp. 6896–6912, 2025, doi: 10.1109/TDSC.2025.3592267.

[12] T. H. Rafi, F. A. Noor, T. Hussain, and D. K. Chae, "Fairness and privacy preserving in federated learning: A survey," *Information Fusion*, vol. 105, Art. no. 102198, 2024, doi: 10.1016/j.inffus.2023.102198.

[13] Y. Wan, Y. Qu, W. Ni, Y. Xiang, L. Gao, and E. Hossain, "Data and model poisoning backdoor attacks on wireless federated learning, and the defense mechanisms: A comprehensive survey," *IEEE Communications Surveys & Tutorials*, vol. 26, no. 3, pp. 1861–1897, 2024, doi: 10.1109/COMST.2024.3361451.

[14] A. Hatamizadeh et al., "Do gradient inversion attacks make federated learning unsafe?" *IEEE Transactions on Medical Imaging*, vol. 42, no. 7, pp. 2044–2056, 2023, doi: 10.1109/TMI.2023.3239391.

[15] Y. Liu et al., "Vertical federated learning: Concepts, advances, and challenges," *IEEE Transactions on Knowledge and Data Engineering*, vol. 36, no. 7, pp. 3615–3634, 2024, doi: 10.1109/TKDE.2024.3352628.

[16] P. Qi, D. Chiaro, A. Guzzo, M. Ianni, G. Fortino, and F. Piccialli, "Model aggregation techniques in federated learning: A comprehensive survey," *Future Generation Computer Systems*, vol. 150, pp. 272–293, 2024, doi: 10.1016/j.future.2023.09.008.

[17] L. Fu, H. Zhang, G. Gao, M. Zhang, and X. Liu, "Client selection in federated learning: Principles, challenges, and opportunities," *IEEE Internet of Things Journal*, vol. 10, no. 24, pp. 21811–21819, 2023, doi: 10.1109/JIOT.2023.3299573.

[18] A. Rauniyar et al., "Federated learning for medical applications: A taxonomy, current trends, challenges, and future research directions," *IEEE Internet of Things Journal*, vol. 11, no. 5, pp. 7374–7398, 2024, doi: 10.1109/JIOT.2023.3329061.

[19] S. Rani, A. Kataria, S. Kumar, and P. Tiwari, "Federated learning for secure IoMT-applications in smart healthcare systems: A comprehensive review," *Knowledge-Based Systems*, vol. 274, Art. no. 110658, 2023, doi: 10.1016/j.knosys.2023.110658.

[20] N. Anjum, Z. Latif, and H. Chen, "Security and privacy of industrial big data: Motivation, opportunities, and challenges," *Journal of Network and Computer Applications*, vol. 237, Art. no. 104130, 2025, doi: 10.1016/j.jnca.2025.104130.

[21] H. Guan, P. T. Yap, A. Bozoki, and M. Liu, "Federated learning for medical image analysis: A survey," *Pattern Recognition*, vol. 151, Art. no. 110424, 2024, doi: 10.1016/j.patcog.2024.110424.

[22] Y. Shi, H. Yu, and C. Leung, "Towards fairness-aware federated learning," *IEEE Transactions on Neural Networks and Learning Systems*, vol. 35, no. 9, pp. 11922–11938, 2024, doi: 10.1109/TNNLS.2023.3263594.

[23] J. Kim et al., "PhenoFlow: A human-LLM driven visual analytics system for exploring large and complex stroke datasets," *IEEE Transactions on Visualization and Computer Graphics*, vol. 31, no. 1, pp. 470–480, 2025, doi: 10.1109/TVCG.2024.3456215.

[24] A. Narechania, K. Odak, M. El-Assady, and A. Endert, "ProvenanceWidgets: A library of UI control elements to track and dynamically overlay analytic provenance," *IEEE Transactions on Visualization and Computer Graphics*, vol. 31, no. 1, pp. 1235–1245, 2025, doi: 10.1109/TVCG.2024.3456144.

[25] G. Moreira et al., "Curio: A dataflow-based framework for collaborative urban visual analytics," *IEEE Transactions on Visualization and Computer Graphics*, vol. 31, no. 1, pp. 1224–1234, 2025, doi: 10.1109/TVCG.2024.3456353.

[26] R. Kaliisa, I. Jivet, and P. Prinsloo, "A checklist to guide the planning, designing, implementation, and evaluation of learning analytics dashboards," *International Journal of Educational Technology in Higher Education*, vol. 20, no. 1, Art. no. 28, 2023, doi: 10.1186/s41239-023-00394-6.

[27] G. Ramaswami, T. Susnjak, and A. Mathrani, "Effectiveness of a learning analytics dashboard for increasing student engagement levels," *Journal of Learning Analytics*, vol. 10, no. 3, pp. 115–134, 2023, doi: 10.18608/jla.2023.7935.

[28] L. Yan et al., "The effects of generative AI agents and scaffolding on enhancing students' comprehension of visual learning analytics," *Computers & Education*, vol. 234, Art. no. 105322, 2025, doi: 10.1016/j.compedu.2025.105322.

[29] M. B. Palchuk et al., "A global federated real-world data and analytics platform for research," *JAMIA Open*, vol. 6, no. 2, Art. no. ooad035, 2023, doi: 10.1093/jamiaopen/ooad035.

[30] J. M. Parra-Ullauri et al., "Federated analytics for 6G networks: Applications, challenges, and opportunities," *IEEE Network*, vol. 38, no. 2, pp. 9–17, 2024, doi: 10.1109/MNET.2024.3355218.

