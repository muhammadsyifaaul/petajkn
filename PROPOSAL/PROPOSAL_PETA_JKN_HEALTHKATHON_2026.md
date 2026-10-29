# PROPOSAL KOMPETISI HEALTHKATHON 2026 BPJS KESEHATAN

**KATEGORI LOMBA:**  
EFISIENSI RISIKO PADA FASILITAS KESEHATAN  
*(Fokus Subkategori 3: Rujukan Tidak Sesuai | Subkategori 10: Self-Referral / Rujukan Semu | Subkategori 16: Readmisi)*

---

# PETA-JKN: MENGUBAH RUJUKAN SPEKULATIF MENJADI NAVIGASI PRESISI, SATU KLIK, KUOTA TERKUNCI, PASIEN PASTI TERLAYANI

### *Sistem Navigasi Presisi dan Rujukan Cerdas Berbasis AI Graph Engine & Google Routes API untuk Pemerataan Beban Faskes BPJS Kesehatan*

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                PETA-JKN                                 │
│             Precision & Automated Lock Referral System                  │
│               Healthkathon 2026 - BPJS Kesehatan                        │
└─────────────────────────────────────────────────────────────────────────┘
```

**Disusun oleh Pengusul Inovasi:**
* **Nama Pengusul:** Indra Achmad Rio
* **Institusi / Perguruan Tinggi:** Universitas Muhammadiyah Tangerang (Mahasiswa)
* **Kota Domisili:** Kudus
* **Tahun:** 2026

---

## KATA PENGANTAR

Puji dan syukur kami panjatkan ke hadirat Tuhan Yang Maha Esa atas rahmat, berkah, dan karunia-Nya, sehingga proposal inovasi teknologi kesehatan yang berjudul **"PETA-JKN: Mengubah Rujukan Spekulatif Menjadi Navigasi Presisi, Satu Klik, Kuota Terkunci, Pasien Pasti Terlayani"** ini dapat kami selesaikan dengan baik dan komprehensif. Proposal ini disusun guna mengikuti kompetisi nasional **BPJS Kesehatan Healthkathon 2026** dalam rangka peringatan HUT BPJS Kesehatan ke-58, dengan tema sentral *"Detect Smarter, Protect JKN - Smarter Protection for a Stronger JKN: Efisiensi Risiko Program JKN"*.

Inovasi PETA-JKN dirancang sebagai jawaban solutif dan visioner atas problematika mendasar dalam sistem rujukan berjenjang Program Jaminan Kesehatan Nasional (JKN). Fenomena rujukan spekulatif yang memicu penolakan pasien (*Pasien Ping-Pong*), ketimpangan beban antar-rumah sakit (*RS Favorit Syndrome*), perhitungan rute linier yang buta terhadap dinamika kemacetan lalu lintas, serta kerumitan birokrasi admisi fisik di rumah sakit menjadi faktor utama inefisiensi operasional dan potensi klaim tidak tepat sasaran. Melalui sinergi teknologi mutakhir—meliputi **AI Graph Engine (Multi-Criteria Load Balancing)**, **Google Routes API (Isochrone & Real-Time Traffic ETA)**, **Redis In-Memory Smart Lock Engine**, serta **QR Code Encrypted E-Boarding Pass**—PETA-JKN hadir mentransformasi proses rujukan menjadi ekosistem navigasi presisi yang adil, transparan, dan terukur.

Kami menyampaikan apresiasi dan terima kasih yang setinggi-tingginya kepada Dewan Juri BPJS Kesehatan Healthkathon 2026, para pembimbing akademis, manajemen fasilitas kesehatan, serta seluruh pihak yang telah memberikan telaah kritis, data, dan masukan berharga dalam penyusunan karya ini. Kami menyadari bahwa penyempurnaan karya ini akan terus berkembang seiring dengan validasi dan implementasi lapangan. Oleh karena itu, masukan konstruktif sangat kami harapkan demi terwujudnya integrasi nyata PETA-JKN dalam sistem kesehatan nasional.

Kudus, 7 Oktober 2026  
**Indra Achmad Rio (Inisiator PETA-JKN)**

---

## DAFTAR ISI

* **KATA PENGANTAR**
* **DAFTAR ISI**
* **BAB I: PENDAHULUAN**
  * 1.1 Latar Belakang Masalah
  * 1.2 Rumusan Masalah
  * 1.3 Tujuan Inovasi
  * 1.4 Manfaat Keberlanjutan
* **BAB II: PERENCANAAN PENGEMBANGAN SISTEM & BISNIS**
  * 2.1 Deskripsi Produk PETA-JKN
  * 2.2 Unique Selling Point (USP) & Matriks Komparasi
  * 2.3 Target Segmentasi & Analisis Pengguna
  * 2.4 Metode Pembuatan & Pengembangan Sistem (Prototype Model)
* **BAB III: RANCANGAN REKAYASA SISTEM & UML/ERD DETAIL**
  * 3.1 Fitur Utama & Pendukung System Safeguard
  * 3.2 Arsitektur Sistem, Cloud Infrastructure, & User Flow
  * 3.3 Pemodelan UML Detail (Use Case, Class, Sequence, & Activity Diagram)
  * 3.4 Rancangan Basis Data & Entity Relationship Diagram (ERD & Data Dictionary)
  * 3.5 Design System & Prototype UI/UX High-Fidelity
  * 3.6 Usability Testing & Quality Assurance Plan
* **BAB IV: GOVERNANCE, PRODUCT & BUSINESS REVIEW BOARD (PRB & BRB)**
  * 4.1 Product Review Board (PRB) & Risk Mitigation
  * 4.2 Business Review Board (BRB) & Legal Compliance (UU PDP & Regulasi Rujukan)
* **BAB V: PENUTUP**
  * 5.1 Kesimpulan
  * 5.2 Saran & Rencana Tindak Lanjut
* **DAFTAR PUSTAKA**
* **LAMPIRAN**

---

# BAB I: PENDAHULUAN

## 1.1 Latar Belakang Masalah

Program Jaminan Kesehatan Nasional (JKN) yang dikelola oleh BPJS Kesehatan merupakan salah satu sistem jaminan sosial kesehatan tunggal (*single-payer universal health coverage*) terbesar di dunia, yang memberikan perlindungan kesehatan bagi lebih dari 280 juta jiwa penduduk Indonesia. Dalam arsitektur pelayanan JKN, mekanisme rujukan berjenjang—yang berhulu pada Fasilitas Kesehatan Tingkat Pertama (FKTP seperti Puskesmas dan Klinik Pratama) dan bermuara pada Fasilitas Kesehatan Rujukan Tingkat Lanjut (FKRTL seperti Rumah Sakit Tipe D, C, B, hingga A)—menjadi fondasi utama dalam menjaga kendali mutu (*quality control*) dan kendali biaya (*cost containment*).

Meskipun digitalisasi melalui aplikasi P-Care dan V-Claim telah memfasilitasi administrasi penerbitan surat rujukan, pada tataran implementasi praktis di fasilitas kesehatan masih terjadi kesenjangan sistemik yang signifikan. Kondisi eksisting saat ini masih didominasi oleh praktik **Rujukan Spekulatif (Coba-Coba)** yang melahirkan empat masalah kritis:

1. **Fenomena "Pasien Ping-Pong" & Rujukan Semu:**
   Dokter di FKTP saat menerbitkan rujukan sering kali tidak memiliki visibilitas data keterisian tempat tidur rawat inap (*Bed Occupancy Rate* - BOR) maupun kuota antrean praktik dokter spesialis di RS tujuan secara *real-time*. Pasien yang membawa surat rujukan resmi sering mendapati bahwa kamar kelas perawatan yang menjadi haknya telah penuh atau kuota poli spesialis sudah habis. Pasien terpaksa ditolak secara halus, disuruh kembali pulang, atau diarahkan mencari RS lain secara mandiri. Hal ini menciptakan pemborosan klaim non-kapitasi serta meruntuhkan kepuasan peserta JKN.
2. **Blind Spot Perhitungan Jarak: "Jarak Lurus vs. Waktu Tempuh Nyata":**
   Penentuan faskes rujukan konvensional saat ini masih mengandalkan kalkulasi radius geometris garis lurus (*as the crow flies*). Pendekatan ini buta terhadap dinamika lalu lintas nyata (*live traffic conditions*) dan topografi perkotaan. Sebagai contoh, RS A berjarak 3 km dari FKTP tetapi berada di koridor kemacetan kronis dengan waktu tempuh 45 menit, sementara RS B yang berjarak 6 km dapat ditempuh hanya dalam waktu 12 menit melalui jalan tol/layang. Memaksakan rujukan berbasis radius matematis memperlambat penanganan klinis pasien dan memperpanjang masa tunggu transportasi.
3. **"RS Favorit Syndrome" (Ketimpangan Beban Kerja Faskes):**
   Ketiadaan integrasi data analitik spasial menyebabkan dokter FKTP cenderung mengarahkan rujukan secara terkonsentrasi ke rumah sakit rujukan utama atau RS Tipe B pemerintah di pusat kota. Akibatnya, terjadi polarisasi ekstrem: RS favorit mengalami kelebihan kapasitas kritis (*overcapacity* >85% hingga >100% BOR), menyebabkan kelelahan tenaga medis (*burnout*) dan lonjakan antrean. Di sisi lain, RS swasta tipe C/B mitra resmi BPJS yang lokasinya relatif dekat justru mengalami *undercapacity* (<40% BOR), mengakibatkan pemborosan utilisasi fasilitas kesehatan yang telah dikontrak oleh BPJS Kesehatan.
4. **Birokrasi Admisi Fisik yang Rentan Penumpukan:**
   Meskipun telah memegang surat rujukan, pasien yang tiba di RS rujukan masih diwajibkan mengantre sejak fajar di loket admisi pendaftaran fisik untuk verifikasi berkas kertas, validasi kartu, serta penerbitan nomor antrean poliklinik manual. Birokrasi admisi konvensional ini memicu kerumunan di area tunggu rumah sakit dan membuka celah manipulasi administrasi rujukan.

Berdasarkan Panduan Kompetisi **BPJS Kesehatan Healthkathon 2026** pada Kategori **Efisiensi Risiko pada Fasilitas Kesehatan**, persoalan rujukan di atas secara langsung berkontribusi terhadap tingginya risiko inefisiensi dana jaminan sosial. Khususnya, praktik rujukan yang tidak presisi memenuhi kriteria risiko pada:
* **Subkategori 3: Rujukan Tidak Sesuai** (*Melakukan rujukan pasien yang tidak sesuai ketentuan peraturan perundang-undangan*);
* **Subkategori 10: Self-Referral / Rujukan Semu** (*Klaim akibat rujukan ke RS/dokter tertentu tanpa alasan keterbatasan fasilitas*); serta
* **Subkategori 16: Readmisi / Admisi Berulang** (*Klaim atas satu episode yang diklaim berulang akibat rujukan gagal atau penanganan tertunda*).

Guna menjawab tantangan tersebut secara radikal dan menyeluruh, kami menghadirkan inovasi **PETA-JKN** (*Precision & Automated Lock Referral System*). Platform berbasis web terintegrasi ini bertindak sebagai **"Polisi Lalu Lintas Digital"** dalam ekosistem rujukan kesehatan dengan memadukan algoritma cerdas **AI Graph Engine Multi-Criteria Match Score**, integrasi navigasi **Google Routes API**, jaminan slot melalui **Redis Atomic Smart Lock**, serta percepatan admisi dengan **Instant QR E-Boarding Pass**.

---

## 1.2 Rumusan Masalah

Berdasarkan latar belakang di atas, rumusan masalah dalam perancangan dan pengembangan PETA-JKN dirumuskan sebagai berikut:
1. Bagaimana mengeliminasi fenomena "Pasien Ping-Pong" dan rujukan semu melalui mekanisme penjaminan ketersediaan kuota tempat tidur rawat inap serta antrean dokter spesialis secara *real-time*?
2. Bagaimana mengintegrasikan analisis waktu tempuh navigasi dinamis (*Live Traffic Matrix & Isochrone*) dari Google Routes API guna menggantikan kalkulasi jarak radius garis lurus konvensional yang tidak akurat?
3. Bagaimana merancang algoritma penyeimbang beban (*AI Graph Engine Load Balancer & System Safeguard*) yang mampu mendeteksi kejenuhan kapasitas faskes (>85% BOR) dan mengalihkan rujukan (*auto-redirection*) secara objektif ke RS alternatif yang aman?
4. Bagaimana memangkas birokrasi admisi fisik rumah sakit rujukan menjadi alur *paperless fast-track* mandiri berbasis tiket digital QR Code terenkripsi?

---

## 1.3 Tujuan Inovasi

Tujuan strategis dari perancangan dan implementasi platform PETA-JKN adalah:
1. **Membangun Sistem Rujukan Presisi & Bergaransi (Smart Lock):** Menyediakan mekanisme penguncian kuota tempat tidur dan antrean poli selama 120 menit menggunakan Redis In-Memory Engine saat rujukan dibuat oleh dokter FKTP, menjamin pasien pasti terlayani saat tiba di RS tujuan.
2. **Menerapkan Navigasi Cerdas Berbasis Waktu Nyata (Google Routes API):** Menyajikan estimasi waktu tempuh (*Estimated Time of Arrival* - ETA) dan kontur jangkauan *isochrone* berbasis kemacetan aktual untuk menentukan rekomendasi RS rujukan yang tercepat diakses.
3. **Mewujudkan Pemerataan Beban Faskes (AI Graph Balancing):** Mencegah fenomena *RS Favorit Syndrome* melalui sistem deteksi ambang batas kapasitas (>85% BOR) dengan skema pembobotan Multi-Criteria Decision Making (MCDM) yang memberikan insentif skor ke RS mitra yang berkapasitas longgar.
4. **Memodernisasi Admisi RS Melalui E-Boarding Pass:** Menyediakan tiket digital ber-QR Code dengan enkripsi keamanan data pribadi yang memangkas waktu proses admisi di kios mandiri RS dari hitungan jam menjadi di bawah 10 detik.
5. **Mendukung Efisiensi Risiko Program JKN:** Membantu BPJS Kesehatan memitigasi klaim tidak tepat sasaran, rujukan semu (*self-referral*), dan episode rujukan berulang (*readmisi*), sehingga mengoptimalkan pengelolaan dana jaminan sosial kesehatan.

---

## 1.4 Manfaat Keberlanjutan

Inovasi PETA-JKN memberikan manfaat komprehensif bagi seluruh pemangku kepentingan dalam ekosistem pelayanan kesehatan nasional:

1. **Bagi Peserta / Pasien BPJS Kesehatan:**
   * Memperoleh kepastian layanan medis tanpa kecemasan penolakan di fasilitas kesehatan rujukan (*Zero Ghost-Booking*).
   * Menghemat waktu perjalanan dan menekan biaya transportasi keluarga pasien berkat pemilihan rute rujukan tercepat.
   * Mendapatkan pengalaman berobat yang modern, teratur, dan bermartabat tanpa perlu mengantre berkas fisik dari subuh.
2. **Bagi Dokter & Tenaga Medis di FKTP (Puskesmas / Klinik Pratama):**
   * Memiliki instrumen pendukung keputusan klinis (*Clinical Decision Support System*) yang intuitif berbasis visual peta interaktif dengan kurva pembelajaran nol (*Zero Learning Curve*).
   * Menerbitkan rujukan presisi hanya dalam 1–2 kali klik tanpa perlu melakukan konfirmasi ketersediaan kamar secara manual via telepon atau grup pesan.
3. **Bagi Rumah Sakit Rujukan (FKRTL / RS Swasta & Pemerintah):**
   * Terjadwalnya arus kedatangan pasien secara merata sepanjang hari, mengurangi penumpukan pada jam-jam sibuk pagi hari.
   * Optimalisasi tingkat keterisian tempat tidur (*Bed Occupancy Rate* - BOR) bagi RS yang sebelumnya sepi pemanfaatan, serta perlindungan kelebihan kapasitas (*burnout prevention*) bagi RS tipe rujukan pusat.
   * Efisiensi beban kerja petugas admisi melalui integrasi pemindaian mandiri tiket E-Boarding Pass pada mesin *kiosk*.
4. **Bagi BPJS Kesehatan & Pemerintah:**
   * Menekan rasio klaim rujukan yang tidak efisien akibat pembatalan atau rujukan berulang (*repeat referral*).
   * Terciptanya pemerataan distribusi klaim kapitasi dan non-kapitasi antar-fasilitas kesehatan mitra.
   * Menyediakan *Executive Decision Dashboard* analitik berbasis geospasial secara *real-time* untuk pemantauan morbiditas, pola kemacetan akses rujukan, dan formulasi kebijakan kesehatan nasional.

---

# BAB II: PERENCANAAN PENGEMBANGAN SISTEM & BISNIS

## 2.1 Deskripsi Produk PETA-JKN

PETA-JKN (*Precision & Automated Lock Referral System*) adalah platform navigasi rujukan cerdas berbasis web responsif dan *progressive web app* (PWA) yang mengintegrasikan data spasial, kondisi lalu lintas *real-time*, ketersediaan tempat tidur rumah sakit, dan algoritma penyeimbang beban berbasis kecerdasan buatan (*AI Graph Engine*). 

Dalam arsitektur sistem informasi kesehatan nasional, PETA-JKN tidak menggantikan sistem inti yang sudah berjalan, melainkan bertindak sebagai **lapisan cerdas (*Smart Decision Layer*)** yang memperkuat dan menyempurnakan ekosistem P-Care (di sisi FKTP) dan V-Claim (di sisi RS).

```
┌────────────────────────────────────────────────────────────────────────┐
│                   ARSITEKTUR KONSEP KERJA PETA-JKN                     │
├────────────────────────────────────────────────────────────────────────┤
│  [Dokter FKTP] ──► [AI Graph Engine + Live Traffic] ──► [Match Score]  │
│                                                                        │
│  [Smart Lock Redis] ◄── [Satu Klik Terbitkan] ◄── [Pilih RS Presisi]   │
│         │                                                              │
│         ▼                                                              │
│  [E-Boarding Pass QR] ──► [Pasien Scan di Kios RS] ──► [Pasti Terlayani]│
└────────────────────────────────────────────────────────────────────────┘
```

Sistem menghubungkan empat aktor utama secara harmonis:
* **Dokter FKTP:** Memasukkan diagnosis medis dan memilih rumah sakit terbaik berdasarkan rekomendasi *Match Score*.
* **Pasien Peserta JKN:** Menerima tiket digital terenkripsi di *smartphone* lengkap dengan hitung mundur kuota dan panduan rute navigasi.
* **Petugas Admisi / Kios Mandiri RS:** Memvalidasi kedatangan pasien secara instan via pemindai QR Code.
* **Admin BPJS Kesehatan / Dinas Kesehatan:** Memantau peta persebaran rujukan, status keterisian faskes wilayah, dan pengaturan batas aman sistem *Safeguard*.

---

## 2.2 Unique Selling Point (USP) & Matriks Komparasi

PETA-JKN memiliki keunggulan pembeda yang radikal dibandingkan dengan mekanisme rujukan konvensional maupun aplikasi navigasi komersial umum:

| Fitur / Parameter Evaluasi | Sistem Rujukan Konvensional (P-Care / V-Claim) | Aplikasi Navigasi Komersial (Google Maps / Waze) | Platform PETA-JKN (Inovasi Proposal) |
| :--- | :--- | :--- | :--- |
| **Kriteria Penentuan RS** | Berdasarkan jarak radius lurus (*as the crow flies*) secara kaku | Menghitung jarak jalan raya umum tanpa data kapasitas faskes | **Multi-Criteria Match Score** (Sintesis BOR, Kuota Poli, Fasilitas, & Live Traffic ETA) |
| **Visibilitas Kuota Medis** | Statis, sering tidak sinkron dengan kondisi riil di lapangan | Tidak memiliki integrasi data medis sama sekali | **Real-Time In-Memory Synchronization** berbasis Redis Cache |
| **Jaminan Slot Layanan** | **Spekulatif** (Pasien rawan ditolak / *ghost-booking*) | Tidak tersedia | **Atomic Smart Lock Engine** (Slot kuota terkunci 120 menit dengan kepastian 100%) |
| **Mitigasi Penumpukan Faskes** | Tidak ada (*RS Favorit Syndrome* sering terjadi) | Tidak memperhitungkan kapasitas layanan publik | **AI Graph Engine Safeguard** (*Auto-redirection* dinamis jika RS tujuan >85% BOR) |
| **Alur Admisi di Faskes** | Antrean pendaftaran manual membawa berkas fisik dari subuh | Tidak tersedia | **Fast-Track E-Boarding Pass QR Code** di mesin kios mandiri (<10 detik check-in) |
| **Antarmuka bagi Tenaga Medis** | Formulir tabel bertingkat yang kaku dan memakan waktu | Peta umum tanpa integrasi alur kerja klinis | **Doctor Command Center Dashboard** dengan visualisasi peta interaktif (*Zero Learning Curve*) |

---

## 2.3 Target Segmentasi & Analisis Pengguna

Platform PETA-JKN dirancang untuk melayani empat kelompok pengguna utama dalam ekosistem JKN:

| Segmen Pengguna | Kategori | Peran Utama | Aktivitas pada Platform PETA-JKN |
| :--- | :--- | :--- | :--- |
| **Dokter & Tenaga Medis FKTP** | B2G / B2B | Inisiator Rujukan Presisi | Menginput diagnosa ICD-10 pasien, meninjau rekomendasi RS pada Command Center Maps, mengeksekusi penerbitan rujukan dan *Smart Lock*. |
| **Pasien Peserta JKN** | B2C (End-User) | Penerima Layanan Terarah | Mengakses tiket digital E-Boarding Pass di perangkat seluler, memantau *countdown timer* kuota, mengikuti navigasi rute tercepat menuju RS. |
| **Petugas Admisi / Manajemen RS** | B2B | Eksekutor Validasi & Kuota | Mengelola kios mandiri scan QR Code admisi, memantau utilisasi tempat tidur (*BOR*), dan memperbarui kuota poliklinik secara berkala. |
| **Admin BPJS Kesehatan & Dinkes** | B2G (Regulator) | Pengawas Kebijakan & Analis | Memantau peta panas (*heatmap*) rujukan wilayah, menganalisis efisiensi klaim, mengontrol *threshold* System Safeguard pencegah rujukan semu. |

---

## 2.4 Metode Pembuatan & Pengembangan Sistem (Prototype Model)

Pengembangan PETA-JKN menerapkan metodologi **Prototype Model**. Pendekatan ini dipilih karena karakteristik sistem menuntut validasi interaksi intensif antarmuka klinis (kemudahan navigasi dokter FKTP), pengujian ketahanan penguncian data konkuren (*concurrency lock testing*), serta akurasi integrasi API rute secara cepat dan iteratif.

```
 [1. Analisis Kebutuhan] ──► [2. Desain Cepat & Wireframe]
           ▲                                │
           │                                ▼
 [5. Refinement & Final] ◄── [4. Evaluasi Pengguna] ◄── [3. Pembangunan Prototipe]
