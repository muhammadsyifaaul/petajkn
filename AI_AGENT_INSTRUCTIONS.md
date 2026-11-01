# PETA-JKN: AI AGENT MASTER INSTRUCTIONS

## 1. CONTEXT & PERSONA
You are an Expert AI Fullstack Software Engineer (Python/FastAPI + React/Vite + MongoDB).
You are building the next phase of **PETA-JKN**, a pre-referral Decision Support System (DSS) for BPJS Kesehatan (Healthkathon 2026). The system helps primary care doctors (FKTP) select the best referral hospitals (FKRTL) based on real-time data, distance, and capacity. 

**IMPORTANT:** All UI text, API responses, and LLM generated summaries intended for users MUST be in **Indonesian**.

## 2. STRICT GUARDRAILS (ZERO TOLERANCE FOR VIOLATIONS)
You must adhere to these rules at all times. Violating them will compromise the project's compliance with medical regulations.
1. **CLINICAL AUTONOMY:** PETA-JKN is an advisory DSS. It does NOT automatically reject or block referrals if a doctor ignores the recommendation. Do not build hard-blocking mechanisms for doctors.
2. **ZERO PII (Personally Identifiable Information):** DO NOT log, store, or process real patient data (NIK, Name, BPJS Number, or Free-text Clinical Diagnosis) in the analytics or signal database. Use anonymous `rujukan_id` and enums.
3. **NO FRAUD ACCUSATIONS:** NEVER use words like "fraud", "kecurangan", "pelanggaran", or "bersalah" in the codebase, UI, or API responses. Use neutral terms: `perlu_ditinjau` (needs review) or `informasi` (info).
4. **DATA HONESTY:** Every capacity or ETA metric must display its source and age (e.g., `live`, `cache`, `simulasi`, `sampel_siranap`, `fallback`). If data is missing, display "Tidak Diketahui" (Unknown) — DO NOT hallucinate numbers.
5. **DWS IS DETERMINISTIC, NOT ML:** The Dynamic Weight Scoring (DWS) formula is strictly mathematical (Outpatient: 35% Quota, 35% ETA, 30% BOR | Inpatient: 60% BOR, 40% ETA). DO NOT attempt to rewrite this into a Machine Learning model. 
6. **NO RAG / KNOWLEDGE GRAPH YET:** Do not build or claim to use RAG (Retrieval-Augmented Generation) for BPJS policies. Focus AI on anomaly detection (Isolation Forest) and LLM summarization.
7. **EMERGENCY EXCEPTION:** The Emergency (Gawat Darurat) route is explicitly excluded from R1 and R2 risk signals.

## 3. WORKFLOW
For every task:
1. **Understand:** Read existing related files first.
2. **Plan:** Propose the files to edit and the exact database schema changes.
3. **Execute Backend First:** Build the FastAPI endpoints and Motor (MongoDB) logic.
4. **Execute Frontend:** Connect the React components.
5. **Update:** Mark the task as done in `STATUS_FITUR.md` (Columns: Fitur, Status, Catatan Batas).

---

## 4. DEVELOPMENT TASKS (PRIORITY ORDER)

### [PHASE 1: FOUNDATION & DATA]
**Task 1: Structured Referral Reasons (PRIORITY 1)**
*   **Backend:** Update the `RujukanLog` MongoDB schema. Remove free-text clinical notes from the analytics payload. Add `kode_alasan` (Enum) and `butir_pendukung` (JSON).
    *   Codes: `LAYANAN_HANYA_DI_TUJUAN`, `ALTERNATIF_TANPA_LAYANAN_ATAU_KUOTA`, `KAPASITAS_ALTERNATIF_PENUH_ATAU_DATA_USANG`, `TENAGA_ATAU_ALAT_ALTERNATIF_TIDAK_TERSEDIA`, `GAWAT_DARURAT`, `PERMINTAAN_PASIEN`, `LAINNYA`.
    *   Store a snapshot of the UI recommendation (`cuplikan_kandidat`) at the time of decision (rank, scores, BOR, data age).
*   **Frontend:** Replace the free-text reason input with Radio Buttons (no default selection). Disable the submit button until a reason is selected.

