# PROPOSAL INOVASI DIGITAL

## PETA-JKN
### Sistem Pendukung Keputusan Rujukan Berbasis Kesesuaian Layanan, Transparansi Data, dan Ketahanan Transaksi

**Healthkathon BPJS Kesehatan 2026**  
**Kategori: Efisiensi Risiko pada Fasilitas Kesehatan**  
**Pengusul: Indra Achmad Rio**  
**Domisili: Kudus**  
**Mahasiswa Universitas Muhammadiyah Tangerang**  
**Tahun: 2026**

> **Ringkasan status karya.** Dokumen ini menjelaskan prototipe PETA-JKN dan rancangan pengembangannya. Aplikasi demonstrasi menggunakan data fasilitas dan kapasitas simulasi wilayah Kudus. Integrasi kapasitas operasional rumah sakit dan transaksi dengan Mobile JKN, P-Care, V-Claim, atau sistem resmi lain bukan kemampuan yang diklaim telah aktif.

## Kata Pengantar

Puji syukur saya panjatkan kepada Tuhan Yang Maha Esa. Melalui proposal ini, saya mengajukan PETA-JKN sebagai inovasi digital pada kategori Efisiensi Risiko Fasilitas Kesehatan dalam Healthkathon BPJS Kesehatan 2026. Gagasan ini berangkat dari kebutuhan di titik pelayanan: dokter FKTP memerlukan cara yang ringkas untuk meninjau pilihan tujuan rujukan, sementara pasien dan rumah sakit membutuhkan informasi perjalanan serta kesiapan layanan yang dapat diperiksa sumber dan waktu pembaruannya.

PETA-JKN mengembangkan pendekatan **Deterministic and Explainable Decision Support Engine**. Sistem menyaring kandidat berdasarkan layanan yang tercatat, kemudian menyajikan faktor jarak atau waktu perjalanan serta indikator kapasitas dengan penjelasan yang dapat diperiksa. Keputusan klinis tetap berada pada dokter. Status data ditampilkan bersama sumbernya sehingga pengguna dapat menilai dasar rekomendasi dengan tepat.

Prototipe yang saya kembangkan menyediakan alur pencarian rekomendasi, peta, simulasi reservasi, tiket digital, validasi check-in, dan pemantauan kapasitas. Tahap berikutnya adalah menguji alur bersama pemangku kepentingan dan menyiapkan integrasi melalui mekanisme resmi. Manfaatnya akan dinilai dengan indikator dan pembanding yang ditetapkan sebelum uji.

Saya menyampaikan proposal ini untuk mendapat masukan dari BPJS Kesehatan, tenaga kesehatan, rumah sakit, pengelola data, dan peserta. Masukan mereka akan membantu memastikan rancangan ini sesuai dengan kebutuhan klinis, alur pelayanan, keamanan, tata kelola data, serta kesiapan integrasi.

**Kudus, 2026**  
**Indra Achmad Rio**

## Daftar Isi

1. BAB I - Pendahuluan
2. BAB II - Perencanaan Pengembangan
3. BAB III - Perancangan Website dan Spesifikasi Teknis
4. BAB IV - Penutup
5. Daftar Pustaka
6. Lampiran

# BAB I - PENDAHULUAN

## 1.1 Latar Belakang

Rujukan merupakan proses klinis sekaligus koordinasi layanan. Dokter FKTP menilai kebutuhan pasien dan memilih tindak lanjut sesuai indikasi, kompetensi fasilitas, serta ketentuan yang berlaku. Pada tahap tersebut, informasi yang mudah diperiksa mengenai layanan tujuan, lokasi, dan kesiapan operasional dapat membantu perencanaan kunjungan. Permenkes Nomor 16 Tahun 2024 menempatkan sistem rujukan pelayanan kesehatan perseorangan dalam kerangka penguatan rujukan yang terkoordinasi dan sesuai kebutuhan pelayanan [1].

Di lapangan, pasien dapat menghadapi perjalanan berulang ketika informasi tujuan belum lengkap, layanan yang dibutuhkan tidak sesuai, atau kapasitas berubah sebelum kedatangan. Fenomena yang kerap disebut “pasien ping-pong” menggambarkan pengalaman yang perlu dicegah melalui koordinasi lebih baik; proposal ini tidak menyatakan angka kejadian nasional tanpa pengukuran. Dugaan ketimpangan beban rujukan antarfasilitas juga perlu diuji melalui data dasar, definisi indikator, dan analisis yang melindungi konteks klinis.

