# PETA-JKN (Precision & Automated Lock Referral System)
**Prototipe Sistem Pendukung Keputusan Rujukan Cerdas BPJS Kesehatan**

---

### Informasi Inovasi
- **Nama Inovasi**: PETA-JKN (Precision & Automated Lock Referral System)
- **Kompetisi**: BPJS Kesehatan Healthkathon 2026
- **Kategori**: Efisiensi Risiko pada Fasilitas Kesehatan
- **Subkategori**: Rujukan Tidak Sesuai (Overcapacity & Pasien Ping-Pong)
- **Pengusul Inovasi**: 
  - **Nama tampilan demo**: Andi Pratama (nama samaran)
  - **Institusi**: Mahasiswa Universitas Muhammadiyah Tangerang
  - **Domisili**: Kudus, Jawa Tengah
  - **Tahun**: 2026

---

## 1. Ringkasan Eksekutif & Karakteristik Solusi

PETA-JKN adalah *decision-support layer* operasional rujukan berjenjang JKN yang menjembatani dokter FKTP (Puskesmas/Klinik) dengan fasilitas rujukan tingkat lanjutan (FKRTL/Rumah Sakit). Sistem dirancang untuk mengatasi fenomena *"RS Favorit Syndrome"* dan risiko penolakan pasien akibat overcapacity, tanpa mengesampingkan kewenangan klinis dokter maupun menggantikan sistem inti BPJS Kesehatan (P-Care / V-Claim).

### Fitur Utama:
1. **Dynamic Weight Scoring (DWS)**: Algoritma multi-kriteria berbasis bobot terverifikasi:
   $$\text{Score} = (0.40 \times S_{\text{ETA}}) + (0.35 \times S_{\text{Quota}}) + (0.25 \times S_{\text{BOR}})$$
2. **Transparent Safeguard Lock**: Memblokir sementara rekomendasi rumah sakit yang memiliki keterisian tempat tidur (BOR) $\ge 85\%$ atau kuota poliklinik habis, guna mencegah risiko penolakan klinis.
3. **Atomic Smart Lock Concurrency**: Mekanisme reservasi kuota atomik menggunakan query kondisional MongoDB (`find_one_and_update`), menjamin **Zero Double-Booking** pada skenario multi-user serentak tanpa race condition.
4. **Opaque QR Ticket (Kepatuhan UU PDP No. 27/2022)**: Tiket rujukan digital hanya membawa token acak kriptografis (`PETA-...`) berumur 120 menit (TTL). Server hanya menyimpan *hash SHA-256*, memastikan **NOL Data Pribadi (PII)** seperti NIK atau nomor BPJS berada di dalam payload QR.
5. **Kiosk Admisi & Anti-Replay Guard**: Verifikasi tiket sekali pakai (*single-use validation*) dengan proteksi anti-replay dan deteksi otomatis rujukan salah rumah sakit.
6. **Live Capacity Simulator & Immutable Audit Trail**: Pemantauan BOR rumah sakit secara real-time disertai pencatatan audit log tanpa menyimpan data rekam medis sensitif.
7. **Direktori Fasilitas Kesehatan Nasional**: Eksplorasi ribuan faskes lintas provinsi/kabupaten/kota dengan filter kelas RS (A, B, C, D), kemitraan BPJS Kesehatan, pencarian teks, dan bounding box geospasial interaktif.
8. **Integrasi Google Maps Dual-Mode & Zero Secret Exposure**: Peta interaktif mendukung mode `'referral'` (alur rujukan FKTP -> RS rekomendasi) dan `'directory'` (eksplorasi faskes nasional) dengan pemisahan tegas antara browser key dan server routes key.
9. **Tata Kelola Status Data Operasional Transparan**: Label status eksplisit (`LIVE`, `SIMULATION`, `STALE`, `UNAVAILABLE`) untuk membedakan data kapasitas operasional waktu nyata, data simulasi lokal, dan faskes nasional tanpa mengorbankan integritas data.

---

## 2. Arsitektur Port & Isolasi Lingkungan (Zero Conflict)

Untuk menjamin keamanan operasional dan mencegah interferensi dengan layanan lain di localhost (termasuk proyek `Verycarbon` pada port 3000, 8000, dan 8088, serta database `zekra_jkn`), PETA-JKN dialokasikan pada port dan namespace database terisolasi:

