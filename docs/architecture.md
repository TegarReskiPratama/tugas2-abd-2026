# Lintas Kota · Arsitektur dan proposal produk data

**Analisis Big Data · Universitas Muhammadiyah Malang · Fase 1–4**

Tegar Reski Pratama dan Aldela Kurniawati

## 1. Masalah dan sasaran pengguna

### Kapan perlu memeriksa ketersediaan armada?

Seorang koordinator sif perlu memilih waktu pergantian pengemudi. Total bulanan menutupi lonjakan satu jam, sedangkan pola seluruh kota bisa didominasi satu wilayah. Membuka ulang jutaan catatan setiap kali memilih jam akan menghambat perbandingan saat rapat.

**Pengguna utama** adalah perencana armada dan analis mobilitas yang mengevaluasi penjemputan taksi kuning di lima wilayah New York. Mereka dapat memilih hari dan wilayah, mencari jam sibuk, lalu memeriksa apakah prakiraan esok hari cukup andal untuk perencanaan awal.

**Contoh keputusan.** Pada data lengkap, Kamis pukul 18.00 rata-rata mencatat 8.944,6 perjalanan. Koordinator dapat memeriksa kapasitas pada jendela tersebut, memilih Queens, lalu membandingkan durasi dan volume dengan Manhattan. Durasi yang lebih panjang dapat mengurangi jumlah perjalanan yang bisa dilayani per sif. Untuk menetapkan jumlah kendaraan, koordinator masih memerlukan data pasokan, waktu tunggu dan permintaan yang gagal dilayani.

## 2. Sumber dan skala