PETA-JKN dirancang untuk memperjelas proses pemilihan tujuan rujukan melalui tiga sumber informasi yang dapat ditinjau: kesesuaian layanan, estimasi perjalanan dari FKTP perujuk, dan status kapasitas beserta asal serta waktu pembaruannya. Informasi jarak dan waktu perjalanan dapat dihitung memakai Google Routes API dengan preferensi lalu lintas, bila konfigurasi dan koneksi layanan tersedia [2]. Jika layanan gagal atau tidak dikonfigurasi, sistem menandai hasil sebagai estimasi fallback, bukan waktu tempuh aktual.

Masalah inti bukan sekadar menemukan rumah sakit terdekat. Pilihan perlu sesuai kebutuhan klinis dan layanan yang tersedia, sementara kapasitas tempat tidur dan kuota poli merupakan dua jenis sumber daya berbeda. Karena itu, rekomendasi PETA-JKN bersifat transparan dan dapat dijelaskan. Sistem tidak mendiagnosis, tidak menetapkan indikasi rujukan, dan tidak mengubah peringkat menjadi kewajiban memilih fasilitas tertentu.

## 1.2 Identifikasi Masalah

1. Informasi layanan, lokasi, ketersediaan, serta waktu pembaruan dapat tersebar di beberapa sistem dan tidak selalu muncul bersama saat tujuan rujukan dipertimbangkan.
2. Pasien berisiko mengalami kunjungan berulang apabila informasi layanan atau kapasitas tidak sesuai dengan kondisi saat kedatangan.
3. Pemilihan berdasarkan kebiasaan atau popularitas saja dapat menyulitkan peninjauan pemerataan beban, tetapi setiap pola tetap perlu dibaca dalam konteks klinis dan operasional.
4. Informasi waktu tempuh perlu dibedakan antara rute jalan berbasis layanan peta dan estimasi geometris/fallback.
5. Reservasi digital membutuhkan status transaksi yang jelas, idempotensi, kedaluwarsa, dan proses rekonsiliasi agar kegagalan jaringan tidak membuat status kuota membingungkan.

## 1.3 Rumusan Masalah

1. Bagaimana membantu dokter FKTP membandingkan fasilitas yang memiliki layanan sesuai kebutuhan tanpa mengambil alih keputusan klinis?
2. Bagaimana menampilkan sumber, waktu pembaruan, dan tingkat keandalan data kapasitas serta perjalanan?
3. Bagaimana merancang reservasi sementara yang tahan terhadap pengiriman ulang, pemesanan bersamaan, pembatalan, dan kedaluwarsa?
4. Bagaimana mengukur perubahan waktu pencarian tujuan dan distribusi rujukan melalui uji terkontrol, bukan asumsi?
5. Bagaimana menyiapkan integrasi nasional secara modular dengan persetujuan pemilik data dan sistem?

## 1.4 Tujuan

1. Mengembangkan prototipe sistem pendukung keputusan yang menyajikan kandidat FKRTL berdasarkan layanan dan faktor operasional yang dapat dijelaskan.
2. Memisahkan lokasi pasien, FKTP perujuk, dan rumah sakit tujuan; rute rujukan dihitung dari FKTP perujuk.
3. Menampilkan provenance data, waktu sinkronisasi, serta label data live, cache, simulasi, atau fallback.
4. Merancang transaksi reservasi dengan batas waktu server, kunci idempotensi, validasi kuota, QR berbasis token acak, dan audit minimum.
5. Menetapkan indikator uji untuk mengukur kegunaan, ketepatan proses, konsistensi kapasitas, serta potensi pemerataan.
6. Menyediakan arsitektur adapter yang dapat dihubungkan ke direktori atau sistem operasional setelah akses resmi tersedia.

## 1.5 Ruang Lingkup dan Posisi Inovasi

PETA-JKN merupakan lapisan pendukung keputusan dan demonstrasi alur rujukan. Prototipe yang tersedia menggunakan React, FastAPI, MongoDB, pemetaan Google Maps, adapter rute Google Routes API/Distance Matrix, cache rute lokal, serta fallback Haversine. Lingkup data demonstrasi fasilitas dan kapasitas saat ini berfokus pada Kudus.