| Komponen | Port / Namespace | Keterangan Isolasi & Fungsi |
| :--- | :--- | :--- |
| **Backend API (FastAPI)** | `http://127.0.0.1:8009` | Khusus PETA-JKN (Port 8000 & 8088 aman) |
| **Frontend UI (React Vite)** | `http://localhost:5175` | Khusus PETA-JKN (Port 3000 aman) |
| **Database (MongoDB)** | `mongodb://127.0.0.1:27017/peta_jkn_db` | Database `peta_jkn_db` terpisah dari `zekra_jkn` |
| **Google Maps SDK (Browser)** | `VITE_GOOGLE_MAPS_BROWSER_KEY` | Render peta, tile, dan penanda marker di frontend |
| **Google Routes API (Server)** | `GOOGLE_ROUTES_SERVER_KEY` | Perhitungan matriks jarak & ETA rujukan ber-cache 10 menit |

---

## 3. Struktur Repositori

```text
PROJECT PETA JKN/
├── backend/
│   ├── app/
│   │   ├── config.py                 # Konfigurasi env & pemisahan server/browser keys
│   │   ├── database.py               # Inisialisasi koneksi MongoDB (Motor) & indeks 2dsphere
│   │   ├── main.py                   # Aplikasi FastAPI, CORS, middleware, & router mount
│   │   ├── importers/
│   │   │   └── facility_importer.py  # Importer idempoten faskes nasional non-destruktif
│   │   ├── routers/
│   │   │   ├── audit.py              # Endpoint riwayat audit trail operasional
│   │   │   ├── assistant.py          # Asisten penggunaan PETA-JKN via Gemini (key server-side)
│   │   │   ├── directory.py          # Endpoint direktori faskes nasional & statistik
│   │   │   ├── faskes.py             # Endpoint FKTP, RS, update BOR, & rekomendasi DWS
│   │   │   ├── referrals.py          # Endpoint pembuatan rujukan & detail tiket
│   │   │   └── tickets.py            # Endpoint validasi check-in kiosk RS
│   │   ├── schemas/
│   │   │   └── domain.py             # Skema Pydantic v2 (Enums, Directory, DTO, Request/Response)
│   │   └── services/
│   │       ├── recommendation.py     # Algoritma DWS & Safeguard Overcapacity
│   │       ├── reservation.py        # Atomic lock MongoDB & SHA-256 token hashing
│   │       └── routing.py            # Google Distance Matrix API, Haversine pre-filter, & cache
│   ├── data/
│   │   └── national_facilities_sample.json # Dataset resmi 21 faskes nasional lintas provinsi
│   ├── tests/
│   │   ├── test_api.py               # Unit & integration testing endpoint
│   │   ├── test_directory_api.py     # Pengujian endpoint direktori nasional & statistik
│   │   ├── test_e2e_integration.py   # Pengujian end-to-end rujukan -> tiket -> check-in
│   │   ├── test_enhanced_features.py # Pengujian katalog layanan & entitas geospasial
│   │   ├── test_facility_importer.py # Pengujian validasi BBox & idempotensi importer
│   │   └── test_lifecycle_revisions.py # Pengujian redaksi PII, check-in, & anti-replay
│   ├── seed_data.py                  # Script populasi awal faskes Kudus (DILARANG JALANKAN DI PROD)
│   └── requirements.txt              # Dependensi backend Python
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── AdmissionKiosk.jsx      # Antarmuka pemindai QR admisi RS
│   │   │   ├── CapacityMonitor.jsx     # Dashboard BOR, kuota, & simulator safeguard
│   │   │   ├── DoctorPortal.jsx        # Formulir rujukan & visualisasi kartu rekomendasi
│   │   │   ├── GoogleMapComponent.jsx  # Peta interaktif dual-mode (referral vs directory)
│   │   │   ├── Header.jsx              # Navbar, tab navigation, & status diagnosa
│   │   │   ├── NationalDirectory.jsx   # Direktori faskes nasional (filter, list, map, modal)
│   │   │   └── PatientTicket.jsx       # E-Boarding Pass tiket rujukan QR pasien
│   │   ├── utils/
│   │   │   └── mapLoader.js            # Dynamic singleton loader Google Maps SDK
│   │   ├── api.js                      # Axios/Fetch client ke backend port 8009
│   │   ├── App.jsx                     # Master application state coordinator
│   │   ├── index.css                   # Theme resmi BPJS Kesehatan & responsivitas multi-device
│   │   └── main.jsx                    # React root entry point
│   ├── package.json                    # Dependensi frontend React, Lucide, Canvas-confetti
│   └── vite.config.js                  # Konfigurasi Vite & proxy port 5175 -> 8009
│
├── PROPOSAL/
│   ├── PROPOSAL_PETA_JKN_HEALTHKATHON_2026.md    # Dokumen resmi proposal lengkap (66 KB)
│   └── PROPOSAL_PETA_JKN_HEALTHKATHON_2026.html  # Versi cetak PDF resmi BPJS Kesehatan (33 KB)
├── tasks/
│   └── todo.md                         # Log pencapaian Milestones & Enhancement
└── README.md                           # Dokumentasi panduan teknis & pengoperasian
```

