# Panduan Deployment Modern PETA-JKN (GitHub CI/CD & Local Runner)

Dokumen ini menjelaskan alur *Continuous Integration* (CI) dan *Continuous Deployment* (CD) untuk aplikasi **PETA-JKN (Precision & Automated Lock Referral System)** yang terintegrasi dengan GitHub dan GCP Compute Engine.

---

## 1. Arsitektur & Alur Deployment

```
[Developer / Local Machine]
       │
       ├──► 1. Jalankan `git push origin main`
       │
[GitHub Repository: elrioprotradesol/petajkn]
       │
       ├──► 2. GitHub Actions CI (`.github/workflows/ci.yml`)
       │       ├── Menjalankan 60 Unit Tests Backend (pytest)
       │       ├── Memeriksa sintaks & variabel frontend (oxlint)
       │       └── Mengompilasi bundle produksi frontend (vite build)
       │
       └──► 3. GitHub Actions CD (`.github/workflows/deploy.yml`)
               ├── Dipicu via tab "Actions" -> "Run workflow"
               ├── Menghubungkan SSH ke server GCP (34.31.106.19)
               ├── Menjalankan `docker compose up -d --no-deps --build backend frontend`
               └── Menjaga kontainer database MongoDB tetap utuh (Zero DB Touch)
```

---

## 2. Cara Menyiapkan GitHub Actions CD (Otomatisasi Penuh)

Agar GitHub Actions dapat melakukan *deploy* langsung ke server GCP:

1. Buka repositori Anda di GitHub: [https://github.com/elrioprotradesol/petajkn](https://github.com/elrioprotradesol/petajkn)
2. Masuk ke tab **Settings** -> **Secrets and variables** -> **Actions**.
3. Klik tombol **New repository secret**, lalu tambahkan:

| Nama Secret | Nilai / Isi Secret | Keterangan |
| :--- | :--- | :--- |
| `GCP_SSH_KEY` | Isi berkas `ssh/peta_jkn_agent` | *Private key* untuk akses SSH ke VM GCP |
| `GCP_HOST` | `34.31.106.19` | IP publik server produksi GCP |
| `GCP_USER` | `solusiagrinusantara` | Username login SSH di server GCP |

Setelah *secret* di atas ditambahkan, Anda dapat melakukan deployment kapan saja hanya dengan menekan tombol **"Run workflow"** di menu **Actions -> PETA-JKN Continuous Deployment** di GitHub.

---

## 3. Cara Deployment Lokal Satu Perintah (`deploy_production.py`)

Jika Anda ingin melakukan deployment langsung dari terminal lokal komputer Anda (tanpa menunggu GitHub Actions):

Jalankan perintah satu baris berikut di root proyek:

```powershell
python scripts/deploy_production.py
```

Skrip ini akan secara otomatis:
1. **Pre-flight Checks**: Memverifikasi 60 unit test backend dan variabel frontend.
2. **Build**: Mengompilasi frontend React Vite menjadi bundle produksi `dist/`.
3. **Packaging**: Mengemas backend dan frontend secara otomatis dengan cap waktu (*timestamp*).
4. **Deploy GCP**: Mengunggah ke VM GCP via SCP dan me-restart container dengan opsi aman:
   ```bash
   docker compose up -d --no-deps --build backend frontend
   ```
   *(Kontainer database `peta_jkn_mongo` tidak disentuh sedikit pun — Zero Downtime & Zero Data Loss)*.
5. **Verify**: Memeriksa respons live di `https://petajkn.com/api/health`.

---

## 4. Aturan Mutlak Produksi (Zero Data Loss)
- **Dilarang me-restart atau me-recreate kontainer `peta_jkn_mongo`**.
- Database produksi memuat 54+ rujukan dan tiket aktif yang digunakan untuk demonstrasi dewan juri Healthkathon 2026.
- Seluruh pembaruan wajib menggunakan flag `--no-deps` dan hanya menargetkan service `backend` dan `frontend`.