Reservasi tempat tidur atau kuota poli hanya dapat disebut operasional jika rumah sakit menyediakan sumber data dan endpoint yang berwenang untuk mengonfirmasi serta mengunci sumber daya tersebut. Di luar integrasi seperti itu, tombol reservasi merupakan demonstrasi pada basis data prototipe, bukan jaminan kamar atau rujukan resmi. PETA-JKN tidak menyatakan integrasi aktif dengan Mobile JKN, P-Care, V-Claim, BPJS HFIS, SATUSEHAT, atau SIMRS.

## 1.6 Manfaat yang Diharapkan

- **Dokter FKTP:** meninjau beberapa pilihan layanan dalam satu layar, memahami alasan pemeringkatan, dan mengurangi langkah pencarian manual.
- **Pasien:** menerima informasi tujuan dan langkah kunjungan yang lebih jelas. Kepastian tempat tidur atau fast-track admisi hanya dapat dijanjikan jika sistem rumah sakit mengonfirmasi dan menjalankan proses tersebut.
- **FKRTL:** memperoleh alur konfirmasi kedatangan dan gambaran permintaan layanan yang lebih tertata, bergantung pada integrasi serta tata kerja fasilitas.
- **BPJS Kesehatan dan pengelola program:** memperoleh rancangan indikator dan jejak proses untuk mengevaluasi kesesuaian rujukan serta distribusi layanan secara agregat, dengan akses dan interpretasi yang berwenang.
- **Ekosistem layanan kesehatan:** memiliki pola integrasi modular yang dapat diuji bertahap tanpa mengganti sistem inti.

# BAB II - PERENCANAAN PENGEMBANGAN

## 2.1 Deskripsi Produk

PETA-JKN adalah aplikasi web responsif untuk membantu tenaga kesehatan menelusuri pilihan tujuan rujukan dan menyiapkan kunjungan. Alur memisahkan pencarian read-only dari tindakan reservasi: pencarian mengirim kode FKTP, layanan, dan parameter pencarian; data pasien dan catatan klinis tidak diperlukan untuk menyusun daftar kandidat. Setelah dokter meninjau dan menyetujui tujuan, sistem dapat mengirim permintaan reservasi sesuai kewenangan dan sumber kapasitas yang terhubung.

Dalam demonstrasi, status kapasitas dan kuota diberi label simulasi. Estimasi rute dapat berasal dari Google Routes API/Distance Matrix, cache, atau fallback; masing-masing perlu diidentifikasi pada hasil. Integrasi sistem resmi menjadi tahap kerja sama dan validasi tersendiri.

## 2.2 Nilai Tambah per Pengguna

| Pengguna | Nilai yang dituju | Cara mengukurnya |
|---|---|---|
| Dokter FKTP | Mempercepat pencarian tujuan yang sesuai, menampilkan dasar skor dan status data | Waktu dari mulai pencarian hingga shortlist ditinjau; tingkat keberhasilan tugas; jumlah klik |
| Pasien | Memahami tujuan, status konfirmasi, jadwal, dan proses kedatangan | Pemahaman instruksi; kunjungan ulang akibat informasi tujuan; keluhan terkait proses |
| FKRTL | Melihat permintaan dan kedatangan melalui status yang konsisten | Akurasi status reservasi, rasio check-in, dan selisih kapasitas tercatat dengan sumber RS |
| BPJS/pengelola | Mengevaluasi distribusi rujukan dan risiko secara agregat | Indeks konsentrasi/variasi sebelum-sesudah dengan penyesuaian volume dan campuran kasus |
| Pengelola fasilitas | Memperbarui layanan dan ketersediaan dengan provenance | Kelengkapan data, usia data, frekuensi koreksi, dan proporsi data yang melewati batas kesegaran |

Manfaat pasien dirumuskan sebagai **informasi dan konfirmasi layanan yang lebih jelas**, bukan “pasti dapat kamar”. Istilah fast-track hanya digunakan sebagai sasaran pengurangan langkah check-in, bukan klaim hasil, sampai rumah sakit menyetujui integrasi dan uji operasional.

## 2.3 Indikator Evaluasi dan Target Uji

Semua angka berikut adalah **target pilot yang diusulkan**, bukan capaian yang sudah terbukti.