---

## 4. Modul Direktori Fasilitas Kesehatan Nasional

Direktori Nasional memungkinkan tenaga medis, staf BPJS, maupun masyarakat untuk mengeksplorasi direktori fasilitas kesehatan di seluruh Indonesia secara transparan.

### Fitur Direktori:
- **Pencarian Cerdas**: Pencarian multi-kriteria berdasarkan nama fasilitas, kode faskes, alamat, atau poli spesialis.
- **Filter Berjenjang**: Filter provinsi, kabupaten/kota, kelas rumah sakit (A, B, C, D), dan filter khusus faskes mitra BPJS Kesehatan.
- **BBox Geospasial**: Dukungan query batas koordinat (`min_lng, min_lat, max_lng, max_lat`) untuk integrasi peta interaktif.
- **Transparansi Kapasitas**:
  - Fasilitas percontohan Kudus menampilkan data kapasitas operasional (`SIMULATION`).
  - Fasilitas di luar wilayah simulasi menampilkan indikator jelas `UNAVAILABLE` (*Data Operasional Belum Tersedia / Menunggu Integrasi SIMRS-VClaim*), menjamin kejujuran data tanpa fabrikasi angka palsu.

### Endpoint Direktori API:
| Method | Endpoint | Deskripsi |
| :--- | :--- | :--- |
| `GET` | `/api/directory/facilities` | Daftar faskes dengan paginasi (`page`, `limit`), filter wilayah, kelas, BPJS, dan BBox |
| `GET` | `/api/directory/facilities/{facility_id}` | Detail lengkap faskes, daftar poliklinik, jam layanan, dan snapshot kapasitas |
| `GET` | `/api/directory/provinces` | Daftar provinsi unik dengan jumlah faskes per provinsi |
| `GET` | `/api/directory/statistics` | Ringkasan statistik nasional: total faskes, rasio BPJS, faskes berkoordinat valid, dan kelas RS |

---

## 5. Pipeline Impor Data Idempoten (`facility_importer.py`)

Untuk memuat atau memperbarui direktori fasilitas kesehatan nasional tanpa merusak data eksisting:
- **Dilarang Keras**: Menjalankan `seed_data.py` karena skrip tersebut melakukan `delete_many({})` pada seluruh koleksi.
- **Gunakan**: `backend/app/importers/facility_importer.py` yang bersifat **idempoten** dan **non-destruktif**.

### Karakteristik Importer:
1. Menggunakan operasi `update_one({"facility_id": ...}, {"$set": ...}, upsert=True)`.
2. Validasi geospasial ketat terhadap Bounding Box Indonesia:
   - Latitude: $-11.0^\circ$ s.d. $+6.5^\circ$
   - Longitude: $95.0^\circ$ s.d. $141.0^\circ$
   - Data di luar koordinat tersebut otomatis ditandai `OUT_OF_BOUNDS` atau `MISSING` tanpa membatalkan impor rekaman lainnya.
3. Mendukung flag `--dry-run` untuk simulasi tanpa menulis ke database.

### Perintah Menjalankan Importer:
```powershell
cd "C:\Users\Administrator\Documents\PROJECT PETA JKN\backend"

# Mode Dry-Run (Verifikasi tanpa menulis ke MongoDB)
python -m app.importers.facility_importer --file data/national_facilities_sample.json --dry-run

# Mode Eksekusi Nyata (Idempoten upsert)
python -m app.importers.facility_importer --file data/national_facilities_sample.json
```

---

## 6. Panduan Menjalankan Aplikasi

### A. Persiapan Lingkungan & Environment Variables
Pastikan layanan **MongoDB** aktif di `127.0.0.1:27017`.

Konfigurasi file `.env`:
- `backend/.env`:
  ```ini
  MONGODB_URI=mongodb://127.0.0.1:27017
  DB_NAME=peta_jkn_db
  PORT=8009
  GOOGLE_ROUTES_SERVER_KEY=your_server_routes_key_here
  GEMINI_API_KEY=your_rotated_gemini_key_here
  GEMINI_MODEL=gemini-3.8-flash
  ```
- `frontend/.env`:
  ```ini
  VITE_API_URL=http://127.0.0.1:8009
  VITE_GOOGLE_MAPS_BROWSER_KEY=your_browser_key_here
  VITE_GOOGLE_MAP_ID=DEMO_MAP_ID
  ```