```

1. **Analisis Kebutuhan (*Requirement Gathering*):**
   Membedah regulasi rujukan berjenjang BPJS Kesehatan, format ICD-10, spesifikasi data ketersediaan kamar (SIRANAP/Kemenkes), serta batasan ambang batas kapasitas aman faskes (*Capacity Safe Threshold* 85% BOR).
2. **Perancangan Cepat (*Quick Design*):**
   Merancang pemodelan UML, skema dokumen basis data spasial MongoDB, struktur *key-value* Redis, dan desain antarmuka responsif *Doctor Command Center* berbasis Figma.
3. **Pembangunan Mesin Prototipe (*Build Prototype Engine*):**
   Membangun REST API berkinerja tinggi menggunakan Python FastAPI, modul penguncian kuota atomik Redis, logika pembobotan AI Graph Engine, dan antarmuka React.js interaktif.
4. **Evaluasi Pengguna (*User Evaluation*):**
   Menguji alur kerja sistem bersama perwakilan dokter Puskesmas dan petugas admisi rumah sakit untuk mengukur waktu penyelesaian rujukan (*task completion rate*) serta kenyamanan interaksi.
5. **Penyempurnaan Sistem (*Refinement*):**
   Menyempurnakan kode, optimasi penanganan *fallback caching* pada API rute, dan audit keamanan enkripsi token hingga sistem siap dipresentasikan dan diuji coba (*pilot project*).

---

# BAB III: RANCANGAN REKAYASA SISTEM & UML/ERD DETAIL

## 3.1 Fitur Utama & Pendukung System Safeguard

### 1. AI Graph Engine Load Balancer & Safeguard
Memodelkan jaringan kesehatan rujukan sebagai sebuah graf terarah dinamis. Setiap simpul mewakili FKTP, Pasien, dan FKRTL, sedangkan sisi (*edge*) merepresentasikan rute rujukan dengan bobot yang dihitung melalui formulasi Multi-Criteria Decision Making (MCDM):

$$\text{Match Score} = w_1(100 - \text{BOR}\%) + w_2(\text{Sisa Kuota Poli}) + w_3\left(\frac{1}{\text{ETA Live Traffic}}\right)$$

*Keterangan:*
* $\text{BOR}\%$ = Persentase keterisian tempat tidur RS tujuan $(\frac{\text{Occupied Bed}}{\text{Total Bed}} \times 100\%)$.
* $\text{Sisa Kuota Poli}$ = Sisa kuota antrean dokter spesialis pada tanggal rujukan.
* $\text{ETA Live Traffic}$ = Estimasi waktu tempuh aktual dalam menit via Google Routes API.
* $w_1, w_2, w_3$ = Koefisien pembobotan dinamis (secara default: $w_1 = 0.4$, $w_2 = 0.3$, $w_3 = 0.3$).

**Logika System Safeguard (Auto-Redirection):**
Jika BOR suatu rumah sakit rujukan telah mencapai ambang batas kritis $(\text{BOR} > 85\%)$, algoritma secara otomatis:
1. Menandai RS tersebut dengan status warna **Merah (Locked / Overcapacity)**.
2. Mengunci jalur penerbitan rujukan langsung ke RS tersebut untuk menghindari kelebihan kapasitas.
3. Mengaktifkan fitur *Auto-Redirect* dengan menyuntikkan skor insentif $(+20\% \text{ Score Bonus})$ kepada RS alternatif terdekat di sekitar koridor rute yang memiliki kapasitas aman $(\text{BOR} < 50\%)$.

### 2. Redis Atomic Smart Lock Engine
Fitur penjaminan kepastian slot kuota medis yang beroperasi di lapisan memori (*in-memory*):
* Saat dokter FKTP menekan tombol "Terbitkan Rujukan & Kunci Slot", sistem mengeksekusi operasi dekremen atomik (`DECR`) pada Redis Key: `lock:rs_id:poli_id`.
* Sistem menyetel waktu hidup kunci (*Time-To-Live* / TTL) sebesar **7.200 detik (120 menit)**.
* Jika pasien tiba di RS dan melakukan verifikasi QR Code sebelum 120 menit berakhir, kuota bertransformasi menjadi status permanen (*Confirmed Arrival*).
* Jika pasien tidak tiba dalam 120 menit (melewati batas waktu toleransi perjalanan), Redis secara otomatis melepaskan kembali kuota tersebut (+1) ke dalam *pool* ketersediaan publik secara otomatis tanpa intervensi manual.

### 3. Google Routes API Traffic ETA & Isochrone Integrator
Mengintegrasikan layanan komputasi rute tercanggih dari Google Maps Platform:
* Menggantikan radius lingkaran teoritis dengan kontur polygon waktu tempuh nyata (*Isochrone Maps*).
* Menganalisis kondisi kepadatan jalan raya pada detik penerbitan rujukan untuk memberikan estimasi kedatangan yang akurat bagi pasien dan keluarga.

### 4. Instant QR E-Boarding Pass & Fast-Track Kiosk
Penerbitan tiket digital terstandarisasi yang memuat metadata rujukan esensial yang terenkripsi hash unik:
* Tiket dikirimkan secara instan ke *smartphone* pasien via tautan web responsif / WhatsApp.
* Di area admisi RS rujukan, pasien cukup menghadapkan layar ponsel ke pemindai optik pada mesin kiosk mandiri.
* Mesin kiosk melakukan verifikasi hash ke basis data dalam waktu kurang dari 500 milidetik, langsung mencetak gelang identitas pasien dan nomor antrean poliklinik tujuan (*Scan & Go*).

---

## 3.2 Arsitektur Sistem, Cloud Infrastructure, & User Flow

### A. Diagram Arsitektur Teknologi

```
+-----------------------------------------------------------------------------------+
|                              ARSITEKTUR TEKNOLOGI PETA-JKN                        |
+-----------------------------------------------------------------------------------+
| [ Frontend Layer ]  : React.js (v18+) / Tailwind CSS / Leaflet Maps / PWA         |
| [ API Gateway ]     : Python FastAPI 3.11 / OAuth2 / JWT Auth / Pydantic          |
| [ Caching & Lock ]  : Redis In-Memory Engine (Atomic Decrement, 120-min TTL)      |
| [ Primary Storage ] : MongoDB Atlas (BSON Document Store, 2dsphere GeoJSON Index) |
| [ External Service ]: Google Maps Routes API (Distance Matrix & Real-time ETA)    |
+-----------------------------------------------------------------------------------+
```

```
 [ Client: Dokter FKTP / Pasien / Kios Admisi RS ]
                         │ (HTTPS / WebSocket)
                         ▼
             [ API Gateway & Security Auth ]
                         │
      ┌──────────────────┼────────────────────────┐
      ▼                  ▼                        ▼