| Indikator | Definisi pengukuran | Target uji awal |
|---|---|---|
| Waktu pencarian shortlist | Median waktu sejak dokter memulai pencarian sampai kandidat relevan tampil dan dapat ditinjau | ≤ 60 detik pada ≥ 80% skenario uji |
| Kesesuaian kandidat | Proporsi kandidat yang dinilai sesuai layanan oleh panel klinis/fasilitas | Target ditetapkan setelah baseline dan definisi layanan disepakati |
| Konsistensi transaksi | Jumlah reservasi ganda atau kuota negatif pada skenario konkurensi terkontrol | 0 pada skenario uji yang ditetapkan |
| Kesegaran data | Proporsi record kapasitas dalam ambang umur data yang disepakati | Ambang ditentukan bersama tiap fasilitas |
| Pemerataan distribusi | Perubahan relatif koefisien variasi atau indeks Gini antar-RS untuk kelompok layanan sebanding | Eksplorasi penurunan 35-45% terhadap baseline, hanya bila mutu data dan penyesuaian kasus memadai |
| Pengalaman pengguna | Keberhasilan menyelesaikan tugas inti dan skor usability | Ambang ditetapkan sebelum uji, dilaporkan bersama ukuran sampel |

Target 35-45% adalah hipotesis evaluasi, bukan janji dampak. Perbandingan harus memakai periode setara, mengontrol perubahan volume, ketersediaan layanan, tingkat urgensi, komposisi kasus, dan perubahan kebijakan. Bila data tidak cukup untuk analisis yang adil, indikator dilaporkan sebagai belum konklusif.

## 2.4 Tahapan Pengembangan

1. **Validasi kebutuhan dan domain:** wawancara dokter FKTP, petugas FKRTL, pengelola kapasitas, BPJS, dan pasien; petakan jalur normal, keadaan darurat, jenis rujukan, pembatalan, dan pengecualian.
2. **Penyempurnaan prototipe:** rapikan alur pencarian, provenance, status transaksi, aksesibilitas, dan penjelasan batas simulasi.
3. **Uji teknis terkendali:** uji beban, konkurensi, idempotensi, expiry, pemulihan kegagalan, keamanan QR, dan ketahanan integrasi.
4. **Uji kegunaan simulasi:** gunakan data sintetis dan skenario yang disetujui; jangan memakai data kesehatan nyata tanpa tata kelola.
5. **Pilot terbatas:** hanya setelah persetujuan tertulis, perjanjian data, sandbox, SOP, kontrol akses, dan penanggung jawab layanan ditetapkan.
6. **Evaluasi dan perluasan:** bandingkan indikator dengan baseline, terbitkan temuan dan keterbatasan, lalu putuskan apakah wilayah atau layanan layak diperluas.

## 2.5 Tata Kelola dan Keberlanjutan

PETA-JKN memerlukan pemilik data untuk setiap atribut: direktori fasilitas, kompetensi layanan, kapasitas bed, kuota poli, dan status penerimaan. Setiap record perlu mencatat sumber, waktu observasi/sinkronisasi, status kesegaran, serta pihak yang bertanggung jawab atas koreksi. Kapasitas tempat tidur dan kuota poli tidak boleh digabung menjadi satu indikator.

Keberlanjutan dibangun melalui kemitraan institusional dan integrasi berdasarkan API serta otorisasi resmi. Pengembangan tidak mengandalkan penjualan data pasien atau insentif komersial yang memengaruhi pemeringkatan. Estimasi biaya infrastruktur, layanan peta, pemeliharaan konektor, dukungan pengguna, dan audit keamanan disusun bersama calon mitra setelah ruang lingkup pilot ditentukan.

# BAB III - PERANCANGAN WEBSITE DAN SPESIFIKASI TEKNIS

## 3.1 Alur Antarmuka

1. Petugas masuk menggunakan akun dan peran yang tervalidasi pada implementasi operasional.
2. Pengguna menentukan wilayah dan FKTP perujuk. GPS pasien hanya opsional untuk membantu menyarankan FKTP terdekat dan tidak menggantikan fasilitas perujuk.
3. Dokter memilih layanan/kompetensi dan parameter pencarian.
4. Sistem menjalankan pencarian read-only dan menampilkan kandidat yang cocok dengan layanan serta provenance data.
5. Dokter memeriksa peta, estimasi waktu, kapasitas/kuota, serta faktor skor; keputusan klinis tetap pada dokter.
6. Setelah konfirmasi eksplisit, sistem mengirim permintaan reservasi idempoten ke sumber yang berwenang.
7. Jika sumber mengonfirmasi, sistem menerbitkan tiket QR ber-token opaque. Jika respons tidak pasti, layar menampilkan status “perlu verifikasi”, bukan sukses.
8. Petugas tujuan memindai QR; server memeriksa masa berlaku, tujuan, status, dan penggunaan sebelumnya sebelum check-in.