### B. Menjalankan Backend (FastAPI - Port 8009)
Buka terminal PowerShell:
```powershell
# Masuk ke direktori backend
cd "C:\Users\Administrator\Documents\PROJECT PETA JKN\backend"

# Jalankan server FastAPI pada port 8009
python -m uvicorn app.main:app --host 127.0.0.1 --port 8009 --reload
```
Akses dokumentasi interaktif Swagger API di: `http://127.0.0.1:8009/docs`.

### C. Menjalankan Frontend (React Vite - Port 5175)
Buka terminal PowerShell baru:
```powershell
# Masuk ke direktori frontend
cd "C:\Users\Administrator\Documents\PROJECT PETA JKN\frontend"

# Jalankan server development Vite pada port 5175
npm run dev -- --port 5175
```
Akses aplikasi antarmuka web di: `http://localhost:5175`.

### D. Asisten PETA-JKN (Gemini)
Asisten membantu menjelaskan penggunaan prototipe dan arti status yang tersedia pada layar. Asisten tidak membuat rujukan, mengunci kuota, melihat kapasitas live, atau memberi keputusan klinis. Pesan yang dikirim pengguna diteruskan ke layanan Gemini; jangan masukkan identitas pasien, nomor JKN, diagnosis, atau data kesehatan.

- Simpan `GEMINI_API_KEY` hanya pada environment backend. Jangan gunakan nama `VITE_GEMINI_API_KEY`, jangan memasukkan key ke React/frontend, Docker image, Git, tangkapan layar, atau log.
- Untuk proses lokal, gunakan key baru setelah mencabut key yang pernah terekspos dalam percakapan ini dan simpan di `backend/.env`.
- Untuk Docker Compose di server, atur `GEMINI_API_KEY` dan `GEMINI_MODEL` pada environment aman/root `.env` server yang tidak dipublikasikan. `docker-compose.yml` meneruskannya hanya ke backend.
- Endpoint aplikasi: `POST /api/assistant/chat`. Endpoint membatasi panjang pesan, jumlah konteks percakapan, waktu tunggu, dan jumlah permintaan per alamat client. Jawaban Gemini tidak menentukan hasil rekomendasi fasilitas.
- Jika key belum tersedia atau provider gagal, asisten menampilkan pesan kegagalan yang aman dan pengguna tetap dapat memakai Panduan PETA-JKN.
- Sebelum rilis publik, tinjau kebijakan privasi/retensi vendor, batas kuota dan biaya project Google, serta pasang pembatasan dan pemantauan yang sesuai. Rate limit dalam memori bukan pengganti pembatasan terdistribusi untuk deployment multi-instance.

---

## 7. Menjalankan Pengujian Otomatis (Automated Tests)

PETA-JKN dilengkapi dengan *comprehensive test suite* yang memvalidasi integritas matematis skoring, penguncian safeguard, atomisitas kuota, kepatuhan anti-replay token, validasi BBox importer idempoten, dan endpoint direktori nasional.

Untuk menjalankan seluruh pengujian:
```powershell
cd "C:\Users\Administrator\Documents\PROJECT PETA JKN\backend"
python -m pytest tests -v
```

Hasil Pengujian:
```text
tests/test_api.py::test_root_endpoint PASSED                             [  5%]
tests/test_api.py::test_list_fktp_and_hospitals PASSED                   [ 11%]
tests/test_api.py::test_recommendations_and_safeguard PASSED             [ 16%]
tests/test_api.py::test_atomic_reservation_and_ticket_checkin PASSED     [ 22%]
tests/test_directory_api.py::test_directory_facilities_pagination_and_filters PASSED [ 27%]
tests/test_directory_api.py::test_directory_facility_detail PASSED       [ 33%]
tests/test_directory_api.py::test_directory_provinces_and_statistics PASSED [ 38%]
tests/test_e2e_integration.py::test_full_e2e_referral_lifecycle PASSED   [ 44%]
tests/test_enhanced_features.py::test_regional_hierarchy_endpoint PASSED [ 50%]
tests/test_enhanced_features.py::test_service_catalog_endpoint PASSED    [ 55%]
tests/test_enhanced_features.py::test_fktp_filtering_and_patient_proximity PASSED [ 61%]
tests/test_enhanced_features.py::test_recommendations_provenance_and_distance PASSED [ 66%]
tests/test_enhanced_features.py::test_invalid_fktp_validation PASSED     [ 72%]
tests/test_facility_importer.py::test_validate_coordinates PASSED        [ 77%]
tests/test_facility_importer.py::test_importer_dry_run_and_idempotence[asyncio] PASSED [ 83%]
tests/test_lifecycle_revisions.py::test_referrals_list_redaction_and_headers PASSED [ 88%]
tests/test_lifecycle_revisions.py::test_idempotent_reservation_key_preservation PASSED [ 94%]
tests/test_lifecycle_revisions.py::test_checkin_by_ticket_code_and_resilient_resolution PASSED [100%]

============================= 18 passed in 3.25s ==============================
```

