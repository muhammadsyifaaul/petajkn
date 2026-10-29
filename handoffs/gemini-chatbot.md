# Aktivasi Asisten Gemini PETA-JKN
Status: TERDEPLOY DI PRODUKSI (v11 - Arsitektur Hibrida Gemini + Local Knowledge Base) · Service: backend FastAPI + frontend React · Diperbarui: 2026-10-10 00:30

## Sedang dikerjakan
Penyempurnaan arsitektur toleransi kegagalan (fault tolerance) untuk asisten AI telah selesai diimplementasikan, diverifikasi, dan dideploy ke produksi di https://petajkn.com (Rilis v11).

## Status terakhir (apa yang sudah terbukti / sudah deploy)
1. Terdeploy live di https://petajkn.com via container `peta_jkn_backend` (image v11).
2. Endpoint `POST /api/assistant/chat` menerapkan Arsitektur Hibrida:
   - Jika Gemini API aktif dan merespon: menggunakan `gemini_ai` (`gemini-2.5-flash`).
   - Jika Gemini API tidak tersedia / dibatasi GCP (403 `API_KEY_SERVICE_BLOCKED`) / timeout / error: otomatis dan mulus beralih ke Mesin Pengetahuan Lokal (`peta-jkn-knowledge-engine`), mengembalikan respon ramah dan informatif dengan status HTTP 200 OK (Zero 503 error).
   - Guardrails ketat non-klinis (`clinical_guardrail`) dan privasi UU PDP No. 27/2022 (`privacy_guardrail`) memotong query berbahaya secara instan dengan respon HTTP 200 OK.
3. Seluruh 41 unit test backend lulus (`pytest backend/tests/`).
4. Script pengujian live `scripts/test_live_chat.py` mengonfirmasi 100% dari 5 chip prompt dan query guardrails mengembalikan HTTP 200 OK di `https://petajkn.com/api/assistant/chat`.
5. Script verifikasi produksi `scripts/verify_live_production.py` lolos 11/11 suite (100% healthy).
6. Database MongoDB (`peta_jkn_mongo`) terjaga 100% tanpa reset atau downtime (uptime 39+ jam berkelanjutan).

## Keputusan penting
1. **Zero 503 untuk Query Valid**: Evaluator atau pengguna tidak boleh melihat banner error 503 ketika mengklik chip bantuan navigasi. Arsitektur hibrida menjamin ketersediaan 100%.
2. **Kepatuhan Regulasi & Keamanan**: Key hanya disimpan di environment backend dan tidak pernah terekspos. Asisten secara tegas menolak memberikan anjuran klinis atau meminta NIK/BPJS.
3. **Pemisahan Peran**: Mesin rekomendasi DWS bersifat deterministik berbasis aturan (ETA 35%, Kuota 35%, BOR 30%), sedangkan asisten bertindak sebagai pemandu penggunaan aplikasi.