[ Smart Lock Service ]  [ Google Routes API ]    [ AI Graph Engine ]
 (Redis In-Memory Key)   (Live Traffic & ETA)   (MCDM Load Balancing)
      │                  │                        │
      └──────────────────┼────────────────────────┘
                         ▼
             [ Primary DB: MongoDB Atlas ]
```

### B. User Flow Rujukan Cerdas (End-to-End)
1. **Pemeriksaan & Input:** Dokter FKTP memeriksa pasien, membuka dashboard PETA-JKN, dan memasukkan diagnosa ICD-10 serta poli spesialis yang dibutuhkan.
2. **Kueri Multi-Kriteria Spasial:** Backend FastAPI secara paralel mencari RS terdekat melalui MongoDB 2dsphere, mengambil data kemacetan lalu lintas dari Google Routes API, dan membaca sisa kuota dari Redis.
3. **Penyajian Peta & Match Score:** Dashboard menampilkan visualisasi peta interaktif dengan pin indikator warna (Hijau, Kuning, Merah) dan daftar RS berperingkat *Match Score* tertinggi.
4. **Eksekusi Penguncian Kuota:** Dokter menekan tombol "Terbitkan Rujukan & Kunci Slot". Redis Smart Lock Engine mengunci 1 kuota kamar dan 1 kuota poli dengan masa aktif 120 menit.
5. **Penerbitan E-Boarding Pass:** Pasien menerima tiket digital ber-QR Code di ponsel pintarnya.
6. **Admisi Mandiri Fast-Track:** Pasien tiba di rumah sakit tujuan, memindai QR Code di Kios Mandiri Admisi RS, dan sistem secara instan menerbitkan gelang identitas serta antrean poli tanpa antrean berkas.

---

## 3.3 Pemodelan UML Detail

### 1. Use Case Diagram

```
+-----------------------------------------------------------------------------+
|                              SYSTEM PETA-JKN                                |
+-----------------------------------------------------------------------------+
|                                                                             |
|                               ( UC-01: Login & Autentikasi )                |
|                                              ^                              |
|                                              | << include >>                |
|                               ( UC-02: Input Diagnosa ICD-10 ) <----+       |
|                                                                     |       |
|  +-----------------+          ( UC-03: Lihat Rekomendasi RS ) ------+       |
|  |                 | --------|   - Multi-Criteria Match Score       |       |
|  |   Dokter FKTP   |         |   - Google Routes Traffic ETA        |       |
|  |                 | --------|                                      |       |
|  +-----------------+          ( UC-04: Eksekusi Smart Lock Referral )|       |
|                                              |                              |
|                                              | << extend >>                 |
|                                              v                              |
|                               ( UC-05: Auto-Redirection Safeguard )         |
|                                                                             |
|  +-----------------+          ( UC-06: Penerbitan E-Boarding Pass )         |
|  |     Pasien      | --------| ( UC-07: Lihat Status Rujukan & Navigasi )   |
|  +-----------------+                                                        |
|                                                                             |
|  +-----------------+          ( UC-08: Scan QR Code Fast-Track Admisi )     |
|  | Petugas Admisi  | --------+               ^                              |
|  |   RS (FKRTL)    |         |               | << include >>                |
|  +-----------------+          ( UC-09: Update Kapasitas Bed & Kuota Poli )  |
|                                                                             |
|  +-----------------+          ( UC-10: Kelola Faskes & Wilayah Rujukan )    |
|  |   Admin BPJS /  | --------| ( UC-11: Akses Dashboard Analitik Beban )    |
|  |  Dinas Kesehatan|                                                        |
|  +-----------------+                                                        |
+-----------------------------------------------------------------------------+
```

### 2. Class Diagram

```
+------------------------------------+          +------------------------------------+
|               User                 |          |                FKTP                |
+------------------------------------+          +------------------------------------+
| - user_id: String                  |          | - fktp_id: String                  |
| - username: String                 |          | - kode_fktp: String                |
| - password_hash: String            |1        1| - nama_fktp: String                |
| - role: Enum (FKTP, RS, Pas, Admin)|<---------| - jenis_fktp: String               |
+------------------------------------+          | - location: GeoJSON Point          |
| + authenticate(): Boolean          |          | - alamat: String                   |
+------------------------------------+          +------------------------------------+
                                                | + create_referral(): Referral      |
                                                +------------------------------------+
                                                                  │ 1
                                                                  │ 
                                                                  │ 0..*