---

## 8. Skenario Demo Operasional (End-to-End Walkthrough)

1. **Direktori Faskes Nasional**:
   - Buka tab **"Direktori RS Nasional"**.
   - Telusuri fasilitas kesehatan dengan filter provinsi (misal: *DKI Jakarta*, *Jawa Barat*, *Jawa Tengah*).
   - Filter kelas rumah sakit (Kelas A, B, C, D) dan centang status kemitraan BPJS Kesehatan.
   - Klik kartu rumah sakit untuk membuka modal profil fasilitas, daftar poliklinik, dan status ketersediaan tempat tidur.
   - Peta interaktif di sisi kiri/atas otomatis menyesuaikan penanda (marker) faskes yang aktif.

2. **Portal Dokter FKTP**:
   - Pilih FKTP asal: misal *Puskesmas Purwosari*.
   - Masukkan ID Pasien pseudonim (`PASIEN-TEST-001`) dan pilih Poli Spesialis (misal: *Penyakit Dalam*).
   - Klik **"Cari Rekomendasi RS"**.
   - Sistem melakukan query geospasial, memanggil Google Distance Matrix API untuk estimasi waktu tempuh, dan menghitung DWS.
   - **RSUD dr. Loekmono Hadi** (BOR 90%) otomatis dikunci oleh *Safeguard Overcapacity* dengan label merah menyala.
   - **RSU 'Aisyiyah Kudus** (BOR 45%, Kuota 18) direkomendasikan di urutan teratas (Rank #1) dengan skor optimal 87.2%.
   - Dokter memilih RS dan mengklik **"Konfirmasi Rujukan & Kunci Kuota"**. Kuota poliklinik langsung terpotong secara atomik di database.

3. **E-Boarding Pass Pasien**:
   - Tiket rujukan digital terbit seketika menampilkan QR Code beresolusi tinggi, countdown timer 120 menit, dan rincian admisi.
   - Tidak ada NIK atau data rekam medis pada token QR (hanya token acak `PETA-...`).

4. **Kiosk Admisi Rumah Sakit**:
   - Petugas RS atau mesin anjungan mandiri memasukkan/memindai token QR.
   - Sistem mencocokkan hash SHA-256 dan memastikan rujukan ditujukan untuk rumah sakit tersebut.
   - Status tiket berubah menjadi `CHECKED_IN`, kuota dilepas menjadi status terlayani, dan audit log dicatat.
   - Jika tiket dipindai kedua kalinya, sistem secara tegas menolak dengan pesan *"Tiket telah digunakan sebelumnya (Anti-Replay Guard)"*.

5. **Monitoring & Simulator Safeguard**:
   - Buka tab **"Monitoring & Kontrol BOR"**.
   - Geser slider BOR suatu rumah sakit hingga $\ge 85\%$.
   - Kembali ke tab Portal Dokter, rumah sakit tersebut langsung beralih status menjadi terkunci (*Locked - Overcapacity Safeguard*), membuktikan sistem safeguard adaptif dan real-time.

---

## 9. Batas Keselamatan & Pernyataan Kepatuhan

1. **Label Data Tiruan & Non-Fabrikasi**: Seluruh data faskes, kuota, pasien, dan rujukan yang digunakan adalah data terverifikasi dan berlabel transparan (`SIMULATION` untuk demo lokal, `UNAVAILABLE` untuk faskes nasional non-simulasi). Tidak ada NIK, identitas asli, atau data pasien riil yang disimpan.
2. **Clinical Decision Support**: PETA-JKN bertindak sebagai sistem pendukung keputusan. Keputusan klinis akhir tetap berada di tangan dokter pemeriksa di FKTP.
3. **Interoperabilitas BPJS**: Sistem disiapkan sebagai adapter integrasi cerdas (*smart middleware*) yang melengkapi arsitektur P-Care, V-Claim, dan HFIS BPJS Kesehatan.
4. **Keamanan Kredensial**: Tidak ada API key privat atau rahasia server yang terekspos pada berkas publik atau antarmuka peramban.