| Aspek | Spesifikasi |
|---|---|
| Perjalanan | [NYC TLC Yellow Taxi Trip Records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) melalui [Hugging Face Datasets](https://huggingface.co/datasets/dknoxon/nyc-tlc-yellow-2024-25) |
| Skala | Tiga Parquet bulanan, 160.389.205 byte, 9.554.778 catatan awal |
| Unit pengamatan | Satu perjalanan dengan waktu jemput dan tiba dalam jam lokal New York |
| Periode | 1 Januari–31 Maret 2024, 91 tanggal termasuk 29 Februari |
| Dimensi | Tanggal, jam, hari dalam minggu, wilayah asal |
| Kolom sumber | `tpep_pickup_datetime`, `tpep_dropoff_datetime`, `PULocationID`, `trip_distance`, `total_amount` |
| Geografi | [Kamus zona TLC](https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv) dan [batas wilayah NYC](https://a841-dotweb01.nyc.gov/arcgis/rest/services/GAZETTEER/Borough_Boundaries/MapServer/0) |
| Hasil | 9.168.685 perjalanan, 8.648 kelompok jam dan wilayah, 31 tanggal uji |
| Audit | [Revisi, checksum dan rekonsiliasi](../data/reports/quality.json) · [skema dan aturan](../data/README.md) |

## 3. Aliran data

```mermaid
flowchart TD
    HF["Hugging Face · Parquet publik NYC TLC"] --> Download["Unduh per bulan dan verifikasi SHA-256"]
    Zones["Kamus zona TLC"] --> Download
    Download --> Raw["data/raw · hanya di komputer pengolah"]
    Raw --> Duck["DuckDB · deduplikasi, validasi, join, agregasi"]
    Duck --> Audit["Laporan kualitas JSON"]
    Duck --> Hour["Polars · validasi agregat dan pemeriksaan penyamaran"]
    Hour --> Daily["Total harian dan fitur historis"]
    Daily --> Forecast["Ridge dan acuan mingguan · uji Maret"]
    Hour --> Snapshot["Parquet ringkas · hourly dan forecast"]
    Forecast --> Snapshot
    Snapshot --> Remote["Hugging Face Datasets · agregat tim"]
    Remote -->|hf://| DB["DuckDB · tabel dalam memori"]
    Snapshot -.->|Salinan lokal| DB
    Filters["Tanggal, wilayah, hari, jam"] --> Query["Kueri berparameter dan rata-rata bergerak"]
    DB --> Query
    Query --> Cache["Cache hasil Streamlit"]
    Cache --> UI["Streamlit Community Cloud · KPI, Plotly, CSV"]
    Snapshot --> Build["GitHub Actions · build_pages.py"]
    Build --> Pages["GitHub Pages · Plotly dan filter di browser"]
```

[Aplikasi Streamlit Community Cloud](https://lintas-kota-abd-2026.streamlit.app/) menjalankan `app.py` dari `main` dengan Python 3.12. Di Cloud, `HF_DATASET` menunjuk ke [Aldela6666/lintas-kota-nyc-q1-2024](https://huggingface.co/datasets/Aldela6666/lintas-kota-nyc-q1-2024). DuckDB membaca `hourly.parquet` dan `forecast.parquet` melalui `hf://`. Sumber yang digunakan dapat diperiksa di bagian bawah [Pola Mingguan](https://lintas-kota-abd-2026.streamlit.app/Pola_Mingguan).

Bila pembacaan jarak jauh gagal, aplikasi memberi peringatan dan menggunakan salinan di `data/snapshot`. Menjalankan aplikasi tanpa `HF_DATASET` langsung memakai salinan tersebut. Tombol audit pada halaman utama memeriksa jumlah baris sumber mentah dari metadata tiga partisi publik secara terpisah.

GitHub Pages menyediakan tampilan interaktif tanpa proses Python di server. Build mengemas kolom terpilih, batas peta, skor model, pustaka Plotly dan video. Browser menghitung ulang statistik deskriptif dari agregat yang sama. Pelatihan model dan pemeriksaan sumber jarak jauh berada di luar halaman ini.

## 4. Pemrosesan dan cache

### Pengolahan di luar aplikasi

1. `scripts/unduh_data.py` memeriksa SHA-256 sumber dan kamus zona. Pengulangan melewati berkas yang cocok.
2. `src/pipeline.py` memproses satu bulan per iterasi. DuckDB memakai tiga thread, batas memori mesin 950 MB dan direktori sementara di disk. Pemilahan waktu, jarak, biaya, duplikasi dan zona dilakukan sebelum agregasi. Setiap baris yang ditolak mendapat satu alasan.
3. Pada kombinasi tanggal, jam dan wilayah berisi kurang dari sepuluh perjalanan, DuckDB mengganti jumlah sen, jarak dan detik dengan null. Polars memeriksa aturan itu, keunikan kunci dan kelengkapan kalender. Volume tetap tersedia.
4. `src/forecast.py` membentuk fitur historis dari total harian dengan Polars. Riwayat dua minggu mendahului 46 tanggal latih dan 31 tanggal uji. Hanya data latih yang menentukan skala dan koefisien Ridge. [Dokumen evaluasi](model.md) menjelaskan acuan, galat dan batas pemakaian.

### Kueri aplikasi

`src/queries.py` menggunakan dua thread dan batas memori DuckDB 200 MB. Setiap panggilan memiliki kursor dan tabel sementara sendiri. Nilai filter diikat dengan parameter SQL. Kalender memasukkan tanggal terpilih dengan nol penjemputan. Polars menghitung rata-rata bergerak pada tanggal terpilih dalam tujuh hari kalender terakhir. Peta panas membagi volume setiap sel dengan jumlah kemunculan hari tersebut dalam rentang.

| Objek Streamlit | Masa simpan | Alasan |
|---|---|---|
| `st.cache_resource` pada koneksi | 6 jam | Memuat dua Parquet sekali per sumber dan menggunakan kursor terpisah |
| `st.cache_data` pada agregasi | 1 jam, paling banyak 64 kombinasi | Mempercepat pilihan yang berulang dan membatasi pertumbuhan cache |
| `st.cache_data` pada evaluasi | 1 jam | Hasil model tetap untuk seluruh kota |
| `st.cache_data` pada audit sumber | 24 jam | Membatasi permintaan ke metadata jarak jauh |

## 5. Rancangan layar dan interaksi

```text
┌─────────────────────┬───────────────────────────────────────────────────┐
│ Filter analisis     │ Penjemputan taksi kuning · periode dan wilayah    │
│ Tanggal             ├────────────┬────────────┬────────────┬────────────┤
│ Wilayah asal        │ Perjalanan │ Tagihan    │ Durasi     │ Jarak      │
│ Kelompok hari       ├────────────┴────────────┴────────────┴────────────┤
│ Rentang jam         │ Ikhtisar   Wilayah   Uji prediksi   Data & unduhan│
│ Atur ulang          ├──────────────────────────────┬────────────────────┤
│                     │ Volume harian dan rerata     │ Jam tersibuk       │
│ Sumber dan periode  ├──────────────────────────────┴────────────────────┤
│                     │ Ritme mingguan dan penjelasan puncak              │
└─────────────────────┴───────────────────────────────────────────────────┘
```

- **Ikhtisar** menampilkan kurva harian, diagram batang per jam dan peta panas hari × jam.
- **Wilayah** membandingkan peta, pangsa dan hubungan antara durasi dan tagihan. Area tanpa pengukuran tidak diberi titik nol.
- **Uji prediksi** membandingkan aktual dengan dua prakiraan dan menunjukkan galat bertanda. Tab menjelaskan cakupan Maret yang tetap.
- **Data & unduhan** menyajikan tabel dan CSV harian sesuai filter. Aplikasi Streamlit juga memeriksa skala sumber di Hugging Face.

Rentang belum lengkap, pilihan tanpa hasil dan statistik yang dilindungi masing-masing memiliki pesan berbeda. Lihat [tampilan aplikasi](dashboard.png) dan [video](https://tegarreskipratama.github.io/tugas2-abd-2026/#demo).

## 6. Pembagian tanggung jawab

| Anggota | Peran | Tanggung jawab |
|---|---|---|
| Tegar Reski Pratama | Data Backend serta Repo & Deploy Maintainer | Sumber, kualitas, kueri, evaluasi, pengujian, Docker, CI, publikasi, dan dokumentasi rilis |
| Aldela Kurniawati | Aplikasi Frontend | Tata letak Streamlit, filter, grafik, narasi, aksesibilitas dan uji pengalaman pengguna |

Tabel ini memuat pembagian peran. Bukti pelaksanaan mengikuti [commit](https://github.com/TegarReskiPratama/tugas2-abd-2026/commits/main/) dan [ulasan pull request](https://github.com/TegarReskiPratama/tugas2-abd-2026/pulls?q=is%3Apr+is%3Amerged) dari akun masing-masing. Setiap anggota perlu meninjau perubahan rekan sebelum penggabungan berikutnya.