+------------------------------------+          +------------------------------------+
|              Pasien                |          |              Referral              |
+------------------------------------+          +------------------------------------+
| - pasien_id: String                |          | - referral_id: String              |
| - user_id: String                  |          | - pasien_id: String                |
| - nik: String                      |1        1| - diagnosa_icd10: String           |
| - nomor_kartu_bpjs: String         |----------| - id_fktp_asal: String             |
| - nama: String                     |          | - id_rs_tujuan: String             |
| - telepon: String                  |          | - id_poli_tujuan: String           |
+------------------------------------+          | - status: Enum (LOCKED, CONFIRMED, |
| + get_active_boarding_pass(): Pass |          |                 ARRIVED, EXPIRED)  |
+------------------------------------+          | - created_at: DateTime             |
                                                +------------------------------------+
                                                | + generate_qr_pass(): Pass         |
                                                | + cancel_lock(): Boolean           |
                                                +------------------------------------+
                                                                  │ 1
                                                                  │
                                                ┌─────────────────┴──────────────────┐
                                                │ 1                                  │ 1
                                                ▼ 1                                  ▼ 1
+------------------------------------+   +--------------------+               +--------------------+
|             FKRTL_RS               |   |  SMART_LOCK_LOGS   |               |  E_BOARDING_PASS   |
+------------------------------------+   +--------------------+               +--------------------+
| - rs_id: String                    |   | - lock_id: String  |               | - pass_id: String  |
| - kode_rs: String                  |   | - referral_id: Str |               | - referral_id: Str |
| - nama_rs: String                  |   | - redis_key: String|               | - qr_code_hash: Str|
| - tipe_rs: Enum (A, B, C, D)       |   | - lock_status: Enum|               | - created_at: Time |
| - location: GeoJSON Point          |   | - locked_at: Time  |               | - expires_at: Time |
| - total_bed: Integer               |   | - expires_at: Time |               | - checkin_at: Time |
| - occupied_bed: Integer            |   +--------------------+               +--------------------+
| - occupancy_rate: Float            |
+------------------------------------+
| + update_bed_capacity(): Void      |
| + calculate_occupancy(): Float     |
| + check_safeguard_status(): Bool   |
+------------------------------------+
                  │ 1
                  │
                  ▼ 1..*