Pencarian kandidat tidak membuat record rujukan, tiket, reservasi, atau penahanan kuota. Perubahan pilihan form hanya memperbarui state pencarian. Identitas pasien dan catatan klinis dikumpulkan seminimal mungkin dan hanya pada tahap yang memang memerlukannya.

## 3.2 Deterministic and Explainable Decision Support Engine

PETA-JKN menggunakan mesin pemeringkatan deterministik berbasis aturan. Sebutan “Explainable Decision Support” lebih tepat daripada klaim bahwa prototipe telah menggunakan model machine learning. Kandidat terlebih dahulu melalui **hard filters**: fasilitas aktif, layanan yang tercatat cocok, wilayah/radius sesuai konfigurasi, serta status data minimum. Kandidat yang tidak memenuhi syarat tidak memperoleh peringkat layak.

Contoh rumus uji setelah penyaringan:

**Skor = (wₜ × Sₜ) + (wₖ × Sₖ) + (wₘ × Sₘ)**

dengan:

- **Sₜ** = skor estimasi waktu tempuh dari FKTP perujuk;
- **Sₖ** = skor ketersediaan layanan/kuota hanya jika sumbernya tervalidasi dan masih segar;
- **Sₘ** = skor indikator kapasitas yang disepakati, bukan pengganti kecocokan klinis;
- **wₜ, wₖ, wₘ** = bobot yang ditetapkan melalui lokakarya domain, diuji sensitivitasnya, dan jumlahnya 1.

Jika data kapasitas tidak tersedia atau usang, faktor tersebut ditandai unknown; skor tidak boleh mengubah unknown menjadi nilai seolah-olah pasti. Rekomendasi menampilkan rincian faktor, waktu pembaruan, serta status sumber. Skor tidak menilai mutu klinis dan tidak menggantikan pemeriksaan dokter. Parameter seperti ambang BOR harus divalidasi bersama fasilitas dan tidak boleh menjadi satu-satunya dasar menolak rujukan yang diperlukan secara klinis.

## 3.3 Arsitektur Sistem dan Integrasi Modular

**Lapisan presentasi:** React menyediakan portal FKTP, peta, tiket pasien, kiosk admisi, dan dashboard demonstrasi. UI menampilkan status simulasi dan status sumber secara eksplisit.

**Lapisan layanan:** FastAPI menangani validasi permintaan, katalog, pencarian kandidat, pemeringkatan, reservasi, validasi tiket, dan audit. Adapter memisahkan sumber direktori, kapasitas, rute, dan transaksi agar sumber dapat diganti tanpa menulis ulang aturan domain.

**Penyimpanan prototipe:** MongoDB menyimpan fasilitas, layanan, kapasitas simulasi, rujukan, tiket, dan audit. Pengurangan kuota prototipe memakai update bersyarat atomik pada dokumen fasilitas melalui find_one_and_update disertai lock proses lokal. Lock lokal bukan distributed lock dan tidak cukup menjadi jaminan konsistensi pada deployment multi-instance; hal itu menjadi item penguatan sebelum pilot.

**Perutean:** adapter mencoba Google Routes API v2 dengan TRAFFIC_AWARE, kemudian Distance Matrix sesuai konfigurasi, dan memakai cache rute lokal berumur terbatas atau fallback Haversine ketika penyedia gagal. Perbedaan live API, cache, dan estimasi harus tampil pada kartu kandidat. Google Routes API mendukung preferensi lalu lintas dan matriks perjalanan, dengan batas elemen dan biaya yang perlu diperhitungkan [2][3].

