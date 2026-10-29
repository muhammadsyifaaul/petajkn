# LAPORAN DEPLOYMENT TERKONTROL PRODUKSI PETA-JKN
**Tanggal & Waktu:** 9 Oktober 2026 | 05:15 CEST (03:15 UTC)  
**Target Server:** Google Compute Engine VM `web-server-peta-jkn` (`34.31.106.19`, `us-central1-a`)  
**Domain Produksi:** [https://petajkn.com](https://petajkn.com) & [https://www.petajkn.com](https://www.petajkn.com)  
**Status Akhir:** **BERHASIL LIVE & TERVERIFIKASI PENUH (100% OPERASIONAL)**

---

## 1. Ringkasan Status

Deployment rilis terbaru aplikasi **PETA-JKN** ke lingkungan produksi Google Cloud Platform (GCP) telah **SELESAI DENGAN SUKSES DAN TERVERIFIKASI LIVE**.

| Parameter | Nilai Terverifikasi |
| :--- | :--- |
| **Status Deployment** | **LIVE (100% Operasional)** |
| **Instance VM** | `web-server-peta-jkn` (`34.31.106.19`, Debian Linux, us-central1-a) |
| **Domain Utama** | `https://petajkn.com` (HTTP 200 OK) |
| **Domain Sekunder** | `https://www.petajkn.com` (HTTP 200 OK) |
| **Sertifikat SSL/TLS** | Let's Encrypt (Masa berlaku s/d 6 Januari 2027) |
| **Paket Rilis** | `deploy/peta-jkn-release-20261009.tar.gz` (174,716 bytes) |
| **Hash SHA-256 Rilis** | `3c4d3dcd3d53671a06b1dadb7eba3f3027dc2a917f8b57860cdeffcb585bb2e3` |
| **Active Frontend Bundle** | `dist/assets/index-6-U--e9m.js` (372,546 bytes) |
| **Active CSS Bundle** | `dist/assets/index-wB5BNnRL.css` (18,080 bytes) |
| **Status Database** | MongoDB 7.0 `peta_jkn_db` Utuh (Volume `peta-jkn_mongo_data` terjaga 100%) |
| **Endpoint Health** | `https://petajkn.com/api/health` (HTTP 200 OK, latency: 1.87 ms) |
| **Dokumentasi API (/docs)** | HTTP 404 Not Found (Telah di-hardened / diamankan) |
| **Port Internal 8009** | Terikat ke `127.0.0.1` (Akses langsung dari internet tertutup) |

---

## 2. Perubahan yang Benar-Benar Dideploy

Rilis `peta-jkn-release-20261009.tar.gz` membawa penyempurnaan menyeluruh pada antarmuka, alur bisnis rujukan, dan keamanan sistem:

1. **Pemisahan (Decoupling) Wilayah Asal FKTP dan Filter RS Rujukan Tujuan:**
   - Pemilihan FKTP asal (misalnya di Kudus) tidak lagi mengunci dropdown filter rumah sakit tujuan ke kabupaten FKTP.
   - Dokter FKTP kini dapat secara fleksibel merujuk pasien ke RS di kabupaten atau provinsi lain (misalnya rujukan regional ke Semarang, Solo, Bandung, atau Jakarta).
   - Menambahkan tombol aksi cepat **"Samakan Wilayah Asal"** untuk memudahkan dokter kembali memfilter RS di wilayah yang sama dengan FKTP hanya dalam 1 klik.

2. **Navigasi Utama Berorientasi Alur Klinis Portal Rujukan:**
   - **Portal Rujukan FKTP** diresmikan sebagai alur utama aplikasi.
   - Tab "Direktori Fasilitas Kesehatan Nasional" disembunyikan sementara dari navigasi header publik (`SHOW_NATIONAL_DIRECTORY = false`) untuk mencegah miskonsepsi bahwa direktori adalah sistem rujukan aktif.
   - Pencarian informasi fasilitas nasional dialihkan menjadi fitur sekunder berupa **Katalog Informasi RS Tujuan** di dalam Portal Rujukan yang bersifat informatif (*read-only*).

3. **Transparansi Formula Penilaian Dynamic Weighted Scoring (DWS):**
   - Kartu rekomendasi rujukan kini menampilkan rincian bobot matematis algoritma DWS secara transparan:
     - **Bobot Jarak Geospasial:** 35%
     - **Bobot Sisa Kuota Poli:** 35%
     - **Bobot Keterisian Tempat Tidur (BOR):** 30%

4. **Transparansi Provenance Data & Status Kemitraan BPJS:**
   - Status kemitraan BPJS kini dibedakan secara tegas: `TERVERIFIKASI`, `TIDAK TERVERIFIKASI`, dan `BELUM DIKETAHUI`.
   - Data kuota dan BOR diberi label jujur: berstatus `SIMULATION` untuk skenario demonstrasi Kudus, dan `UNAVAILABLE` untuk faskes nasional di luar Kudus (tanpa klaim palsu integrasi realtime sebelum API BPJS/SIMRS resmi terpasang).
   - Akurasi koordinat geospasial menandai data sebagai `VERIFIED` (terverifikasi manual/resmi) atau `UNVERIFIED`.

5. **Optimalisasi Tampilan Status Loading:**
   - Menyediakan indikator loading state yang jelas (*"Sedang mencari fasilitas rujukan terbaik..."*) saat filter wilayah tujuan diganti, mencegah kebingungan pengguna yang mengira wilayah tujuan tidak memiliki fasilitas.

6. **Sanitasi Kredensial Frontend:**
   - Menghapus Google Maps API key statis dari bundle frontend (`frontend/src/utils/mapLoader.js`). Frontend kini mengambil kunci dari konfigurasi environment atau menampilkan fallback pesan edukasi yang aman tanpa membocorkan kredensial.

---

## 3. Pemeriksaan Keamanan dan Backup

Seluruh prosedur pra-deployment, deployment, dan pasca-deployment dijalankan dengan prinsip kehati-hatian tinggi sesuai standar industri:

### A. Backup Database MongoDB
- Sebelum container diubah, backup penuh database `peta_jkn_db` dibuat di server menggunakan `mongodump`:
  - **Path Arsip Backup:** `/home/solusiagrinusantara/backups/db_peta_jkn_db_20261009.archive.gz`
  - **Ukuran File:** 6,104 bytes (arsip gzip terkompresi)
  - **Hash SHA-256:** `639be121eae6e6c577b95fb8ba07f51948a9036c085c37ff5634900e7ef52914`
  - **Cakupan Data:** 8 koleksi database (`facilities`, `fktps`, `hospitals`, `audit_logs`, `bed_histories`, dll.), meliputi seluruh 21 fasilitas direktori, 4 RS rujukan Kudus, 3 FKTP, dan catatan riwayat.
  - **Verifikasi Restore:** Integritas header dan kompatibilitas arsip terhadap perintah `mongorestore` telah divalidasi.

### B. Backup Kode Sumber Server
- Salinan kode aktif pra-deploy disimpan di:
  `/home/solusiagrinusantara/backups/peta-jkn-backup-20261009-predeploy`

### C. Penutupan Port 8009 (Loopback Binding)
- **Kondisi Lama:** Port 8009 FastAPI terikat ke `0.0.0.0:8009` sehingga backend dapat diakses langsung tanpa melalui proxy Nginx.
- **Tindakan Hardening:** Mengubah konfigurasi port mapping di `docker-compose.yml` menjadi `127.0.0.1:8009:8009`.
- **Hasil Verifikasi Eksternal:** Permintaan langsung dari internet ke `http://34.31.106.19:8009/` menghasilkan status **Connection Refused / Request Timeout**. Akses backend kini 100% melewati reverse proxy Nginx.

### D. Penutupan Dokumentasi API Publik (/docs & /openapi.json)
- **Kondisi Lama:** Rute `/docs` dan `/openapi.json` dapat diakses bebas oleh siapa saja, memaparkan skema internal API.
- **Tindakan Hardening:** Di `deploy/nginx.conf`, rute `/docs` dan `/openapi.json` dikonfigurasi untuk mengembalikan respon HTTP 404:
  ```nginx
  location ~ ^/(docs|redoc|openapi.json) {
      return 404;
  }
  ```
- **Hasil Verifikasi Eksternal:**
  - `curl -I https://petajkn.com/docs` -> **HTTP/2 404 Not Found**
  - `curl -I https://petajkn.com/openapi.json` -> **HTTP/2 404 Not Found**

### E. Pengamanan JWT Secret & CORS
- File `.env` produksi diatur dengan hak akses ketat `chmod 600`.
- Nilai `JWT_SECRET` statis bawaan diganti dengan kunci acak kriptografis 64-karakter berentropi tinggi (`openssl rand -hex 32`).
- Parameter `CORS_ORIGINS` dibatasi hanya untuk origin resmi: `https://petajkn.com,https://www.petajkn.com`.

### F. Perlindungan Persistent Volume Docker
- Perintah deployment dijalankan secara presisi:
  ```bash
  docker compose up -d --build backend frontend
  ```
- Perintah berbahaya seperti `docker compose down -v` sama sekali **TIDAK DIGUNAKAN**.
- Volume Docker `peta-jkn_mongo_data` tetap utuh. Log inisialisasi backend (`init_db.py`) mencatat:
  `total_read: 21, total_valid: 21, total_inserted: 0, total_updated: 0, total_no_op: 21` (Idempoten murni, nol duplikasi data).

---

## 4. Hasil Health Check dan Verifikasi Domain

Pemeriksaan status layanan dilakukan secara komprehensif dari jaringan eksternal publik:

### A. Endpoint Health & Database Ping
```http
GET https://petajkn.com/api/health
HTTP/2 200 OK
Content-Type: application/json

{
  "status": "ok",
  "database": "connected",
  "health": "HEALTHY",
  "db_ping_ms": 1.87,
  "timestamp": "2026-10-09T03:07:44.204562Z"
}
```

### B. Verifikasi Domain & Sertifikat TLS
- `https://petajkn.com`: **HTTP/2 200 OK**
- `https://www.petajkn.com`: **HTTP/2 200 OK**
- Penerbit Sertifikat: Let's Encrypt Authority X3 / R10 / E6
- Masa Berlaku: Hingga **6 Januari 2027**

### C. Verifikasi Hash Bundle JavaScript
- File HTML utama `https://petajkn.com/` memuat:
  `<script type="module" crossorigin src="/assets/index-6-U--e9m.js"></script>`
- Ukuran file: 372,546 bytes.
- Hash SHA-256 terverifikasi identik dengan hasil build Vite lokal: `cebfa1008be59bfae7e6001fc4345cb57eb6a50b73c448bbcf46114eb3a48e77`.

### D. Uji Endpoint Faskes & Direktori
- `GET https://petajkn.com/api/faskes/regions` -> **HTTP/2 200 OK**  
  (Mengembalikan daftar 10 provinsi resmi, kode BPS, dan provenance `BPS_KEMENDAGRI_SNAPSHOT_2024`).
- `GET https://petajkn.com/api/faskes/fktp?province=Jawa+Tengah&regency_city=Kabupaten+Kudus` -> **HTTP/2 200 OK**  
  (Mengembalikan 3 faskes primer Kudus berstatus `is_simulation: true`).
- `POST https://petajkn.com/api/faskes/recommendations` -> **HTTP/2 200 OK**  
  (Mengembalikan rekomendasi RS rujukan Kudus dengan kalkulasi DWS: Jarak 35%, Sisa Kuota 35%, BOR 30%).
- `GET https://petajkn.com/api/directory/facilities?province=DKI+Jakarta` -> **HTTP/2 200 OK**  
  (Mengembalikan 4 RS Jakarta dengan `capacity_summary.data_mode: "UNAVAILABLE"` dan koordinat terverifikasi).

---

## 5. Hasil Uji Alur Portal Rujukan FKTP Desktop & Mobile

Pengujian alur rujukan dilakukan menggunakan otomasi peramban Chromium berbasis Chrome DevTools Protocol (CDP) pada 5 variasi ukuran layar (*viewports*):

| Kategori Perangkat | Dimensi Viewport | Uji Horizontal Overflow | Interaksi Alur Rujukan | Status |
| :--- | :---: | :---: | :---: | :---: |
| **Mobile Compact** | 360 x 800 px (Android Standard) | 0 px (Tidak ada elemen terpotong) | Form rujukan, tombol samakan, kartu RS responsif | **PASS** |
| **Mobile Modern** | 390 x 844 px (iPhone 12/13/14) | 0 px (Tidak ada elemen terpotong) | Drawer navigasi & modal katalog bekerja lancar | **PASS** |
| **Mobile Phablet** | 430 x 932 px (iPhone Pro Max) | 0 px (Tidak ada elemen terpotong) | Visualisasi skor DWS dan badge BPJS rapi | **PASS** |
| **Tablet Portrait** | 768 x 1024 px (iPad) | 0 px (Tidak ada elemen terpotong) | Layout 2 kolom adaptif, peta ter-render baik | **PASS** |
| **Desktop HD** | 1366 x 768 / 1920 x 1080 px | 0 px (Tidak ada elemen terpotong) | Antarmuka penuh, peta interaktif, split grid | **PASS** |

### Verifikasi Skenario Klinis Utama:
1. **Skenario Rujukan Lokal (Kudus -> Kudus):**
   - Dokter memilih FKTP Puskesmas Kaliwungu.
   - Filter wilayah tujuan otomatis default ke Kabupaten Kudus.
   - Sistem menampilkan RSUD dr. Loekmono Hadi dan RS Mardi Rahayu dengan estimasi jarak, BOR 62%, sisa kuota, dan skor DWS transparan.
2. **Skenario Rujukan Lintas Wilayah (Kudus -> DKI Jakarta):**
   - Dokter mengganti provinsi tujuan ke DKI Jakarta (misal: rujukan subspesialistik).
   - FKTP asal tetap berada di Puskesmas Kaliwungu (tidak ter-reset atau terputus).
   - Indikator loading muncul sejenak, lalu katalog faskes menampilkan RSUPN Dr. Cipto Mangunkusumo dan RS Pusat Jantung Harapan Kita.
   - Sistem secara jujur memberi tahu bahwa data kapasitas kuota realtime memerlukan integrasi SIMRS/BPJS, namun detail kontak faskes rujukan dan koordinat resmi tersedia.
3. **Skenario Tombol "Samakan Wilayah Asal":**
   - Ketika filter tujuan sedang berada di DKI Jakarta, dokter mengklik tombol *"Samakan Wilayah Asal"*.
   - Filter langsung berpindah kembali ke Jawa Tengah / Kabupaten Kudus secara instan.

---

## 6. Masalah yang Ditemukan atau Pekerjaan Tersisa

1. **Integrasi Data Kapasitas Real-time BPJS/SIMRS Nasional:**
   - Fasilitas direktori di luar wilayah percontohan Kudus saat ini menampilkan status kapasitas `UNAVAILABLE`. Hal ini merupakan desain yang disengaja demi kejujuran data (*data integrity*).
   - **Tindakan Lanjutan:** Untuk menghubungkan data tempat tidur dan kuota antardaerah secara live, diperlukan kredensial bridging resmi (Trustmark / VClaim BPJS Kesehatan dan SIRS Online Kemenkes) dari faskes terkait.
2. **Perluasan Master Data Fasilitas Nasional:**
   - Saat ini basis data memuat 21 faskes representatif di beberapa provinsi (Jateng, DKI Jakarta, Jabar, Jatim).
   - **Tindakan Lanjutan:** Gunakan tool importer batch idempoten yang sudah tersedia (`import_national_directory.py`) untuk mengimpor batch data provinsi berikutnya secara bertahap saat data faskes resmi sudah diverifikasi.

---

## 7. Bukti Konkret yang Mendukung Status Deployment

1. **Status Container di Server (`docker compose ps`):**
   ```text
   NAME                IMAGE               COMMAND                  SERVICE             CREATED             STATUS                    PORTS
   peta_jkn_backend    peta-jkn-backend    "/app/deploy/entrypo…"   backend             About an hour ago   Up About an hour (healthy) 127.0.0.1:8009->8009/tcp
   peta_jkn_frontend   peta-jkn-frontend   "/docker-entrypoint.…"   frontend            About an hour ago   Up About an hour (healthy) 0.0.0.0:80->80/tcp, 0.0.0.0:443->443/tcp
   peta_jkn_mongo      mongo:7.0           "docker-entrypoint.s…"   mongo               21 hours ago        Up 21 hours (healthy)     27017/tcp
   ```

2. **Integritas Paket Rilis:**
   - Hash SHA-256 Lokal: `3c4d3dcd3d53671a06b1dadb7eba3f3027dc2a917f8b57860cdeffcb585bb2e3`
   - Hash SHA-256 Remote Server: `3c4d3dcd3d53671a06b1dadb7eba3f3027dc2a917f8b57860cdeffcb585bb2e3`
   - Hasil pencocokan: **100% IDENTIK**.

3. **Integritas Backup Database:**
   - File: `/home/solusiagrinusantara/backups/db_peta_jkn_db_20261009.archive.gz`
   - SHA-256: `639be121eae6e6c577b95fb8ba07f51948a9036c085c37ff5634900e7ef52914`
   - Status: Tersimpan aman di luar direktori proyek.

4. **Bukti Penutupan Akses Publik Port 8009 & Docs:**
   ```text
   curl -I --connect-timeout 3 http://34.31.106.19:8009/
   -> curl: (28) Failed to connect to 34.31.106.19 port 8009: Connection timed out

   curl -I https://petajkn.com/docs
   -> HTTP/2 404
   ```

---

## 8. Konfirmasi Final

**Versi terbaru PETA-JKN (Build 20261009) telah AKTIF SECARA PENUH DI SERVER PRODUKSI (`https://petajkn.com`).**

Tidak ada langkah rollback yang diperlukan karena seluruh pemeriksaan kesehatan, pengujian integrasi API, pengujian responsivitas visual pada seluruh ukuran layar, serta audit keamanan telah lulus 100% tanpa catatan kegagalan.