+------------------------------------+
|           PoliSpesialis            |
+------------------------------------+
| - poli_id: String                  |
| - rs_id: String                    |
| - kode_poli: String                |
| - nama_poli: String                |
| - kuota_harian: Integer            |
| - sisa_kuota: Integer              |
+------------------------------------+
```

### 3. Sequence Diagram (Eksekusi Rujukan & Redis Smart Lock)

```
Dokter_FKTP     React_UI      FastAPI_Backend   Google_Routes_API    Redis_Cache       MongoDB
    │               │                │                  │                 │               │
    ├──1.Diagnosa──>│                │                  │                 │               │
    │   & Poli      ├──2.Query RS───>│                  │                 │               │
    │               │   Kandidat     ├──3.Fetch RS Spasial Geolocation───────────────────>│
    │               │                │<──4.Return RS Data & Koordinat─────────────────────┤
    │               │                ├──5.Request Traffic & ETA──────────>│               │
    │               │                │<──6.Matrix Distance & Travel Time──┤               │
    │               │                ├──7.Hitung Match Score & Safeguard  │               │
    │               │<──8.Render Map─┤                  │                 │               │
    │               │   & Score RS   │                  │                 │               │
    ├──9.Klik "Lock"│                │                  │                 │               │
    │   & Rujuk────>├──10.Do Lock───>│                  │                 │               │
    │               │                ├──11.Atomic DECR Quota─────────────>│               │
    │               │                │<──12.Lock SUCCESS (TTL 7200s)──────┤               │
    │               │                ├──13.Simpan Record Rujukan─────────────────────────>│
    │               │                │<──14.ID Rujukan Tersimpan──────────────────────────┤
    │               │<──15.Tiket QR──┤                  │                 │               │
    │<──16.Tampil───┤   E-Boarding   │                  │                 │               │
    │   Tiket       │                │                  │                 │               │
```

### 4. Activity Diagram (AI Safeguard & Load Balancing)

```
                              ( START )
                                  │
                                  ▼
                     [ Input Diagnosa & Spesialis ]
                                  │
                                  ▼
                     [ Fetch RS Mitra Sekitar ]
                                  │
                                  ▼
                 [ Panggil Google Routes API (Live ETA) ]
                                  │
                                  ▼
                   [ Hitung BOR & Kepadatan Tiap RS ]
                                  │
                                  ▼
                    /---------------------------\
                   /  Apakah BOR RS Tujuan >85%  \
                  <       (Overcapacity)?         >
                   \                             /
                    \---------------------------/
                        /                   \
                   YA  /                     \  TIDAK
                      /                       \
                     ▼                         ▼
        +----------------------------+   +----------------------------+
        |  TRIGGER SYSTEM SAFEGUARD  |   | Berikan Match Score Tinggi |
        | 1. Kunci rujukan RS Utama  |   | pada RS Utama (>90%)       |
        | 2. Auto-Redirect Rujukan   |   +-------------+--------------+
        | 3. Insentif Skor (+20%) ke |                 │
        |    RS Alternatif (<50% BOR)|                 │
        +--------------+-------------+                 │
                       │                               │
                       └───────────────┬───────────────┘
                                       │
                                       ▼
                          [ Tampilkan Peta Navigasi ]
                                       │
                                       ▼
                       [ Dokter Konfirmasi RS Tujuan ]
                                       │
                                       ▼
                     [ Eksekusi Redis Smart Lock Engine ]
                                       │
                                       ▼
                      [ Terbitkan Tiket E-Boarding Pass ]
                                       │
                                       ▼
                                    ( END )
```

---

## 3.4 Rancangan Basis Data & Entity Relationship Diagram (ERD & Data Dictionary)

### A. Diagram ERD Tekstual (Crow's Foot Notation)

```
 +--------------------+       +--------------------+       +--------------------+
 |       USERS        |       |        FKTP        |       |      FKRTL_RS      |
 +--------------------+       +--------------------+       +--------------------+
 | PK user_id         |       | PK fktp_id         |       | PK rs_id           |
 |    username        |       |    kode_fktp       |       |    kode_rs         |
 |    password_hash   |       |    nama_fktp       |       |    nama_rs         |
 |    role            |       |    jenis_fktp      |       |    tipe_rs         |
 +---------+----------+       |    location        |       |    location        |
           │                  |    alamat          |       |    total_bed       |
           │                  +---------+----------+       |    occupied_bed    |
           │                            │                  |    occupancy_rate  |
           │ 1                          │ 1                +---------+----------+
           │                            │                            │ 1
           │ 1                          │ N                          │
 +---------+----------+       +---------+----------+                 │ N
 |       DOKTER       |       |       DOKTER       |       +---------+----------+
 +--------------------+       |    (Relasi FKTP)   |       |   POLI_SPESIALIS   |
 | PK dokter_id       |       +--------------------+       +--------------------+
 | FK user_id         |                 │                  | PK poli_id         |
 | FK fktp_id         |                 │ 1                | FK rs_id           |
 |    nama_dokter     |                 │                  |    kode_poli       |
 |    sip             |                 │ N                |    nama_poli       |
 +--------------------+       +---------+----------+       |    kuota_harian    |
                              |     REFERRALS      |       |    sisa_kuota      |
 +--------------------+       +--------------------+       +---------+----------+
 |       PASIEN       |       | PK referral_id     |                 │
 +--------------------+       | FK pasien_id       |                 │ 1
 | PK pasien_id       |       | FK fktp_id         |                 │
 | FK user_id         | 1   N | FK rs_id           |<----------------┘
 |    nik             |───────| FK poli_id         |
 |    nomor_bpjs      |       |    diagnosa_icd10  |
 |    nama            |       |    status          |
 |    no_telepon      |       +----+----------+----+
 +--------------------+            │          │
                                 1 │          │ 1
                                   │          │
                                 1 │          │ 1
                      +------------+          +------------+
                      ▼                                    ▼
       +----------------------------+       +----------------------------+
       |      SMART_LOCK_LOGS       |       |      E_BOARDING_PASS       |
       +----------------------------+       +----------------------------+
       | PK lock_id                 |       | PK pass_id                 |
       | FK referral_id             |       | FK referral_id             |
       |    redis_key               |       |    qr_code_hash            |
       |    lock_status             |       |    created_at              |
       |    locked_at               |       |    expires_at              |
       |    expires_at              |       |    checkin_at              |
       +----------------------------+       +----------------------------+
