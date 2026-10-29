import React, { useState, useEffect, useRef, useCallback } from 'react';
import { 
  X, 
  ArrowRight, 
  ArrowLeft, 
  CheckCircle, 
  Compass, 
  MapPin, 
  Stethoscope, 
  Activity, 
  ShieldCheck, 
  FileText,
  RotateCcw,
  Ticket,
  Scan,
  BarChart3,
  MessageCircle,
  Layers,
  HelpCircle,
  Play,
  Users,
  Building2
} from 'lucide-react';

// Friendly SVG Mascot: "Pita" - Si Pendamping Cerdas PETA-JKN
export function PitaMascot({ mood = 'happy', size = 56 }) {
  return (
    <div className={`peta-mascot-wrapper mood-${mood}`} style={{ width: size, height: size }}>
      <svg 
        viewBox="0 0 100 100" 
        width={size} 
        height={size} 
        className="peta-mascot-svg"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id="mascotBodyGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#0284C7" />
            <stop offset="100%" stopColor="#004B87" />
          </linearGradient>
          <linearGradient id="mascotBellyGrad" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="100%" stopColor="#E0F2FE" />
          </linearGradient>
          <filter id="mascotGlow" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="3" stdDeviation="3" floodColor="#0284C7" floodOpacity="0.25" />
          </filter>
        </defs>

        {/* Outer Shadow & Body Sphere */}
        <circle cx="50" cy="52" r="38" fill="url(#mascotBodyGrad)" filter="url(#mascotGlow)" />

        {/* White Inner Face / Belly */}
        <circle cx="50" cy="55" r="28" fill="url(#mascotBellyGrad)" />

        {/* Cheeks */}
        <ellipse cx="32" cy="58" rx="4" ry="2.5" fill="#FDA4AF" opacity="0.8" />
        <ellipse cx="68" cy="58" rx="4" ry="2.5" fill="#FDA4AF" opacity="0.8" />

        {/* Eyes */}
        <circle cx="38" cy="51" r="3.6" fill="#0F172A" />
        <circle cx="39.2" cy="49.8" r="1.3" fill="#FFFFFF" />

        <circle cx="62" cy="51" r="3.6" fill="#0F172A" />
        <circle cx="63.2" cy="49.8" r="1.3" fill="#FFFFFF" />

        {/* Friendly Smile */}
        <path 
          d="M 43 59 Q 50 65 57 59" 
          stroke="#0F172A" 
          strokeWidth="2.2" 
          strokeLinecap="round" 
          fill="none" 
        />

        {/* Stethoscope around neck */}
        <path 
          d="M 28 44 C 28 66 72 66 72 44" 
          stroke="#94A3B8" 
          strokeWidth="3.2" 
          strokeLinecap="round" 
          fill="none" 
        />
        {/* Stethoscope bell */}
        <circle cx="50" cy="67" r="4.5" fill="#059669" stroke="#E2E8F0" strokeWidth="1.5" />

        {/* Doctor Hat / Geopin Badge atop Head */}
        <g transform="translate(40, 4) scale(0.7)">
          <path 
            d="M14 0 C6.268 0 0 6.268 0 14 C0 24.5 14 36 14 36 C14 36 28 24.5 28 14 C28 6.268 21.732 0 14 0 Z" 
            fill="#10B981" 
            stroke="#FFFFFF" 
            strokeWidth="2" 
          />
          <rect x="12" y="7" width="4" height="12" rx="1.5" fill="white" />
          <rect x="8" y="11" width="12" height="4" rx="1.5" fill="white" />
        </g>
      </svg>
    </div>
  );
}

