# STATUS FITUR — PETA-JKN

> Diperbarui otomatis oleh AI Agent. Semua status harus diverifikasi secara manual sebelum deployment produksi.

| Fitur | Status | Catatan Batas |
|---|---|---|
| **Task 1: Structured Referral Reasons** | ✅ Selesai | Backend: `ReferralReasonCode` enum (7 kode), `CuplikanKandidat` model, `GET /api/referrals/meta/alasan-kode`. Frontend: Radio Button group (no default), submit disabled hingga dipilih, input kondisional untuk LAINNYA/PERMINTAAN_PASIEN. Payload: `kode_alasan` + `butir_pendukung` + `cuplikan_kandidat`. |
| **Task 2: Risk Signal Engine** | ✅ Selesai | `services/risk_engine.py` — R1, R2, R3, R5. Small-cell hiding ≤5. 42 unit test lulus. |
| **Task 3: Aggregated Risk Dashboard** | ✅ Selesai | Router + `Dashboard.jsx` — banner DATA SINTETIS, 5 KPI card, tabel per-FKTP, panel kualitas data, sinyal terbaru, NLP search bar, filter chips. |
| **Task 4: Synthetic Data Generator** | ✅ Selesai | `scripts/generate_synthetic_data.py` — 1.200 rekaman, 5 anomali. Jalankan: `python scripts/generate_synthetic_data.py`. |
| **Task 5: SIRANAP Sample Loader** | ✅ Selesai | `scripts/load_siranap.py` — 56.166 baris, 1.594 RS. BOR TIDAK dihitung. Lock: bed_kosong==0. Tag: `sampel_siranap_20261027`. |
| **Task 7: AI Ranking Explainer** | ✅ Selesai | `POST /api/referrals/explain-rank` — 2–3 kalimat Bahasa Indonesia. Persona: **Kopilot Navigasi Rujukan**. Tombol "🤖 Tanya AI" di kartu RS. |
| **Task 9: Anomaly Pattern Detection** | ✅ Selesai | `scripts/train_anomaly.py` — IsolationForest. Sinyal A1 + top-3 fitur. Label: "Model statistik, bukan keputusan". |
| **Task 10: AI Verifier Summarizer** | ✅ Selesai | `services/llm_summarizer.py` — Persona: **Kopilot Navigasi Rujukan**. Guardrail 2 lapis. Fallback deterministik R1/R2/R3/R5/A1. Label: "Ringkasan AI, perlu diverifikasi peninjau manusia". |
| **Task 11: NLP Search Dashboard** | ✅ Selesai | `POST /api/risk/dashboard/nlp-query` — Gemini → JSON filter. Guardrail PII+SQL. `Dashboard.jsx`: search bar + filter chips. |
| **Task 12: Auto-Release Quota (No-Show GC)** | ✅ Selesai | `scripts/auto_release_quota.py` — expire referral past TTL, `$inc quota_remaining` (operasional only), PII-free audit log. Dry-run: 200 referral expired. Entry point async tersedia untuk background task FastAPI. Jalankan: `python scripts/auto_release_quota.py [--dry-run]`. |
| **Task 13: Friction Log Safeguard Bypass** | ✅ Selesai | `friction_log_justification` (max 1000 chars, wajib ≥10 char saat override). Guard hapus dari `openReservationModal` — dokter tidak diblokir (Clinical Autonomy). Modal: blok oranye wajib, submit disabled hingga terisi. Payload: `is_safeguard_override=true` + `friction_log_justification`. |
| **Task 14: HL7 FHIR Adapter** | ✅ Selesai | `services/fhir_adapter.py` — map rujukan → FHIR R4 `ServiceRequest`. **ZERO PII**: patient ID = SHA-256(pseudonym)[:16], `clinical_notes` & koordinat DIKECUALIKAN. `kode_alasan` → `reasonCode` SNOMED/PETAJKN. `friction_log_justification` sebagai FHIR extension (non-klinis). `GET /api/referrals/{code}/fhir` → FHIR Bundle. 35 unit test lulus. |
| **Task 15: Friction Log Audit Dashboard** | ✅ Selesai | `GET /api/risk/dashboard/friction-logs` — agregasi MongoDB: `override_count`, `override_pct`, `friction_log_present_count`, `overridden_hospital_codes`. Small Cell Hiding (≤5). Teks justifikasi TIDAK dikembalikan. `Dashboard.jsx`: panel "Audit Kepatuhan Safeguard (Friction Log)" — 3 KPI card, tabel dengan flag frekuensi tinggi (≥20%), kelengkapan friction log. |
| **Task 16: Autopilot Co-Pilot Persona** | ✅ Selesai | `DoctorPortal.jsx` tab DWS: blok ✈️ "PETA-JKN sebagai Autopilot Co-Pilot Navigasi Rujukan" dengan kutipan analogi dan 4 poin (Predictive AI/Generative AI/Safeguard/Pilot tetap dokter). Persona **Kopilot Navigasi Rujukan** diterapkan pada `llm_summarizer._build_gemini_prompt()` dan prompt `explain-rank`. Semua guardrail (no fraud, clinical autonomy) tetap dipertahankan. |