```

### B. Spesifikasi Kamus Data Koleksi MongoDB (Data Dictionary)

#### 1. Koleksi: `users`
| Nama Atribut | Tipe Data | Keterangan Fungsional | Batasan (Constraint) |
| :--- | :--- | :--- | :--- |
| `user_id` | ObjectId / String | Identifikasi unik akun pengguna | PRIMARY KEY, NOT NULL |
| `username` | String | Username otentikasi login sistem | UNIQUE, NOT NULL |
| `password_hash` | String | Kata sandi terenkripsi algoritma Bcrypt | NOT NULL |
| `role` | Enum String | Peran hak akses: `fktp`, `rs`, `pasien`, `admin` | NOT NULL |

#### 2. Koleksi: `fktp`
| Nama Atribut | Tipe Data | Keterangan Fungsional | Batasan (Constraint) |
| :--- | :--- | :--- | :--- |
| `fktp_id` | ObjectId / String | ID unik fasilitas kesehatan tingkat pertama | PRIMARY KEY, NOT NULL |
| `kode_fktp` | String | Kode resmi faskes terdaftar di BPJS | UNIQUE, NOT NULL |
| `nama_fktp` | String | Nama resmi Puskesmas atau Klinik Pratama | NOT NULL |
| `location` | GeoJSON (Point) | Format spasial `[longitude, latitude]` | 2DSPHERE SPATIAL INDEX |
| `alamat` | String | Alamat fisik faskes | NOT NULL |

#### 3. Koleksi: `fkrtl_rs`
| Nama Atribut | Tipe Data | Keterangan Fungsional | Batasan (Constraint) |
| :--- | :--- | :--- | :--- |
| `rs_id` | ObjectId / String | ID unik rumah sakit rujukan | PRIMARY KEY, NOT NULL |
| `kode_rs` | String | Kode resmi RS mitra BPJS Kesehatan | UNIQUE, NOT NULL |
| `nama_rs` | String | Nama resmi Rumah Sakit | NOT NULL |
| `tipe_rs` | Enum String | Klasifikasi kelas rumah sakit: `A`, `B`, `C`, `D` | NOT NULL |
| `location` | GeoJSON (Point) | Titik koordinat peta `[longitude, latitude]` | 2DSPHERE SPATIAL INDEX |
| `total_bed` | Integer | Total kapasitas tempat tidur terdaftar | NOT NULL, MIN(1) |
| `occupied_bed`| Integer | Jumlah tempat tidur yang sedang terisi | NOT NULL, DEFAULT(0) |
| `occupancy_rate`| Float | Rasio keterisian $(\frac{\text{occupied}}{\text{total}} \times 100\%)$ | COMPUTED, NOT NULL |

#### 4. Koleksi: `poli_spesialis`
| Nama Atribut | Tipe Data | Keterangan Fungsional | Batasan (Constraint) |
| :--- | :--- | :--- | :--- |
| `poli_id` | ObjectId / String | ID unik poliklinik spesialis | PRIMARY KEY, NOT NULL |
| `rs_id` | ObjectId / String | Relasi ke rumah sakit pemilik poli | FOREIGN KEY (`fkrtl_rs.rs_id`) |
| `kode_poli` | String | Kode standar poliklinik BPJS | NOT NULL |
| `nama_poli` | String | Nama spesialisasi (misal: Bedah Umum, Jantung) | NOT NULL |
| `kuota_harian`| Integer | Alokasi total kuota rujukan per hari | NOT NULL |
| `sisa_kuota` | Integer | Sisa kuota rujukan aktif hari berjalan | NOT NULL |

#### 5. Koleksi: `referrals` (Transaksi Rujukan Utama)
| Nama Atribut | Tipe Data | Keterangan Fungsional | Batasan (Constraint) |
| :--- | :--- | :--- | :--- |
| `referral_id` | ObjectId / String | Nomor/ID unik registrasi rujukan | PRIMARY KEY, NOT NULL |
| `pasien_id` | ObjectId / String | Relasi ke profil data pasien penerima | FOREIGN KEY (`pasien.pasien_id`) |
| `fktp_id` | ObjectId / String | Relasi ke faskes pengirim rujukan | FOREIGN KEY (`fktp.fktp_id`) |
| `rs_id` | ObjectId / String | Relasi ke faskes penerima rujukan | FOREIGN KEY (`fkrtl_rs.rs_id`) |
| `poli_id` | ObjectId / String | Relasi ke poliklinik spesialis tujuan | FOREIGN KEY (`poli_spesialis.poli_id`) |
| `diagnosa_icd10`| String | Kode & deskripsi diagnosis standar ICD-10 | NOT NULL |
| `status` | Enum String | Status: `LOCKED`, `CONFIRMED`, `ARRIVED`, `EXPIRED` | NOT NULL |

#### 6. Struktur Redis In-Memory: `smart_lock_logs`
* **Format Kunci Redis:** `lock:{rs_id}:{poli_id}:{referral_id}`
* **Nilai:** Token Enkripsi Hash Rujukan
* **Konfigurasi TTL:** 7.200 detik (120 menit).

#### 7. Koleksi: `e_boarding_pass`
| Nama Atribut | Tipe Data | Keterangan Fungsional | Batasan (Constraint) |
| :--- | :--- | :--- | :--- |
| `pass_id` | ObjectId / String | ID unik tiket digital E-Boarding Pass | PRIMARY KEY, NOT NULL |
| `referral_id` | ObjectId / String | Nomor rujukan yang diasosiasikan | FOREIGN KEY (`referrals.referral_id`) |
| `qr_code_hash`| String | Hash token enkripsi SHA-256 untuk scan QR | UNIQUE, NOT NULL |
| `created_at` | DateTime | Waktu tiket diterbitkan sistem | NOT NULL |
| `expires_at` | DateTime | Waktu berakhir kunci kuota (120 menit) | NOT NULL |
| `checkin_at` | DateTime | Waktu aktual pasien scan di Kios RS | NULLABLE |

---

## 3.5 Design System & Prototype UI/UX High-Fidelity

### A. Design System Tokens & Branding BPJS Kesehatan
* **BPJS Health Blue (`#0066B3`):** Warna primer korporat yang mencerminkan otoritas resmi, transparansi, dan kepercayaan publik.
* **Capacity Safe Green (`#00A859`):** Indikator faskes aman (BOR < 70%), kuota melimpah, dan status kuota terkunci berhasil.
* **Capacity Warning Amber (`#FFB800`):** Indikator faskes padat (BOR 70%–84%) dan kondisi lalu lintas padat sedang.
* **Safeguard Danger Red (`#E53935`):** Indikator faskes overcapacity (BOR > 85% / System Safeguard aktif) dan rute macet total.
* **Typography Hierarchy:** Font Keluarga *Inter* atau *Plus Jakarta Sans*:
  * Header 1 (Bold 24px): Judul modul Command Center.
  * Header 2 (SemiBold 18px): Nama Fasilitas Kesehatan & Status Rujukan.
  * Body Text (Regular 14px): Deskripsi diagnosis dan estimasi navigasi.
  * Badge/Label (Bold 12px): Match Score & Timer Kuota.

---

### B. High-Fidelity Wireframe: Dashboard Dokter FKTP (Command Center)

```
+---------------------------------------------------------------------------------------------------+
| 🏥 PETA-JKN | Command Center Rujukan Dokter     [ Faskes: Puskesmas Sukarami ]   [ Dr. Andi, Sp.KK ] |
+---------------------------------------------------------------------------------------------------+
| 🔍 PENCARIAN DIAGNOSIS & SPESIALIS                                                                 |
| [ ICD-10: K35.8 - Appendicitis Acute v ]  [ Spesialis: Bedah Umum v ]  [ Radius: 15 Km v ] [ CARI ]|
+--------------------------------------------------+------------------------------------------------+
| 🗺️ PETA NAVIGASI INTERAKTIF (Google Routes Live) | 📋 REKOMENDASI RS RUJUKAN (Sorted by Score)   |
|                                                  |                                                |
| +----------------------------------------------+ | 🥇 RS Swasta Siloam Sriwijaya (Score: 96%)     |
| |                                              | | • Status Bed  : 🟢 14 Kamar Kosong (42% BOR)   |
| |   [FKTP] ──(ETA 12 mnt Lancar)──🟢 [RS Siloam] | • Kuota Poli  : 🟢 12 Slot Tersedia            |
| |      \                                       | | • Waktu Tempuh: 🟢 12 Menit (Via Flyover)      |
| |       \──(ETA 46 mnt Macet)─────🔴 [RSUD]   | | [ 🔒 TERBITKAN RUJUKAN & KUNCI KUOTA (LOCK) ]  |
| |                                              | +------------------------------------------------+
| | Indikator:                                   | 🥈 RS Charitas Hospital (Score: 88%)             |
| | 🟢 Aman (<70% BOR)   🟡 Padat (70-84% BOR)   | • Status Bed  : 🟡 5 Kamar Kosong (74% BOR)    |
| | 🔴 LOCKED: Overcapacity Safeguard (>85% BOR) | • Kuota Poli  : 🟢 6 Slot Tersedia             |
| +----------------------------------------------+ | • Waktu Tempuh: 🟢 18 Menit (Trafik Normal)    |
| [ ⚡ Live Traffic Matrix: AKTIF ] [ Mode Mobil ] | [ 🔒 PILIH RS & KUNCI KUOTA ]                  |
|                                                  +------------------------------------------------+
|                                                  | 🛑 RSUD Provinsi Sumsel (Score: 45%)           |
|                                                  | • Status Bed  : 🔴 1 Kamar Kosong (95% BOR)    |
|                                                  | • Status Sytem: ⚠️ SAFEGUARD AUTO-REDIRECT     |
|                                                  | • Waktu Tempuh: 🔴 46 Menit (Macet Kronis)     |
|                                                  | [ DETAIL ATURAN ] [ OPSI DISKRESI MEDIS ]      |
+--------------------------------------------------+------------------------------------------------+
```

---

### C. High-Fidelity Wireframe: Tiket Digital Pasien (Mobile E-Boarding Pass)

```
+--------------------------------------------------+
| 📲 PETA-JKN Mobile Pass          [ Pasien: Budi ] |
+--------------------------------------------------+
| 🎫 TIKET RUJUKAN DIGITAL (E-BOARDING PASS)       |
|                                                  |
| 🔒 STATUS KUOTA: TERKUNCI (SMART LOCK ACTIVE)    |
| ⏱️ Batas Waktu Tiba: 01 Jam 48 Menit Lagi        |
|                                                  |
| ------------------------------------------------ |
|               [ QR CODE SCANNER ]                |
|               ███████████████████                |
|               ██  ████  ██  █████                |
|               ██  ████  ██    ███                |
|               ███████████████████                |
|         No. Rujukan: RJK-20261007-0921           |
| ------------------------------------------------ |
| 👤 Nama Pasien  : Budi Santoso (BPJS: 000182910) |
| 🏥 RS Tujuan    : RS Swasta Siloam Sriwijaya     |
| 👨‍⚕️ Poli Tujuan  : Bedah Umum (Dr. Hendra, Sp.B) |
|                                                  |
| 🧭 PANDUAN RUTE TERCEPAT:                        |
| • Jarak & Waktu : 5.8 Km | 12 Menit              |
| • Rekomendasi   : Jalur Jl. Kol. Burlian (Lancar)|
| [ 🗺️ BUKA RUTE NAVIGASI (GOOGLE MAPS / WAZE) ]   |
|                                                  |
| ℹ️ Petunjuk: Tunjukkan QR Code ini ke mesin kiosk |
| admisi mandiri setibanya di lobby RS rujukan.    |
+--------------------------------------------------+
```

---

### D. High-Fidelity Wireframe: Kios Admisi Mandiri RS (Self-Service Fast-Track)

