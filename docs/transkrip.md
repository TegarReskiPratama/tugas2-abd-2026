# Tur Lintas Kota

Rekaman layar aplikasi Streamlit dengan narasi sintetis bahasa Indonesia. [Putar video dengan takarir](https://tegarreskipratama.github.io/tugas2-abd-2026/#demo) atau [unduh video](https://tegarreskipratama.github.io/tugas2-abd-2026/demo.mp4).

## 00:00 · Lintas Kota

Kapan taksi kuning paling banyak menjemput penumpang di New York? Dan seberapa tepat jumlah perjalanan esok hari bisa diperkirakan? Lintas Kota membantu perencana armada menjawab kedua pertanyaan ini. Produk ini disusun untuk tugas kelompok Analisis Big Data oleh Tegar Reski Pratama dan Aldela Kurniawati.

## 00:21 · Dari arsip ke dashboard

Data berasal dari komisi taksi dan limusin New York. Tiga berkas publik di Hugging Face mencakup Januari sampai Maret tahun dua ribu dua puluh empat. Dari sembilan juta lima ratus ribu lebih catatan, sekitar sembilan juta seratus enam puluh sembilan ribu perjalanan memenuhi kriteria. Proses pembersihan memeriksa duplikasi, waktu, wilayah, jarak, dan tagihan.

## 00:45 · Membaca indikator

Empat kartu di atas merangkum hasil pilihan. Rata-rata tagihan tercatat sekitar dua puluh tujuh dolar Amerika. Durasi rata-rata lima belas setengah menit, dengan jarak sekitar tiga koma tiga mil. Angka ini menggambarkan perjalanan yang tercatat. Permintaan yang gagal mendapatkan taksi tidak ikut dihitung.

## 01:06 · Puncak harian

Pada grafik kiri, garis tipis menunjukkan volume harian, sementara garis hijau tua meratakan fluktuasi dalam tujuh hari kalender. Puncak terjadi pada sembilan Maret, dengan lebih dari seratus tiga puluh ribu penjemputan. Grafik kanan memperlihatkan jam tersibuk, yaitu pukul enam sore waktu New York.

## 01:27 · Menguji filter

Sekarang kita pilih Sabtu dan Minggu. Jumlah perjalanan turun menjadi sekitar dua juta lima ratus sembilan puluh dua ribu. Keempat indikator dan grafik menyesuaikan pilihan. Kita juga bisa membatasi rentang tanggal, memilih wilayah tertentu, dan menyaring jam penjemputan. Tombol atur ulang mengembalikan cakupan awal.

## 01:48 · Pola hari dan jam

Peta panas membandingkan jam yang sama di setiap hari. Semakin gelap warnanya, semakin banyak penjemputan rata-rata. Kamis pukul enam sore menjadi kombinasi tersibuk, dengan hampir delapan ribu sembilan ratus lima puluh perjalanan. Ini waktu yang patut diperiksa ketika merencanakan pergantian sif.

## 02:09 · Pola antarwilayah

Di tab wilayah, kita melihat lokasi penjemputan pada peta dan pangsanya di grafik batang. Manhattan menyumbang lebih dari sembilan puluh persen perjalanan. Queens berada di urutan kedua dengan sekitar delapan setengah persen. Dominasi ini membuat angka seluruh kota kurang mewakili wilayah lain.

## 02:29 · Durasi dan tagihan

Grafik sebar membandingkan durasi rata-rata dengan tagihan per wilayah. Ukuran titik mengikuti jumlah perjalanan yang bisa diukur. Untuk mengurangi risiko pengenalan individu, pengukuran pada kelompok kecil disembunyikan. Statistik yang kosong tidak boleh dibaca sebagai biaya nol.

## 02:49 · Prediksi satu hari ke depan

Untuk menguji prakiraan, kami memakai Januari dan Februari sebagai periode pelatihan. Setelah menyiapkan riwayat dua minggu, tersedia empat puluh enam hari latih. Seluruh bulan Maret dipisahkan sebagai data uji. Model regresi menggunakan pola hari dan volume historis yang tersedia sampai sehari sebelumnya.

## 03:11 · Membandingkan kesalahan

Hasilnya, acuan sederhana berdasarkan hari yang sama minggu lalu lebih akurat. Rata-rata kesalahan absolutnya sekitar lima ribu empat ratus dua puluh enam perjalanan. Galat model regresi sekitar enam ribu tujuh ratus empat puluh sembilan. Pada sembilan Maret, keduanya memperkirakan volume terlalu rendah. Perencana tetap perlu mengantisipasi lonjakan.

## 03:35 · Audit dan unduhan

Tab data menyediakan ringkasan harian yang bisa diunduh. Pengguna dapat memeriksa jumlah baris sumber di Hugging Face. Data pribadi penumpang dan perjalanan individual tidak ditampilkan. Seluruh perhitungan memakai agregat ringkas sehingga perubahan filter tidak perlu memuat ulang jutaan catatan.

## 03:56 · Keputusan operasional

Kesimpulannya, periksa kapasitas armada pada sore hari, pecah analisis menurut wilayah, dan gunakan pola mingguan sebagai acuan awal. Sebelum dipakai untuk jadwal saat ini, ulangi evaluasi dengan data terbaru. Kode, sumber data, hasil pengujian, dan penjelasan metode tersedia di repositori Lintas Kota.

## Kredit

Video pendidikan ini menggunakan rekaman Lintas Kota dan suara sintetis [Piper id_ID-news_tts-medium](https://huggingface.co/rhasspy/piper-voices/tree/main/id/id_ID/news_tts/medium). Model dilatih dari [Indonesian Speech Database for Text-to-Speech Systems](https://github.com/s-sakti/data_indsp_news_tts). Suara tidak mewakili anggota tim. Video dan naskah dibagikan dengan [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Atribusi [data dan peta](../data/README.md) mengikuti sumber masing-masing.