**Arsitektur target untuk skala operasional:** layanan reservasi terdistribusi dengan Redis TTL dapat dipertimbangkan untuk lock sementara 120 menit, sedangkan basis data transaksional tetap menjadi sumber catatan bisnis. Desain final perlu atomic acquire/release, kunci idempotensi unik, perlindungan kuota negatif, rekonsiliasi setelah gangguan, dan strategi konsistensi lintas Redis-database. Redis TTL tidak dengan sendirinya menjamin transaksi bisnis atau pelepasan kuota tercatat. Implementasi saat ini belum menggunakan Redis; TTL 120 menit disimpan sebagai waktu kedaluwarsa tiket/rujukan dan expiry diproses pada alur validasi tiket, bukan scheduler otomatis.

## 3.4 Reservasi, Idempotensi, dan Tiket Digital

Permintaan reservasi harus membawa Idempotency-Key unik per niat transaksi. Pengiriman ulang akibat timeout memakai key yang sama dan mengembalikan hasil transaksi yang sama, bukan membuat referral/tiket baru. Key disimpan dengan indeks unik pada lingkup yang sesuai dan tidak berisi data pasien. Sebelum mengembalikan status sukses, server memastikan sumber kuota mengonfirmasi operasi. Kegagalan setelah pengurangan kuota harus memicu rollback atau rekonsiliasi yang dapat diaudit.

TTL adalah batas waktu status reservasi, bukan bukti bahwa sumber daya rumah sakit dikunci oleh sistem eksternal. Penerapan TTL produksi memerlukan kesepakatan rumah sakit tentang jenis sumber daya (bed dan poli terpisah), waktu mulai, pembatalan, expiry, pelepasan kuota, keadaan darurat, dan tanggung jawab operasional.

QR memuat token acak opaque, bukan diagnosis, NIK, nomor kartu, atau identitas langsung. Prototipe menyimpan hash SHA-256 token dan memvalidasi token melalui server. Istilah yang digunakan adalah **token QR opaque**, bukan “QR terenkripsi”, kecuali format dan mekanisme enkripsinya memang diterapkan serta diaudit.

## 3.5 Keamanan, Privasi, dan Tata Kelola

- Terapkan autentikasi, otorisasi berbasis peran/fasilitas, TLS, rate limit, secret management, dan audit akses sebelum menerima data nyata.
- Pisahkan endpoint pencarian read-only dari endpoint mutasi reservasi/check-in.
- Jangan merekam diagnosis, token mentah, koordinat pasien, atau API key pada log.
- Batasi data pasien pada minimum yang dibutuhkan. Tentukan dasar pemrosesan, tujuan, retensi, hak akses, koreksi, penghapusan, serta prosedur insiden bersama pemilik data sesuai UU Pelindungan Data Pribadi [4].
- API key browser dibatasi berdasarkan referrer dan API; kredensial server disimpan di secret manager.
- Data simulasi diberi label pada UI, API, seed, dan laporan uji; jangan dicampur dengan data produksi.
- Tampilkan sumber, waktu sinkronisasi, dan status kesegaran untuk setiap nilai kapasitas. Sediakan fallback aman dan jalur prosedur manual saat integrasi gagal.

## 3.6 Rencana Validasi

1. **Klinis dan operasional:** panel dokter serta petugas menilai kesesuaian layanan, alasan shortlist, dan SOP pengecualian.
2. **Teknis:** unit/integration testing, konkurensi, idempotensi, uji expiry, pemulihan, keamanan endpoint, akses peran, dan beban.
3. **Kegunaan:** task-based test dengan protokol, ukuran sampel, tingkat keberhasilan, waktu tugas, dan temuan kualitatif yang dilaporkan.
4. **Dampak pilot:** baseline dan periode pembanding, definisi distribusi beban, pengendalian campuran kasus, interval ketidakpastian, serta persetujuan pemilik data.

## 3.7 Deskripsi Antarmuka dan Dokumentasi Visual

Bagian ini menyiapkan urutan dokumentasi antarmuka yang akan dilengkapi dengan tangkapan layar prototipe. Nomor halaman 21-27 menjadi penanda penempatan gambar dan keterangannya pada naskah final.

### Halaman 21 - Decision Support System

Layar utama split-screen menempatkan peta fasilitas di satu sisi dan panel rekomendasi pada sisi lain. Peta membedakan marker FKTP perujuk dan rumah sakit tujuan. Daftar kandidat menampilkan layanan yang cocok, Match Score, faktor pembentuk skor, estimasi perjalanan, status kapasitas, sumber data, serta waktu pembaruan. Label simulasi tetap terlihat pada data demo.