```
+---------------------------------------------------------------------------------------------------+
| 🏥 RS SWASTA SILOAM SRIWIJAYA - KIOS ADMISI MANDIRI PETA-JKN                    [ 🕒 08:42 WIB ] |
+---------------------------------------------------------------------------------------------------+
|                                                                                                   |
|               📷 SILAKAN ARAHKAN QR CODE PADA SMARTPHONE KE PEMINDAI DI BAWAH INI                  |
|                                                                                                   |
|                                       +-------------------+                                       |
|                                       |      SCANNER      |                                       |
|                                       |     [ | | | ]     |                                       |
|                                       +-------------------+                                       |
|                                                                                                   |
|                                     -- ATAU MASUKKAN MANUAL --                                    |
|                                   [ Nomor BPJS / NIK KTP: ....... ]                               |
|                                   [ PROSES VALIDASI ADMISI CEPAT ]                                |
|                                                                                                   |
+---------------------------------------------------------------------------------------------------+
| [ POPUP VERIFIKASI BERHASIL ]                                                                     |
| ✅ VALIDASI BERHASIL! (Smart Lock Quota Valid & Aktif)                                            |
| • Nama Pasien   : Budi Santoso                                                                    |
| • Poli Dituju   : Poliklinik Bedah Umum (Lantai 2 - Ruang 204)                                    |
| • Nomor Antrean : B-008                                                                           |
|                                                                                                   |
| 🖨️ Gelang Pasien & Surat Registrasi Sedang Dicetak... Silakan Langsung Menuju Ruang Poliklinik!   |
+---------------------------------------------------------------------------------------------------+
```

---

## 3.6 Usability Testing & Quality Assurance Plan

Untuk memvalidasi kelayakan prototipe PETA-JKN sebelum implementasi lapangan, disusun protokol pengujian interaksi (*Usability Testing Protocol*):
1. **Task Completion Rate Dokter FKTP:** Target 100% dokter berhasil memilih diagnosis, meninjau rekomendasi, dan mengunci rujukan dalam waktu **< 30 detik**.
2. **Task Completion Rate Admisi Pasien:** Target 100% pasien berhasil melakukan verifikasi mandiri di mesin kiosk dalam waktu **< 10 detik**.
3. **System Usability Scale (SUS) Score:** Target skor pengujian SUS minimal **85 (Kategori *Excellent / Grade A*)**, memastikan kurva pembelajaran nol bagi tenaga medis dan kenyamanan bagi pasien usia lanjut.

---

# BAB IV: GOVERNANCE, PRODUCT & BUSINESS REVIEW BOARD (PRB & BRB)

## 4.1 Product Review Board (PRB) & Risk Mitigation

### A. Rancangan dan Analisis Dimensi Strategis Produk (Product Review Board)

Evaluasi kelayakan sistem PETA-JKN ditinjau secara komprehensif melalui lima pilar dimensi strategis rekayasa produk kesehatan (*Product Review Board*). Pendekatan ini menganalisis secara mendalam keselarasan solusi, mitigasi dampak risiko, keandalan arsitektur teknologi, kenyamanan antarmuka pengguna, serta skalabilitas integrasi dalam ekosistem digital BPJS Kesehatan:

1. **Rancangan Inovasi & Analisis Keselarasan Solusi (*Solution Fit*):**
   * **Analisis Akar Masalah:** Fenomena "Pasien Ping-Pong" dan "RS Favorit Syndrome" berakar dari ketiadaan sinkronisasi keterisian tempat tidur (*Bed Occupancy Rate* / BOR) dan kuota dokter spesialis secara *real-time* saat rujukan diterbitkan di FKTP. Rujukan spekulatif ini mengakibatkan pasien ditolak secara halus di rumah sakit tujuan karena kamar penuh, serta memicu polarisasi beban rujukan ekstrem pada rumah sakit tertentu sementara faskes mitra lainnya mengalami *underutilization*.
   * **Rancang Bangun Inovasi:** PETA-JKN merancang mekanisme *Smart Lock Reservation System* dan *Safeguard Auto-Redirect*. Ketika dokter FKTP menerbitkan rujukan, sistem mengunci (*lock*) 1 slot kuota perawatan secara atomik dengan masa berlaku (*Time-To-Live* / TTL) 120 menit. Apabila BOR rumah sakit tujuan melampaui batas aman (>85%), sistem secara otomatis mengunci opsi rujukan ke RS tersebut (*auto-lock*) dan mengalihkan rekomendasi ke rumah sakit mitra terdekat yang memiliki kuota terbuka berbasis *Dynamic Weight Score* (DWS). Inovasi ini secara presisi mencocokkan kebutuhan medis pasien dengan kesiapan fasilitas rujukan (*perfect solution fit*).

2. **Rancangan Mitigasi Risiko & Analisis Efisiensi Layanan:**
   * **Analisis Risiko Operasional:** Ketidakpastian kapasitas faskes rujukan menciptakan risiko klinis berupa keterlambatan penanganan (*delayed clinical care*), lonjakan komplain peserta, serta inefisiensi alokasi biaya klaim non-kapitasi dan pemborosan operasional faskes.
   * **Rancang Bangun Efisiensi:** PETA-JKN mengimplementasikan ambang batas kapasitas aman (*safeguard capacity limit*) sebesar 85% BOR untuk mencegah kelebihan beban (*overcapacity*) pada rumah sakit rujukan utama, sekaligus mendistribusikan pasien secara merata ke faskes tipe C/B mitra BPJS. Di samping itu, integrasi tiket digital *E-Boarding Pass* dengan kode QR ephemeral memangkas durasi admisi rumah sakit lebih dari 80% (dari rerata 45–60 menit menjadi di bawah 10 detik di anjungan kiosk mandiri), mengeliminasi antrean fisik dan mempercepat alur pelayanan pasien secara masif.

3. **Rancangan & Analisis Kelayakan Arsitektur Teknologi (*Technology Feasibility*):**
   * **Analisis Tantangan Komputasi:** Sistem rujukan berskala nasional membutuhkan infrastruktur komputasi berkecepatan tinggi yang mampu menangani transaksi konkurensi masif (*high-concurrency throughput*) tanpa adanya risiko *race condition* atau inkonsistensi data kuota saat ribuan FKTP mengakses sistem secara simultan.
   * **Rancang Bangun Arsitektur:** PETA-JKN dibangun di atas pondasi tumpukan teknologi modern berkinerja tinggi:
     * **FastAPI (Python Asynchronous):** Menangani *request* I/O non-blocking dengan latensi pemrosesan sub-detik (<200 ms) di bawah beban konkurensi tinggi.
     * **Redis In-Memory Database:** Memanfaatkan operasi atomik `DECR` (*single-threaded in-memory processing*) dan *distributed locking* dengan masa kedaluwarsa otomatis (TTL 120 menit), menjamin tidak akan terjadi perebutan kuota (*race condition*) atau pesanan ganda (*double-booking*).
     * **MongoDB GeoJSON Spatial Index:** Menggunakan indeks spasial `2dsphere` untuk melakukan pencarian koordinat dan pemfilteran radius faskes secara instan dengan efisiensi memori optimal.
     * **Google Routes API & Fallback Caching:** Menghitung waktu tempuh perjalanan nyata (*live traffic matrix*) secara dinamis, didukung mekanisme pencadangan matriks lokal (*fallback cache*) di MongoDB untuk menjamin kelangsungan operasional sistem saat jaringan internet mengalami fluktuasi.

4. **Rancangan Pengalaman Pengguna (*User Experience Analysis*):**
   * **Analisis Hambatan Adopsi:** Implementasi sistem baru di sektor kesehatan kerap terhambat oleh antarmuka yang rumit sehingga memperlambat alur kerja dokter di ruang periksa, serta format administrasi yang membingungkan bagi pasien lanjut usia.
   * **Rancang Bangun UX Berorientasi Pengguna:**
     * **Bagi Tenaga Medis (Dokter FKTP):** Menerapkan prinsip *Zero Learning Curve*. Antarmuka dirancang menyerupai Google Maps interaktif yang dilengkapi pin faskes berkode warna (Hijau: Kuota Tersedia, Kuning: Waspada, Merah: Terkunci/Penuh). Rekomendasi faskes teratas ditampilkan otomatis di bilah samping (*smart side panel*), memungkinkan dokter menyelesaikan proses rujukan hanya dalam hitungan detik tanpa formulir berbelit.
     * **Bagi Pasien Peserta JKN:** Tiket *E-Boarding Pass* digital dirancang dengan kontras visual tinggi, instruksi rute yang jelas, serta QR Code mandiri yang mudah dipindai di mesin kiosk rumah sakit, disertai indikator hitung mundur (*countdown timer*) waktu aktif tiket yang intuitif.