// =========================================================================
// SATU ALUR TUR TERPADU (UNIFIED 17-STEP TOUR FLOW)
// Meliputi: Portal FKTP (12 langkah), Tiket Pasien, Kiosk Admisi RS, Monitoring BOR, Asisten AI, Penutup
// =========================================================================
const UNIFIED_TOUR_STEPS = [
  {
    tab: 'doctor',
    targetSelector: '[data-tour="portal-header"]',
    fallbackSelector: '.portal-grid',
    title: '1. Portal Rujukan FKTP',
    menuBadge: 'Portal FKTP',
    content: 'Pusat penelaahan rujukan terarah bagi fasilitas kesehatan tingkat pertama (FKTP) berbasis ketersediaan kapasitas dan urgensi klinis pasien.',
    user: 'Petugas Administrasi FKTP & Dokter DPJP',
    purpose: 'Menyusun dan menelaah usulan rujukan terencana dari FKTP ke rumah sakit sekunder secara transparan',
    effect: 'Membuka lembar kerja penyusunan rujukan faskes tingkat pertama',
    limit: 'Sistem bersifat Clinical Decision Support (alat bantu telaah), bukan pemutus klinis otomatis; rujukan resmi tetap melalui kanal BPJS',
    term: { 
      title: 'Rujukan Berjenjang', 
      exp: 'Sistem alur pelayanan kesehatan terstruktur BPJS Kesehatan dari FKTP ke faskes sekunder (RS Tipe C/D/B) dan tersier (RS Tipe A) berdasarkan keparahan medis dan kompetensi fasilitas.' 
    },
    icon: Stethoscope,
    preferredPlacement: 'bottom'
  },
  {
    tab: 'doctor',
    targetSelector: '[data-tour="referral-role"]',
    fallbackSelector: '.portal-grid',
    title: '2. Konteks Peran Nakes (Skenario Demo)',
    menuBadge: 'Portal FKTP',
    content: 'Pilih simulasi peran kerja: Petugas FKTP (menyiapkan draf usulan) atau Dokter DPJP (menguji telaah & pengesahan rujukan).',
    user: 'Penguji Sistem (Petugas Administrasi FKTP atau Dokter DPJP)',
    purpose: 'Mensimulasikan pembagian peran kerja antara staf administrasi dan dokter pemeriksa',
    effect: 'Menyesuaikan status draf usulan, format nama pembuat rujukan, serta label tombol tindakan konfirmasi',
    limit: 'Pilihan peran adalah konteks skenario simulasi antarmuka/demo, bukan proses autentikasi login atau bukti kewenangan hukum',
    term: { 
      title: 'Dokter DPJP vs Petugas FKTP', 
      exp: 'Dokter Penanggung Jawab Pelayanan (DPJP) berwenang penuh mengesahkan rujukan medis. Petugas FKTP bertugas menginput kelengkapan data administratif tanpa wewenang medis.' 
    },
    icon: Users,
    preferredPlacement: 'bottom'
  },
  {
    tab: 'doctor',
    targetSelector: '[data-tour="referral-type"]',
    fallbackSelector: '.portal-grid',
    title: '3. Jenis Rujukan & Bobot Aturan DWS',
    menuBadge: 'Portal FKTP',
    content: 'Tentukan jenis rujukan: Rawat Jalan (Poli), Rawat Inap (Kamar), atau Gawat Darurat (IGD). Sistem menerapkan formula bobot multikriteria yang berbeda sesuai kebutuhan.',
    user: 'Dokter DPJP / Petugas FKTP',
    purpose: 'Menyesuaikan kriteria evaluasi faskes sesuai urgensi dan kebutuhan perawatan pasien',
    effect: 'Mengaktifkan formula skoring aturan: Rawat Jalan (35% Kuota, 35% ETA, 30% BOR); Rawat Inap (60% BOR, 40% ETA); Gawat Darurat (70% ETA, 30% BOR)',
    limit: 'Formula DWS adalah aturan skoring deterministik rancangan sistem PETA-JKN untuk optimasi antrean, bukan protokol triase klinis baku atau regulasi resmi',
    term: { 
      title: 'DWS (Dynamic Weighted Scoring)', 
      exp: 'Algoritma skoring multikriteria deterministik yang menimbang jarak/waktu tempuh (ETA), kuota antrean poli, dan keterisian tempat tidur (BOR) secara proporsional.' 
    },
    icon: Activity,
    preferredPlacement: 'bottom'
  },
  {
    tab: 'doctor',
    targetSelector: '[data-tour="service-select"]',
    fallbackSelector: '.portal-grid',
    title: '4. Layanan & Spesialisasi Poli Rujukan',
    menuBadge: 'Portal FKTP',
    content: 'Pilih poliklinik spesialisasi tujuan rujukan pasien (Poli Jantung, Penyakit Dalam, Mata, Bedah Umum, dll.).',
    user: 'Dokter DPJP / Petugas FKTP',
    purpose: 'Menyaring rumah sakit yang memiliki poliklinik dan dokter spesialis yang sesuai kebutuhan medis',
    effect: 'Memfilter matriks kapasitas RS mitra agar hanya mengevaluasi faskes yang menyediakan layanan tersebut',
    limit: 'Jadwal praktik dokter spesialis pada simulasi mengikuti data skenario demo dan perlu diverifikasi ke faskes tujuan',
    term: { 
      title: 'Spesialisasi Poli', 
      exp: 'Unit rawat jalan sekunder di rumah sakit tempat dokter spesialis memberikan konsultasi dan tindakan medis lanjutan.' 
    },
    icon: Layers,
    preferredPlacement: 'bottom'
  },
  {
    tab: 'doctor',
    targetSelector: '[data-tour="referral-reason"]',
    fallbackSelector: '.portal-grid',
    title: '5. Alasan Rujukan Medis (Justifikasi Klinis)',
    menuBadge: 'Portal FKTP',
    content: 'Masukkan justifikasi klinis kebutuhan rujukan (misal: evaluasi kardiomegali, persiapan tindakan bedah, dsb). Bukan penentu kode diagnosis ICD-10.',
    user: 'Dokter DPJP / Petugas FKTP',
    purpose: 'Menyediakan catatan pertimbangan klinis rujukan bagi dokter di faskes sekunder penerima',
    effect: 'Menyertakan catatan alasan rujukan ke dalam draf usulan dan ringkasan e-boarding pass',
    limit: 'Alasan rujukan tersimpan privat secara lokal di peramban, tidak dikirimkan ke model AI eksternal demi privasi medis',
    term: { 
      title: 'Justifikasi Klinis', 
      exp: 'Keterangan medis yang menjelaskan mengapa pasien membutuhkan pemeriksaan atau tindakan di fasilitas kesehatan tingkat lebih tinggi.' 
    },
    icon: FileText,
    preferredPlacement: 'bottom'
  },
  {
    tab: 'doctor',
    targetSelector: '[data-tour="fktp-region"]',
    fallbackSelector: '.portal-grid',
    title: '6. Wilayah Administratif FKTP Perujuk',
    menuBadge: 'Portal FKTP',
    content: 'Pilih provinsi dan kabupaten/kota lokasi FKTP pengirim dari master Kemendagri 2025 (38 provinsi & 514 kab/kota). Titik tolak resmi rute selalu dihitung dari FKTP.',
    user: 'Petugas FKTP / Dokter DPJP',
    purpose: 'Menentukan wilayah kerja faskes pengirim untuk pemetaan jarak rute resmi rujukan',
    effect: 'Memuat daftar FKTP terdaftar di wilayah tersebut dan menetapkan koordinat awal rute rujukan',
    limit: 'Master wilayah bersifat nasional; simulasi kapasitas mendalam saat ini difokuskan pada skenario Kabupaten Kudus',
    term: { 
      title: 'Master Kemendagri & FKTP Perujuk', 
      exp: 'Katalog wilayah administratif resmi pemerintah Indonesia dan fasilitas kesehatan tingkat pertama yang menjadi basis legalitas rujukan berjenjang BPJS.' 
    },
    icon: MapPin,
    preferredPlacement: 'bottom'
  },
  {
    tab: 'doctor',
    targetSelector: '[data-tour="fktp-select"]',
    fallbackSelector: '.portal-grid',
    title: '7. Fasilitas Pengirim (FKTP Perujuk)',
    menuBadge: 'Portal FKTP',
    content: 'Pilih fasilitas kesehatan primer tempat pasien terdaftar sebagai titik tolak resmi rujukan berjenjang.',
    user: 'Petugas FKTP / Dokter DPJP',
    purpose: 'Menetapkan titik awal resmi koordinat rute dan faskes perujuk yang sah',
    effect: 'Menetapkan koordinat asal untuk perhitungan jarak rute dan mengunci faskes perujuk pada berkas rujukan',
    limit: 'Daftar FKTP dimuat otomatis berdasarkan kabupaten/kota yang dipilih dari master data faskes terdaftar',
    term: { 
      title: 'FKTP Perujuk Sah', 
      exp: 'Fasilitas kesehatan primer (Puskesmas/Klinik Pratama/Dokter Praktik Mandiri) tempat kepesertaan aktif pasien terdaftar sebagai gerbang pertama pelayanan JKN.' 
    },
    icon: Building2,
    preferredPlacement: 'bottom'
  },
  {
    tab: 'doctor',
    targetSelector: '[data-tour="patient-location-accordion"]',
    fallbackSelector: '.portal-accordion-box',
    title: '8. Lokasi Pasien Advisory (Opsional)',
    menuBadge: 'Portal FKTP',
    content: 'Jika pasien berada jauh dari domisili faskes terdaftar, masukkan nama kota atau koordinat GPS untuk melihat faskes terdekat sebagai bahan pertimbangan advisory.',
    user: 'Petugas FKTP / Pasien Luar Domisili',
    purpose: 'Membantu pertimbangan akses pasien yang sedang berada di luar domisili fasilitas',
    effect: 'Menampilkan indikator jarak alternatif penolong tanpa memindahkan koordinat legal FKTP',
    limit: 'Fitur ini murni advisory (penolong). Titik tolak administrasi dan legal rujukan resmi tetap bersumber dari FKTP terdaftar',
    term: { 
      title: 'Lokasi Advisory', 
      exp: 'Informasi geospasial bantuan penolong untuk pertimbangan kemudahan akses pasien, bukan penentu rute administratif rujukan.' 
    },
    icon: Compass,
    preferredPlacement: 'right'
  },
  {
    tab: 'doctor',
    targetSelector: '[data-tour="search-button"]',
    fallbackSelector: '.portal-grid',
    title: '9. Cari Kandidat Rumah Sakit (DWS)',
    menuBadge: 'Portal FKTP',
    content: 'Klik tombol ini untuk mengevaluasi faskes rujukan sekunder. Tombol hanya aktif jika titik asal yang sah telah siap (FKTP terpilih atau koordinat Titik Pin Bebas ditentukan). Lokasi pasien hanya advisory/opsional dan tidak menggantikan FKTP.',
    user: 'Dokter DPJP / Petugas FKTP',
    purpose: 'Memicu evaluasi komputasi multikriteria kandidat rumah sakit rujukan secara transparan',
    effect: 'Memanggil backend untuk menghitung skor kecocokan berdasarkan kuota poli, waktu tempuh, dan kapasitas tempat tidur',
    limit: 'Tombol nonaktif jika belum ada titik asal yang sah. Jika wilayah belum memiliki FKTP terdaftar, gunakan opsi Titik Pin Bebas atau telusuri Direktori RS',
    term: { 
      title: 'Kalkulasi Rekomendasi Objektif', 
      exp: 'Proses pemeringkatan terarah berbasis data kuantitatif kapasitas dan jarak untuk mencegah penumpukan pasien di rumah sakit tertentu.' 
    },
    icon: Play,
    preferredPlacement: 'right'
  },
  {
    tab: 'doctor',
    targetSelector: '[data-tour="view-toggle"]',
    fallbackSelector: '[data-tour="results-list"]',
    title: '10. Tampilan Peta Interaktif & Filter',
    menuBadge: 'Portal FKTP',
    content: 'Anda dapat menyesuaikan mode tampilan antara Peta Geospasial, Daftar Kartu, atau Tampilan Split Gabungan, serta menyaring fasilitas berdasarkan radius dan kelas faskes.',
    user: 'Dokter DPJP / Petugas FKTP',
    purpose: 'Menyesuaikan visualisasi hasil rekomendasi faskes sesuai preferensi kenyamanan penelaahan',
    effect: 'Mengubah tata letak layout antara peta interaktif layar penuh atau daftar detail per faskes',
    limit: 'Peta menggunakan data koordinat faskes terdaftar; rute jalan menggunakan estimasi waktu tempuh atau jarak langsung',
    term: { 
      title: 'Multi-View Display', 
      exp: 'Fleksibilitas melihat sebaran geografis fasilitas kesehatan pada peta atau membaca detail kuota pada kartu daftar.' 
    },
    icon: Activity,
    preferredPlacement: 'left'
  },
  {
    tab: 'doctor',
    targetSelector: '[data-tour="top-rec-card"]',
    fallbackSelector: '[data-tour="results-list"]',
    title: '11. Kartu Rekomendasi & Skor DWS',
    menuBadge: 'Portal FKTP',
    content: 'Daftar RS diurutkan dari skor kecocokan DWS tertinggi sesuai formula jenis rujukan. Setiap kartu menyajikan rincian kesiapan layanan/kuota, estimasi waktu tempuh (ETA), BOR rawat inap, badge akreditasi, serta rincian transparansi bobot skor.',
    user: 'Dokter DPJP / Petugas FKTP',
    purpose: 'Menelaah komparasi kapasitas faskes dan alasan mengapa faskes tertentu direkomendasikan di peringkat teratas',
    effect: 'Menampilkan transparansi faktor penilaian: komponen kuota, jarak, dan BOR secara gamblang',
    limit: 'Faskes dengan BOR ≥ 85% memicu safeguard Overcapacity. Pada rujukan Gawat Darurat, kuota poli tidak dinilai (0%) dan status IGD tidak disimpulkan dari BOR melainkan wajib konfirmasi RS.',
    term: { 
      title: 'Safeguard Overcapacity 85%', 
      exp: 'Aturan keselamatan pasien: faskes dengan keterisian tempat tidur ≥ 85% otomatis diblokir reservasi rujukannya demi mencegah penolakan pasien di faskes tujuan.' 
    },
    icon: Building2,
    preferredPlacement: 'left'
  },
  {
    tab: 'doctor',
    targetSelector: '[data-tour="referral-action-btn"]',
    fallbackSelector: '[data-tour="results-list"]',
    title: '12. Aksi Kandidat (Draf / Pengesahan)',
    menuBadge: 'Portal FKTP',
    content: 'Tombol aksi untuk menindaklanjuti rekomendasi: jika peran adalah Petugas FKTP tombol akan menyiapkan "Draf Usulan Rujukan", sedangkan jika peran adalah Dokter DPJP tombol akan "Mengesahkan Rujukan & Terbitkan Tiket".',
    user: 'Petugas FKTP (Simpan Draf) atau Dokter DPJP (Pengesahan)',
    purpose: 'Membuat rekam transaksi simulasi rujukan terarah dan menerbitkan dokumen digital e-boarding pass',
    effect: 'Menyimpan rujukan ke database simulasi dan otomatis membuka tiket pasien berformat e-boarding pass',
    limit: 'Aksi ini bekerja pada lingkungan simulasi PETA-JKN, tidak mengubah kuota atau data pasien pada sistem operasional BPJS Health/VClaim',
    term: { 
      title: 'Penerbitan Tiket Simulasi', 
      exp: 'Pembuatan dokumen rujukan digital demo lengkap dengan token perantara untuk pengujian alur hilir admisi.' 
    },
    icon: CheckCircle,
    preferredPlacement: 'left'
  },
  {
    tab: 'ticket',
    targetSelector: '[data-tour="ticket-search-box"]',
    fallbackSelector: '[data-tour="ticket-empty-state"]',
    title: '13. Tiket Pasien (E-Boarding Pass)',
    menuBadge: 'Tiket Pasien',
    content: 'Modul Tiket Pasien menampilkan dokumen digital ringkasan rujukan berformat e-boarding pass, jadwal layanan poli, panduan rute perjalanan, dan kode token perantara simulasi.',
    user: 'Pasien JKN & Petugas Loket Faskes',
    purpose: 'Melihat dokumen ringkasan rujukan digital dan kode token perantara untuk verifikasi kedatangan',
    effect: 'Menampilkan lembar tiket digital dan barcode QR berisi kode token perantara acak tanpa data NIK mentah',
    limit: 'Tiket ini adalah tiket simulasi lokal PETA-JKN, bukan Surat Eligibilitas Peserta (SEP) resmi rumah sakit',
    term: { 
      title: 'E-Boarding Pass & QR Token Perantara', 
      exp: 'Dokumen digital rujukan yang memuat kode token perantara acak untuk identifikasi simulasi kedatangan tanpa memaparkan data pribadi mentah.' 
    },
    icon: Ticket,
    preferredPlacement: 'bottom'
  },
  {
    tab: 'admission',
    targetSelector: '[data-tour="kiosk-scanner-box"]',
    fallbackSelector: '[data-tour="kiosk-hospital-select"]',
    title: '14. Kiosk Admisi RS Mandiri (Fast-Track)',
    menuBadge: 'Kiosk Admisi',
    content: 'Simulasi anjungan pendaftaran mandiri cepat di rumah sakit tujuan untuk memvalidasi kedatangan pasien rujukan simulasi secara instan.',
    user: 'Petugas Admisi RS / Pasien Hadir di RS Tujuan',
    purpose: 'Memvalidasi kehadiran fisik pasien di rumah sakit rujukan dan mengonfirmasi kedatangan rujukan',
    effect: 'Memvalidasi kode token perantara atau kode tiket pada database simulasi dan mencatat waktu admisi kedatangan',
    limit: 'Anjungan beroperasi pada database simulasi lokal PETA-JKN; belum terintegrasi ke sistem antrean loket operasional SIMRS faskes',
    term: { 
      title: 'Fast-Track Check-In Simulasi', 
      exp: 'Konsep percepatan admisi mandiri di rumah sakit rujukan berbasis pemindaian token digital simulasi untuk mengurai antrean loket pendaftaran.' 
    },
    icon: Scan,
    preferredPlacement: 'bottom'
  },
  {
    tab: 'capacity',
    targetSelector: '[data-tour="capacity-table"]',
    fallbackSelector: '[data-tour="capacity-safeguard"]',
    title: '15. Monitoring Kapasitas, BOR & SIRANAP',
    menuBadge: 'Monitoring BOR',
    content: 'Transparansi keterisian tempat tidur (BOR), inventori tempat tidur rawat inap SIRANAP Kemenkes per kelas, dan sisa kuota poli faskes skenario simulasi Kudus.',
    user: 'Dinas Kesehatan, BPJS Watcher, & Manajemen RS',
    purpose: 'Memantau distribusi beban layanan rumah sakit dan inventori tempat tidur rawat inap secara transparan',
    effect: 'Menampilkan tabel komparatif BOR, kuota poli, inventori tempat tidur SIRANAP per kelas, safeguard 85%, serta log audit transaksi simulasi',
    limit: 'Data bersumber dari simulasi lokal skenario Kudus & modul SIRANAP dual-mode; ketersediaan fisik kamar tetap wajib dikonfirmasi ke rumah sakit',
    term: { 
      title: 'BOR & SIRANAP Dual-Mode', 
      exp: 'BOR mengukur persentase keterisian total RS. Modul SIRANAP menyajikan data tempat tidur per kelas rawat inap (Kelas I, II, III, ICU, VIP, Isolasi) dengan circuit breaker dan safeguard 85%.' 
    },
    icon: BarChart3,
    preferredPlacement: 'top'
  },
  {
    tab: null,
    targetSelector: '[data-tour="assistant-launcher"]',
    fallbackSelector: '.assistant-launcher',
    title: '16. Asisten Bantuan AI Cerdas (Gemini)',
    menuBadge: 'Asisten AI',
    content: 'Pemandu cerdas bertenaga AI Gemini di pojok kanan bawah dengan guardrail regulasi ketat untuk konsultasi tata kelola rujukan dan panduan sistem.',
    user: 'Tenaga Medis, Petugas FKTP, & Penguji Sistem',
    purpose: 'Konsultasi interaktif seputar regulasi rujukan BPJS, formula DWS, dan navigasi fitur aplikasi',
    effect: 'Membuka jendela dialog tanya-jawab bertenaga AI Gemini dengan fallback mesin pengetahuan lokal yang selalu aktif',
    limit: 'Asisten AI difungsikan murni untuk navigasi dan edukasi regulasi; tidak melayani konsultasi diagnosis medis mandiri',
    term: { 
      title: 'Grounded AI Guardrail', 
      exp: 'Pembatasan ketat pada model AI agar menjawab hanya berdasarkan basis pengetahuan sistem dan aturan rujukan resmi.' 
    },
    icon: MessageCircle,
    preferredPlacement: 'left'
  },
  {
    tab: 'doctor',
    targetSelector: '[data-tour="guide-tour-btn"]',
    fallbackSelector: '[data-tour="portal-header"]',
    title: '17. Eksplorasi Selesai & Panduan Siap Pakai',
    menuBadge: 'Portal FKTP',
    content: 'Anda telah memahami seluruh alur rujukan PETA-JKN: dari penyusunan rujukan FKTP, e-boarding pass, anjungan admisi RS, monitoring BOR, hingga asisten AI. Anda dapat membuka kembali panduan ini kapan saja melalui tombol "Tur Interaktif" atau "Panduan & FAQ".',
    user: 'Seluruh Pengguna Sistem',
    purpose: 'Menyelesaikan tur dan kembali ke alur kerja mandiri',
    effect: 'Menyimpan status selesai di browser dan menutup spotlight panduan',
    limit: 'Seluruh fungsi sistem siap dicoba secara mandiri tanpa risiko perubahan data operasional riil',
    term: { 
      title: 'Siklus Utuh Rujukan Terarah', 
      exp: 'Integrasi terkoordinasi antara faskes primer, sekunder, pasien, dan pengawas untuk rujukan yang transparan, adil, dan berkualitas.' 
    },
    icon: CheckCircle,
    preferredPlacement: 'bottom'
  }
];