### Halaman 22 - Form Rujukan FKTP

Formulir berisi wilayah, FKTP perujuk, layanan/poli, urgensi bila digunakan, serta identitas minimum yang dibutuhkan pada tahap transaksi. Lokasi pasien ditempatkan sebagai bantuan opsional untuk menyarankan FKTP, bukan asal rute rujukan. Tombol pencarian hanya memanggil endpoint read-only dan tidak menyimpan catatan klinis atau menahan kuota.

### Halaman 23 - Pop-up Konfirmasi Reservasi

Modal menampilkan FKTP, fasilitas tujuan, layanan, jenis sumber daya yang diminta, sumber/waktu data, masa berlaku, status simulasi/operasional, serta data yang akan dikirim dan disimpan. Pengguna mengonfirmasi secara eksplisit. Untuk prototipe, copy tidak menyatakan kamar rawat inap pasti tersedia; bed dan slot poli ditampilkan sebagai item berbeda dan hanya disebut terkonfirmasi setelah respons sumber resmi.

### Halaman 24 - E-Boarding Pass / Tiket Rujukan Digital

Kartu digital menampilkan kode rujukan demonstrasi, tujuan, layanan, waktu kedaluwarsa, dan status. QR berisi token opaque acak untuk validasi server. Bentuk contoh REF-20261008-… hanya format ilustratif; nomor harus berasal dari transaksi demonstrasi yang benar dan tidak memuat PII. Istilah “terenkripsi” tidak digunakan kecuali enkripsi QR benar-benar diterapkan.

### Halaman 25 - Fast-Track Admission Scanner Kiosk

Kiosk petugas/admisi menyediakan pemindaian QR dan input kode secara manual sebagai fallback. Hasil validasi memperlihatkan status, tujuan yang cocok, dan penggunaan token sebelumnya. “Fast-track” adalah sasaran pengurangan langkah administrasi yang harus diuji bersama RS; tampilan tidak boleh menyiratkan bahwa identitas peserta atau penjaminan resmi sudah diverifikasi bila konektornya belum aktif.

### Halaman 26 - Hasil Validasi dan Check-in

Layar kedua kiosk mengonfirmasi check-in satu kali, waktu validasi, dan langkah berikutnya. QR kedaluwarsa, salah rumah sakit, token telah digunakan, atau koneksi gagal menghasilkan pesan yang dapat ditindaklanjuti. Respons timeout tidak boleh ditampilkan sebagai check-in berhasil sebelum status server dipastikan.

### Halaman 27 - Dashboard Kapasitas dan Safeguard

Dashboard menyajikan peta/heatmap tekanan kapasitas regional, tabel BOR dan kuota poli, umur data, sumber, serta simulasi safeguard. Warna menandai kondisi data dan parameter simulasi, bukan diagnosis mutu RS. Safeguard demonstrasi menunjukkan bagaimana aturan dapat menahan reservasi pada ambang konfigurasi; ambang dan tindakan operasional perlu divalidasi fasilitas serta tidak menggantikan keputusan klinis.

# BAB IV - PENUTUP

## 4.1 Kesimpulan

PETA-JKN menawarkan pendekatan praktis untuk membuat pilihan tujuan rujukan lebih terbaca: fasilitas disaring berdasarkan layanan, estimasi perjalanan dihitung dari FKTP perujuk, faktor pemeringkatan ditampilkan, dan mutu data dinyatakan melalui sumber serta waktu pembaruan. Mesin berbasis aturan memberi alasan yang dapat diperiksa, sementara dokter tetap menjadi pengambil keputusan klinis.

Prototipe telah menjadi fondasi demonstrasi yang dapat dikembangkan melalui arsitektur modular. Integrasi dengan Mobile JKN, P-Care, V-Claim, SIMRS, direktori fasilitas, dan sumber kapasitas resmi merupakan jalur implementasi yang realistis jika disertai persetujuan pemilik sistem, akses sandbox, spesifikasi API, pengujian keamanan, dan tata kelola data. PETA-JKN dirancang agar interoperabilitas tersebut dapat ditempuh bertahap tanpa mengklaim hubungan yang belum aktif.

Nilai program akan ditentukan oleh validitas data dan hasil uji lapangan. Karena itu, target waktu shortlist ≤60 detik dan hipotesis pemerataan 35-45% menjadi ukuran yang akan diuji, bukan janji hasil. Dengan validasi klinis, operasional, teknis, dan privasi, PETA-JKN berpotensi menjadi lapisan pendukung yang membantu koordinasi rujukan secara lebih transparan dan terukur.

