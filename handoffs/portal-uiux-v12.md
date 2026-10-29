# Penyempurnaan UI/UX Portal FKTP (Rilis v12)
Status: TERDEPLOY DI PRODUKSI (v12 - Progressive Disclosure, Guided Tour Pita, View Mode Toggle) · Service: frontend React · Diperbarui: 2026-10-10 01:55

## Sedang dikerjakan
Penyempurnaan antarmuka dan pengalaman pengguna (UI/UX) Portal Rujukan FKTP PETA-JKN telah selesai diimplementasikan, diverifikasi, dan dideploy ke produksi di https://petajkn.com (Rilis v12).

## Status terakhir (apa yang sudah terbukti / sudah deploy)
1. Terdeploy live di https://petajkn.com via bundle `index-H0eP7ERY.js` dan CSS `index-D8F1hOEh.css` pada container `peta_jkn_frontend`.
2. **Progressive Disclosure 3 Tahap**:
   - Tahap 1: Pemilihan Asal & Kebutuhan Layanan (ringkas dan bersih, input ID pasien & DPJP dipindahkan ke tahap konfirmasi).
   - Tahap 2: Hasil Rekomendasi Faskes & Kanvas Peta (dilengkapi banner alasan rekomendasi human-readable dan accordion rincian bobot DWS).
   - Tahap 3: Modal Konfirmasi Rujukan & Pengamanan Data Pribadi (input pseudonim, catatan klinis, kepatuhan UU PDP No. 27/2022).
3. **Guided Tour Interaktif Maskot "Pita" (`frontend/src/components/GuidedTour.jsx`)**:
   - Karakter maskot pita stetoskop ramah dengan 5 pose SVG interaktif (menyapa, menganalisis, membimbing, safeguard, sukses).
   - 5 langkah pengenalan alur rujukan, integrasi DWS, safeguard overcapacity, kepatuhan privasi, dan navigasi keyboard (kiri/kanan/Esc) + accessibility.
4. **View Mode Toggle (Peta & Daftar | Hanya Daftar RS | Hanya Peta)**:
   - Pengguna terutama pada perangkat mobile kini dapat beralih tampilan dengan 1 klik tanpa terhalang kanvas peta yang panjang.
5. **Panel Accordion Lipat**:
   - "Lokasi Pasien Advisory" dan "Filter Lanjutan RS Tujuan" diringkas ke dalam accordion lipat dengan badge status aktif.
6. **Tab FAQ Rujukan JKN**:
   - 7 tanya jawab terkurasi pada Modal Panduan seputar PCare/VClaim, DPJP wewenang klinis mutlak, safeguard 85%, dan privasi data.
7. Seluruh verifikasi produksi (`scripts/verify_live_production.py` 11/11 suite) dan chat asisten (`scripts/test_live_chat.py`) lulus 100%.
8. Database MongoDB (`peta_jkn_mongo`) uptime 40+ jam utuh tanpa reset.

## Keputusan penting
1. **Beban Kognitif Minimal**: Dokter tidak perlu mengisi identitas pasien sebelum melihat ketersediaan rumah sakit tujuan.
2. **Kebenaran Domain JKN**: Titik awal rujukan wajib FKTP perujuk; lokasi pasien bersifat advisory dan tidak mengubah legalitas surat rujukan.
3. **Auditabilitas Deterministic Weighted Scoring (DWS)**: Bobot 35% ETA, 35% Kuota, dan 30% BOR tetap dapat diaudit transparan melalui accordion rincian formula.