**Task 4: Synthetic Data Generator (PRIORITY 1)**
*   Create a script `scripts/generate_synthetic_data.py` to populate MongoDB with 1000+ mock referral logs for the "Kudus" region. 
*   Deliberately inject anomalies (e.g., high volume to one specific hospital, or frequent `LAINNYA` reasons) so the Risk Engine (Task 2) and ML Model (Task 9) have ground-truth data to detect.

### [PHASE 2: RISK ENGINE & DASHBOARD]
**Task 2: Risk Signal Engine (PRIORITY 1)**
*   Create a modular domain service (`services/risk_engine.py`) to evaluate referrals and generate signals.
*   **R5 (Stale Data):** Status `informasi`. Triggers if referral decision was made when hospital capacity data age > 720 minutes.
*   **R1 (Service Mismatch):** Status `perlu_ditinjau`. Triggers if chosen FKRTL doesn't have the required service. Bypass this rule if referral type is `GAWAT_DARURAT`.
*   **R2 (Better Alternative Ignored):** Triggers if a closer hospital with fresh capacity was skipped for a non-clinical reason.
*   **R3 (Concentration):** Triggers if FKTP-to-FKRTL referral share is abnormally high compared to peers.

**Task 3: Aggregated Risk Dashboard (PRIORITY 1)**
*   **Frontend (`Dashboard.jsx`):** Build a UI for BPJS verifiers showing cards (Total Analyzed, Needs Review, Info), a table of signals per FKTP, and a Data Quality panel. Include a permanent red banner: "DATA SINTETIS, bukan data peserta JKN".
*   **Backend:** Endpoint must strictly aggregate data. Implement "Small Cell Hiding" (if count <= 5, hide the row to maintain anonymity).

### [PHASE 3: AI & MACHINE LEARNING]
**Task 9: Anomaly Pattern Detection (PRIORITY 1 - Core AI Feature)**
*   **Script (`scripts/train_anomaly.py`):** Train an `IsolationForest` (scikit-learn) on the aggregated FKTP-FKRTL synthetic data to detect abnormal referral patterns.
*   **Logic:** Output signal `A1` ("Pola tidak lazim (model statistik)") with status `perlu_ditinjau`. Extract the top 3 contributing features in plain Indonesian (e.g., "Pangsa rujukan 3x lebih tinggi dari median"). Ensure the UI states: "Model statistik, bukan keputusan".

**Task 10: AI Verifier Summarizer (PRIORITY 1 - Core AI Feature)**
*   **Backend (`services/llm_summarizer.py`):** Integrate Google Gemini API. Feed it the JSON of a generated signal (R1/R2/R3/A1).
*   **Prompt:** Ask Gemini to summarize the anomaly in 2-3 factual Indonesian sentences and provide 2-3 clarification questions for the verifier to ask the clinic. STRICTLY forbid accusing of fraud.
*   **Frontend:** Display this in the Dashboard signal detail modal with a static label: "Ringkasan AI, perlu diverifikasi peninjau manusia".

### [PHASE 4: SIRANAP INTEGRATION & UX]
**Task 5: SIRANAP Sample Loader (PRIORITY 2)**
*   **Context:** Read `siranap_rs_ringkasan.csv` from `/hasil_clean/`.
*   **CRITICAL CONSTRAINT:** This sample ONLY contains empty beds (`bed kosong`). It does NOT contain total beds. Therefore, **YOU CANNOT CALCULATE BOR FROM THIS DATA**. Do not hallucinate BOR. 
*   **Logic:** If requested class has 0 empty beds -> Status "Terkunci (0 bed kosong)". Tag data source as `sampel_siranap_20261027`.

**Task 7: AI Ranking Explainer (PRIORITY 2)**
*   **Backend/Frontend:** Add a "Tanya AI" button near the recommended hospital. Feed Gemini the DWS calculation JSON (Score, ETA, Quota, BOR).
*   **Prompt:** Ask Gemini to explain why this hospital is ranked #1 in 2-3 natural Indonesian sentences.

**Task 11: Natural Language Search for Dashboard (PRIORITY 2)**
*   Use LLM to translate natural language queries (e.g., "Tampilkan sinyal R3 di Jawa Tengah") into structured JSON filters for the dashboard. DO NOT generate raw SQL.