## 4.2 Rencana Tindak Lanjut

1. Melengkapi verifikasi kategori, format, dan dokumen administrasi sesuai panduan resmi Healthkathon 2026.
2. Menjalankan demonstrasi dengan data simulasi dan mendokumentasikan skenario normal maupun kegagalan.
3. Mengadakan validasi kebutuhan dengan dokter FKTP, FKRTL, BPJS Kesehatan, serta pemilik data dan sistem.
4. Menyusun protokol uji, baseline, target, ukuran sampel, dan definisi indikator sebelum pilot.
5. Meminta persetujuan dan sandbox resmi untuk integrasi; menilai Redis/distributed lock dan konsistensi transaksi sebelum deployment multi-instance.
6. Menetapkan penilaian dampak privasi, kontrol akses, retensi, SOP insiden, dan tata kelola perubahan.
7. Menerbitkan laporan pilot yang memuat hasil aktual, keterbatasan, dan keputusan lanjut.

# DAFTAR PUSTAKA

1. Kementerian Kesehatan Republik Indonesia. 2024. **Peraturan Menteri Kesehatan Nomor 16 Tahun 2024 tentang Sistem Rujukan Pelayanan Kesehatan Perseorangan.** JDIH Kementerian Kesehatan. https://jdih.kemkes.go.id/documents/peraturan-menteri-kesehatan-nomor-16-tahun-2024
2. Google for Developers. **Google Maps Platform Routes API: Compute Routes dan traffic-aware routing.** https://developers.google.com/maps/documentation/routes/
3. Google for Developers. **Get a route matrix - Routes API.** https://developers.google.com/maps/documentation/routes/compute_route_matrix
4. Republik Indonesia. 2022. **Undang-Undang Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi.** https://peraturan.bpk.go.id/Details/229798/uu-no-27-tahun-2022
5. BPJS Kesehatan. **Panduan prosedur pelayanan kesehatan rujukan tingkat lanjutan.** https://web.bpjs-kesehatan.go.id/uploads/information/4bd28c6ea8f022040f6eb93cfcd6e723.pdf
6. BPJS Kesehatan. 2026. **Participant Guide Healthkathon 2026.** Rujukan bibliografis perlu dicocokkan dengan salinan panduan resmi yang digunakan peserta.

# LAMPIRAN

## Lampiran 1 - Tautan Prototipe dan Repositori

**Prototipe fungsional PETA-JKN dapat diakses melalui [https://petajkn.com](https://petajkn.com).**

Repositori kode dan tautan interaktif pendukung akan saya tampilkan pada sesi demonstrasi di hadapan dewan juri.

## Lampiran 2 - Dokumentasi UI/UX

Tujuh tangkapan layar akan disisipkan pada halaman 21-27 setelah naskah proposal. Setiap gambar menampilkan alur prototipe yang benar-benar tersedia, menggunakan data demonstrasi berlabel simulasi, serta tidak menampilkan data pasien nyata, token aktif, kredensial, atau rahasia API.

## Lampiran 3 - Matriks Klaim dan Status Bukti

| Klaim | Status pada proposal |
|---|---|
| Mesin rekomendasi deterministik dan faktor skor yang dapat dijelaskan | Kemampuan prototipe; formula dan parameter perlu validasi domain |
| Google Routes API / Distance Matrix dengan fallback | Tersedia pada adapter proyek; hasil perlu menampilkan provenance live/cache/fallback |
| Data kapasitas/kuota | Data simulasi Kudus pada demonstrasi; bukan feed operasional nasional |
| Reservasi 120 menit | Alur prototipe menyimpan waktu kedaluwarsa; Redis dan scheduler expiry belum diterapkan |
| Idempotensi | Dukungan backend tersedia; alur antarmuka perlu memastikan key yang sama saat retry |
| Integrasi Mobile JKN/P-Care/V-Claim/SIMRS | Rencana modular, bukan integrasi aktif |
| Target shortlist ≤60 detik dan pemerataan 35-45% | Target/hipotesis pilot, bukan hasil penelitian |
| QR digital | Token opaque dan hash pada prototipe; bukan klaim QR terenkripsi |
