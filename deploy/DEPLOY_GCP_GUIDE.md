# Panduan Resmi Deployment PETA-JKN ke Google Cloud VM
**Nama Instance:** `web-server-peta-jkn`  
**Zona:** `us-central1-a`  
**Komponen:** React Frontend (Port 80 Nginx) + FastAPI Backend (Port 8009) + MongoDB 7.0

---

## 1. Prasyarat Jaringan GCP (Wajib Dilakukan di GCP Console)

Berdasarkan status antarmuka jaringan VM Anda saat ini:
- **External IP:** `None` *(Belum memiliki IP Publik - VM belum bisa download package ke internet atau diakses publik)*
- **Network Tag:** `https-server` *(Port 80 HTTP masih tertutup)*

### Langkah Penyesuaian di Google Cloud Console:
1. Buka [Google Cloud Console - Compute Engine VM instances](https://console.cloud.google.com/compute/instances).
2. Klik nama instance **`web-server-peta-jkn`**.
3. Klik tombol **EDIT** di toolbar bagian atas.
4. Pada bagian **Firewalls**:
   - [x] Centang **Allow HTTP traffic** *(menambahkan tag `http-server`)*.
   - [x] Centang **Allow HTTPS traffic** *(mempertahankan tag `https-server`)*.
5. Scroll ke bagian **Network interfaces** lalu klik pada antarmuka `default (nic0)`:
   - Pada pilihan **External IPv4 address**, ubah dari `None` menjadi **`Ephemeral`**.
6. Scroll ke paling bawah lalu klik **SAVE**.
7. Catat **External IP** publik yang muncul di tabel VM (contoh: `34.xxx.xxx.xxx`).

---

## 2. Cara Mengunggah & Menjalankan Aplikasi di VM

Paket rilis produksi telah dikemas di direktori lokal Anda:
`C:\Users\Administrator\Documents\PROJECT PETA JKN\peta-jkn-deploy.tar.gz` (Ukuran: ~140 KB).

### Langkah A: Buka SSH VM di Browser
1. Di halaman VM instances Google Cloud Console, pada baris `web-server-peta-jkn`, klik tombol **SSH**.
2. Jendela terminal berbasis web akan terbuka dan login otomatis ke VM.

### Langkah B: Upload Arsip Deployment
1. Di pojok kanan atas jendela SSH browser, klik tombol **Settings (ikon roda gigi)** -> pilih **"Upload file"**.
2. Pilih file `peta-jkn-deploy.tar.gz` dari komputer Anda (`C:\Users\Administrator\Documents\PROJECT PETA JKN\peta-jkn-deploy.tar.gz`).
3. Tunggu proses unggah hingga selesai 100%.

### Langkah C: Jalankan Perintah Deployment Otomatis (1 Baris)
Ketik atau paste perintah berikut di jendela SSH terminal:

```bash
mkdir -p ~/peta-jkn && tar -xzf ~/peta-jkn-deploy.tar.gz -C ~/peta-jkn && cd ~/peta-jkn && bash deploy/setup_server.sh
```

Skrip `setup_server.sh` akan otomatis:
1. Memperbarui paket OS Linux (Debian / Ubuntu).
2. Memasang Docker Engine dan Docker Compose Plugin resmi jika belum terpasang.
3. Menjalankan MongoDB 7.0 dengan volume penyimpanan persisten `mongo_data`.
4. Menginisialisasi backend FastAPI dan otomatis melakukan seed data faskes, kuota poli, dan index 2dsphere geospasial.
5. Menjalankan Nginx Web Server pada port 80 untuk menyajikan frontend React sekaligus reverse proxy endpoint `/api/` ke backend FastAPI.
6. Memverifikasi status kesehatan sistem via `http://127.0.0.1/api/health`.

---

## 3. URL Akses Layanan Setelah Deployment Selesai

Setelah skrip selesai, aplikasi dapat langsung diakses di browser:
- **Aplikasi Web PETA-JKN:** `http://<EXTERNAL_IP>/`
- **Status Diagnosa Kesehatan:** `http://<EXTERNAL_IP>/api/health`
- **Dokumentasi Interaktif API (Swagger UI):** `http://<EXTERNAL_IP>:8009/docs`

---

## 4. Perintah Operasional Server (Maintenance)

Jika Anda ingin memantau atau mengelola container di kemudian hari melalui SSH:

- **Melihat status container:**
  ```bash
  cd ~/peta-jkn && sudo docker compose ps
  ```
- **Melihat log backend:**
  ```bash
  cd ~/peta-jkn && sudo docker compose logs -f backend
  ```
- **Melihat log Nginx web server:**
  ```bash
  cd ~/peta-jkn && sudo docker compose logs -f frontend
  ```
- **Restart seluruh layanan:**
  ```bash
  cd ~/peta-jkn && sudo docker compose restart
  ```
- **Hentikan layanan:**
  ```bash
  cd ~/peta-jkn && sudo docker compose down
  ```