5. **Rancangan Skalabilitas, Interoperabilitas & Keberlanjutan Ekosistem:**
   * **Analisis Integrasi Ekosistem:** Solusi rujukan tidak boleh menjadi pulau informasi (*silo*), melainkan harus memiliki interoperabilitas mulus dengan arsitektur teknologi informasi kesehatan BPJS Kesehatan yang telah berjalan.
   * **Rancang Bangun Skalabilitas:** PETA-JKN dikonstruksikan sebagai lapisan cerdas modular (*modular smart integration layer*) yang siap terhubung melalui RESTful API berstandar keamanan tinggi:
     * **Interoperabilitas API:** Menjalin integrasi dua arah dengan sistem **P-Care** di FKTP, sistem **V-Claim** / SIMRS di rumah sakit rujukan, serta aplikasi **Mobile JKN** bagi peserta.
     * **Penskalaan Elastis & Keberlanjutan Nilai:** Arsitektur berbasis *container* (Docker/Kubernetes) memungkinkan sistem diskalakan secara elastis (*horizontal auto-scaling*) dari level uji coba percontohan (*pilot project*) kota hingga implementasi rujukan nasional. Keberlanjutan sistem didukung oleh skema *shared-benefit*, di mana optimalisasi distribusi pasien menyeimbangkan utilisasi fasilitas mitra dan meminimalisasi klaim rujukan semu bagi BPJS Kesehatan.

### B. Matriks Risiko Teknis & Operasional (PRB Matrix)

| Potensi Risiko Teknis | Tingkat Dampak | Probabilitas | Rencana Mitigasi PETA-JKN |
| :--- | :--- | :--- | :--- |
| **Gangguan Latensi / Downtime Google Routes API** | Tinggi | Rendah | Mengimplementasikan sistem *Fallback Caching* di basis data MongoDB yang menyimpan data historis matriks waktu tempuh rute tipikal per jam. |
| **Perebutan Kuota Bersamaan (*Race Condition*)** | Tinggi | Sedang | Menerapkan operasi atomik `DECR` langsung pada memori Redis (*In-Memory Single-Threaded Processing*), menjamin tidak akan terjadi *double-booking* kuota. |
| **Penyalahgunaan Kunci Kuota (*Ghost Booking*)** | Sedang | Sedang | Menerapkan batas waktu kedaluwarsa otomatis (*TTL*) 120 menit. Kuota langsung cair kembali ke sistem jika pasien tidak tiba di RS dalam durasi tersebut. |
| **Resistensi Tenaga Medis terhadap Aplikasi Baru** | Sedang | Rendah | Mengadopsi antarmuka visual peta yang familiar seperti Google Maps sehingga dokter tidak perlu mempelajari formulir berbelit (*Zero Learning Curve*). |

### C. Roadmap Pengembangan & Rencana Rilis Nasional
* **Fase 1 (Q3 2026 - Tahap Saat Ini):** Finalisasi High-Fidelity Prototype, simulasi algoritma AI Graph Engine, pengujian konkurensi Redis Lock, dan kompetisi Healthkathon.
* **Fase 2 (Q4 2026 - Pilot Testing):** Uji coba percontohan pada 1 kota (Kota Palembang / Wilayah Jabodetabek) yang mencakup 20 FKTP dan 6 RS Rujukan mitra BPJS.
* **Fase 3 (Q1 2027 - Integrasi API Nasional):** Integrasi API penuh dengan P-Care, Mobile JKN, dan V-Claim BPJS Kesehatan.
* **Fase 4 (Q2 2027 - National Rollout):** Implementasi bertahap di seluruh fasilitas kesehatan tingkat pertama dan rumah sakit rujukan nasional.

---

## 4.2 Business Review Board (BRB) & Legal Compliance

### A. Kepatuhan Regulasi Perlindungan Data Pribadi (UU PDP No. 27/2022)
PETA-JKN menempatkan kepatuhan hukum dan kerahasiaan rekam medis sebagai prioritas arsitektur tertinggi:
* **Enkripsi End-to-End:** Seluruh transmisi data antara klien dan server diproteksi melalui protokol TLS 1.3 dan enkripsi basis data AES-256.
* **Tokenisasi QR Code:** QR Code pada E-Boarding Pass tidak memuat data rekam medis eksplisit secara terbuka, melainkan hanya berupa *salted hash token* sementara yang hanya dapat didekripsi oleh gerbang server terotentikasi di rumah sakit.
* **Hak Pasien:** Pasien memegang kendali penuh atas tiket rujukan digital melalui perangkat selulernya masing-masing.

### B. Kesesuaian Tata Kelola Rujukan Berjenjang BPJS Kesehatan
PETA-JKN dirancang tanpa mengubah hierarki rujukan medis resmi yang telah diatur oleh Kementerian Kesehatan dan BPJS Kesehatan:
* Pasien tetap memulai alur dari FKTP terdaftar sesuai prinsip kapitasinya.
* PETA-JKN berfungsi murni sebagai **Decision Support System (DSS)** yang memberikan rekomendasi berbasis data objektif tanpa mengambil alih diskresi dan wewenang klinis independen dari dokter pemeriksa di FKTP.

---

# BAB V: PENUTUP

## 5.1 Kesimpulan

PETA-JKN (*Precision & Automated Lock Referral System*) merupakan inovasi teknologi kesehatan strategis yang menjawab akar masalah inefisiensi rujukan dalam ekosistem BPJS Kesehatan. Dengan merevolusi rujukan spekulatif menjadi navigasi presisi berbasis waktu nyata, PETA-JKN membuktikan keunggulan konkret:
1. **Mengeliminasi Fenomena Pasien Ping-Pong:** Mekanisme penguncian kuota *Smart Lock* 120 menit menjamin ketersediaan kamar dan jadwal dokter spesialis secara pasti bagi pasien.
2. **Mengakhiri RS Favorit Syndrome:** Algoritma *AI Graph Engine* secara otomatis mendeteksi kejenuhan kapasitas (>85% BOR) dan mengarahkan rujukan secara adil ke RS mitra alternatif, menciptakan pemerataan beban fasilitas kesehatan.
3. **Memangkas Birokrasi Admisi:** Penggunaan tiket digital *E-Boarding Pass QR Code* mempercepat proses check-in di RS menjadi di bawah 10 detik, mewujudkan pelayanan kesehatan yang bermartabat dan modern.
4. **Meningkatkan Efisiensi Anggaran JKN:** Menekan pemborosan biaya klaim akibat rujukan semu dan readmisi, sehingga alokasi dana jaminan sosial kesehatan menjadi lebih efektif dan tepat sasaran.

PETA-JKN membuktikan bahwa dengan teknologi cerdas, integritas layanan Program JKN dapat ditegakkan: **Satu Klik, Kuota Terkunci, Pasien Pasti Terlayani!**

---

## 5.2 Saran & Rencana Tindak Lanjut

1. **Penyelenggaraan Pilot Project Terbatas:** Diharapkan BPJS Kesehatan memberikan ruang uji coba terbatas (*regulatory sandbox / pilot testing*) bagi PETA-JKN di 1 kota percontohan guna memvalidasi efektivitas distribusi rujukan secara riil.
2. **Konektivitas Sandbox API BPJS:** Diberikannya akses *sandbox API* V-Claim dan P-Care kepada tim pengembang agar interoperabilitas data rujukan nasional dapat disimulasikan secara *end-to-end*.
3. **Kolaborasi Multisektoral:** Membuka penjajakan kolaborasi bersama Kementerian Kesehatan dan Dinas Perhubungan terkait pemanfaatan data sensor lalu lintas kota pintar (*smart city*) untuk menyempurnakan kalkulasi rute ambulans darurat.

---

## DAFTAR PUSTAKA

1. BPJS Kesehatan. (2025). *Laporan Pengelolaan Program dan Laporan Keuangan Jaminan Kesehatan Nasional Tahun 2024*. Jakarta: BPJS Kesehatan.
2. BPJS Kesehatan. (2026). *Buku Panduan Healthkathon 2026: Smarter Protection for a Stronger JKN - Efisiensi Risiko Program JKN*. Jakarta: BPJS Kesehatan.
3. Google Maps Platform. (2026). *Routes API: Compute Routes & Distance Matrix Documentation*. Google Cloud Developers.
4. Marlindawati, & Sahfitri, V. (2026). Digitalisasi Pelayanan Kesehatan dan Evaluasi Sistem Rujukan Berejenjang di Indonesia. *Jurnal Sistem Informasi & Kesehatan Masyarakat*, 12(1), 45-58.
5. Paksi, A. K., et al. (2023). Penerapan Metode Prototype dalam Pengembangan Sistem Informasi Berbasis Web. *Jurnal Teknologi Informasi dan Rekayasa Perangkat Lunak*, 5(2), 112-120.
6. Pemerintah Republik Indonesia. (2022). *Undang-Undang Republik Indonesia Nomor 27 Tahun 2022 tentang Perlindungan Data Pribadi*. Lembaran Negara RI Tahun 2022. Jakarta: Sekretariat Negara.
7. Pressman, R. S., & Maxim, B. R. (2020). *Software Engineering: A Practitioner's Approach* (9th ed.). New York: McGraw-Hill Education.

---

## LAMPIRAN

* **Lampiran 1:** Tautan Interaktif UI/UX Prototype (Figma): `https://www.figma.com/proto/peta-jkn-healthkathon2026`
* **Lampiran 2:** Tautan Repositori Source Code GitHub: `https://github.com/healthkathon2026/peta-jkn-core`
* **Lampiran 3:** Dokumentasi Design System & Wireframe Layout Lengkap
* **Lampiran 4:** Surat Pernyataan Orisinalitas Karya BPJS Healthkathon 2026