// Helper: Komputasi posisi popover anti-tumpang tindih (Anti-Overlap Placement)
function computePopoverPlacement(targetRect, isMobile, preferred = 'bottom') {
  if (isMobile || !targetRect) {
    return {};
  }

  const headerEl = typeof document !== 'undefined' ? document.querySelector('.app-header') : null;
  const headerHeight = headerEl ? headerEl.offsetHeight : 100;
  const margin = 16;
  const winW = typeof window !== 'undefined' ? window.innerWidth : 1200;
  const winH = typeof window !== 'undefined' ? window.innerHeight : 800;

  const popWidth = Math.min(370, winW - margin * 2);
  const popHeight = Math.min(360, Math.max(220, winH - headerHeight - margin * 2));

  const spaceRight = winW - targetRect.right - margin;
  const spaceLeft = targetRect.left - margin;
  const spaceBelow = winH - targetRect.bottom - margin;
  const spaceAbove = targetRect.top - headerHeight - margin;

  const clampLeft = (l) => Math.max(margin, Math.min(winW - popWidth - margin, l));
  const clampTop = (t) => Math.max(headerHeight + margin, Math.min(winH - popHeight - margin, t));

  // Komputasi top yang selaras secara vertikal di samping elemen target
  const calcSideTop = () => {
    if (targetRect.height >= 160) {
      // Untuk kartu tinggi (seperti Data Administratif Pasien), sejajarkan dengan bagian atas kartu
      return clampTop(targetRect.top - 8);
    }
    // Untuk tombol/elemen ramping (seperti Tombol Cari), posisikan agar tombol sejajar dengan area tengah-atas popover
    const centered = targetRect.top + (targetRect.height / 2) - 80;
    return clampTop(centered);
  };

  // Pada layar pendek (<= 680px), prioritaskan penempatan lateral/samping jika ruang cukup agar tidak memotong tombol popover
  const isShortScreen = winH <= 680;
  if (isShortScreen) {
    if (spaceRight >= 280) {
      return {
        top: calcSideTop(),
        left: targetRect.right + 14,
        width: Math.min(popWidth, spaceRight - 10)
      };
    }
    if (spaceLeft >= 280) {
      return {
        top: calcSideTop(),
        left: Math.max(margin, targetRect.left - Math.min(popWidth, spaceLeft - 10) - 14),
        width: Math.min(popWidth, spaceLeft - 10)
      };
    }
  }

  // 1. Coba penempatan preferensi jika ruang cukup tanpa menutupi target
  if (preferred === 'right' && spaceRight >= 280) {
    const effectiveWidth = Math.min(popWidth, spaceRight - 10);
    return {
      top: calcSideTop(),
      left: targetRect.right + 14,
      width: effectiveWidth
    };
  }
  if (preferred === 'left' && spaceLeft >= 280) {
    const effectiveWidth = Math.min(popWidth, spaceLeft - 10);
    return {
      top: calcSideTop(),
      left: Math.max(margin, targetRect.left - effectiveWidth - 14),
      width: effectiveWidth
    };
  }
  if (preferred === 'bottom' && spaceBelow >= popHeight) {
    return {
      top: targetRect.bottom + 14,
      left: clampLeft(targetRect.left),
      width: popWidth
    };
  }
  if (preferred === 'top' && spaceAbove >= popHeight) {
    return {
      top: Math.max(headerHeight + margin, targetRect.top - popHeight - 14),
      left: clampLeft(targetRect.left),
      width: popWidth
    };
  }

  // 2. Jika preferensi tidak muat, coba sisi lain yang memiliki ruang aman
  if (spaceRight >= 280) {
    const effectiveWidth = Math.min(popWidth, spaceRight - 10);
    return {
      top: calcSideTop(),
      left: targetRect.right + 14,
      width: effectiveWidth
    };
  }
  if (spaceLeft >= 280) {
    const effectiveWidth = Math.min(popWidth, spaceLeft - 10);
    return {
      top: calcSideTop(),
      left: Math.max(margin, targetRect.left - effectiveWidth - 14),
      width: effectiveWidth
    };
  }
  if (spaceBelow >= popHeight) {
    return {
      top: targetRect.bottom + 14,
      left: clampLeft(targetRect.left),
      width: popWidth
    };
  }
  if (spaceAbove >= popHeight) {
    return {
      top: Math.max(headerHeight + margin, targetRect.top - popHeight - 14),
      left: clampLeft(targetRect.left),
      width: popWidth
    };
  }

  // 3. Fallback: jika elemen lebar/tengah, tempatkan di paruh layar yang berlawanan dari fokus kontrol
  if (targetRect.left > winW / 2) {
    return {
      top: clampTop(targetRect.top),
      left: margin,
      width: Math.min(popWidth, Math.max(260, targetRect.left - margin * 2))
    };
  } else {
    return {
      top: clampTop(targetRect.top),
      left: Math.max(margin, winW - popWidth - margin),
      width: popWidth
    };
  }
}

