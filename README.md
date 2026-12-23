# Lintas Kota · Penjemputan taksi kuning di New York

[![Validasi](https://github.com/TegarReskiPratama/tugas2-abd-2026/actions/workflows/lint_check.yml/badge.svg?branch=main)](https://github.com/TegarReskiPratama/tugas2-abd-2026/actions/workflows/lint_check.yml)

**Kapan koordinator perlu memeriksa ketersediaan taksi?** Sepanjang Januari–Maret 2024, waktu penjemputan tersibuk di New York adalah pukul 18.00–18.59. Kamis pada jam tersebut mencatat rata-rata 8.945 perjalanan. Dashboard ini membantu perencana armada membandingkan pola itu antarwilayah dan mengukur seberapa jauh prakiraan harian bisa meleset.

## Tautan Produk Data

- **[Live Dashboard (Streamlit Community Cloud)](https://lintas-kota-abd-2026.streamlit.app/)**
- **[Dataset Olahan (Hugging Face)](https://huggingface.co/datasets/Aldela6666/lintas-kota-nyc-q1-2024)** · [Data sumber](https://huggingface.co/datasets/dknoxon/nyc-tlc-yellow-2024-25)
- **[Video Presentasi Tugas 2 (Google Drive)](https://drive.google.com/drive/folders/1eSZG8nSFWpk80GVo3rAse_tqpWt5ld6h?usp=sharing)** · Aldela Kurniawati dan Tegar Reski Pratama

[![Tampilan Streamlit dengan periode, empat indikator, tren harian dan distribusi jam](docs/dashboard.png)](https://lintas-kota-abd-2026.streamlit.app/)

## Tim dan ruang lingkup

[Tugas 2 Analisis Big Data](https://github.com/UMM-GURU/tugas2-abd-2026) · Universitas Muhammadiyah Malang · [Identitas](identitas.md) · [Proposal dan arsitektur](docs/architecture.md)

| Nama | NIM | GitHub | Peran |
|---|---|---|---|
| Tegar Reski Pratama | 202310370311215 | [@TegarReskiPratama](https://github.com/TegarReskiPratama) | Data Backend dan Repo & Deploy Maintainer |
| Aldela Kurniawati | 202310370311209 | [@aldela5612](https://github.com/aldela5612) | Aplikasi Frontend |

Satu observasi sumber adalah satu perjalanan taksi kuning yang tercatat oleh [NYC Taxi & Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). Tiga partisi Parquet di [Hugging Face](https://huggingface.co/datasets/dknoxon/nyc-tlc-yellow-2024-25/tree/952bf70ac969c75e7d4682fe778ef0231764b9ae/year%3D2024) berisi **9.554.778 baris** dengan ukuran total **160.389.205 byte**. Setelah satu duplikat persis dan 386.092 baris di luar kriteria disisihkan, tersisa **9.168.685 perjalanan** pada 91 tanggal di lima wilayah. Batas waktu mengikuti jam lokal New York.

| Berkas | Kegunaan |
|---|---|
| [Panduan data](data/README.md) dan [laporan kualitas](data/reports/quality.json) | Perolehan, checksum, kriteria seleksi, skema dan rekonsiliasi |
| [Agregat per jam](data/snapshot/hourly.parquet) | 8.648 kelompok tanggal, jam dan wilayah |
| [Prediksi harian](data/snapshot/forecast.parquet) dan [metrik](data/reports/model.json) | Aktual, prakiraan dan evaluasi Maret |
| [Pipeline](src/pipeline.py), [model](src/forecast.py) dan [kueri](src/queries.py) | Pemrosesan DuckDB dan Polars, pemodelan serta filter berparameter |
| [Aplikasi Streamlit](app.py), [versi web](web) dan [pengujian](tests) | Tampilan interaktif, ekspor dan pemeriksaan otomatis |

## Menjelajahi dashboard

1. Di **Ikhtisar**, pilih tanggal, wilayah asal, kelompok hari, dan jam. Empat kartu merangkum jumlah perjalanan, tagihan, durasi, dan jarak. Coba **Sabtu–Minggu** untuk melihat 2.591.645 perjalanan.
2. Pilih **Atur ulang filter**, lalu buka **Wilayah**. Bandingkan volume pada peta dengan durasi perjalanan pada grafik sebar. Coba memilih Staten Island saja untuk melihat cara aplikasi melindungi statistik kelompok kecil.
3. Di **Uji prediksi**, bandingkan garis aktual, acuan mingguan, dan Ridge. Evaluasi selalu mencakup seluruh kota pada Maret agar kedua pendekatan dibandingkan pada tanggal yang sama.
4. Di **Data & unduhan**, unduh CSV ringkasan harian sesuai filter. Aplikasi Streamlit juga menyediakan tombol pemeriksaan jumlah baris sumber melalui DuckDB dan `hf://`.
5. Di halaman [Pola Mingguan](https://lintas-kota-abd-2026.streamlit.app/Pola_Mingguan) pada Streamlit, bandingkan penjemputan Senin–Jumat dengan akhir pekan. Buka **Akurasi prediksi** untuk memeriksa galat harian pada Maret. Filter penjemputan tidak mengubah hasil evaluasi seluruh kota.

## Insight Utama

Angka berikut menggunakan seluruh periode dan wilayah kecuali jika ada pilihan yang disebutkan.

1. **Puncak harian hampir dua kali lipat dibanding hari terendah.** Grafik *Volume harian* menunjukkan 130.641 perjalanan pada 9 Maret dan 64.656 pada 7 Januari. Pada 14 Maret tercatat 130.637 perjalanan, hanya empat lebih sedikit dari puncak. Perencana perlu memeriksa beberapa hari sibuk sebelum menentukan kapasitas.
2. **Satu dari lima penjemputan terjadi pada pukul 17.00–19.59.** Grafik *Jam tersibuk* mencatat 1.884.859 perjalanan dalam tiga jam itu (20,56%). Jam 18.00 sendiri menyumbang 664.905 (7,25%). Pergantian sif pada rentang tersebut perlu mempertimbangkan berapa kendaraan yang tetap tersedia.
3. **Kamis dan Senin memiliki pola berbeda.** Ringkasan harian menunjukkan rata-rata 114.254 penjemputan pada Kamis dan 83.590 pada Senin, selisih 36,7%. Sel tertinggi pada *Ritme mingguan* adalah Kamis pukul 18.00 dengan rata-rata 8.944,6 penjemputan. Satu jadwal seragam untuk seluruh hari kerja dapat melewatkan variasi ini.
4. **Manhattan mendominasi angka kota.** Grafik *Pangsa wilayah* menempatkan Manhattan di posisi pertama dengan 8.277.908 perjalanan (90,28%). Queens berada di urutan kedua dengan 782.973 (8,54%). Gunakan filter wilayah sebelum menerapkan pola kota untuk merencanakan satu area.
5. **Perjalanan dari Queens rata-rata lebih lama dan lebih mahal.** Pada grafik *Durasi dan tagihan*, rata-rata Queens adalah 34,4 menit dan US$72,63, sedangkan Manhattan 13,5 menit dan US$23,04. Perhitungan memakai perjalanan dengan pengukuran tersedia. Data agregat ini belum menjelaskan penyebab perbedaan tarif.
6. **Acuan mingguan unggul dalam uji Maret.** Pada *Uji prediksi*, MAE acuan mingguan 5.425,77 perjalanan per hari, sekitar 19,6% lebih rendah daripada MAE Ridge 6.748,71. Pada 9 Maret keduanya memperkirakan terlalu rendah. Grafik galat menunjukkan kekurangan prediksi Ridge sebesar 21.893 perjalanan. Sisakan ruang untuk lonjakan yang tidak ditangkap pola mingguan.

## Metode dan evaluasi

DuckDB memproses satu partisi per bulan dengan ruang kerja sementara di disk. Polars memeriksa kunci dan kalender, menghitung rata-rata bergerak, serta membentuk fitur historis. Streamlit menggunakan dua Parquet ringkas berukuran total kurang dari 100 kB. Koneksi disimpan selama enam jam dan hasil kueri selama satu jam untuk paling banyak 64 kombinasi filter. Delapan grafik Plotly menyajikan tren, distribusi jam, peta panas, peta geografis, pangsa, sebaran, prediksi dan galat.

Perkiraan dibuat untuk satu hari ke depan. Setelah 14 hari awal untuk riwayat, model dilatih pada 46 tanggal (15 Januari–29 Februari). Model diuji pada 31 hari Maret tanpa pengacakan. Fitur pada hari prediksi hanya memakai informasi yang tersedia sampai sehari sebelumnya. [Rincian evaluasi](docs/model.md) menjelaskan simulasi dan keterbatasan.

| Metode | MAE, perjalanan per hari | RMSE, perjalanan per hari |
|---|---:|---:|
| Hari yang sama minggu lalu | **5.425,77** | **7.196,81** |
| Regresi Ridge | 6.748,71 | 8.547,71 |

MAE menunjukkan besar kesalahan rata-rata. RMSE memberi bobot lebih besar pada kesalahan ekstrem. Pengujian satu bulan belum mewakili siklus tahunan. Data penjemputan juga tidak mengukur permintaan yang gagal terlayani, jumlah pengemudi yang tersedia, atau pendapatan bersih.

## Menjalankan secara lokal

Gunakan Python 3.12 dalam lingkungan virtual aktif. Salinan agregat sudah tersedia di repositori sehingga aplikasi bisa langsung dijalankan setelah instalasi.

```bash
git clone https://github.com/TegarReskiPratama/tugas2-abd-2026.git
cd tugas2-abd-2026
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Untuk Docker, jalankan dari akar repositori saat port 8501 tersedia.

```bash
docker build -t lintas-kota-abd:1.0 .
docker run --rm -p 127.0.0.1:8501:8501 --memory 1g lintas-kota-abd:1.0
```

Buka [dashboard lokal](http://localhost:8501) atau [periksa kesehatan server](http://localhost:8501/_stcore/health). Kontainer memakai pengguna non-root. Dataset mentah, berkas rahasia dan video dikecualikan dari konteks build.

### Reproduksi analisis dan pengujian

```bash
python -m pip install -r requirements-dev.txt
python scripts/unduh_data.py
python -m src.pipeline
python -m src.forecast
python -m pytest -q
```

Dua perintah terakhir di bawah ini membangun dan menjalankan versi web lokal dengan Plotly yang disertakan dalam hasil build.

```bash
python scripts/build_pages.py
python -m http.server 8000 --bind 127.0.0.1 --directory public
```

## Publikasi dan CI/CD

| Komponen | Status dan konfigurasi |
|---|---|
| [Streamlit Community Cloud](https://lintas-kota-abd-2026.streamlit.app/) | Dashboard utama dapat dibuka tanpa login. Streamlit menjalankan [`app.py`](app.py) dari branch `main` dengan Python 3.12. Halaman [Pola Mingguan](https://lintas-kota-abd-2026.streamlit.app/Pola_Mingguan) menyediakan perbandingan hari kerja dan akhir pekan. |
| Hugging Face | DuckDB membaca [dua Parquet tim](https://huggingface.co/datasets/Aldela6666/lintas-kota-nyc-q1-2024) melalui `hf://`. Pengaturan Cloud menggunakan `HF_DATASET = "Aldela6666/lintas-kota-nyc-q1-2024"`. Lihat [cara verifikasi](data/README.md#evaluasi-historis-dan-distribusi) atau periksa keterangan sumber di bawah halaman Pola Mingguan. |
| [GitHub Pages](https://tegarreskipratama.github.io/tugas2-abd-2026/) | Versi pendamping menyajikan filter, grafik, hasil evaluasi, CSV dan [arsip demo aplikasi 4 menit 19 detik](https://tegarreskipratama.github.io/tugas2-abd-2026/#demo) ([MP4](https://tegarreskipratama.github.io/tugas2-abd-2026/demo.mp4) · [Transkrip](docs/transkrip.md)). Perhitungan eksplorasi berjalan di browser menggunakan salinan agregat. |
| [GitHub Actions](https://github.com/TegarReskiPratama/tugas2-abd-2026/actions) | Job `validate` memeriksa dependensi, kompilasi, lint, pytest, sintaks JavaScript dan build web. Job `publish` menerbitkan Pages setelah validasi `main` berhasil. |

Perubahan berikutnya masuk lewat branch peran dan pull request ke `main`. Perbarui branch, tunggu `validate` dan minta ulasan anggota lain dari akunnya sendiri. Bukti kontribusi tersedia pada [riwayat commit](https://github.com/TegarReskiPratama/tugas2-abd-2026/commits/main/) dan [pull request](https://github.com/TegarReskiPratama/tugas2-abd-2026/pulls?q=is%3Apr+is%3Amerged). Lihat juga [tutorial pengampu](docs/tutorial_deploy.md).

[Pemeriksaan dashboard](https://github.com/TegarReskiPratama/tugas2-abd-2026/actions/workflows/jaga_app_aktif.yml) berjalan setiap enam jam. Variabel Actions `STREAMLIT_URL` menunjuk ke [aplikasi publik](https://lintas-kota-abd-2026.streamlit.app/). Playwright membuka aplikasi tanpa login dan memeriksa indikator **Total perjalanan**. Untuk menguji secara manual, buka workflow tersebut dan pilih **Run workflow**.

## Etika Data dan UU PDP

[UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi](https://peraturan.bpk.go.id/Details/229798/uu-no-27-tahun-2022) menjadi acuan untuk menilai kemungkinan identifikasi langsung maupun tidak langsung. Kolom analisis tidak memuat nama atau nomor identitas penumpang. Namun, waktu tepat, zona, rute, jarak dan jumlah pembayaran dapat dikaitkan dengan informasi lain untuk mengenali seseorang, khususnya pada perjalanan yang jarang terjadi.

- **Pembatasan tujuan.** Produk membantu perencanaan kapasitas agregat. Hindari pelacakan individu dan penilaian pengemudi dari data ini.
- **Minimisasi.** Aplikasi hanya menyajikan volume per jam dan wilayah, serta statistik ringkas. Catatan perjalanan, waktu persis dan zona tujuan tidak ikut diterbitkan dalam data olahan maupun CSV.
- **Kelompok kecil.** Untuk kelompok dengan kurang dari sepuluh perjalanan, statistik uang, waktu dan jarak dikosongkan sebelum publikasi. Volume tetap dihitung. Rata-rata menggunakan 9.162.903 perjalanan terukur, sementara 5.782 lainnya hanya menyumbang volume.
- **Risiko tersisa.** Volume kecil tetap dapat mengungkap ada perjalanan pada suatu jam. Ambang sepuluh mengurangi paparan dan tidak menjamin anonimitas. Simpan data mentah hanya selama diperlukan untuk audit dan jangan gabungkan dengan data identitas.
- **Keadilan interpretasi.** Penjemputan taksi kuning tidak mewakili seluruh moda atau seluruh warga. Volume rendah suatu wilayah belum cukup untuk menyimpulkan rendahnya kebutuhan transportasi.

## Pernyataan Penggunaan AI (AI Disclosure Statement)

**Ya.** OpenAI ChatGPT/Codex membantu menyusun dan menjalankan pipeline, model, kueri, antarmuka, pengujian, Docker, workflow GitHub, analisis hasil, dokumentasi dan naskah demo. Demo aplikasi yang diarsipkan di GitHub Pages menggunakan rekaman aplikasi serta [narasi sintetis Piper](docs/transkrip.md#kredit). Angka dalam laporan berasal dari pemrosesan dataset dan hasil evaluasi yang dapat dijalankan ulang.

**Komitmen tim.** Setiap anggota bertanggung jawab mempelajari, memeriksa dan menjelaskan kode serta hasil yang diserahkan. Kontribusi dan ulasan perorangan harus dilakukan dari akun masing-masing. Tim bertanggung jawab atas integritas data, interpretasi dan fungsi produk saat presentasi.
