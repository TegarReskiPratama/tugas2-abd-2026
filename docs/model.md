# Seberapa baik volume esok hari dapat diperkirakan?

Perencana armada memerlukan perkiraan jumlah penjemputan harian di lima wilayah. Kami membandingkan regresi Ridge dengan aturan sederhana yang menggunakan jumlah perjalanan tepat tujuh hari sebelumnya. Unit galat adalah perjalanan per hari di seluruh kota.

## Desain uji

Dari 91 total harian yang telah melalui validasi, 14 hari pertama membentuk riwayat. Model memakai **46 hari latih** pada 15 Januari–29 Februari 2024. **31 hari uji** pada 1–31 Maret dijaga terpisah tanpa pengacakan. Model hanya dilatih sekali. Pada setiap prediksi satu hari ke depan, volume aktual sampai kemarin boleh digunakan, termasuk hari uji yang sudah lewat. Ini simulasi bergulir dengan informasi terbaru, bukan ramalan sebulan sekaligus.

Fitur terdiri dari volume 1, 7 dan 14 hari lalu, rata-rata 7 hari yang berakhir kemarin, sinus dan kosinus hari dalam minggu serta indikator akhir pekan. Standardisasi hanya dipelajari pada data latih. Ridge memakai penalti tetap 4 untuk menstabilkan koefisien saat fitur lag berkorelasi. Prediksi dibulatkan ke jumlah perjalanan nonnegatif. Model dilatih atas 46 baris agregat, sehingga tidak ada matriks jutaan perjalanan di memori.

| Pendekatan | MAE | RMSE |
|---|---:|---:|
| Volume 7 hari sebelumnya | **5.425,77** | **7.196,81** |
| Regresi Ridge | 6.748,71 | 8.547,71 |

MAE merata-ratakan nilai absolut selisih aktual dan prediksi. RMSE adalah akar rata-rata kuadrat selisih dan memberi bobot lebih pada kesalahan besar. Perhitungan memakai 31 hari yang sama. [Hasil mesin](../data/reports/model.json) dan [kode](../src/forecast.py) tersedia untuk audit.

## Keputusan dan batas penggunaan

Acuan mingguan memiliki MAE sekitar 19,6% lebih rendah dibanding Ridge. Pada 9 Maret, volume mencapai 130.641 perjalanan. Ridge memperkirakan 108.748 dan acuan mingguan 115.840. Keduanya meremehkan puncak. Tim operasional dapat memakai acuan mingguan sebagai titik awal, lalu memeriksa kapasitas ekstra saat ada agenda kota atau perubahan cuaca.

Tiga bulan ini tidak cukup untuk menguji pola tahunan, dampak sebab-akibat, atau perubahan pasar terkini. Pengujian berikutnya membutuhkan beberapa periode uji berurutan dan informasi yang benar-benar tersedia sebelum hari prediksi. Model berlaku di tingkat kota. Filter eksplorasi dashboard tidak mengubah populasi evaluasi.