export default function GuidedTour({ 
  isOpen, 
  onClose, 
  activeTab = 'doctor', 
  onNavigateTab = () => {} 
}) {
  // Sesuai aturan mutlak Rules of Hooks React: Seluruh hook dideklarasikan di level teratas
  const [tourStarted, setTourStarted] = useState(false);
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [targetRect, setTargetRect] = useState(null);
  const [isTargetMissing, setIsTargetMissing] = useState(false);
  const [showTerm, setShowTerm] = useState(false);

  const popoverRef = useRef(null);
  const introModalRef = useRef(null);
  const targetElementRef = useRef(null);
  const lastFocusedElementRef = useRef(null);

  const steps = UNIFIED_TOUR_STEPS;
  const step = steps[currentStepIndex] || steps[0];
  const isFirst = currentStepIndex === 0;
  const isLast = currentStepIndex === steps.length - 1;

  // Reset state saat modal tour dibuka kembali
  useEffect(() => {
    if (isOpen) {
      lastFocusedElementRef.current = document.activeElement;
      setTourStarted(false);
      setCurrentStepIndex(0);
      setTargetRect(null);
      setIsTargetMissing(false);
      setShowTerm(false);
      window.dispatchEvent(new CustomEvent('peta-jkn:close-map-popups'));
    }
  }, [isOpen]);

  useEffect(() => {
    setShowTerm(false);
    if (tourStarted && isOpen) {
      window.dispatchEvent(new CustomEvent('peta-jkn:close-map-popups'));
    }
  }, [currentStepIndex, tourStarted, isOpen]);

  // Posisi dan koordinasi elemen target saat langkah berganti
  const updateTargetPosition = useCallback(() => {
    if (!tourStarted || !isOpen || !step) return;

    // Pastikan tab yang benar aktif
    if (step.tab && step.tab !== activeTab) {
      onNavigateTab(step.tab);
    }

    // Berikan jeda agar rendering DOM selesai (khususnya saat ganti tab)
    const timeoutId = setTimeout(() => {
      let el = document.querySelector(step.targetSelector);
      let missing = false;

      if (!el && step.fallbackSelector) {
        el = document.querySelector(step.fallbackSelector);
        missing = true;
      }

      if (!el) {
        // Fallback terakhir: container utama atau body
        el = document.querySelector('.main-container') || document.body;
        missing = true;
      }

      targetElementRef.current = el;
      setIsTargetMissing(missing);

      if (el) {
        const rect = el.getBoundingClientRect();
        setTargetRect({
          top: rect.top,
          left: rect.left,
          width: rect.width,
          height: rect.height,
          bottom: rect.bottom,
          right: rect.right
        });

        // Anti-overlap scroll: scroll elemen ke area pandang aman di bawah sticky header
        const headerEl = document.querySelector('.app-header');
        const headerH = headerEl ? headerEl.offsetHeight : 100;
        const absTop = rect.top + window.pageYOffset;
        const isMobileScreen = window.innerWidth < 768;

        if (isMobileScreen) {
          const targetY = Math.max(0, absTop - headerH - 16);
          window.scrollTo({ top: targetY, behavior: 'smooth' });
        } else {
          // Jika elemen berada terlalu di atas (tertutup sticky header)
          if (rect.top < headerH + 20) {
            const targetY = Math.max(0, absTop - headerH - 24);
            window.scrollTo({ top: targetY, behavior: 'smooth' });
          } 
          // Jika elemen berada terlalu di bawah viewport, scroll secukupnya agar elemen dan konteks di atasnya tetap terlihat
          else if (rect.bottom > window.innerHeight - 40) {
            const targetY = Math.max(0, absTop - (window.innerHeight - rect.height - 80));
            window.scrollTo({ top: targetY, behavior: 'smooth' });
          }
        }
      }
    }, 120);

    return () => clearTimeout(timeoutId);
  }, [tourStarted, isOpen, step, activeTab, onNavigateTab]);

  useEffect(() => {
    const cleanup = updateTargetPosition();
    return cleanup;
  }, [updateTargetPosition, currentStepIndex]);

  // Listener untuk window resize dan scroll agar spotlight tetap presisi
  useEffect(() => {
    if (!tourStarted || !isOpen) return undefined;

    const handleWindowChange = () => {
      if (targetElementRef.current) {
        const rect = targetElementRef.current.getBoundingClientRect();
        setTargetRect({
          top: rect.top,
          left: rect.left,
          width: rect.width,
          height: rect.height,
          bottom: rect.bottom,
          right: rect.right
        });
      }
    };

    window.addEventListener('resize', handleWindowChange, { passive: true });
    window.addEventListener('scroll', handleWindowChange, { passive: true });

    return () => {
      window.removeEventListener('resize', handleWindowChange);
      window.removeEventListener('scroll', handleWindowChange);
    };
  }, [tourStarted, isOpen]);

  const handleClose = () => {
    onClose();
    if (lastFocusedElementRef.current && typeof lastFocusedElementRef.current.focus === 'function') {
      setTimeout(() => {
        try {
          lastFocusedElementRef.current.focus();
        } catch {
          // ignore focus error
        }
      }, 50);
    }
  };

  const handleComplete = () => {
    try {
      localStorage.setItem('peta_jkn_tour_completed', 'true');
    } catch (err) {
      console.warn('LocalStorage not accessible', err);
    }
    handleClose();
  };

  const handleStartTour = () => {
    setTourStarted(true);
    setCurrentStepIndex(0);
    const firstStep = steps[0];
    if (firstStep?.tab && firstStep.tab !== activeTab) {
      onNavigateTab(firstStep.tab);
    }
  };

  const handleNext = () => {
    if (isLast) {
      handleComplete();
    } else {
      setCurrentStepIndex(prev => prev + 1);
    }
  };

  const handlePrev = () => {
    if (!isFirst) {
      setCurrentStepIndex(prev => prev - 1);
    }
  };

  const handleRestart = () => {
    setCurrentStepIndex(0);
    const firstStep = steps[0];
    if (firstStep?.tab && firstStep.tab !== activeTab) {
      onNavigateTab(firstStep.tab);
    }
  };

  const handleSkipStep = () => {
    if (isLast) {
      handleComplete();
    } else {
      setCurrentStepIndex(prev => prev + 1);
    }
  };

  // Keyboard navigation: Escape (tutup), ArrowRight (next), ArrowLeft (prev)
  useEffect(() => {
    if (!isOpen) return undefined;

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        handleClose();
      } else if (tourStarted) {
        if (e.key === 'ArrowRight') {
          if (!isLast) {
            setCurrentStepIndex(prev => prev + 1);
          }
        } else if (e.key === 'ArrowLeft') {
          if (!isFirst) {
            setCurrentStepIndex(prev => prev - 1);
          }
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, tourStarted, isFirst, isLast]);

  // Early return ditempatkan строго di bawah seluruh eksekusi hooks
  if (!isOpen) return null;

  const StepIcon = step.icon || Compass;

  // =========================================================================
  // FASE 1: INTRO DIALOG TERPADU DENGAN SATU TOMBOL "MULAI TUR"
  // =========================================================================
  if (!tourStarted) {
    return (
      <div 
        className="modal-overlay tour-modal-overlay" 
        role="dialog" 
        aria-modal="true" 
        aria-labelledby="tour-intro-title"
      >
        <div 
          ref={introModalRef}
          className="modal-content tour-intro-content"
          style={{ maxWidth: 580 }}
        >
          {/* Header */}
          <div className="tour-modal-header">
            <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
              <PitaMascot mood="greeting" size={60} />
              <div>
                <span className="tour-step-badge">Panduan Kontekstual Interaktif</span>
                <h3 id="tour-intro-title" className="tour-title">
                  Selamat Datang di PETA-JKN
                </h3>
                <p className="tour-subtitle">
                  Eksplorasi alur rujukan terarah &amp; berkeadilan BPJS Kesehatan
                </p>
              </div>
            </div>
            <button 
              type="button" 
              className="tour-close-btn"
              onClick={handleClose}
              aria-label="Tutup panduan"
            >
              <X size={20} />
            </button>
          </div>

          {/* Intro Body dengan Ringkasan 5 Modul Terpadu */}
          <div className="modal-body tour-intro-body">
            <p style={{ margin: '0 0 14px', fontSize: '0.86rem', color: '#1E293B', lineHeight: 1.55 }}>
              Hai, saya <strong>Pita</strong>! Tur interaktif ini membimbing Anda menjelajahi alur lengkap sistem PETA-JKN langkah demi langkah melalui <strong>penyorotan kontekstual pada elemen antarmuka nyata</strong>.
            </p>

            <div className="tour-overview-box">
              <div className="tour-overview-header">
                <strong>Alur Terpadu 17 Langkah (5 Modul Utama):</strong>
              </div>
              <div className="tour-overview-grid">
                <div className="tour-overview-item">
                  <span className="tour-overview-num">1</span>
                  <div>
                    <strong>Portal Rujukan FKTP (12 Langkah)</strong>
                    <p>Peran nakes, jenis rujukan &amp; formula DWS, poli, alasan klinis, master wilayah, lokasi advisory, tombol cari, peta/tampilan, kartu rekomendasi, dan aksi draf/pengesahan</p>
                  </div>
                </div>
                <div className="tour-overview-item">
                  <span className="tour-overview-num">2</span>
                  <div>
                    <strong>Tiket Pasien (E-Boarding Pass)</strong>
                    <p>Ringkasan rujukan digital, estimasi jadwal &amp; rute, dan kode token perantara simulasi</p>
                  </div>
                </div>
                <div className="tour-overview-item">
                  <span className="tour-overview-num">3</span>
                  <div>
                    <strong>Kiosk Admisi RS Mandiri</strong>
                    <p>Simulasi anjungan pendaftaran cepat (fast-track check-in) di faskes tujuan</p>
                  </div>
                </div>
                <div className="tour-overview-item">
                  <span className="tour-overview-num">4</span>
                  <div>
                    <strong>Monitoring Kapasitas &amp; BOR RS</strong>
                    <p>Transparansi keterisian tempat tidur, kuota rawat jalan, inventori SIRANAP, dan safeguard 85%</p>
                  </div>
                </div>
                <div className="tour-overview-item">
                  <span className="tour-overview-num">5</span>
                  <div>
                    <strong>Asisten Bantuan AI Cerdas</strong>
                    <p>Pemandu cerdas Gemini untuk konsultasi regulasi rujukan dan navigasi sistem</p>
                  </div>
                </div>
              </div>
            </div>

            <div className="tour-intro-notice">
              <ShieldCheck size={18} color="#059669" style={{ flexShrink: 0 }} />
              <div style={{ fontSize: '0.75rem', color: '#065F46', lineHeight: 1.45 }}>
                <strong>Aman &amp; Non-Destruktif:</strong> Tur ini murni edukatif dan memandu antarmuka. Anda dapat melewati langkah kapan saja tanpa risiko mutasi data pasien, penguncian kuota, atau perubahan kapasitas faskes operasional.
              </div>
            </div>
          </div>

          {/* Footer Actions: Satu Tombol Utama "Mulai Tur" */}
          <div className="modal-footer tour-footer">
            <button
              type="button"
              className="btn btn-outline"
              style={{ fontSize: '0.82rem', padding: '8px 16px' }}
              onClick={handleClose}
            >
              Jelajahi Sendiri
            </button>

            <button
              type="button"
              className="btn btn-primary"
              style={{ fontSize: '0.86rem', padding: '8px 24px' }}
              onClick={handleStartTour}
              autoFocus
            >
              <Play size={15} style={{ marginRight: 6 }} />
              <span>Mulai Tur (17 Langkah • ~3-4 Menit)</span>
            </button>
          </div>
        </div>
      </div>
    );
  }

  // =========================================================================
  // FASE 2: SPOTLIGHT COACHMARK & ANTI-OVERLAP POPOVER BERBASIS ELEMEN NYATA
  // =========================================================================

  // Hitung posisi kotak spotlight dengan aman
  const spotStyle = targetRect ? {
    top: Math.max(0, targetRect.top - 8),
    left: Math.max(0, targetRect.left - 8),
    width: Math.max(30, targetRect.width + 16),
    height: Math.max(30, targetRect.height + 16)
  } : {
    top: '20%',
    left: '20%',
    width: 200,
    height: 100
  };

  // Deteksi layar mobile
  const isMobile = typeof window !== 'undefined' && window.innerWidth < 768;

  // Hitung posisi popover yang tidak menutupi elemen target (Anti-Overlap)
  const popoverPlacementStyle = computePopoverPlacement(targetRect, isMobile, step.preferredPlacement);

  return (
    <div 
      className="tour-coachmark-container"
      role="region"
      aria-label="Panduan Interaktif Kontekstual"
      aria-live="polite"
    >
      {/* 1. Backdrop Spotlight Lembut dengan Lubang Sorot Presisi */}
      <div 
        className="tour-spotlight-box" 
        style={spotStyle}
        onClick={(e) => e.stopPropagation()}
      />

      {/* 2. Kartu Popover Penjelasan Kontekstual (Anti-Tumpang Tindih) */}
      <div 
        ref={popoverRef}
        className={`tour-popover-card ${isMobile ? 'mobile-dock' : ''}`}
        style={isMobile ? {} : popoverPlacementStyle}
        role="dialog"
        aria-modal="false"
        aria-labelledby="tour-step-title"
      >
        {/* Top Header */}
        <div className="tour-popover-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span className="tour-popover-step-pill">
              Langkah {currentStepIndex + 1} dari {steps.length}
            </span>
            {step.menuBadge && (
              <span className="tour-popover-tab-pill">
                {step.menuBadge}
              </span>
            )}
          </div>
          <button 
            type="button" 
            className="tour-popover-close"
            onClick={handleClose}
            aria-label="Tutup panduan"
            title="Tutup panduan (Esc)"
          >
            <X size={16} />
          </button>
        </div>

        {/* Content Body */}
        <div className="tour-popover-body">
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10, marginBottom: 8 }}>
            <div className="tour-popover-icon-box">
              <StepIcon size={18} color="#0066B3" />
            </div>
            <div>
              <h4 id="tour-step-title" className="tour-popover-title">
                {step.title}
              </h4>
            </div>
          </div>

          <p className="tour-popover-text">
            {step.content}
          </p>

          {/* Kotak 4 Jawaban Terstruktur: Pengguna, Tujuan, Efek, Batasan */}
          {(step.user || step.purpose || step.effect || step.limit) && (
            <div className="tour-q-box">
              {step.user && (
                <div className="tour-q-row">
                  <span className="tour-q-label">👤 Siapa Pengguna:</span>
                  <span className="tour-q-val">{step.user}</span>
                </div>
              )}
              {step.purpose && (
                <div className="tour-q-row">
                  <span className="tour-q-label">🎯 Untuk Apa:</span>
                  <span className="tour-q-val">{step.purpose}</span>
                </div>
              )}
              {step.effect && (
                <div className="tour-q-row">
                  <span className="tour-q-label">⚙️ Efek Teknis:</span>
                  <span className="tour-q-val">{step.effect}</span>
                </div>
              )}
              {step.limit && (
                <div className="tour-q-row tour-q-limit">
                  <span className="tour-q-label">⚠️ Batasan Sistem:</span>
                  <span className="tour-q-val">{step.limit}</span>
                </div>
              )}
            </div>
          )}

          {/* Collapsible Definisi Istilah Teknis */}
          {step.term && (
            <div className="tour-term-box">
              <button 
                type="button" 
                className="tour-term-toggle"
                onClick={() => setShowTerm(prev => !prev)}
                aria-expanded={showTerm}
              >
                <span>📖 Istilah: <strong>{step.term.title}</strong></span>
                <span style={{ fontSize: '0.72rem', marginLeft: 'auto' }}>
                  {showTerm ? '▲ Sembunyikan' : '▼ Pelajari Istilah'}
                </span>
              </button>
              {showTerm && (
                <div className="tour-term-content">
                  {step.term.exp}
                </div>
              )}
            </div>
          )}

          {isTargetMissing && (
            <div className="tour-popover-missing-notice">
              <span style={{ fontSize: '0.85rem' }}>ℹ️</span>
              <span>
                Elemen ini akan aktif setelah tindakan sebelumnya dilakukan. Anda dapat menekan <strong>Lanjut</strong> atau <strong>Lewati Langkah</strong> untuk meneruskan tur.
              </span>
            </div>
          )}

          {step.tip && (
            <div className="tour-popover-tip">
              <span className="tour-popover-tip-icon">💡</span>
              <span>{step.tip}</span>
            </div>
          )}
        </div>

        {/* Footer Navigation */}
        <div className="tour-popover-footer" style={{ flexWrap: 'wrap', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            {/* Step Dots Indicator */}
            <div className="tour-popover-dots">
              {steps.map((_, idx) => (
                <button
                  key={idx}
                  type="button"
                  className={`tour-popover-dot ${idx === currentStepIndex ? 'active' : ''} ${idx < currentStepIndex ? 'completed' : ''}`}
                  onClick={() => setCurrentStepIndex(idx)}
                  title={`Loncat ke langkah ${idx + 1}`}
                  aria-label={`Langkah ${idx + 1}`}
                />
              ))}
            </div>

            <button
              type="button"
              className="btn btn-outline"
              onClick={handleRestart}
              title="Mulai ulang tur dari langkah pertama"
              aria-label="Mulai ulang tur dari langkah pertama"
              style={{
                fontSize: '0.72rem',
                padding: '3px 8px',
                color: '#475569',
                borderColor: '#CBD5E1',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '3px'
              }}
            >
              <RotateCcw size={11} />
              <span>Mulai Ulang</span>
            </button>
          </div>

          <div style={{ display: 'flex', gap: 6, alignItems: 'center', marginLeft: 'auto' }}>
            <button
              type="button"
              className="btn btn-ghost"
              onClick={handleSkipStep}
              title="Lewati langkah ini dan lanjut ke langkah berikutnya"
              style={{ 
                fontSize: '0.74rem', 
                padding: '4px 6px', 
                color: '#64748B',
                background: 'transparent',
                border: 'none',
                cursor: 'pointer'
              }}
            >
              Lewati Langkah
            </button>

            <button
              type="button"
              className="btn btn-secondary"
              onClick={handlePrev}
              disabled={isFirst}
              style={{ 
                opacity: isFirst ? 0.35 : 1, 
                fontSize: '0.76rem', 
                padding: '4px 9px',
                cursor: isFirst ? 'not-allowed' : 'pointer'
              }}
              aria-label="Kembali ke langkah sebelumnya"
            >
              <ArrowLeft size={12} style={{ marginRight: 3 }} />
              <span>Sebelumnya</span>
            </button>

            <button
              type="button"
              className="btn btn-primary"
              onClick={handleNext}
              style={{ fontSize: '0.76rem', padding: '4px 12px' }}
              autoFocus
            >
              <span>{isLast ? 'Selesai' : 'Lanjut'}</span>
              {isLast ? (
                <CheckCircle size={13} style={{ marginLeft: 4 }} />
              ) : (
                <ArrowRight size={13} style={{ marginLeft: 4 }} />
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
