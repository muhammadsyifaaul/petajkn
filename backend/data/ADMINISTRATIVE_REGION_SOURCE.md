# Sumber Master Wilayah Administratif

PETA-JKN memuat hierarki provinsi dan kabupaten/kota dari endpoint data wilayah berikut:

- Dokumentasi dan format endpoint: https://wilayah.id/
- Daftar provinsi: https://wilayah.id/api/provinces.json
- Daftar kabupaten/kota per provinsi: `https://wilayah.id/api/regencies/{kode_provinsi}.json`
- Acuan administratif yang dinyatakan penyedia: Kepmendagri 300.2.2-2138 Tahun 2025.
- Perubahan resmi atas keputusan tersebut: Kepmendagri 300.2.2-2430 Tahun 2025.

Metadata API yang terakhir terlihat menyatakan pembaruan 4 Juli 2025. Snapshot runtime diverifikasi memiliki 38 provinsi dan sekurang-kurangnya 500 kabupaten/kota sebelum diterima. Angka dan tanggal versi yang benar-benar dikembalikan API disajikan pada respons hierarki.

Kode dari endpoint dicatat sebagai `administrative_code`; kolom kode BPS hanya diisi ketika tersedia dari metadata pemetaan lama yang telah ada. Nama wilayah administratif bukan data fasilitas kesehatan.

## Batas penggunaan di aplikasi

- Hierarki dipakai untuk pemilihan/filter wilayah asal dan tujuan.
- Jumlah fasilitas hanya dihitung dari catatan katalog lokal.
- Status simulasi aktif hanya diberikan untuk fasilitas simulasi yang tersedia di basis data aplikasi.
- Wilayah tanpa entri katalog tetap muncul dengan jumlah nol dan status `NO_FACILITY_DATA`.
- Daftar wilayah tidak membuktikan bahwa FKTP, RS, layanan spesialis, kerja sama BPJS, rute, atau kapasitas realtime tersedia.
- API dicache di memori selama 24 jam dan disimpan sebagai snapshot referensi di MongoDB agar dapat dipakai saat sumber eksternal tidak tersedia. Snapshot ini tidak mengubah catatan fasilitas maupun rujukan.

Jika sumber wilayah gagal dan belum ada snapshot tersimpan, API menggunakan master lokal terbatas dan menandai `source_status=LOCAL_FALLBACK`; UI harus menyebut keterbatasan tersebut.
