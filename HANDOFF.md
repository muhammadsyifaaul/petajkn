# HANDOFF & PRESERVASI KONTEKS PROYEK PETA-JKN
**Status Rilis Terkini: Release V45 (Live Production di https://petajkn.com)**  
*Terakhir Diperbarui: 12 Oktober 2026 | Lingkungan Produksi: Google Cloud Platform (GCP)*

---

## 1. Identitas & Ringkasan Inovasi

- **Nama Inovasi**: PETA-JKN (*Precision & Automated Lock Referral System*)
- **Target Kompetisi**: BPJS Kesehatan Healthkathon 2026
- **Kategori**: Efisiensi Risiko pada Fasilitas Kesehatan
- **Subkategori**: Rujukan Tidak Sesuai (*Overcapacity*, *Bounced Referral*, & *Pasien Ping-Pong*)
- **Peran Sistem**: *Decision Support Layer* / Alat Bantu Telaah Pra-Rujukan Berjenjang untuk FKTP (Puskesmas/Klinik).
- **Prinsip Utama**:
  - Memberikan rekomendasi berjenjang yang transparan berbasis *Dynamic Weight Scoring* (DWS).
  - Melindungi hak klinis dokter (DPJP) tanpa mutasi data sepihak ke sistem faskes/SIMRS.
  - Membedakan secara jujur antara data *Live*, *Simulasi*, *Stale*, dan *Unavailable*.
  - Menjaga privasi data pasien (Nol PII pada QR code, kepatuhan UU PDP No. 27/2022).

---

## 2. Status Lingkungan & Peladen Produksi

| Parameter | Lingkungan Produksi | Lingkungan Lokal (Dev) |
|---|---|---|
| **Domain / URL** | `https://petajkn.com` | `http://localhost:5175` |
| **Backend API** | `https://petajkn.com/api` (Container `peta_jkn_backend`) | `http://127.0.0.1:8009` |
| **Basis Data** | MongoDB 7.0 (`peta_jkn_mongo` container di GCP) | `mongodb://127.0.0.1:27017/peta_jkn_db` |
| **Host IP (GCP)** | `34.31.106.19` (Region: `asia-southeast1`) | Localhost Windows |
| **Kredensial SSH** | `ssh -i ssh/peta_jkn_agent solusiagrinusantara@34.31.106.19` | - |
| **Direktori Server** | `/home/solusiagrinusantara/peta-jkn` | `C:\Users\Administrator\Documents\PROJECT PETA JKN` |
| **Uptime Database** | **3+ Hari Aktif Kontinu (Zero Downtime / Zero Reset)** | Dev database |
| **Koleksi Database** | `referrals`: 54, `tickets`: 54, `audit_logs`: 120, `fktps`: 3, `hospitals`: 4 | Test database |

> [!CAUTION]
> **ATURAN MUTLAK DATABASE (ZERO DATA LOSS):**  
> Kontainer `peta_jkn_mongo` TIDAK BOLEH di-restart, di-drop, atau di-recreate. Saat melakukan deployment, HANYA targetkan service backend dan frontend dengan perintah:  
> `docker compose up -d --no-deps --build backend frontend`

---

## 3. Rincian Rilis Terkini (Release V45)

Release V45 berfokus pada penyempurnaan **Geometri Poliline Jalan Riil dan Visualisasi Kemacetan Multi-Segmen**:

1. **Google Routes API v2 `TRAFFIC_ON_POLYLINE`:**
   - Parameter `extraComputations: ["TRAFFIC_ON_POLYLINE"]` pada panggilan backend.
   - Field mask `routes.polyline.encodedPolyline` dan `routes.legs.travelAdvisory.speedReadingIntervals`.
   - Domain model `ScoreBreakdown` membawa `encoded_polyline`, `speed_reading_intervals`, `traffic_segment_summary`, dan `traffic_condition`.

2. **Dekoder & Slicer Poliline (`frontend/src/utils/polyline.js`):**
   - Mendekode poliline 5-desimal standar Google Maps menjadi koordinat `{lat, lng}`.
   - Memotong segmen poliline kontinu tanpa celah berbasis interval kecepatan:
     - 🔵 **NORMAL (Lancar):** Biru tenang `#2563EB` (strokeWeight: 5, strokeOpacity: 0.9).
     - 🟡 **SLOW (Ramai):** Amber/kuning `#D97706` (strokeWeight: 6, strokeOpacity: 0.95).
     - 🔴 **TRAFFIC_JAM (Padat/Macet):** Merah `#DC2626` (strokeWeight: 6, strokeOpacity: 0.95).
     - ⚪ **UNKNOWN / Heuristik:** Abu-abu slate `#64748B` (strokeWeight: 4, strokeOpacity: 0.8).

3. **Visualisasi Peta & Fallback Heuristik Aksesibel:**
   - **Anti-Red Bias:** Rute darurat tidak lagi diwarnai merah secara seragam hanya karena statusnya gawat darurat.
   - **Garis Putus-Putus Abu-Abu:** Jika provider peta tidak mengembalikan geometri jalan (fallback heuristik garis lurus), garis digambar berupa garis putus-putus abu-abu slate `#64748B` (`strokeOpacity: 0.8`, `strokeWeight: 3`), bukan garis merah solid.

4. **Eliminasi Total Indikator Palsu "Lancar":**
   - Pada rute heuristik atau tak tersedia data lalu lintas, InfoWindow peta dan kartu faskes menampilkan: *"Trafik Belum Tersedia (Estimasi Jarak Lurus)"* dengan latar abu-abu netral, bukan badge hijau "Lancar".

5. **Legenda Responsif Mobile:**
   - Overlay legenda peta Google Maps mendukung scroll adaptif (`max-height: 90px; overflow-y: auto;`) pada layar ponsel (<=768px).

---

## 4. Struktur Repositori & File Kunci

```text
PROJECT PETA JKN/
├── backend/
│   ├── app/
│   │   ├── config.py                 # Konfigurasi env & pemisahan server/browser keys
│   │   ├── database.py               # Inisialisasi koneksi MongoDB (Motor) & indeks 2dsphere
│   │   ├── main.py                   # Aplikasi FastAPI, CORS, middleware, & router mount
│   │   ├── schemas/
│   │   │   └── domain.py             # Model Pydantic (ScoreBreakdown, Hospital, Referral, dll.)
│   │   ├── routers/
│   │   │   ├── faskes.py             # Router pencarian rekomendasi & direktori nasional
│   │   │   ├── referrals.py          # Router pembuatan rujukan & penerbitan tiket
│   │   │   ├── kiosk.py              # Router kiosk admisi RS & validasi tiket
│   │   │   ├── siranap.py            # Adaptor ketersediaan tempat tidur SIRANAP dual-mode
│   │   │   └── assistant.py          # Chatbot asisten AI hibrida (Gemini + Local KB)
│   │   └── services/
│   │       ├── recommendation.py     # Algoritma DWS & safeguard capacity lock
│   │       └── routing.py            # Google Routes API v2, polyline traffic, & caching
│   └── tests/
│       ├── test_api.py               # Test suite endpoint umum (56 tests)
│       ├── test_routing_and_pin.py   # Test suite routing, ambulans, polyline (9 tests)
│       └── test_siranap.py           # Test suite integrasi SIRANAP (5 tests)
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── DoctorPortal.jsx      # Portal telaah rujukan FKTP (Fitur Utama)
│   │   │   ├── GoogleMapComponent.jsx # Kanvas peta interaktif, polyline multi-segmen
│   │   │   ├── CommandBar.jsx        # Clinical Command Bar (Ctrl+K)
│   │   │   ├── PatientTicket.jsx     # Modul Tiket Pasien Digital & QR Token
│   │   │   ├── AdmissionKiosk.jsx    # Kiosk Admisi RS & Anti-Replay Validator
│   │   │   ├── CapacityMonitor.jsx   # Monitoring BOR & Kapasitas RS Real-Time
│   │   │   ├── NationalDirectory.jsx # Direktori Nasional Fasilitas Kesehatan
│   │   │   ├── GuidedTour.jsx        # Tur Interaktif 14 Langkah Terpadu
│   │   │   └── InfoButton.jsx        # Tombol Informasi Aksesibel (3-Tier Hierarchy)
│   │   └── utils/
│   │       └── polyline.js           # Decoder poliline & segment slicer warna kemacetan
│   ├── index.html                    # Entry point HTML frontend
│   └── vite.config.js                # Konfigurasi build Vite
├── scripts/
│   ├── check_frontend_identifiers.py # Validator sintaks JSX / referensi identifier
│   ├── package_v45.py                # Builder & bundler frontend/backend V45
│   ├── deploy_v45_remote.py          # Script deploy remote SSH/SCP ke 34.31.106.19
│   └── verify_production_v45.py      # Verifikator otomatis smoke test produksi live
├── ssh/
│   └── peta_jkn_agent                # Private key SSH akses deployment GCP
├── CHANGELOG_FIXES.md                # Riwayat lengkap perbaikan sistem (Fix #1 s/d #20)
└── HANDOFF.md                        # Dokumen ini (Preservasi Konteks)
```

---

## 5. Prosedur Operasional & Deployment Standar

Untuk melakukan perubahan kode di masa mendatang, ikuti alur standar yang telah terbukti aman:

### Langkah 1: Pengujian Lokal
```powershell
# Jalankan unit test backend (wajib 60/60 passing)
pytest backend/tests/

# Validasi identifier frontend
python scripts/check_frontend_identifiers.py

# Kompilasi frontend lokal
cd frontend
npm run build
cd ..
```

### Langkah 2: Packaging & Deploy ke GCP
```powershell
# Paketkan aset backend dan frontend
python scripts/package_v45.py

# Jalankan deployment remote ke 34.31.106.19
python scripts/deploy_v45_remote.py
```

### Langkah 3: Verifikasi Produksi Live
```powershell
# Jalankan verifikasi otomatis terhadap https://petajkn.com
python scripts/verify_production_v45.py
```

---

## 6. Riwayat Rilis Utama Terakhir

- **Release V45 (11 Okt 2026):** Visualisasi poliline jalan riil & segmentasi warna kemacetan (`TRAFFIC_ON_POLYLINE`), fallback garis putus-putus abu-abu slate, eliminasi false "Lancar".
- **Release V44 (11 Okt 2026):** Estimasi rute berbasis lalu lintas untuk rujukan ambulans darurat (`GAWAT_DARURAT`), koordinat GPS lapangan (`LOKASI_AMBULANS`), resolusi layout mobile map 320px–430px.
- **Release V43 (11 Okt 2026):** Badge kepastian kecocokan layanan (`✓ Layanan Sesuai` vs `Belum Terverifikasi`) dan chip penjelas faktor ranking sekilas.
- **Release V42 (11 Okt 2026):** Perbaikan sinkronisasi dan stabilitas Clinical Command Bar (`Ctrl+K`).
- **Release V41 (11 Okt 2026):** Pembersihan informasi teknis internal (`Stack: FastAPI`, Port, status `READ-ONLY`).
- **Release V40 (11 Okt 2026):** Health check menyeluruh, eliminasi inkonsistensi data antar modul.

---

## 7. Catatan Penting untuk Sesi Berikutnya

1. **Integritas Database**: Jika menambah model atau skema, pastikan backwards compatibility karena database produksi memuat 54 rujukan dan tiket aktif yang digunakan untuk demonstrasi juri.
2. **Kepatuhan Privasi (UU PDP No. 27/2022)**: Jangan pernah memasukkan nama asli, NIK, atau nomor BPJS ke dalam QR code atau URL parameter. Selalu gunakan token kriptografis ber-TTL.
3. **Posisikan Sebagai Decision Support**: Hindari klaim bahwa sistem melakukan mutasi sepihak pada sistem RS atau menjamin ketersediaan kamar 100%. PETA-JKN adalah pendukung telaah klinis cerdas bagi faskes perujuk.
