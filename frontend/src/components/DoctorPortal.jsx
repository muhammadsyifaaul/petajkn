import React, { useState, useEffect, useRef } from 'react';
import { 
  fetchFKTPList, 
  fetchRecommendations, 
  createReferral,
  fetchRegions,
  fetchServices,
  fetchDirectoryFacilities,
  fetchDirectoryRegencies,
  fetchReferralReasonCodes,
  explainRank
} from '../api';
import GoogleMapComponent from './GoogleMapComponent';
import GuidedTour from './GuidedTour';
import InfoButton from './InfoButton';
import { loadGoogleMaps } from '../utils/mapLoader';
import { getFallbackCityCoordinates } from '../utils/cityCoordinates';
import { 
  Stethoscope, 
  Search, 
  ShieldAlert, 
  CheckCircle2, 
  Clock, 
  MapPin, 
  CircleHelp,
  X, 
  Activity, 
  Users, 
  Lock, 
  ArrowRight,
  Compass,
  Info,
  Globe2,
  Navigation,
  Filter,
  RotateCcw,
  Building2,
  Loader2,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Calculator,
  Layers,
  HelpCircle,
  FileText,
  BedDouble,
  Sparkles,
  AlertCircle
} from 'lucide-react';

const FAQ_CATEGORIES = [
  { id: 'ALL', label: 'Semua Kategori' },
  { id: 'ALUR', label: 'Alur & Kewenangan' },
  { id: 'SKOR', label: 'Skor DWS & Kapasitas' },
  { id: 'DATA', label: 'Status Data & Simulasi' },
  { id: 'TIKET', label: 'Tiket, Kiosk & AI' }
];

const FAQ_ITEMS = [
  {
    id: 1,
    category: 'DATA',
    q: '1. Apa perbedaan katalog faskes statis vs faskes simulasi aktif?',
    a: 'Katalog Faskes Statis (Direktori Nasional) adalah basis data referensi faskes publik Kemenkes di seluruh Indonesia yang memuat nama, tipe kelas, alamat, dan status kemitraan dasar. Pada fasilitas berstatus katalog statis, data kapasitas lokal belum terhubung ke prototipe sehingga skor DWS dan reservasi ditiadakan (N/A) demi menjaga integritas data. Sebaliknya, Faskes Simulasi Aktif (Pilot Kabupaten Kudus / Regional) dilengkapi data simulasi kapasitas tempat tidur (BOR), kuota poliklinik, serta rute darat sehingga skor DWS dapat dihitung secara deterministik untuk simulasi pengujian alur rujukan.'
  },
  {
    id: 2,
    category: 'SKOR',
    q: '2. Mengapa faskes luar wilayah/luar Kudus tidak memiliki skor DWS atau kuota?',
    a: 'PETA-JKN mematuhi prinsip kejujuran data. Menampilkan skor DWS atau kuota sintetis untuk fasilitas di luar wilayah percontohan tanpa adanya feed kapasitas lokal yang valid akan menyesatkan klinisi. Oleh karena itu, faskes di luar wilayah pilot ditampilkan apa adanya sebagai pembanding direktori katalog referensi dengan skor DWS dinonaktifkan (N/A).'
  },
  {
    id: 3,
    category: 'ALUR',
    q: '3. Apakah pencarian faskes otomatis membuat rujukan resmi atau memotong kuota RS?',
    a: 'Sama sekali tidak. Proses pencarian kandidat faskes bersifat murni non-destruktif (eksploratif). Mengklik tombol "Cari Kandidat Rumah Sakit" hanya menjalankan kalkulasi matematika DWS dan penyusunan daftar rekomendasi. Sistem tidak pernah membuat rujukan resmi, tidak memotong kuota fasilitas, dan tidak menerbitkan tiket sebelum pengguna secara sadar mengklik tombol aksi pembuatan Draf (Petugas FKTP) atau Pengesahan Simulasi (Dokter DPJP).'
  },
  {
    id: 4,
    category: 'DATA',
    q: '4. Mengapa estimasi waktu tempuh menggunakan label heuristik/garis lurus saat API rute tidak aktif?',
    a: 'Ketika Google Routes API tidak aktif, kuota API habis, atau koneksi jaringan terputus, sistem beralih ke metode fallback estimasi geometris berbasis garis lurus (Haversine) yang dikoreksi faktor belokan jalan raya perkotaan (detour factor 1.35x @ 25 km/jam). Sistem memberi label jujur "Estimasi demo berbasis garis lurus / heuristik (Faktor Belokan 1.35x @ 25 km/jam; Bukan Navigasi Jalan Riil)" untuk menegaskan bahwa waktu tempuh tersebut adalah estimasi kasar demo dan tidak memperhitungkan kondisi kemacetan riil atau penyeberangan.'
  },
  {
    id: 5,
    category: 'DATA',
    q: '5. Apakah data keterisian tempat tidur (BOR/SIRANAP) terhubung langsung ke SIMRS rumah sakit?',
    a: 'Tidak. Seluruh data kapasitas rawat inap, BOR, dan ketersediaan tempat tidur yang ditampilkan saat ini bersumber dari database simulasi lokal prototipe PETA-JKN, bukan koneksi live langsung ke SIMRS rumah sakit maupun feed produksi SIRANAP Kemenkes. Angka tempat tidur ini ditujukan untuk demonstrasi logika penyeimbangan beban (load-balancing). Dokter dan petugas perujuk WAJIB melakukan konfirmasi telepon langsung ke rumah sakit tujuan sebelum merujuk pasien rawat inap.'
  },
  {
    id: 6,
    category: 'ALUR',
    q: '6. Apa yang harus dilakukan jika tombol Cari Faskes terkunci / disabled?',
    a: 'Tombol "Cari Kandidat Rumah Sakit" dinonaktifkan secara aman jika salah satu prasyarat rujukan belum terpenuhi: (1) Data FKTP sedang dimuat — tunggu hingga proses selesai; (2) Fasilitas Pengirim (FKTP) belum dipilih — pilih FKTP asal rujukan terlebih dahulu; (3) Spesialisasi / Layanan Tujuan belum dipilih; atau (4) Wilayah belum memiliki FKTP terdaftar — klik tombol "Gunakan Titik Pin Bebas" pada banner interaktif untuk menetapkan titik tolak simulasi pada peta, atau klik "Reset Kudus" untuk kembali ke wilayah percontohan.'
  },
  {
    id: 7,
    category: 'SKOR',
    q: '7. Mengapa RS tujuan yang sangat jauh (>250 km) tidak dapat dipilih untuk rujukan darat operasional?',
    a: 'Berdasarkan batas aman logistik ambulans dan rujukan darat, fasilitas yang berada di luar radius operasional darat (>250 km atau lintas pulau) dikelompokkan secara terpisah sebagai "Pembanding Katalog — Bukan Opsi Rujukan Operasional". Sistem tidak memberikan peringkat rujukan darat kompetitif atau skor DWS pada fasilitas tersebut guna mencegah bias pemilihan rujukan darat yang tidak realistis secara waktu tempuh dan keselamatan pasien.'
  },
  {
    id: 8,
    category: 'ALUR',
    q: '8. Kapan persetujuan manual (override) dokter diperlukan dalam proses rujukan?',
    a: 'Persetujuan manual dan justifikasi klinis tertulis dari Dokter DPJP wajib dilakukan dalam dua kondisi utama: (1) Saat DPJP memutuskan memilih rumah sakit alternatif di luar rekomendasi peringkat #1 (misal pertimbangan rekam medis spesialis sebelumnya); (2) Saat rujukan darurat ke fasilitas berstatus overcapacity (BOR ≥85%) mutlak harus dilakukan karena merupakan satu-satunya fasilitas terdekat yang memiliki sarana penyelamatan jiwa (life-saving). Tindakan override mencatat alasan klinis ke audit trail sistem.'
  },
  {
    id: 9,
    category: 'ALUR',
    q: '9. Apa perbedaan antara draf rujukan, verifikasi klinis, dan e-boarding pass final?',
    a: 'Ketiganya mencerminkan pemisahan kewenangan tata kelola: (1) Draf Rujukan: Dibuat oleh Petugas FKTP sebagai usulan administratif awal; belum memotong kuota dan belum berlaku sebagai izin rujukan; (2) Verifikasi Klinis: Pemeriksaan indikasi medis, diagnosis, dan validasi fasilitas tujuan yang dilakukan secara mutlak oleh Dokter DPJP; (3) E-Boarding Pass Final: Tiket digital ber-QR token unik yang diterbitkan setelah pengesahan DPJP, memiliki masa berlaku simulasi (TTL 120 menit) untuk validasi check-in mandiri di Kiosk Admisi RS tujuan.'
  },
  {
    id: 10,
    category: 'DATA',
    q: '10. Apakah PETA-JKN dapat digunakan langsung untuk rujukan operasional riil faskes saat ini?',
    a: 'Tidak. PETA-JKN berstatus prototipe Clinical Decision Support System (CDSS) dan inovasi riset untuk BPJS Healthkathon. Sistem saat ini beroperasi menggunakan data simulasi terkontrol dan belum terintegrasi secara resmi ke bridging API PCare BPJS, VClaim BPJS, maupun SIMRS rumah sakit secara nasional. Seluruh penerbitan surat rujukan resmi dan klaim pembiayaan jaminan kesehatan tetap wajib diproses melalui kanal resmi BPJS Kesehatan yang berlaku.'
  },
  {
    id: 11,
    category: 'ALUR',
    q: '11. Apakah pilihan peran (Dokter DPJP vs Petugas FKTP) merupakan sistem autentikasi / login resmi?',
    a: 'Bukan. Pilihan peran di antarmuka hanyalah simulasi konteks kerja untuk menguji tata kelola rujukan. Mode Dokter DPJP menyimulasikan kewenangan klinis penuh (penelaahan dan pengesahan rujukan), sedangkan Petugas FKTP menyimulasikan penyiapan draf administratif yang belum memotong kuota dan membutuhkan pengesahan medis DPJP.'
  },
  {
    id: 12,
    category: 'ALUR',
    q: '12. Mengapa titik awal rute rujukan selalu dihitung dari FKTP, bukan lokasi pasien?',
    a: 'Sesuai regulasi sistem rujukan berjenjang BPJS Kesehatan, rujukan medis secara administratif diterbitkan dan diberangkatkan dari fasilitas perujuk resmi (FKTP). Fitur "Lokasi Pasien Advisory" (GPS / Nama Kota) hanya berfungsi sebagai alat bantu untuk mempermudah pencarian FKTP terdekat di sekitar posisi pasien, bukan menjadi asal rute rujukan ke rumah sakit.'
  },
  {
    id: 13,
    category: 'SKOR',
    q: '13. Bagaimana formula Dynamic Weighted Scoring (DWS) dihitung secara matematis?',
    a: 'Skor DWS dihitung secara transparan berbasis aturan deterministik sesuai jenis rujukan: (1) Rawat Jalan: 35% Kuota Poli + 35% Waktu Tempuh ETA + 30% Kapasitas Bed (BOR); (2) Rawat Inap: 60% Kapasitas Bed (BOR) + 40% Waktu Tempuh ETA (kuota poli tidak dinilai); (3) Gawat Darurat: 70% Waktu Tempuh ETA + 30% Kapasitas Bed (BOR) (prioritas mutlak akses cepat IGD; kuota poli tidak dinilai).'
  },
  {
    id: 14,
    category: 'SKOR',
    q: '14. Apa perbedaan antara Kuota Poli, BOR, dan Ketersediaan Kamar Inap?',
    a: 'Ketiganya adalah metrik operasional yang berbeda: Kuota Poli adalah slot antrean terjadwal dokter spesialis rawat jalan; BOR (Bed Occupancy Rate) adalah persentase total tempat tidur rumah sakit yang terisi; sedangkan Ketersediaan Kamar Inap adalah estimasi fisik tempat tidur bangsal/ICU yang belum terisi. Nilai BOR <85% menunjukkan kapasitas aman keseluruhan, tetapi BUKAN jaminan pasti tersedianya kamar kelas tertentu.'
  },
  {
    id: 15,
    category: 'SKOR',
    q: '15. Apa itu mekanisme Safeguard Overcapacity (BOR >= 85%)?',
    a: 'Jika angka BOR rumah sakit mencapai atau melampaui 85%, sistem secara otomatis mengunci rekomendasi rumah sakit tersebut ke skor 0.0 dan memblokir pembuatan reservasi. Mekanisme ini melindungi keselamatan pasien dari risiko penolakan serta mencegah kelebihan beban (overcapacity) pada rumah sakit rujukan.'
  },
  {
    id: 16,
    category: 'SKOR',
    q: '16. Mengapa status kesiapan IGD tidak disimpulkan dari angka BOR dan wajib konfirmasi telepon?',
    a: 'BOR (Bed Occupancy Rate) adalah metrik keterisian tempat tidur rawat inap rumah sakit secara agregat, bukan indikator jam operasional, kesiapan dokter jaga, atau ketersediaan bed triase IGD secara real-time. Sistem PETA-JKN belum terhubung ke feed live triase IGD RS. Angka BOR <85% hanya menandakan kapasitas bangsal RS secara umum belum overcapacity, sedangkan BOR ≥85% memicu safeguard pemblokiran darurat. Oleh karena itu, FKTP/DPJP WAJIB segera menghubungi IGD rumah sakit tujuan via telepon untuk koordinasi pra-hospital dan memastikan kesiapan penanganan pasien.'
  },
  {
    id: 17,
    category: 'DATA',
    q: '17. Bagaimana perlindungan data pribadi pasien diterapkan sesuai UU PDP No. 27/2022?',
    a: 'PETA-JKN menerapkan arsitektur Privacy by Design. Sistem hanya memproses identitas pseudonim (misal: ID Rekam Medis contoh). Sistem melarang keras penginputan dan penyimpanan NIK KTP atau Nomor Kartu BPJS mentah pada database dan transmisi jaringan publik.'
  },
  {
    id: 18,
    category: 'TIKET',
    q: '18. Apa fungsi dari modul Tiket Pasien (E-Boarding Pass) dan masa berlaku TTL 120 Menit?',
    a: 'Tiket Pasien menyajikan ringkasan rujukan digital, estimasi waktu tempuh, instruksi rujukan, serta kode token perantara simulasi untuk pengujian admisi di RS tujuan. Kuota yang ditahan sementara memiliki masa berlaku 120 menit; jika pasien tidak check-in di Kiosk RS hingga batas waktu berakhir, kuota otomatis dipulihkan kembali ke database (expired recovery) untuk mencegah kebocoran kuota.'
  },
  {
    id: 19,
    category: 'TIKET',
    q: '19. Apa fungsi dari modul Kiosk Admisi RS?',
    a: 'Kiosk Admisi menyimulasikan anjungan pendaftaran mandiri (fast-track check-in) di rumah sakit tujuan. Pengguna memasukkan kode token atau memindai QR token untuk menyimulasikan validasi kedatangan dan mencatat riwayat pada audit trail sistem.'
  },
  {
    id: 20,
    category: 'TIKET',
    q: '20. Apa peran dan batasan Asisten Bantuan AI (Gemini) pada sistem ini?',
    a: 'Asisten Gemini bertindak secara ketat sebagai pemandu navigasi aplikasi, penjelas formula DWS, dan penjawab tata kelola teknis. Asisten AI dipagari (guardrailed) agar TIDAK memberikan diagnosis penyakit, triase klinis mandiri, atau rekomendasi terapi medis.'
  }
];

// REFERRAL_REASON_TEMPLATES removed — replaced by structured kode_alasan radio buttons (Task 1 PHASE 4)
// Kept as empty export to avoid breaking any external import references.
export const REFERRAL_REASON_TEMPLATES = {};

export default function DoctorPortal({ 
  onReferralSuccess, 
  onNavigateTab, 
  onOpenTour,
  activeCommandFilter,
  onClearCommandFilter
}) {
  // Request ID ref for preventing race conditions in async recommendation queries
  const searchReqIdRef = useRef(0);
  const fktpReqIdRef = useRef(0);
  const catalogReqIdRef = useRef(0);
  const catalogRegenciesReqIdRef = useRef(0);
  const patientCityReqIdRef = useRef(0);
  const guideCloseButtonRef = useRef(null);
  const [guideOpen, setGuideOpen] = useState(false);
  const [tourOpen, setTourOpen] = useState(false);
  const [viewMode, setViewMode] = useState('both'); // 'both' | 'list' | 'map'
  const [patientLocOpen, setPatientLocOpen] = useState(false);
  const [destFilterOpen, setDestFilterOpen] = useState(false);
  const [expandedDetails, setExpandedDetails] = useState({});
  const [commandNotice, setCommandNotice] = useState(null);
  const [mobileSection, setMobileSection] = useState('all'); // 'all' | 'form' | 'map' | 'results'

  // Regional & Directory Hierarchy
  const [regionsData, setRegionsData] = useState({ provinces: [], demo_scope: '', national_scaling_note: '' });
  const [regionsLoading, setRegionsLoading] = useState(true);
  const [regionsError, setRegionsError] = useState('');
  const [selectedProvinceCode, setSelectedProvinceCode] = useState('JT');
  const [selectedRegencyName, setSelectedRegencyName] = useState('Kabupaten Kudus');
  
  // Service Catalog
  const [servicesList, setServicesList] = useState([]);
  const [selectedServiceCode, setSelectedServiceCode] = useState('POLI_JANTUNG');

  // Patient Location (Advisory Helper)
  const [patientLocation, setPatientLocation] = useState(null);
  const [patientCityQuery, setPatientCityQuery] = useState('');
  const [patientCitySearchOpen, setPatientCitySearchOpen] = useState(false);
  const [patientCityHighlightedIndex, setPatientCityHighlightedIndex] = useState(-1);
  const [patientCityStatus, setPatientCityStatus] = useState('IDLE');
  const [patientCityMessage, setPatientCityMessage] = useState('');
  const [gpsStatus, setGpsStatus] = useState('IDLE'); // IDLE, LOCATING, SUCCESS, DENIED, ERROR
  const [gpsMessage, setGpsMessage] = useState('');

  // Referring FKTP
  const [fktpList, setFktpList] = useState([]);
  const [fktpLoading, setFktpLoading] = useState(true);
  const [fktpError, setFktpError] = useState('');
  const [fktpReloadTrigger, setFktpReloadTrigger] = useState(0);
  const [fktpSearchQuery, setFktpSearchQuery] = useState('');
  const [selectedFktpCode, setSelectedFktpCode] = useState('');
  const [customPinCoordinates, setCustomPinCoordinates] = useState(null);
  const [customPinName, setCustomPinName] = useState('Titik Pin Simulasi Bebas');
  const [ambulanceCoordinates, setAmbulanceCoordinates] = useState(null);
  const [ambulanceLocating, setAmbulanceLocating] = useState(false);
  const [ambulanceLocationError, setAmbulanceLocationError] = useState('');
  
  // Destination Hospital Filters (National Directory & Regional Selection)
  const [destProvince, setDestProvince] = useState('');
  const [destRegency, setDestRegency] = useState('');
  const [hospSearchQuery, setHospSearchQuery] = useState('');
  const [bpjsOnlyFilter, setBpjsOnlyFilter] = useState(false);
  
  // Clinical Referral Context & Role
  const [actorRole, setActorRole] = useState('DOKTER_FKTP'); // 'DOKTER_FKTP' | 'PETUGAS_FKTP'
  const [referralType, setReferralType] = useState('RAWAT_JALAN'); // 'RAWAT_JALAN' | 'RAWAT_INAP' | 'GAWAT_DARURAT'
  // Task 1 PHASE 4: structured referral reason (replaces free-text referralReason)
  const [kodeAlasan, setKodeAlasan] = useState('');           // enum value — NO default; user must actively choose
  const [butirPendukung, setButirPendukung] = useState('');   // conditional text for LAINNYA / PERMINTAAN_PASIEN
  const [alasanOptions, setAlasanOptions] = useState([]);     // fetched from GET /api/referrals/meta/alasan-kode
  const [alasanLoading, setAlasanLoading] = useState(false);
  // Deprecated free-text kept only so handleReferralTypeChange compiles; no longer rendered or sent
  const referralReason = '';
  const setReferralReason = () => {};
  const [patientId, setPatientId] = useState('SIMULASI-PASIEN-DEMO');
  const [diagnosis, setDiagnosis] = useState('Simulasi klinis: Evaluasi rujukan terarah');
  const [doctorName, setDoctorName] = useState('dr. Simulasi Dokter DPJP');

  const [dismissedContradiction, setDismissedContradiction] = useState(false);

  const handleReferralTypeChange = (newType) => {
    setReferralType(newType);
    setDismissedContradiction(false);
    // kodeAlasan is NOT auto-reset when type changes — doctor must consciously choose again
    // (free-text template logic removed in Task 1 PHASE 4)
  };

  const getClinicalContradiction = () => {
    if (!referralReason || dismissedContradiction) return null;
    const lower = referralReason.toLowerCase();
    
    const emergencyKeywords = [
      'gawat', 'darurat', 'sesak napas', 'sesak nafas', 'sesak berat',
      'syok', 'shock', 'penurunan kesadaran', 'tidak sadar', 'koma',
      'henti jantung', 'henti napas', 'perdarahan masif', 'perdarahan hebat',
      'kejang', 'infark', 'serangan jantung'
    ];
    
    const routineKeywords = [
      'kontrol rutin', 'rujukan berkala', 'perpanjangan obat',
      'stabil tanpa keluhan', 'evaluasi rutin', 'resep rutin', 'konsultasi terencana'
    ];
    
    if (referralType === 'RAWAT_JALAN') {
      const match = emergencyKeywords.find(k => lower.includes(k));
      if (match) {
        return {
          type: 'EMERGENCY_IN_OUTPATIENT',
          keyword: match,
          suggestedType: 'GAWAT_DARURAT',
          message: `Alasan rujukan memuat indikasi gawat darurat ("${match}"), namun jenis rujukan terpilih adalah Rawat Jalan.`
        };
      }
    } else if (referralType === 'GAWAT_DARURAT') {
      const match = routineKeywords.find(k => lower.includes(k));
      if (match) {
        return {
          type: 'ROUTINE_IN_EMERGENCY',
          keyword: match,
          suggestedType: 'RAWAT_JALAN',
          message: `Alasan rujukan memuat indikasi kontrol rutin/terjadwal ("${match}"), namun jenis rujukan terpilih adalah Gawat Darurat.`
        };
      }
    }
    return null;
  };

  // Inpatient bed simulation accordion toggle state per hospital card
  const [expandedBedSims, setExpandedBedSims] = useState({});

  // Task 1 PHASE 4: fetch structured reason codes from API on component mount
  useEffect(() => {
    let mounted = true;
    setAlasanLoading(true);
    fetchReferralReasonCodes()
      .then(data => {
        if (mounted && Array.isArray(data?.kode_alasan_options)) {
          setAlasanOptions(data.kode_alasan_options);
        }
      })
      .catch(() => {
        // Fallback static options if API unavailable (mirrors backend enum exactly)
        if (mounted) setAlasanOptions([
          { value: 'LAYANAN_HANYA_DI_TUJUAN',                   label: 'Layanan hanya tersedia di faskes tujuan',                description: 'Spesialisasi/layanan tidak ada di faskes lain dalam radius pilihan.' },
          { value: 'ALTERNATIF_TANPA_LAYANAN_ATAU_KUOTA',       label: 'Semua alternatif tidak punya layanan atau kuota habis',  description: 'Faskes alternatif tidak menyediakan layanan ini, atau semua kuotanya sudah penuh.' },
          { value: 'KAPASITAS_ALTERNATIF_PENUH_ATAU_DATA_USANG', label: 'Kapasitas alternatif penuh atau data terlalu usang',     description: 'BOR faskes alternatif di atas ambang batas, atau data kapasitas sudah > 12 jam.' },
          { value: 'TENAGA_ATAU_ALAT_ALTERNATIF_TIDAK_TERSEDIA', label: 'Tenaga medis/peralatan spesifik tidak tersedia di alternatif', description: 'Dokter spesialis atau peralatan hanya ada di faskes tujuan.' },
          { value: 'GAWAT_DARURAT',    label: 'Kondisi gawat darurat',              description: 'Pasien butuh penanganan segera — dikecualikan dari pengecekan alternatif.' },
          { value: 'PERMINTAAN_PASIEN', label: 'Atas permintaan pasien / keluarga', description: 'Pasien atau keluarga aktif memilih faskes tujuan ini.' },
          { value: 'LAINNYA',          label: 'Lainnya',                            description: 'Alasan di luar kategori di atas. Sertakan keterangan singkat di kolom tambahan.' },
        ]);
      })
      .finally(() => { if (mounted) setAlasanLoading(false); });
    return () => { mounted = false; };
  }, []);
  const toggleBedSim = (hospCode) => {
    setExpandedBedSims(prev => ({
      ...prev,
      [hospCode]: !prev[hospCode]
    }));
  };

  // Recommendation & Routing Results
  const [loading, setLoading] = useState(false);
  const [recommendations, setRecommendations] = useState([]);
  const [selectedHospitalCode, setSelectedHospitalCode] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');
  const [lastRefreshedAt, setLastRefreshedAt] = useState(null);
  const [searchLatencyMs, setSearchLatencyMs] = useState(null);
  const [hasSearched, setHasSearched] = useState(false);
  const [isSearchStale, setIsSearchStale] = useState(false);
  const lastSearchedParamsRef = useRef(null);
  const [guideTab, setGuideTab] = useState('flow');
  const [faqSearchQuery, setFaqSearchQuery] = useState('');
  const [faqActiveCategory, setFaqActiveCategory] = useState('ALL');

  // Modal State for Confirmation
  const [modalOpen, setModalOpen] = useState(false);
  const [targetCandidate, setTargetCandidate] = useState(null);
  const [reserving, setReserving] = useState(false);
  const [reservationSessionKey, setReservationSessionKey] = useState(null);
  const [reservationError, setReservationError] = useState(null);
  // Task 13: Friction Log state — only used when doctor overrides a safeguard-locked hospital
  const [frictionLogJustification, setFrictionLogJustification] = useState('');

  // Task 7: AI Ranking Explainer state — keyed by hospital code
  // { [hospitalCode]: { status: 'idle'|'loading'|'done'|'error', text: string } }
  const [aiExplanations, setAiExplanations] = useState({});

  // Secondary Section: National Directory Catalog Search (Read-only, non-reservable)
  const [catalogSearchQ, setCatalogSearchQ] = useState('');
  const [catalogProvince, setCatalogProvince] = useState('');
  const [catalogRegency, setCatalogRegency] = useState('');
  const [catalogRegenciesList, setCatalogRegenciesList] = useState([]);
  const [catalogHospitalClass, setCatalogHospitalClass] = useState('');
  const [catalogBpjsOnly, setCatalogBpjsOnly] = useState(false);
  const [catalogLoading, setCatalogLoading] = useState(false);
  const [catalogResults, setCatalogResults] = useState([]);
  const [catalogTotal, setCatalogTotal] = useState(0);
  const [catalogSearched, setCatalogSearched] = useState(false);
  const [catalogError, setCatalogError] = useState('');

  useEffect(() => {
    if (!guideOpen) return undefined;
    const previouslyFocused = document.activeElement;
    guideCloseButtonRef.current?.focus();
    const closeOnEscape = (event) => {
      if (event.key === 'Escape') setGuideOpen(false);
    };
    window.addEventListener('keydown', closeOnEscape);
    return () => {
      window.removeEventListener('keydown', closeOnEscape);
      previouslyFocused?.focus?.();
    };
  }, [guideOpen]);

  useEffect(() => {
    if (!modalOpen) return undefined;
    const previouslyFocused = document.activeElement;
    const closeOnEscape = (event) => {
      if (event.key === 'Escape' && !reserving) handleCloseModal();
    };
    window.addEventListener('keydown', closeOnEscape);
    return () => {
      window.removeEventListener('keydown', closeOnEscape);
      previouslyFocused?.focus?.();
    };
  }, [modalOpen, reserving]);

  // If search parameters changed while modal was open, safely dismiss stale modal
  useEffect(() => {
    if (isSearchStale && modalOpen && !reserving) {
      setModalOpen(false);
      setReservationSessionKey(null);
    }
  }, [isSearchStale, modalOpen, reserving]);

  // Load regencies dynamically for secondary catalog search when catalogProvince changes
  useEffect(() => {
    const requestId = ++catalogRegenciesReqIdRef.current;
    async function loadCatalogRegencies() {
      if (!catalogProvince || catalogProvince === 'Semua Provinsi') {
        setCatalogRegenciesList([]);
        setCatalogRegency('');
        return;
      }
      try {
        const regs = await fetchDirectoryRegencies({ province: catalogProvince });
        if (requestId === catalogRegenciesReqIdRef.current) {
          setCatalogRegenciesList(regs || []);
        }
      } catch (err) {
        console.warn('Gagal memuat kabupaten/kota katalog:', err);
        if (requestId === catalogRegenciesReqIdRef.current) {
          setCatalogRegenciesList([]);
        }
      }
    }
    loadCatalogRegencies();
    return () => {
      if (requestId === catalogRegenciesReqIdRef.current) {
        catalogRegenciesReqIdRef.current++;
      }
    };
  }, [catalogProvince]);

  const handleCatalogSearch = async () => {
    const requestId = ++catalogReqIdRef.current;
    setCatalogLoading(true);
    setCatalogError('');
    setCatalogSearched(true);
    try {
      const res = await fetchDirectoryFacilities({
        q: catalogSearchQ.trim() || undefined,
        province: catalogProvince || undefined,
        regencyCity: catalogRegency || undefined,
        hospitalClass: catalogHospitalClass || undefined,
        bpjsOnly: catalogBpjsOnly || undefined,
        limit: 24
      });
      if (requestId !== catalogReqIdRef.current) return;
      setCatalogResults(res.items || []);
      setCatalogTotal(res.total || 0);
    } catch (err) {
      if (requestId !== catalogReqIdRef.current) return;
      setCatalogError('Gagal memuat data katalog: ' + err.message);
      setCatalogResults([]);
      setCatalogTotal(0);
    } finally {
      if (requestId === catalogReqIdRef.current) setCatalogLoading(false);
    }
  };

  const handleCatalogReset = () => {
    catalogReqIdRef.current++;
    catalogRegenciesReqIdRef.current++;
    setCatalogSearchQ('');
    setCatalogProvince('');
    setCatalogRegency('');
    setCatalogRegenciesList([]);
    setCatalogHospitalClass('');
    setCatalogBpjsOnly(false);
    setCatalogResults([]);
    setCatalogTotal(0);
    setCatalogSearched(false);
    setCatalogError('');
    setCatalogLoading(false);
  };

  // 1. Initial Load: Regional Hierarchy and Service Catalog
  const loadMeta = async () => {
    setRegionsLoading(true);
    setRegionsError('');
    try {
      const [regions, services] = await Promise.all([
        fetchRegions().catch((err) => { throw err; }),
        fetchServices().catch(() => [])
      ]);
      if (regions && regions.provinces) {
        setRegionsData(regions);
      }
      if (services && services.length > 0) {
        setServicesList(services);
        setSelectedServiceCode(services[0].code);
      }
    } catch (err) {
      console.warn('Gagal memuat metadata direktori:', err);
      setRegionsError('Gagal memuat master wilayah administratif: ' + (err.message || 'Koneksi terputus'));
    } finally {
      setRegionsLoading(false);
    }
  };

  useEffect(() => {
    loadMeta();
  }, []);

  // Helper: Reset to active Kudus prototype simulation scenario
  const handleResetToKudus = () => {
    searchReqIdRef.current++;
    fktpReqIdRef.current++;
    setLoading(false);
    setSelectedProvinceCode('JT');
    setSelectedRegencyName('Kabupaten Kudus');
    setDestProvince('');
    setDestRegency('');
    setHospSearchQuery('');
    setBpjsOnlyFilter(false);
    setFktpList([]);
    setSelectedFktpCode('');
    setCustomPinCoordinates(null);
    setCustomPinName('Titik Pin Simulasi Bebas');
    setRecommendations([]);
    setSelectedHospitalCode(null);
    setLastRefreshedAt(null);
    setHasSearched(false);
    setIsSearchStale(false);
    lastSearchedParamsRef.current = null;
    setDismissedContradiction(false);
    setErrorMsg('');
    setFktpError('');
    setFktpReloadTrigger(prev => prev + 1);
  };

  const scrollToCatalog = () => {
    const el = document.getElementById('national-catalog-search-section');
    if (el) {
      el.scrollIntoView({ behavior: 'smooth' });
    }
  };

  // Synchronize Command Bar selections with Doctor Portal form parameters
  useEffect(() => {
    if (!activeCommandFilter) return;

    const serviceCode = activeCommandFilter.type === 'service' 
      ? activeCommandFilter.value 
      : activeCommandFilter.serviceCode;

    const referralTypeVal = activeCommandFilter.type === 'referral_type' 
      ? activeCommandFilter.value 
      : activeCommandFilter.referralType;

    const viewModeVal = activeCommandFilter.type === 'view_mode' 
      ? activeCommandFilter.value 
      : activeCommandFilter.viewMode;

    const isReset = activeCommandFilter.type === 'scenario_reset' || activeCommandFilter.resetToKudus;
    const isGuide = activeCommandFilter.type === 'open_guide' || activeCommandFilter.openGuide;

    if (serviceCode) {
      setSelectedServiceCode(serviceCode);
      const sName = servicesList.find(s => s.code === serviceCode)?.name || activeCommandFilter.label || serviceCode;
      const isStale = Boolean(hasSearched && recommendations.length > 0);
      setCommandNotice({
        title: `Spesialisasi Dipilih: ${sName}`,
        detail: isStale
          ? 'Parameter layanan/poliklinik telah diperbarui. Hasil rekomendasi sebelumnya ditandai usang (stale). Klik "Cari Rekomendasi Faskes" atau "Perbarui Hasil" untuk memuat daftar kandidat terbaru.'
          : 'Parameter layanan/poliklinik telah diperbarui pada formulir rujukan. Klik "Cari Rekomendasi Faskes" untuk memuat daftar kandidat.'
      });
      if (isStale) {
        setIsSearchStale(true);
      }
    } else if (referralTypeVal) {
      handleReferralTypeChange(referralTypeVal);
      const rLabels = {
        'RAWAT_JALAN': 'Rawat Jalan (Terjadwal)',
        'RAWAT_INAP': 'Rawat Inap (Kapasitas Tempat Tidur)',
        'GAWAT_DARURAT': 'Gawat Darurat (Alur Triase IGD)'
      };
      const isStale = Boolean(hasSearched && recommendations.length > 0);
      setCommandNotice({
        title: `Jenis Rujukan Dipilih: ${rLabels[referralTypeVal] || activeCommandFilter.label || referralTypeVal}`,
        detail: isStale
          ? 'Bobot Dynamic Weighted Scoring telah disesuaikan. Hasil rekomendasi sebelumnya ditandai usang (stale). Klik "Perbarui Hasil" untuk menghitung ulang.'
          : 'Bobot Dynamic Weighted Scoring telah disesuaikan. Klik "Cari Rekomendasi Faskes" untuk memperbarui rekomendasi.'
      });
      if (isStale) {
        setIsSearchStale(true);
      }
    } else if (viewModeVal) {
      setViewMode(viewModeVal);
      const vLabels = {
        'both': 'Peta & Daftar Kandidat',
        'list': 'Hanya Daftar Rumah Sakit',
        'map': 'Hanya Peta Geospasial'
      };
      setCommandNotice({
        title: `Mode Tampilan Ruang Kerja: ${vLabels[viewModeVal] || activeCommandFilter.label || viewModeVal}`,
        detail: 'Tampilan peta geospasial dan daftar kandidat telah disesuaikan dengan preferensi Anda.'
      });
    } else if (isReset) {
      handleResetToKudus();
      setCommandNotice({
        title: 'Skenario Reset ke Kabupaten Kudus',
        detail: 'Wilayah percontohan aktif Jawa Tengah - Kab. Kudus telah dipulihkan beserta daftar faskes simulasi.'
      });
    } else if (isGuide) {
      setGuideOpen(true);
    }
  }, [activeCommandFilter, servicesList, hasSearched, recommendations.length]);

  // Listener for custom event to open guide
  useEffect(() => {
    const handleOpenGuide = () => setGuideOpen(true);
    window.addEventListener('peta-jkn:open-guide', handleOpenGuide);
    return () => window.removeEventListener('peta-jkn:open-guide', handleOpenGuide);
  }, []);

  // 2. Load FKTPs whenever region, patient location, or search query changes
  useEffect(() => {
    const requestId = ++fktpReqIdRef.current;
    async function loadFktp() {
      setFktpLoading(true);
      setFktpError('');
      try {
        const provName = regionsData.provinces?.find(p => p.code === selectedProvinceCode)?.name || 'Jawa Tengah';
        const data = await fetchFKTPList({
          province: provName,
          regency: selectedRegencyName,
          q: fktpSearchQuery,
          patientLat: patientLocation?.lat,
          patientLng: patientLocation?.lng
        });
        if (requestId !== fktpReqIdRef.current) return;
        const validList = data || [];
        setFktpList(validList);
        if (validList.length > 0) {
          // Auto-select first FKTP if none selected or if previous selection is not in the list
          setSelectedFktpCode(prev => (prev === 'SIMULATED_USER_PIN' || (prev && validList.some(f => f.code === prev))) ? prev : validList[0].code);
        } else {
          // Keep SIMULATED_USER_PIN if selected; otherwise clear downstream recommendations
          setSelectedFktpCode(prev => {
            if (prev === 'SIMULATED_USER_PIN') return prev;
            searchReqIdRef.current++;
            setLoading(false);
            setRecommendations([]);
            setSelectedHospitalCode(null);
            setLastRefreshedAt(null);
            return '';
          });
        }
      } catch (err) {
        if (requestId !== fktpReqIdRef.current) return;
        setFktpError('Gagal memuat daftar FKTP: ' + err.message);
        setFktpList([]);
        setSelectedFktpCode(prev => {
          if (prev === 'SIMULATED_USER_PIN') return prev;
          searchReqIdRef.current++;
          setLoading(false);
          setRecommendations([]);
          setSelectedHospitalCode(null);
          setLastRefreshedAt(null);
          return '';
        });
      } finally {
        if (requestId === fktpReqIdRef.current) {
          setFktpLoading(false);
        }
      }
    }
    loadFktp();
    return () => {
      if (requestId === fktpReqIdRef.current) {
        fktpReqIdRef.current++;
      }
    };
  }, [selectedProvinceCode, selectedRegencyName, fktpSearchQuery, patientLocation, regionsData.provinces, fktpReloadTrigger]);

  // Derived location, FKTP, and Simulation Mode state
  const isUserPinMode = selectedFktpCode === 'SIMULATED_USER_PIN';
  const isAmbulanceMode = selectedFktpCode === 'LOKASI_AMBULANS';
  const selectedProvince = regionsData.provinces.find(p => p.code === selectedProvinceCode);
  const selectedRegency = selectedProvince?.regencies.find(r => r.name === selectedRegencyName);

  const normalizeCitySearch = (value) => value
    .toLocaleLowerCase('id-ID')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/\b(kabupaten|kota|kab\.)\b/g, ' ')
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim();
  const normalizedPatientCityQuery = normalizeCitySearch(patientCityQuery);
  const patientCityOptions = regionsData.provinces.flatMap(province =>
    (province.regencies || []).map(regency => ({
      name: regency.name,
      provinceName: province.name,
      label: `${regency.name}, ${province.name}`
    }))
  );
  const patientCityMatches = normalizedPatientCityQuery.length < 2 ? [] : patientCityOptions
    .filter(city => normalizeCitySearch(city.label).includes(normalizedPatientCityQuery))
    .slice(0, 8);

  const isCustomPinValid = Boolean(
    customPinCoordinates &&
    typeof customPinCoordinates.lat === 'number' &&
    !isNaN(customPinCoordinates.lat) &&
    typeof customPinCoordinates.lng === 'number' &&
    !isNaN(customPinCoordinates.lng)
  );

  const isAmbulanceValid = Boolean(
    ambulanceCoordinates &&
    typeof ambulanceCoordinates.lat === 'number' &&
    !isNaN(ambulanceCoordinates.lat) &&
    typeof ambulanceCoordinates.lng === 'number' &&
    !isNaN(ambulanceCoordinates.lng)
  );

  const currentFktp = isAmbulanceMode ? (
    isAmbulanceValid ? {
      code: 'LOKASI_AMBULANS',
      name: 'Posisi Unit Ambulans (GPS Lapangan)',
      address: `Koordinat Ambulans: ${ambulanceCoordinates.lat.toFixed(5)}, ${ambulanceCoordinates.lng.toFixed(5)} (Interaktif Peta / GPS Lapangan)`,
      province: selectedProvince?.name || 'DKI Jakarta',
      regency_city: selectedRegencyName || 'Posisi Bergerak Ambulans',
      location: {
        type: 'Point',
        coordinates: [ambulanceCoordinates.lng, ambulanceCoordinates.lat]
      },
      origin_type: 'LOKASI_AMBULANS',
      is_simulation: true
    } : null
  ) : isUserPinMode ? (
    isCustomPinValid ? {
      code: 'SIMULATED_USER_PIN',
      name: customPinName || 'Titik Pin Simulasi Bebas',
      address: `Koordinat Manual: ${customPinCoordinates.lat.toFixed(5)}, ${customPinCoordinates.lng.toFixed(5)} (Interaktif Peta)`,
      province: selectedProvince?.name || 'DKI Jakarta',
      regency_city: selectedRegencyName || 'Kota Administrasi Jakarta Pusat',
      location: {
        type: 'Point',
        coordinates: [customPinCoordinates.lng, customPinCoordinates.lat]
      },
      origin_type: 'SIMULATED_USER_PIN',
      is_simulation: true
    } : null
  ) : fktpList.find(f => f.code === selectedFktpCode);

  const isOriginReady = Boolean(
    (isAmbulanceMode && isAmbulanceValid) ||
    (isUserPinMode && isCustomPinValid) ||
    (!isAmbulanceMode && !isUserPinMode && !fktpLoading && !fktpError && selectedFktpCode && selectedFktpCode !== 'SIMULATED_USER_PIN' && selectedFktpCode !== 'LOKASI_AMBULANS')
  );
  const canSearch = isOriginReady && !loading;

  const getSearchBlockedReason = () => {
    if (fktpLoading) {
      return {
        type: 'FKTP_LOADING',
        title: 'Memuat Fasilitas Pengirim (FKTP)...',
        message: 'Sedang memuat katalog FKTP resmi untuk wilayah terpilih. Tombol pencarian akan aktif setelah data selesai dimuat.',
        actionText: null,
        actionType: null
      };
    }
    if (fktpError) {
      return {
        type: 'FKTP_ERROR',
        title: 'Gagal Memuat Fasilitas Pengirim',
        message: `Terjadi kendala saat memuat FKTP: ${fktpError}. Anda dapat mencoba memuat ulang atau menggunakan mode titik pin bebas.`,
        actionText: 'Muat Ulang FKTP',
        actionType: 'RELOAD_FKTP'
      };
    }
    if (isAmbulanceMode && !isAmbulanceValid) {
      return {
        type: 'NEED_AMBULANCE_COORDS',
        title: 'Posisi GPS Ambulans Belum Ditentukan',
        message: 'Anda memilih titik asal rute dari Posisi Unit Ambulans. Silakan klik tombol "Deteksi GPS Ambulans" atau klik langsung titik di peta untuk menetapkan koordinat penjemputan armada.',
        actionText: 'Tentukan di Peta',
        actionType: 'SCROLL_MAP'
      };
    }
    if (isUserPinMode && !isCustomPinValid) {
      return {
        type: 'NEED_PIN_COORDS',
        title: 'Titik Pin Simulasi Belum Ditentukan',
        message: 'Anda berada dalam mode titik pin simulasi manual. Klik pada peta di sebelah kanan atau masukkan koordinat (Lat, Lng) pada panel kiri untuk menetapkan titik tolak rute rujukan.',
        actionText: 'Tentukan di Peta',
        actionType: 'SCROLL_MAP'
      };
    }
    if (!isUserPinMode && !isAmbulanceMode && fktpList.length === 0) {
      return {
        type: 'NO_FKTP_IN_REGION',
        title: 'Belum Ada FKTP Terdaftar di Wilayah Ini',
        message: `Perhitungan rekomendasi dan rute resmi memerlukan titik awal FKTP perujuk. Wilayah ${selectedRegencyName || selectedProvince?.name || 'terpilih'} belum memiliki data FKTP pada katalog aktif PETA-JKN. Lokasi pasien saat ini hanya bersifat advisory (opsional) dan tidak menggantikan FKTP perujuk.`,
        actionText: 'Gunakan Titik Pin Bebas',
        actionType: 'USE_SIMULATED_PIN'
      };
    }
    if (!isUserPinMode && !isAmbulanceMode && !selectedFktpCode) {
      return {
        type: 'SELECT_FKTP',
        title: 'Pilih Fasilitas Pengirim (FKTP)',
        message: 'Silakan pilih fasilitas perujuk tingkat pertama pada menu dropdown Fasilitas Pengirim di panel kiri untuk memulai evaluasi kandidat.',
        actionText: fktpList.length > 0 ? `Pilih ${fktpList[0].name}` : 'Pilih FKTP',
        actionType: 'AUTO_SELECT_FIRST_FKTP'
      };
    }
    return null;
  };

  const handleMapClick = (coords) => {
    if (coords && coords.lat != null && coords.lng != null) {
      const newCoords = {
        lat: Number(coords.lat.toFixed(5)),
        lng: Number(coords.lng.toFixed(5))
      };
      if (selectedFktpCode === 'LOKASI_AMBULANS') {
        setAmbulanceCoordinates(newCoords);
        setSelectedFktpCode('LOKASI_AMBULANS');
      } else {
        setCustomPinCoordinates(newCoords);
        if (selectedFktpCode === 'SIMULATED_USER_PIN') {
          setSelectedFktpCode('SIMULATED_USER_PIN');
        }
      }
    }
  };

  const handleGetAmbulanceGPS = () => {
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      setAmbulanceLocationError('Browser tidak mendukung pembacaan GPS.');
      return;
    }
    setAmbulanceLocating(true);
    setAmbulanceLocationError('');
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const coords = {
          lat: Number(pos.coords.latitude.toFixed(5)),
          lng: Number(pos.coords.longitude.toFixed(5))
        };
        setAmbulanceCoordinates(coords);
        setSelectedFktpCode('LOKASI_AMBULANS');
        setAmbulanceLocating(false);
      },
      (err) => {
        setAmbulanceLocationError(`Gagal membaca GPS ambulans: ${err.message || 'Izin lokasi ditolak'}`);
        setAmbulanceLocating(false);
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 }
    );
  };

  const renderReadinessBadge = (readiness) => {
    switch (readiness) {
      case 'OPERATIONAL_CONNECTED':
        return <span className="region-status-badge region-status-demo">Prototipe Kudus</span>;
      case 'SIMULATION_READY':
        return <span className="region-status-badge region-status-simulation">Simulasi regional</span>;
      case 'ORIGIN_REQUIRED':
        return <span className="region-status-badge region-status-needed">Perlu titik asal</span>;
      case 'DESTINATION_REQUIRED':
        return <span className="region-status-badge region-status-needed">Perlu RS tujuan</span>;
      case 'NO_MAPPED_FACILITY':
      default:
        return <span className="region-status-badge region-status-empty">Belum terpetakan</span>;
    }
  };

  const renderCoverageStatusBadge = (status, fac = null) => {
    switch (status) {
      case 'DEMO_SIMULATION': {
        const isKudus = fac?.regency_city?.toLowerCase().includes('kudus') || fac?.code?.startsWith('RS-KDS') || selectedRegencyName?.toLowerCase().includes('kudus');
        const regencyLabel = fac?.regency_city || selectedRegencyName || 'Regional';
        return (
          <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#F1F5F9', color: '#475569', border: '1px solid #CBD5E1' }}>
            {isKudus ? 'Skenario Pilot: Kudus' : `Skenario Simulasi: ${regencyLabel}`}
          </span>
        );
      }
      case 'RESERVATION_ENABLED':
        return <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#F1F5F9', color: '#475569', border: '1px solid #CBD5E1' }}>Simulasi Reservasi</span>;
      case 'CAPACITY_CONNECTED':
        return <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#EFF6FF', color: '#1E40AF', border: '1px solid #BFDBFE' }}>Kapasitas Simulasi PETA-JKN</span>;
      case 'SERVICE_VERIFIED':
        return <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#EEF2FF', color: '#4338CA', border: '1px solid #C7D2FE' }}>Layanan Tercatat di Katalog</span>;
      case 'LOCATION_VERIFIED':
        return <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#F0FDFA', color: '#0F766E', border: '1px solid #99F6E4' }}>Koordinat Terdata</span>;
      case 'CATALOG_ONLY':
        return <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#F1F5F9', color: '#475569', border: '1px solid #CBD5E1' }}>📋 Katalog Saja</span>;
      case 'NO_FACILITY_DATA':
      default:
        return null;
    }
  };

  // 3. Fetch Recommendations when referring FKTP, Service, or Destination filters change
  const handleSearchRecommendations = async () => {
    if (!isOriginReady || loading) {
      searchReqIdRef.current++;
      setLoading(false);
      setRecommendations([]);
      setSelectedHospitalCode(null);
      setLastRefreshedAt(null);
      setSearchLatencyMs(null);
      return;
    }

    const isSimMode = Boolean(
      isAmbulanceMode ||
      isUserPinMode ||
      currentFktp?.is_simulation ||
      currentFktp?.origin_type === 'SIMULATED_FROM_MAPPED_FACILITY' ||
      currentFktp?.origin_type === 'SIMULATED_USER_PIN' ||
      currentFktp?.origin_type === 'LOKASI_AMBULANS' ||
      selectedProvinceCode !== 'JT' ||
      selectedRegencyName !== 'Kabupaten Kudus'
    );

    const currentReqId = ++searchReqIdRef.current;
    const startTime = (typeof window !== 'undefined' && window.performance?.now) ? window.performance.now() : Date.now();
    setLoading(true);
    setErrorMsg('');
    setRecommendations([]);
    setSelectedHospitalCode(null);
    setLastRefreshedAt(null);
    setSearchLatencyMs(null);
    try {
      const searchOptions = {
        province: destProvince || undefined,
        regency: destRegency || undefined,
        q: hospSearchQuery.trim() || undefined,
        bpjsOnly: bpjsOnlyFilter,
        includeNational: isSimMode ? true : false,
        simulationMode: isSimMode,
        originType: currentFktp?.origin_type || (isAmbulanceMode ? 'LOKASI_AMBULANS' : (isUserPinMode ? 'SIMULATED_USER_PIN' : (currentFktp?.is_simulation ? 'SIMULATED_FROM_MAPPED_FACILITY' : 'VERIFIED_FKTP'))),
        originName: currentFktp?.name,
        originLat: currentFktp?.location?.coordinates?.[1],
        originLng: currentFktp?.location?.coordinates?.[0],
        referralType: referralType
      };
      const data = await fetchRecommendations(selectedFktpCode, selectedServiceCode, 'REGULER', searchOptions);
      
      // Prevent race conditions: discard result if user already triggered a newer query or changed region
      if (currentReqId !== searchReqIdRef.current) {
        return;
      }

      const nowTime = (typeof window !== 'undefined' && window.performance?.now) ? window.performance.now() : Date.now();
      const elapsedMs = Math.round(nowTime - startTime);
      setSearchLatencyMs(elapsedMs);

      const recs = data || [];
      setRecommendations(recs);
      setHasSearched(true);
      lastSearchedParamsRef.current = {
        selectedFktpCode,
        selectedServiceCode,
        referralType,
        selectedProvinceCode,
        selectedRegencyName,
        isUserPinMode,
        isCustomPinValid,
        isAmbulanceMode,
        isAmbulanceValid,
      };
      setIsSearchStale(false);
      if (recs.length > 0) {
        setSelectedHospitalCode(recs[0].hospital?.code);
      } else {
        setSelectedHospitalCode(null);
      }
      setLastRefreshedAt(new Date().toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit', second: '2-digit' }));
    } catch (err) {
      if (currentReqId === searchReqIdRef.current) {
        setErrorMsg('Gagal mendapatkan rekomendasi: ' + err.message);
        setRecommendations([]);
        setSelectedHospitalCode(null);
        setSearchLatencyMs(null);
        setHasSearched(true);
        setIsSearchStale(false);
        lastSearchedParamsRef.current = null;
      }
    } finally {
      if (currentReqId === searchReqIdRef.current) {
        setLoading(false);
      }
    }
  };

  // Stale detection: When referral parameters change after a search, preserve results and display stale indicator
  useEffect(() => {
    if (lastSearchedParamsRef.current) {
      const prev = lastSearchedParamsRef.current;
      const hasChanged = (
        prev.selectedFktpCode !== selectedFktpCode ||
        prev.selectedServiceCode !== selectedServiceCode ||
        prev.referralType !== referralType ||
        prev.selectedProvinceCode !== selectedProvinceCode ||
        prev.selectedRegencyName !== selectedRegencyName ||
        prev.isUserPinMode !== isUserPinMode ||
        prev.isCustomPinValid !== isCustomPinValid ||
        prev.isAmbulanceMode !== isAmbulanceMode ||
        prev.isAmbulanceValid !== isAmbulanceValid
      );
      setIsSearchStale(hasChanged);
    }
  }, [selectedFktpCode, selectedServiceCode, referralType, selectedProvinceCode, selectedRegencyName, isUserPinMode, isCustomPinValid, isAmbulanceMode, isAmbulanceValid]);

  // Patient GPS Locator Handler
  const handleGetPatientGPS = () => {
    const requestId = ++patientCityReqIdRef.current;
    setPatientLocation(null);
    setPatientCityQuery('');
    setPatientCitySearchOpen(false);
    setPatientCityStatus('IDLE');
    setPatientCityMessage('');
    if (!navigator.geolocation) {
      setGpsStatus('DENIED');
      setGpsMessage('Peramban tidak mendukung Web Geolocation API. Tetap dapat menggunakan titik manual.');
      return;
    }

    setGpsStatus('LOCATING');
    setGpsMessage('Meminta izin akses GPS. Jika dipilih, koordinat dipakai sebagai lokasi pasien advisory untuk menghitung jarak FKTP terdekat.');

    navigator.geolocation.getCurrentPosition(
      (position) => {
        if (requestId !== patientCityReqIdRef.current) return;
        const lat = position.coords.latitude;
        const lng = position.coords.longitude;
        setPatientLocation({
          lat,
          lng,
          label: 'GPS Pasien Terdeteksi (Presisi Otomatis)',
          source: 'GPS',
          precision: 'ACCURATE_DEVICE_GPS'
        });
        setGpsStatus('SUCCESS');
        setPatientCityQuery('');
        setPatientCityMessage('');
        setPatientCityStatus('IDLE');
        setGpsMessage(`Lokasi GPS didapatkan (${lat.toFixed(4)}, ${lng.toFixed(4)}). Koordinat dikirim ke API PETA-JKN untuk menghitung jarak FKTP terdekat; koordinat ini tidak menjadi titik asal rujukan.`);
      },
      (error) => {
        if (requestId !== patientCityReqIdRef.current) return;
        setGpsStatus('DENIED');
        let detail = 'Izin lokasi tidak diberikan atau ditolak.';
        if (error.code === 2) detail = 'Posisi GPS tidak dapat ditentukan.';
        if (error.code === 3) detail = 'Waktu permintaan lokasi habis.';
        setGpsMessage(`${detail} Sistem tetap berjalan dengan pemilihan FKTP manual tanpa hambatan.`);
      },
      { enableHighAccuracy: true, timeout: 8000, maximumAge: 30000 }
    );
  };

  const handleSelectPatientCity = async (city) => {
    const requestId = ++patientCityReqIdRef.current;
    setPatientCityQuery(city.label);
    setPatientCitySearchOpen(false);
    setPatientCityHighlightedIndex(-1);
    setPatientLocation(null);
    setGpsMessage('');
    setPatientCityStatus('LOCATING');
    setPatientCityMessage('Menentukan titik perkiraan pusat wilayah...');

    // 1. Prioritaskan Built-in Administrative Centroid Coordinates
    // Menghilangkan error console Geocoding API, tidak perlu aktivasi API berbayar di GCP, instan 0ms
    const fallback = getFallbackCityCoordinates(city.name, city.provinceName);
    if (fallback) {
      if (requestId !== patientCityReqIdRef.current) return;
      setPatientLocation(fallback);
      setGpsStatus('IDLE');
      setPatientCityStatus('SUCCESS');
      setPatientCityMessage(`Titik perkiraan pusat ${city.label} berhasil ditentukan (${fallback.lat.toFixed(4)}, ${fallback.lng.toFixed(4)}) menggunakan basis data administratif lokal PETA-JKN. Koordinat ini digunakan untuk mengurutkan daftar FKTP terdekat.`);
      return;
    }

    // 2. Fallback sekunder: Jika nama wilayah tidak ada di kamus lokal, coba cari via Google Maps Geocoding
    try {
      const maps = await loadGoogleMaps();
      const { Geocoder } = await maps.importLibrary('geocoding');
      const geocoder = new Geocoder();

      const geocodePromise = geocoder.geocode({
        address: `${city.name}, ${city.provinceName}, Indonesia`,
        componentRestrictions: { country: 'ID' },
        region: 'ID'
      });
      const timeoutPromise = new Promise((_, reject) =>
        setTimeout(() => reject(new Error('TIMEOUT')), 10000)
      );

      const geocodeResponse = await Promise.race([geocodePromise, timeoutPromise]);
      const results = geocodeResponse?.results || [];

      const cityName = normalizeCitySearch(city.name);
      const result = results.find(item => {
        const isAdministrativeArea = item.types?.some(type =>
          type === 'locality' || 
          type === 'administrative_area_level_2' || 
          type === 'administrative_area_level_1' ||
          type === 'sublocality' ||
          type === 'political'
        );
        const isIndonesia = item.address_components?.some(component =>
          component.types?.includes('country') && component.short_name === 'ID'
        );
        const matchesCity = normalizeCitySearch(item.formatted_address || '').includes(cityName) ||
          item.address_components?.some(component =>
            component.types?.some(type => type === 'locality' || type === 'administrative_area_level_2' || type === 'administrative_area_level_1') &&
            normalizeCitySearch(`${component.long_name} ${component.short_name}`).includes(cityName)
          );
        return (isAdministrativeArea || matchesCity) && isIndonesia;
      }) || results[0];

      if (requestId !== patientCityReqIdRef.current) return;
      if (!result || !result.geometry || !result.geometry.location) {
        throw new Error('Titik koordinat perkiraan wilayah tidak ditemukan di Google Maps. Coba pilih nama kota/kabupaten yang lebih spesifik.');
      }

      const lat = typeof result.geometry.location.lat === 'function' ? result.geometry.location.lat() : result.geometry.location.lat;
      const lng = typeof result.geometry.location.lng === 'function' ? result.geometry.location.lng() : result.geometry.location.lng;
      if (!Number.isFinite(lat) || !Number.isFinite(lng) || lat < -11.5 || lat > 6.5 || lng < 95.0 || lng > 141.0) {
        throw new Error('Titik koordinat hasil pencarian berada di luar rentang batas wilayah Republik Indonesia (-11.5 s/d 6.5 LU/LS, 95.0 s/d 141.0 BT).');
      }

      setPatientLocation({
        lat,
        lng,
        label: city.label,
        source: 'GOOGLE_MAPS_GEOCODER',
        precision: 'APPROXIMATE_ADMINISTRATIVE_CENTER'
      });
      setGpsStatus('IDLE');
      setPatientCityStatus('SUCCESS');
      setPatientCityMessage(`Titik perkiraan pusat ${city.label} berhasil ditentukan (${lat.toFixed(4)}, ${lng.toFixed(4)}). Nama wilayah dicari melalui Google Maps; koordinat perkiraan digunakan API PETA-JKN untuk mengurutkan FKTP terdekat. Lokasi ini bukan lokasi presisi pasien dan bukan titik asal rute rujukan.`);
    } catch (error) {
      if (requestId !== patientCityReqIdRef.current) return;

      setPatientLocation(null);
      setPatientCityStatus('ERROR');

      const errStr = (error?.message || error?.status || error?.code || '').toString();
      let friendlyMessage = 'Gagal mencari lokasi perkiraan kota. Coba lagi atau gunakan tombol GPS.';
      if (errStr.includes('REQUEST_DENIED') || error?.status === 'REQUEST_DENIED' || error?.code === 'REQUEST_DENIED') {
        friendlyMessage = 'Layanan Geocoding Google Maps belum aktif pada project aplikasi. Koordinat administratif wilayah ini belum tersedia di kamus lokal PETA-JKN. Silakan gunakan tombol GPS atau lanjutkan pemilihan FKTP perujuk secara langsung.';
      } else if (errStr === 'KEY_NOT_CONFIGURED' || errStr.includes('KEY_NOT_CONFIGURED')) {
        friendlyMessage = 'Peta Google Maps belum dikonfigurasi pada environment ini. Silakan gunakan tombol GPS atau pilih FKTP perujuk secara langsung.';
      } else if (errStr.includes('OVER_QUERY_LIMIT')) {
        friendlyMessage = 'Batas kuota harian Google Maps Geocoding tercapai. Silakan coba beberapa saat lagi atau gunakan tombol GPS.';
      } else if (errStr === 'TIMEOUT') {
        friendlyMessage = 'Waktu permintaan pencarian lokasi ke Google Maps habis. Periksa koneksi internet atau gunakan tombol GPS.';
      } else if (error?.message) {
        friendlyMessage = error.message;
      }
      setPatientCityMessage(friendlyMessage);
    }
  };

  const currentService = servicesList.find(s => s.code === selectedServiceCode);
  const destProvinceObj = regionsData.provinces.find(p => p.name === destProvince || p.code === destProvince);
  const destRegencies = destProvinceObj?.regencies || [];

  const openReservationModal = (cand) => {
    if (isSearchStale) return;
    // Task 13: Locked hospitals are now ALLOWED into the modal.
    // The friction log textarea inside the modal handles clinical autonomy —
    // we never hard-block a doctor, per the CLINICAL AUTONOMY guardrail.
    const newKey = `IDEMP-${cand.hospital.code}-${Date.now()}-${Math.random().toString(36).substring(2, 8).toUpperCase()}`;
    setReservationSessionKey(newKey);
    setTargetCandidate(cand);
    setReservationError(null);
    setFrictionLogJustification(''); // always reset for new modal open
    setModalOpen(true);
  };

  const handleCloseModal = () => {
    if (reserving) return;
    setModalOpen(false);
    setReservationSessionKey(null);
    setReservationError(null);
    setFrictionLogJustification('');
  };

  const handleConfirmReservation = async () => {
    if (!targetCandidate || isSearchStale) return;
    setReserving(true);
    setReservationError(null);
    try {
      const isSimMode = Boolean(
        isAmbulanceMode ||
        isUserPinMode ||
        currentFktp?.is_simulation ||
        currentFktp?.origin_type === 'SIMULATED_FROM_MAPPED_FACILITY' ||
        currentFktp?.origin_type === 'SIMULATED_USER_PIN' ||
        currentFktp?.origin_type === 'LOKASI_AMBULANS' ||
        selectedProvinceCode !== 'JT' ||
        selectedRegencyName !== 'Kabupaten Kudus' ||
        targetCandidate.breakdown?.capacity_status === 'UNAVAILABLE' ||
        targetCandidate.hospital?.capacity_status === 'UNAVAILABLE' ||
        targetCandidate.hospital?.code?.startsWith('FAC-') ||
        targetCandidate.hospital?.code?.startsWith('SIM-')
      );

      // Re-use stable reservationSessionKey on retries of the same reservation session
      const currentKey = reservationSessionKey || `IDEMP-${targetCandidate.hospital.code}-${Date.now()}`;
      const payload = {
        patient_pseudonym: patientId,
        fktp_code: selectedFktpCode,
        hospital_code: targetCandidate.hospital.code,
        service_code: selectedServiceCode,
        clinical_notes: `${diagnosis} (${actorRole === 'PETUGAS_FKTP' ? 'Petugas Administrasi' : 'Dokter DPJP'}: ${doctorName})`,
        // Task 1 PHASE 4: structured reason fields (replaces free-text referral_reason)
        kode_alasan: kodeAlasan,
        butir_pendukung: (kodeAlasan === 'LAINNYA' || kodeAlasan === 'PERMINTAAN_PASIEN') && butirPendukung.trim()
          ? { catatan_tambahan: butirPendukung.trim() }
          : {},
        // cuplikan_kandidat: snapshot of ranked candidates at decision time
        // Built from the current recommendations list so Risk Engine can evaluate R2/R5
        cuplikan_kandidat: recommendations.map((rec, idx) => ({
          rank: idx + 1,
          hospital_code: rec.hospital?.code || '',
          hospital_name: rec.hospital?.name || '',
          total_dws_score: rec.breakdown?.total_dws_score ?? null,
          score_quota: rec.breakdown?.score_quota ?? null,
          score_bor: rec.breakdown?.score_bor ?? null,
          score_distance: rec.breakdown?.score_distance ?? null,
          bor: rec.hospital?.bor ?? null,
          quota_remaining: rec.service?.quota_remaining ?? null,
          road_distance_km: rec.breakdown?.road_distance_km ?? null,
          duration_minutes: rec.breakdown?.duration_minutes ?? null,
          data_age_minutes: rec.breakdown?.cache_age_seconds != null
            ? Math.round(rec.breakdown.cache_age_seconds / 60)
            : null,
          capacity_data_source: rec.breakdown?.capacity_provenance || rec.breakdown?.data_provenance || null,
          is_selected: rec.hospital?.code === targetCandidate?.hospital?.code,
          is_locked_by_safeguard: rec.breakdown?.is_locked_by_safeguard ?? false,
          snapshot_at: new Date().toISOString(),
        })),
        is_safeguard_override: targetCandidate.breakdown?.is_locked_by_safeguard ? true : false,
        // Task 13: friction log — only sent when override is active
        friction_log_justification: targetCandidate.breakdown?.is_locked_by_safeguard
          ? frictionLogJustification.trim()
          : undefined,
        idempotency_key: currentKey,
        simulation_mode: isSimMode,
        origin_type: currentFktp?.origin_type || (isAmbulanceMode ? 'LOKASI_AMBULANS' : (isUserPinMode ? 'SIMULATED_USER_PIN' : (currentFktp?.is_simulation ? 'SIMULATED_FROM_MAPPED_FACILITY' : 'VERIFIED_FKTP'))),
        origin_name: currentFktp?.name,
        origin_coordinates: currentFktp?.location?.coordinates,
        actor_role: actorRole,
        referral_type: referralType,
        is_draft_only: actorRole === 'PETUGAS_FKTP'
      };

      const result = await createReferral(payload);
      setModalOpen(false);
      setReservationSessionKey(null);
      setReservationError(null);
      if (onReferralSuccess) {
        onReferralSuccess(result);
      }
    } catch (err) {
      setReservationError(err.message || 'Gagal memproses reservasi rujukan.');
    } finally {
      setReserving(false);
    }
  };

  return (
    <div>
      <div className="referral-origin-note" role="note">
        <MapPin size={16} aria-hidden="true" />
        <span><strong>Asal rute: FKTP perujuk.</strong> Lokasi pasien bersifat opsional.</span>
      </div>

      {/* Applied Command Filter Chip / Banner */}
      {commandNotice && (
        <div className="applied-filter-chip" role="status">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Sparkles size={16} color="#0066B3" />
            <div>
              <strong style={{ display: 'block', fontSize: '0.8rem', color: '#0F172A' }}>{commandNotice.title}</strong>
              <span style={{ fontSize: '0.74rem', color: '#475569' }}>{commandNotice.detail}</span>
            </div>
          </div>
          <button
            type="button"
            className="applied-filter-chip-dismiss"
            onClick={() => {
              setCommandNotice(null);
              if (onClearCommandFilter) onClearCommandFilter();
            }}
            title="Tutup pemberitahuan filter"
            aria-label="Tutup pemberitahuan filter"
          >
            <X size={14} />
          </button>
        </div>
      )}

      {/* Mobile Section Switcher Tabs (≤ 1024px) */}
      <div className="mobile-section-switcher" role="tablist" aria-label="Navigasi bagian tampilan mobile">
        <button
          type="button"
          className={`mobile-switcher-tab ${mobileSection === 'all' ? 'active' : ''}`}
          onClick={() => {
            setMobileSection('all');
            setTimeout(() => {
              window.dispatchEvent(new Event('peta-jkn:map-resize'));
              window.dispatchEvent(new Event('resize'));
            }, 60);
          }}
          role="tab"
          aria-selected={mobileSection === 'all'}
        >
          Semua
        </button>
        <button
          type="button"
          className={`mobile-switcher-tab ${mobileSection === 'form' ? 'active' : ''}`}
          onClick={() => setMobileSection('form')}
          role="tab"
          aria-selected={mobileSection === 'form'}
        >
          Formulir
        </button>
        <button
          type="button"
          className={`mobile-switcher-tab ${mobileSection === 'map' ? 'active' : ''}`}
          onClick={() => {
            setMobileSection('map');
            setTimeout(() => {
              window.dispatchEvent(new Event('peta-jkn:map-resize'));
              window.dispatchEvent(new Event('resize'));
            }, 60);
          }}
          role="tab"
          aria-selected={mobileSection === 'map'}
        >
          Peta {patientLocation ? '•' : ''}
        </button>
        <button
          type="button"
          className={`mobile-switcher-tab ${mobileSection === 'results' ? 'active' : ''}`}
          onClick={() => setMobileSection('results')}
          role="tab"
          aria-selected={mobileSection === 'results'}
        >
          Hasil ({recommendations.length})
        </button>
      </div>

      <div 
        className={`portal-grid ${hasSearched && recommendations.length > 0 ? 'post-search' : 'pre-search'} mobile-${mobileSection}`}
        data-mobile-section={mobileSection}
      >
        {/* Left Form Panel */}
        <div className="card portal-left-col">
          <div className="portal-form-heading" data-tour="portal-header">
            <h3 className="card-title">
              <Stethoscope size={20} color="#0066B3" />
              <span>Portal Rujukan FKTP</span>
            </h3>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              <button 
                type="button" 
                className="btn btn-outline portal-guide-trigger"
                data-tour="guide-tour-btn"
                onClick={onOpenTour || (() => setTourOpen(true))}
                title="Mulai tur interaktif alur portal"
                style={{ borderColor: '#10B981', color: '#047857', background: '#ECFDF5' }}
              >
                <Compass size={15} color="#10B981" />
                <span>Tur Interaktif</span>
              </button>
              <button type="button" className="btn btn-outline portal-guide-trigger" onClick={() => setGuideOpen(true)}>
                <CircleHelp size={16} />
                <span>Panduan & FAQ</span>
              </button>
            </div>
          </div>

          {/* Stage 1 Draft Status Indicator */}
          <div className="draft-status">
            <span className="draft-status-dot" aria-hidden="true" />
            <strong>Draft belum dikirim</strong>
            <span>Perubahan belum membuat rujukan atau mengunci kuota.</span>
          </div>

          {errorMsg && (
            <div style={{ padding: 10, background: '#FEF2F2', color: '#DC2626', borderRadius: 8, fontSize: '0.8rem', marginBottom: 14 }}>
              {errorMsg}
            </div>
          )}

          {/* 1. Actor Role & Referral Type Selector */}
          <div style={{ background: '#F8FAFC', padding: 12, borderRadius: 8, border: '1px solid #CBD5E1', marginBottom: 14 }}>
            {/* Peran Switcher */}
            <div data-tour="referral-role" style={{ marginBottom: 10 }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6, flexWrap: 'wrap', gap: 4 }}>
                <label className="form-label" style={{ fontSize: '0.74rem', fontWeight: 700, color: '#334155', display: 'flex', alignItems: 'center', gap: 5, margin: 0 }}>
                  <Users size={14} color="#0066B3" />
                  <span>Peran Pembuat Rujukan</span>
                  <InfoButton
                    title="Peran Pembuat Rujukan (Simulasi)"
                    content="Sistem menyediakan simulasi 2 peran: Dokter DPJP (kewenangan klinis penuh untuk telaah & terbitkan rujukan) dan Petugas FKTP (validasi administratif dan penyiapan draf rujukan)."
                  />
                </label>
                <span style={{ fontSize: '0.67rem', fontWeight: 600, color: '#475569', background: '#E2E8F0', padding: '2px 8px', borderRadius: 12 }}>
                  Skenario Demo (Bukan Login Resmi)
                </span>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 }}>
                <button
                  type="button"
                  onClick={() => setActorRole('DOKTER_FKTP')}
                  style={{
                    padding: '6px 10px',
                    borderRadius: 6,
                    border: '1px solid',
                    borderColor: actorRole === 'DOKTER_FKTP' ? '#0066B3' : '#CBD5E1',
                    background: actorRole === 'DOKTER_FKTP' ? '#EFF6FF' : 'white',
                    color: actorRole === 'DOKTER_FKTP' ? '#0066B3' : '#475569',
                    fontSize: '0.76rem',
                    fontWeight: actorRole === 'DOKTER_FKTP' ? 700 : 500,
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: 5
                  }}
                >
                  <Stethoscope size={13} />
                  <span>Dokter DPJP</span>
                </button>
                <button
                  type="button"
                  onClick={() => setActorRole('PETUGAS_FKTP')}
                  style={{
                    padding: '6px 10px',
                    borderRadius: 6,
                    border: '1px solid',
                    borderColor: actorRole === 'PETUGAS_FKTP' ? '#0066B3' : '#CBD5E1',
                    background: actorRole === 'PETUGAS_FKTP' ? '#EFF6FF' : 'white',
                    color: actorRole === 'PETUGAS_FKTP' ? '#0066B3' : '#475569',
                    fontSize: '0.76rem',
                    fontWeight: actorRole === 'PETUGAS_FKTP' ? 700 : 500,
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: 5
                  }}
                >
                  <Users size={13} />
                  <span>Petugas FKTP</span>
                </button>
              </div>
              <div style={{ fontSize: '0.69rem', color: '#64748B', marginTop: 5, lineHeight: 1.35 }}>
                {actorRole === 'DOKTER_FKTP' 
                  ? '🩺 Dokter DPJP: Mode simulasi kewenangan klinis penuh; menguji penelaahan kandidat dan pengesahan rujukan.' 
                  : '📋 Petugas FKTP: Mode simulasi verifikasi data administratif; menyiapkan draf rujukan yang memerlukan verifikasi DPJP.'}
              </div>
            </div>

            {/* Jenis Rujukan Selector */}
            <div data-tour="referral-type">
              <label className="form-label" style={{ fontSize: '0.74rem', fontWeight: 700, color: '#334155', display: 'flex', alignItems: 'center', gap: 5, marginBottom: 6 }}>
                <Activity size={14} color="#0066B3" />
                <span>Jenis Rujukan</span>
                <InfoButton 
                  title="Jenis Rujukan Faskes"
                  content="Pilih jenis alur rujukan: Rawat Jalan (spesialis terjadwal berjenjang), Rawat Inap (indikasi mondok/bed), atau Gawat Darurat (prioritas waktu tempuh ke IGD terdekat)."
                />
              </label>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 4 }}>
                {[
                  { id: 'RAWAT_JALAN', label: 'Rawat Jalan', desc: 'Poli Spesialis' },
                  { id: 'RAWAT_INAP', label: 'Rawat Inap', desc: 'Kamar Rawat' },
                  { id: 'GAWAT_DARURAT', label: 'Gawat Darurat', desc: 'Triase IGD' }
                ].map(item => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => handleReferralTypeChange(item.id)}
                    style={{
                      padding: '5px 4px',
                      borderRadius: 6,
                      border: '1px solid',
                      borderColor: referralType === item.id ? '#0066B3' : '#E2E8F0',
                      background: referralType === item.id ? '#0066B3' : 'white',
                      color: referralType === item.id ? 'white' : '#334155',
                      fontSize: '0.73rem',
                      fontWeight: referralType === item.id ? 700 : 500,
                      cursor: 'pointer',
                      textAlign: 'center'
                    }}
                  >
                    <div>{item.label}</div>
                    <div style={{ fontSize: '0.62rem', opacity: 0.85 }}>{item.desc}</div>
                  </button>
                ))}
              </div>

              {/* Dynamic Weights Banner */}
              <div style={{
                marginTop: 8,
                padding: '6px 8px',
                borderRadius: 6,
                background: referralType === 'GAWAT_DARURAT' ? '#FEF2F2' : referralType === 'RAWAT_INAP' ? '#F0FDF4' : '#F0F9FF',
                border: `1px solid ${referralType === 'GAWAT_DARURAT' ? '#FECACA' : referralType === 'RAWAT_INAP' ? '#BBF7D0' : '#BAE6FD'}`,
                color: referralType === 'GAWAT_DARURAT' ? '#991B1B' : referralType === 'RAWAT_INAP' ? '#166534' : '#0369A1',
                fontSize: '0.68rem',
                lineHeight: 1.4,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                gap: 6
              }}>
                <div>
                  <strong>Bobot DWS: </strong>
                  {referralType === 'GAWAT_DARURAT' && 'Prioritas IGD: 70% ETA • 30% BOR RS (Kuota Poli 0%)'}
                  {referralType === 'RAWAT_INAP' && 'Prioritas Kamar: 60% BOR RS • 40% ETA (Kuota Poli 0%)'}
                  {referralType === 'RAWAT_JALAN' && 'Poli Berimbang: 35% Kuota • 35% ETA • 30% BOR RS'}
                </div>
                <InfoButton 
                  title="Formula Dynamic Weighting System (DWS)"
                  content="Skor DWS (0-100) dihitung secara deterministik berbasis aturan tanpa black-box AI. Bobot disesuaikan dengan urgensi klinis rujukan. Pada Gawat Darurat dan Rawat Inap, kuota poliklinik ditiadakan dari perhitungan."
                />
              </div>
            </div>
          </div>

          {/* 2. Service / Specialty Catalog */}
          <div className="form-group" data-tour="service-select">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
              <label className="form-label" style={{ margin: 0 }}>Layanan yang dibutuhkan</label>
              <span style={{ fontSize: '0.65rem', color: '#0369A1', background: '#E0F2FE', padding: '1px 6px', borderRadius: 4, fontWeight: 600 }}>
                Pilihan Layanan Simulasi
              </span>
            </div>
            <select
              className="form-select"
              value={selectedServiceCode}
              onChange={(e) => setSelectedServiceCode(e.target.value)}
            >
              {servicesList.length > 0 ? (
                servicesList.map(s => (
                  <option key={s.code} value={s.code}>
                  {s.name}
                  </option>
                ))
              ) : (
                <>
                  <option value="POLI_JANTUNG">Poli Jantung & Pembuluh Darah (simulasi)</option>
                  <option value="POLI_PENYAKIT_DALAM">Poli Penyakit Dalam (simulasi)</option>
                  <option value="POLI_MATA">Poli Mata (simulasi)</option>
                  <option value="POLI_BEDAH">Poli Bedah Umum (simulasi)</option>
                </>
              )}
            </select>
            {currentService && (
              <div style={{ fontSize: '0.72rem', color: '#64748B', marginTop: 4 }}>
                {currentService.description}
              </div>
            )}
          </div>

          {/* 2b. Structured Referral Reason — Radio Button Group (Task 1 PHASE 4) */}
          <div className="form-group" data-tour="referral-reason" style={{ marginBottom: 16 }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
              <label className="form-label" style={{ margin: 0, fontWeight: 700 }}>
                Alasan Rujukan <span style={{ color: '#DC2626' }}>*</span>
              </label>
              {!kodeAlasan && !alasanLoading && (
                <span style={{ fontSize: '0.66rem', color: '#DC2626', fontWeight: 700, background: '#FEF2F2', padding: '1px 7px', borderRadius: 4, border: '1px solid #FECACA' }}>
                  Wajib dipilih
                </span>
              )}
              {kodeAlasan && (
                <span style={{ fontSize: '0.66rem', color: '#059669', fontWeight: 700, background: '#ECFDF5', padding: '1px 7px', borderRadius: 4, border: '1px solid #A7F3D0' }}>
                  ✓ Dipilih
                </span>
              )}
            </div>

            <p style={{ fontSize: '0.72rem', color: '#64748B', margin: '0 0 10px 0', lineHeight: 1.4 }}>
              Pilih satu kode alasan yang paling tepat menggambarkan dasar klinis atau administratif rujukan ini.
              Tidak ada pilihan default — dokter wajib menentukan secara aktif.
            </p>

            {alasanLoading ? (
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '10px 0', color: '#64748B', fontSize: '0.78rem' }}>
                <svg style={{ width: 16, height: 16, animation: 'spin 1s linear infinite' }} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <circle cx="12" cy="12" r="10" strokeOpacity="0.25"/><path d="M12 2a10 10 0 0 1 10 10" strokeLinecap="round"/>
                </svg>
                Memuat pilihan alasan...
              </div>
            ) : (
              <div
                role="radiogroup"
                aria-label="Kode alasan rujukan"
                aria-required="true"
                style={{ display: 'flex', flexDirection: 'column', gap: 6 }}
              >
                {alasanOptions.map(opt => {
                  const isSelected = kodeAlasan === opt.value;
                  const isEmergency = opt.value === 'GAWAT_DARURAT';
                  const needsNote = opt.value === 'LAINNYA' || opt.value === 'PERMINTAAN_PASIEN';
                  return (
                    <label
                      key={opt.value}
                      style={{
                        display: 'flex',
                        alignItems: 'flex-start',
                        gap: 10,
                        padding: '9px 12px',
                        borderRadius: 8,
                        border: `1px solid ${isSelected ? (isEmergency ? '#FCA5A5' : '#93C5FD') : '#E2E8F0'}`,
                        background: isSelected
                          ? (isEmergency ? '#FEF2F2' : '#EFF6FF')
                          : '#FAFAFA',
                        cursor: 'pointer',
                        transition: 'all 0.15s',
                      }}
                    >
                      <input
                        type="radio"
                        name="kode_alasan"
                        value={opt.value}
                        checked={isSelected}
                        onChange={() => {
                          setKodeAlasan(opt.value);
                          if (opt.value !== 'LAINNYA' && opt.value !== 'PERMINTAAN_PASIEN') {
                            setButirPendukung('');
                          }
                        }}
                        style={{ marginTop: 2, flexShrink: 0, accentColor: isEmergency ? '#DC2626' : '#0066B3' }}
                        aria-describedby={`alasan-desc-${opt.value}`}
                      />
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <span style={{
                          fontSize: '0.82rem',
                          fontWeight: isSelected ? 700 : 500,
                          color: isSelected ? (isEmergency ? '#DC2626' : '#0066B3') : '#1E293B',
                          display: 'block',
                        }}>
                          {opt.label}
                        </span>
                        <span
                          id={`alasan-desc-${opt.value}`}
                          style={{ fontSize: '0.7rem', color: '#64748B', display: 'block', marginTop: 1, lineHeight: 1.4 }}
                        >
                          {opt.description}
                        </span>
                        {/* Conditional text input for LAINNYA or PERMINTAAN_PASIEN */}
                        {isSelected && needsNote && (
                          <div style={{ marginTop: 8 }}>
                            <input
                              type="text"
                              className="form-input"
                              maxLength={200}
                              value={butirPendukung}
                              onChange={e => setButirPendukung(e.target.value.slice(0, 200))}
                              placeholder={
                                opt.value === 'LAINNYA'
                                  ? 'Keterangan singkat non-klinis (maks. 200 karakter) — jangan cantumkan PII...'
                                  : 'Catatan singkat mengenai preferensi pasien (opsional)...'
                              }
                              style={{ fontSize: '0.78rem', padding: '6px 9px', width: '100%', boxSizing: 'border-box', borderRadius: 6 }}
                              aria-label={`Keterangan tambahan untuk ${opt.label}`}
                            />
                            <div style={{ fontSize: '0.65rem', color: '#94A3B8', marginTop: 3, textAlign: 'right' }}>
                              {butirPendukung.length}/200 · Tidak boleh memuat identitas pasien (PII)
                            </div>
                          </div>
                        )}
                      </div>
                    </label>
                  );
                })}
              </div>
            )}
          </div>

          {/* 3. Administrative Region Selector */}
          <div data-tour="fktp-region" style={{ background: '#F8FAFC', padding: 12, borderRadius: 8, border: '1px solid #E2E8F0', marginBottom: 16 }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <Globe2 size={16} color="#0066B3" />
                <span style={{ fontSize: '0.82rem', fontWeight: 700, color: '#1E293B' }}>Wilayah Fasilitas Pengirim (FKTP)</span>
                <InfoButton
                  title="Wilayah Administrasi FKTP"
                  content="Pilih provinsi dan kabupaten/kota fasilitas kesehatan tingkat pertama pengirim rujukan. Data wilayah terhubung ke master wilayah Kemendagri 2025."
                />
              </div>
              <span className="region-source-badge">
                {regionsLoading ? (
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
                    <Loader2 size={12} className="animate-spin" /> Memuat master wilayah...
                  </span>
                ) : regionsData.source_status === 'LOCAL_FALLBACK' ? (
                  'Master wilayah lokal terbatas'
                ) : (
                  `Kemendagri 2025 • ${regionsData.total_provinces || 0} provinsi`
                )}
              </span>
            </div>
            {!regionsLoading && regionsData.source_status !== 'LOCAL_FALLBACK' && (
              <div style={{ fontSize: '0.65rem', color: '#64748B', marginTop: -4, marginBottom: 8 }}>
                {regionsData.total_regencies || 0} kabupaten/kota • diperbarui {regionsData.source_updated_at || regionsData.snapshot_version}
              </div>
            )}
            {regionsData.source_status === 'LOCAL_FALLBACK' && (
              <div style={{ padding: 8, background: '#FEF3C7', color: '#92400E', borderRadius: 6, fontSize: '0.7rem', marginBottom: 8 }}>
                Sumber master nasional belum tersedia. Daftar wilayah yang tampil terbatas pada data lokal dan bukan cakupan seluruh Indonesia.
              </div>
            )}

            {regionsError && (
              <div style={{ padding: '8px 10px', background: '#FEF2F2', color: '#DC2626', borderRadius: 6, fontSize: '0.74rem', marginBottom: 8, display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
                <span>{regionsError}</span>
                <button
                  type="button"
                  onClick={loadMeta}
                  style={{ background: 'none', border: '1px solid #DC2626', color: '#DC2626', borderRadius: 4, padding: '2px 8px', fontSize: '0.7rem', cursor: 'pointer', flexShrink: 0 }}
                >
                  Coba Lagi
                </button>
              </div>
            )}

            <div className="region-selector-grid">
              <div>
                <label className="form-label" style={{ fontSize: '0.74rem' }}>Provinsi</label>
                <select
                  className="form-select"
                  style={{ fontSize: '0.8rem', padding: '6px 8px' }}
                  value={selectedProvinceCode}
                  disabled={regionsLoading}
                  onChange={(e) => {
                    searchReqIdRef.current++;
                    fktpReqIdRef.current++;
                    setLoading(false);
                    setHasSearched(false);
                    const newProvCode = e.target.value;
                    const province = regionsData.provinces.find(p => p.code === newProvCode);
                    setSelectedProvinceCode(newProvCode);
                    setSelectedRegencyName(province?.regencies[0]?.name || '');
                    setFktpList([]);
                    setSelectedFktpCode('');
                    setCustomPinCoordinates(null);
                    setCustomPinName('Titik Pin Simulasi Bebas');
                    setRecommendations([]);
                    setSelectedHospitalCode(null);
                    setLastRefreshedAt(null);
                    setErrorMsg('');
                  }}
                >
                  {regionsLoading ? (
                    <option value="">Memuat master provinsi...</option>
                  ) : (
                    regionsData.provinces.map(province => (
                      <option key={province.code} value={province.code}>{province.name}</option>
                    ))
                  )}
                </select>
              </div>

              <div>
                <label className="form-label" style={{ fontSize: '0.74rem' }}>Kabupaten / Kota</label>
                <select
                  className="form-select"
                  style={{ fontSize: '0.8rem', padding: '6px 8px' }}
                  value={selectedRegencyName}
                  disabled={regionsLoading}
                  onChange={(e) => {
                    searchReqIdRef.current++;
                    fktpReqIdRef.current++;
                    setLoading(false);
                    setHasSearched(false);
                    const newRegency = e.target.value;
                    setSelectedRegencyName(newRegency);
                    setFktpList([]);
                    setSelectedFktpCode('');
                    setCustomPinCoordinates(null);
                    setCustomPinName('Titik Pin Simulasi Bebas');
                    setRecommendations([]);
                    setSelectedHospitalCode(null);
                    setLastRefreshedAt(null);
                    setErrorMsg('');
                  }}
                >
                  {regionsLoading ? (
                    <option value="">Memuat kabupaten/kota...</option>
                  ) : (
                    (selectedProvince?.regencies || []).map(regency => (
                      <option key={regency.name} value={regency.name}>{regency.name}</option>
                    ))
                  )}
                </select>
              </div>
            </div>

            {selectedRegency && (
              <div style={{
                marginTop: 8,
                padding: '8px 10px',
                borderRadius: 6,
                fontSize: '0.74rem',
                border: '1px solid',
                lineHeight: 1.45,
                background: isUserPinMode
                  ? (isCustomPinValid ? '#F0F9FF' : '#FFFBEB')
                  : (selectedRegency.simulation_readiness === 'OPERATIONAL_CONNECTED' ? '#F0FDF4'
                    : selectedRegency.simulation_readiness === 'SIMULATION_READY' ? '#F0F9FF'
                    : selectedRegency.simulation_readiness === 'ORIGIN_REQUIRED' ? '#FFFBEB'
                    : selectedRegency.simulation_readiness === 'DESTINATION_REQUIRED' ? '#FDF2F8'
                    : '#F8FAFC'),
                borderColor: isUserPinMode
                  ? (isCustomPinValid ? '#BAE6FD' : '#FDE68A')
                  : (selectedRegency.simulation_readiness === 'OPERATIONAL_CONNECTED' ? '#BBF7D0'
                    : selectedRegency.simulation_readiness === 'SIMULATION_READY' ? '#BAE6FD'
                    : selectedRegency.simulation_readiness === 'ORIGIN_REQUIRED' ? '#FDE68A'
                    : selectedRegency.simulation_readiness === 'DESTINATION_REQUIRED' ? '#FBCFE8'
                    : '#E2E8F0'),
                color: isUserPinMode
                  ? (isCustomPinValid ? '#0369A1' : '#92400E')
                  : (selectedRegency.simulation_readiness === 'OPERATIONAL_CONNECTED' ? '#166534'
                    : selectedRegency.simulation_readiness === 'SIMULATION_READY' ? '#0369A1'
                    : selectedRegency.simulation_readiness === 'ORIGIN_REQUIRED' ? '#92400E'
                    : selectedRegency.simulation_readiness === 'DESTINATION_REQUIRED' ? '#9D174D'
                    : '#475569')
              }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4, flexWrap: 'wrap', gap: 4 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 5, fontWeight: 700 }}>
                    <Info size={14} />
                    <span>Status wilayah</span>
                  </div>
                  {isUserPinMode ? (
                    isCustomPinValid ? (
                      <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#E0F2FE', color: '#0369A1', border: '1px solid #BAE6FD' }}>
                        📍 Pin Manual Aktif
                      </span>
                    ) : (
                      <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#FEF3C7', color: '#B45309', border: '1px solid #FDE68A' }}>
                        ⚠️ Menunggu Titik Pin
                      </span>
                    )
                  ) : (
                    renderReadinessBadge(selectedRegency.simulation_readiness)
                  )}
                </div>
                {isUserPinMode ? (
                  isCustomPinValid ? (
                    <div>
                      <strong>Titik asal simulasi aktif.</strong> Rute dan rekomendasi dihitung dari pin yang dipilih.
                    </div>
                  ) : (
                    <div>
                      <strong>Tentukan titik asal.</strong> Pilih lokasi di peta atau masukkan koordinat untuk melanjutkan simulasi.
                    </div>
                  )
                ) : selectedRegency.simulation_readiness === 'OPERATIONAL_CONNECTED' ? (
                  <div>
                    Data Kudus adalah simulasi prototipe; kapasitas bukan data operasional rumah sakit.
                  </div>
                ) : selectedRegency.simulation_readiness === 'SIMULATION_READY' ? (
                  <div>
                    Skenario regional menggunakan data simulasi dan tidak mengubah kuota rumah sakit.
                  </div>
                ) : selectedRegency.simulation_readiness === 'ORIGIN_REQUIRED' ? (
                  <div>
                    Belum ada FKTP terpetakan. Gunakan titik pin untuk menjalankan simulasi.
                  </div>
                ) : selectedRegency.simulation_readiness === 'DESTINATION_REQUIRED' ? (
                  <div>
                    Belum ada RS tujuan di wilayah ini. Perluas filter wilayah tujuan.
                  </div>
                ) : (
                  <div>
                    Belum ada fasilitas terpetakan. Coba wilayah lain atau gunakan titik pin simulasi.
                  </div>
                )}
              </div>
            )}
          </div>

          {/* 4. Referring FKTP Selection */}
          <div className="form-group" data-tour="fktp-select">
            <label className="form-label">Fasilitas Pengirim (FKTP) <span className="field-hint">(titik asal rute)</span></label>
            {fktpLoading ? (
              <div style={{ padding: '12px 14px', background: '#F8FAFC', color: '#475569', borderRadius: 8, border: '1px solid #E2E8F0', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: 8 }}>
                <Loader2 size={16} className="animate-spin" style={{ color: '#0066B3' }} />
                <span>Memuat daftar FKTP perujuk pada wilayah ini...</span>
              </div>
            ) : fktpError ? (
              <div style={{ padding: '12px 14px', background: '#FEF2F2', color: '#991B1B', borderRadius: 8, border: '1px solid #FECACA', fontSize: '0.78rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6, fontWeight: 700 }}>
                  <AlertTriangle size={15} color="#DC2626" />
                  <span>Gagal Memuat Daftar FKTP</span>
                </div>
                <div style={{ lineHeight: 1.45, marginBottom: 10 }}>
                  {fktpError}
                </div>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => setFktpReloadTrigger(prev => prev + 1)}
                  style={{ padding: '5px 10px', fontSize: '0.74rem' }}
                >
                  <RotateCcw size={13} />
                  <span>Coba Lagi</span>
                </button>
              </div>
            ) : isUserPinMode ? (
              <div style={{ padding: '10px 12px', background: '#FFFBEB', borderRadius: 8, border: '1px solid #FCD34D', fontSize: '0.76rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700, color: '#92400E' }}>
                    <MapPin size={15} color="#D97706" />
                    <span>Mode Titik Pin Asal Simulasi Bebas</span>
                  </div>
                  {fktpList.length > 0 && (
                    <button
                      type="button"
                      onClick={() => setSelectedFktpCode(fktpList[0].code)}
                      style={{ background: 'none', border: 'none', color: '#B45309', textDecoration: 'underline', cursor: 'pointer', fontSize: '0.72rem' }}
                    >
                      Pilih FKTP Terdaftar ({fktpList.length})
                    </button>
                  )}
                </div>
                {!isCustomPinValid && (
                  <div style={{ background: '#FEF3C7', border: '1px solid #FDE68A', borderRadius: 6, padding: '8px 10px', marginBottom: 8, color: '#92400E', fontSize: '0.72rem', lineHeight: 1.4 }}>
                    ⚠️ <strong>Titik Pin Belum Ditentukan:</strong> Silakan klik area mana saja pada peta di sebelah kanan atau masukkan koordinat Latitude & Longitude di bawah untuk menetapkan titik tolak simulasi rujukan.
                  </div>
                )}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: 6, marginBottom: 8 }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.68rem', color: '#78350F', fontWeight: 600, marginBottom: 2 }}>
                      Nama / Label Titik Asal:
                    </label>
                    <input
                      type="text"
                      className="form-control"
                      style={{ fontSize: '0.75rem', padding: '4px 8px' }}
                      value={customPinName}
                      onChange={(e) => setCustomPinName(e.target.value)}
                      placeholder="Contoh: Titik Puskesmas Simulasi"
                    />
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 }}>
                    <div>
                      <label style={{ display: 'block', fontSize: '0.68rem', color: '#78350F', fontWeight: 600, marginBottom: 2 }}>Latitude:</label>
                      <input
                        type="number"
                        step="0.00001"
                        className="form-control"
                        style={{ fontSize: '0.75rem', padding: '4px 8px' }}
                        value={customPinCoordinates?.lat ?? ''}
                        placeholder="Contoh: -6.2088 atau 3.5952"
                        onChange={(e) => {
                          const raw = e.target.value.trim();
                          if (raw === '') {
                            setCustomPinCoordinates(prev => (prev?.lng != null ? { lat: null, lng: prev.lng } : null));
                          } else {
                            const val = parseFloat(raw);
                            if (!isNaN(val)) {
                              setCustomPinCoordinates(prev => ({
                                lat: val,
                                lng: prev?.lng ?? null
                              }));
                            }
                          }
                        }}
                      />
                    </div>
                    <div>
                      <label style={{ display: 'block', fontSize: '0.68rem', color: '#78350F', fontWeight: 600, marginBottom: 2 }}>Longitude:</label>
                      <input
                        type="number"
                        step="0.00001"
                        className="form-control"
                        style={{ fontSize: '0.75rem', padding: '4px 8px' }}
                        value={customPinCoordinates?.lng ?? ''}
                        placeholder="Contoh: 106.8456 atau 98.6722"
                        onChange={(e) => {
                          const raw = e.target.value.trim();
                          if (raw === '') {
                            setCustomPinCoordinates(prev => (prev?.lat != null ? { lat: prev.lat, lng: null } : null));
                          } else {
                            const val = parseFloat(raw);
                            if (!isNaN(val)) {
                              setCustomPinCoordinates(prev => ({
                                lat: prev?.lat ?? null,
                                lng: val
                              }));
                            }
                          }
                        }}
                      />
                    </div>
                  </div>
                </div>
                <div style={{ fontSize: '0.7rem', color: '#92400E', background: '#FEF3C7', padding: '5px 8px', borderRadius: 4, lineHeight: 1.4 }}>
                  📍 <strong>Interaktif:</strong> Klik di peta di sebelah kanan untuk memindahkan titik pin ini langsung ke koordinat klik. Jarak & rekomendasi RS akan dihitung dari titik pin ini.
                </div>
                <div style={{ display: 'flex', gap: 6, marginTop: 8, flexWrap: 'wrap' }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ fontSize: '0.72rem', padding: '4px 8px', background: '#FEF3C7', borderColor: '#FDE68A', color: '#92400E' }}
                    onClick={() => {
                      const mapEl = document.querySelector('.map-container') || document.querySelector('#map');
                      if (mapEl) mapEl.scrollIntoView({ behavior: 'smooth' });
                    }}
                  >
                    <MapPin size={12} />
                    <span>Pilih Titik di Peta</span>
                  </button>
                  {isCustomPinValid && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      style={{ fontSize: '0.72rem', padding: '4px 8px', color: '#DC2626' }}
                      onClick={() => setCustomPinCoordinates(null)}
                    >
                      <RotateCcw size={12} />
                      <span>Hapus Titik Pin</span>
                    </button>
                  )}
                </div>
              </div>
            ) : isAmbulanceMode ? (
              <div style={{ padding: '10px 12px', background: '#FEF2F2', borderRadius: 8, border: '1px solid #FECACA', fontSize: '0.76rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700, color: '#991B1B' }}>
                    <Navigation size={15} color="#DC2626" />
                    <span>Titik Posisi Armada Ambulans (LOKASI_AMBULANS)</span>
                  </div>
                  {fktpList.length > 0 && (
                    <button
                      type="button"
                      onClick={() => setSelectedFktpCode(fktpList[0].code)}
                      style={{ background: 'none', border: 'none', color: '#991B1B', textDecoration: 'underline', cursor: 'pointer', fontSize: '0.72rem' }}
                    >
                      Pilih FKTP ({fktpList.length})
                    </button>
                  )}
                </div>
                {!isAmbulanceValid && (
                  <div style={{ background: '#FEE2E2', border: '1px solid #FCA5A5', borderRadius: 6, padding: '8px 10px', marginBottom: 8, color: '#991B1B', fontSize: '0.72rem', lineHeight: 1.4 }}>
                    ⚠️ <strong>Posisi Ambulans Belum Ditentukan:</strong> Klik area mana saja pada peta atau klik tombol <em>Deteksi GPS Ambulans</em> untuk menetapkan koordinat penjemputan armada.
                  </div>
                )}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6, marginBottom: 8 }}>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.68rem', color: '#991B1B', fontWeight: 600, marginBottom: 2 }}>Latitude (Ambulans):</label>
                    <input
                      type="number"
                      step="0.00001"
                      className="form-control"
                      style={{ fontSize: '0.75rem', padding: '4px 8px' }}
                      value={ambulanceCoordinates?.lat ?? ''}
                      placeholder="Contoh: -6.2088"
                      onChange={(e) => {
                        const raw = e.target.value.trim();
                        if (raw === '') {
                          setAmbulanceCoordinates(prev => (prev?.lng != null ? { lat: null, lng: prev.lng } : null));
                        } else {
                          const val = parseFloat(raw);
                          if (!isNaN(val)) {
                            setAmbulanceCoordinates(prev => ({ lat: val, lng: prev?.lng ?? null }));
                          }
                        }
                      }}
                    />
                  </div>
                  <div>
                    <label style={{ display: 'block', fontSize: '0.68rem', color: '#991B1B', fontWeight: 600, marginBottom: 2 }}>Longitude (Ambulans):</label>
                    <input
                      type="number"
                      step="0.00001"
                      className="form-control"
                      style={{ fontSize: '0.75rem', padding: '4px 8px' }}
                      value={ambulanceCoordinates?.lng ?? ''}
                      placeholder="Contoh: 106.8456"
                      onChange={(e) => {
                        const raw = e.target.value.trim();
                        if (raw === '') {
                          setAmbulanceCoordinates(prev => (prev?.lat != null ? { lat: prev.lat, lng: null } : null));
                        } else {
                          const val = parseFloat(raw);
                          if (!isNaN(val)) {
                            setAmbulanceCoordinates(prev => ({ lat: prev?.lat ?? null, lng: val }));
                          }
                        }
                      }}
                    />
                  </div>
                </div>
                {ambulanceLocationError && (
                  <div style={{ fontSize: '0.7rem', color: '#DC2626', marginBottom: 6 }}>
                    {ambulanceLocationError}
                  </div>
                )}
                <div style={{ fontSize: '0.7rem', color: '#991B1B', background: '#FEE2E2', padding: '5px 8px', borderRadius: 4, lineHeight: 1.4 }}>
                  🚑 <strong>Rute Ambulans:</strong> Estimasi waktu tempuh & kondisi lalu lintas nyata (Google Routes TRAFFIC_AWARE) akan dihitung dari posisi armada ambulans ini langsung ke IGD RS rujukan.
                </div>
                <div style={{ display: 'flex', gap: 6, marginTop: 8, flexWrap: 'wrap' }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ fontSize: '0.72rem', padding: '4px 8px', background: '#DC2626', borderColor: '#B91C1C', color: 'white' }}
                    onClick={handleGetAmbulanceGPS}
                    disabled={ambulanceLocating}
                  >
                    <Navigation size={12} />
                    <span>{ambulanceLocating ? 'Membaca GPS...' : 'Deteksi GPS Ambulans'}</span>
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ fontSize: '0.72rem', padding: '4px 8px', background: '#FEE2E2', borderColor: '#FECACA', color: '#991B1B' }}
                    onClick={() => {
                      const mapEl = document.querySelector('.map-container') || document.querySelector('#map');
                      if (mapEl) mapEl.scrollIntoView({ behavior: 'smooth' });
                    }}
                  >
                    <MapPin size={12} />
                    <span>Pilih Titik di Peta</span>
                  </button>
                  {isAmbulanceValid && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      style={{ fontSize: '0.72rem', padding: '4px 8px', color: '#DC2626' }}
                      onClick={() => setAmbulanceCoordinates(null)}
                    >
                      <RotateCcw size={12} />
                      <span>Reset Koordinat</span>
                    </button>
                  )}
                </div>
              </div>
            ) : fktpList.length === 0 ? (
              <div style={{ padding: '12px 14px', background: '#F8FAFC', color: '#475569', borderRadius: 8, border: '1px solid #E2E8F0', fontSize: '0.78rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6, fontWeight: 700, color: '#0F172A' }}>
                  <Info size={15} color="#0066B3" />
                  <span>Belum Ada FKTP Terdaftar di Wilayah Ini</span>
                </div>
                <div style={{ lineHeight: 1.45, marginBottom: 10 }}>
                  Katalog PETA-JKN belum mencatat FKTP aktif di <strong>{selectedRegencyName || selectedProvince?.name || 'wilayah ini'}</strong>.
                  {patientLocation && (
                    <div style={{ marginTop: 5, padding: '4px 8px', background: '#FEF3C7', borderRadius: 4, color: '#92400E', fontSize: '0.74rem' }}>
                      <strong>Perhatian:</strong> Lokasi pasien saat ini ({patientLocation.label}) hanya bersifat advisory/opsional dan <strong>tidak menggantikan titik tolak rute rujukan resmi</strong>.
                    </div>
                  )}
                  <div style={{ marginTop: 5 }}>
                    Untuk melanjutkan pengujian, tentukan <strong>Titik Pin Bebas</strong> sebagai asal rute simulasi, buka <strong>Katalog Direktori RS</strong>, atau kembali ke skenario pilot Kudus.
                  </div>
                </div>
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => {
                      setSelectedFktpCode('SIMULATED_USER_PIN');
                      if (!customPinCoordinates) {
                        const centerLat = patientLocation?.lat || -6.1754;
                        const centerLng = patientLocation?.lng || 106.8272;
                        setCustomPinCoordinates({ lat: Number(centerLat.toFixed(5)), lng: Number(centerLng.toFixed(5)) });
                      }
                    }}
                    style={{ padding: '5px 10px', fontSize: '0.74rem', background: '#D97706', borderColor: '#B45309' }}
                  >
                    <MapPin size={13} />
                    <span>Gunakan Titik Pin Bebas</span>
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={handleResetToKudus}
                    style={{ padding: '5px 10px', fontSize: '0.74rem' }}
                  >
                    <RotateCcw size={13} />
                    <span>Kembali ke Kudus</span>
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={scrollToCatalog}
                    style={{ padding: '5px 10px', fontSize: '0.74rem' }}
                    title="Buka direktori faskes nasional (tidak menghitung rute rujukan)"
                  >
                    <Search size={13} />
                    <span>Buka Katalog Direktori RS</span>
                  </button>
                </div>
              </div>
            ) : (
              <select
                className="form-select"
                value={selectedFktpCode}
                onChange={(e) => {
                  const val = e.target.value;
                  setSelectedFktpCode(val);
                  if (val === 'LOKASI_AMBULANS' && !ambulanceCoordinates) {
                    const centerLat = patientLocation?.lat || -6.1754;
                    const centerLng = patientLocation?.lng || 106.8272;
                    setAmbulanceCoordinates({ lat: Number(centerLat.toFixed(5)), lng: Number(centerLng.toFixed(5)) });
                  }
                }}
              >
                <option value="">Pilih Fasilitas Pengirim (FKTP)</option>
                <option value="SIMULATED_USER_PIN">📍 Titik Pin Peta Simulasi Manual (Bebas)</option>
                <option value="LOKASI_AMBULANS">🚑 Titik Posisi Ambulans (GPS Lapangan)</option>
                {fktpList.map(f => {
                  const distInfo = f.distance_to_patient_km !== undefined && f.distance_to_patient_km !== null
                    ? ((patientLocation?.source === 'GOOGLE_MAPS_GEOCODER' || patientLocation?.source === 'BUILTIN_ADMINISTRATIVE_CENTROID')
                        ? ` • ${f.distance_to_patient_km} km dari perkiraan pusat kota`
                        : ` • ${f.distance_to_patient_km} km dari GPS pasien`)
                    : '';
                  const typeBadge = f.origin_type === 'SIMULATED_FROM_MAPPED_FACILITY' ? ' [Simulasi]' : '';
                  return (
                    <option key={f.code} value={f.code}>
                      {f.name} ({f.code}){typeBadge}{distInfo}
                    </option>
                  );
                })}
              </select>
            )}
            {currentFktp && (
              <div style={{ fontSize: '0.72rem', color: '#475569', marginTop: 6, padding: '5px 8px', background: isAmbulanceMode ? '#FEF2F2' : isUserPinMode ? '#FFFBEB' : '#F8FAFC', borderRadius: 4, border: '1px solid ' + (isAmbulanceMode ? '#FECACA' : isUserPinMode ? '#FDE68A' : '#E2E8F0') }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 5, marginBottom: 2, fontWeight: 600 }}>
                  {isAmbulanceMode ? (
                    <span style={{ color: '#DC2626' }}>🚑 Titik Posisi Armada Ambulans (LOKASI_AMBULANS)</span>
                  ) : isUserPinMode ? (
                    <span style={{ color: '#D97706' }}>📍 Titik Pin Simulasi Manual (User Pin)</span>
                  ) : currentFktp.origin_type === 'SIMULATED_FROM_MAPPED_FACILITY' ? (
                    <span style={{ color: '#0284C7' }}>⚡ FKTP Simulasi Terpetakan ({currentFktp.provenance?.source || 'OpenStreetMap/Katalog'})</span>
                  ) : (
                    <span style={{ color: '#16A34A' }}>
                      🟢 FKTP Terdaftar (Katalog / Simulasi) ({(currentFktp.regency_city || currentFktp.city || '').toLowerCase().includes('kudus') || currentFktp.code?.startsWith('FKTP-KDS') ? 'Simulasi Kudus' : (currentFktp.regency_city || currentFktp.city || 'Regional')})
                    </span>
                  )}
                  {currentFktp.bpjs_status && (
                    <span style={{ fontSize: '0.68rem', padding: '1px 5px', background: '#E2E8F0', borderRadius: 3, fontWeight: 500 }}>
                      {currentFktp.bpjs_status}
                    </span>
                  )}
                </div>
                <div><strong>Alamat/Identitas:</strong> {currentFktp.address}</div>
                <div style={{ color: '#64748B' }}><strong>Titik Koordinat Asal:</strong> {currentFktp.location?.coordinates?.[1]}, {currentFktp.location?.coordinates?.[0]}</div>
              </div>
            )}
          </div>

          {/* 5. Patient Location Helper (Collapsible Accordion) */}
          <div data-tour="patient-location-accordion" className="portal-accordion-box" style={{ borderColor: patientLocation ? '#C084FC' : '#E9D5FF', background: '#FAF5FF', marginBottom: 16 }}>
            <button
              type="button"
              className="portal-accordion-header"
              onClick={() => setPatientLocOpen(prev => !prev)}
              aria-expanded={patientLocOpen}
              style={{ background: '#FAF5FF', color: '#581C87' }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                <MapPin size={16} color="#7C3AED" />
                <span style={{ fontSize: '0.82rem', fontWeight: 700 }}>
                  Lokasi Pasien Saat Ini <span className="optional-label" style={{ background: '#EDE9FE', color: '#6D28D9' }}>Advisory Opsional</span>
                </span>
                <InfoButton
                  title="Lokasi Pasien Saat Ini (Advisory)"
                  content="Lokasi opsional untuk menghitung estimasi jarak dan waktu tempuh langsung dari titik keberadaan pasien ke RS tujuan, tanpa mengubah FKTP perujuk resmi BPJS."
                />
                {patientLocation && (
                  <span style={{ fontSize: '0.68rem', background: '#DDD6FE', color: '#581C87', padding: '2px 8px', borderRadius: 4, fontWeight: 700 }}>
                    📍 Aktif: {patientLocation.label || 'Koordinat'}
                  </span>
                )}
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                {patientLocOpen ? <ChevronUp size={16} color="#7C3AED" /> : <ChevronDown size={16} color="#7C3AED" />}
              </div>
            </button>

            {patientLocOpen && (
              <div className="portal-accordion-content" style={{ paddingTop: 8, borderTop: '1px solid #E9D5FF' }}>
                <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 8 }}>
                  <button
                    type="button"
                    onClick={handleGetPatientGPS}
                    disabled={gpsStatus === 'LOCATING'}
                    style={{
                      background: '#7C3AED',
                      color: 'white',
                      border: 'none',
                      borderRadius: 6,
                      padding: '4px 10px',
                      fontSize: '0.72rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 4
                    }}
                  >
                    <Navigation size={12} />
                    <span>{gpsStatus === 'LOCATING' ? 'Mencari...' : 'Gunakan GPS'}</span>
                  </button>
                </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: 6 }}>
              <label htmlFor="patient-city-search" style={{ fontSize: '0.74rem', fontWeight: 600, color: '#581C87' }}>
                Cari kota/kabupaten
              </label>
              <input
                id="patient-city-search"
                className="form-input"
                type="search"
                autoComplete="off"
                role="combobox"
                aria-autocomplete="list"
                aria-expanded={patientCitySearchOpen && patientCityMatches.length > 0}
                aria-controls="patient-city-suggestions"
                aria-activedescendant={
                  patientCityHighlightedIndex >= 0 && patientCityMatches[patientCityHighlightedIndex]
                    ? `patient-city-option-${patientCityHighlightedIndex}`
                    : undefined
                }
                placeholder="Contoh: Kota Bandung"
                value={patientCityQuery}
                onFocus={() => setPatientCitySearchOpen(true)}
                onChange={(event) => {
                  patientCityReqIdRef.current++;
                  setPatientCityQuery(event.target.value);
                  setPatientCitySearchOpen(true);
                  setPatientCityHighlightedIndex(-1);
                  setPatientLocation(null);
                  setPatientCityStatus('IDLE');
                  setPatientCityMessage('');
                  setGpsMessage('');
                }}
                onKeyDown={(event) => {
                  if (event.key === 'ArrowDown') {
                    event.preventDefault();
                    if (!patientCitySearchOpen) {
                      setPatientCitySearchOpen(true);
                    }
                    setPatientCityHighlightedIndex(prev => {
                      if (patientCityMatches.length === 0) return -1;
                      return prev < patientCityMatches.length - 1 ? prev + 1 : 0;
                    });
                  } else if (event.key === 'ArrowUp') {
                    event.preventDefault();
                    setPatientCityHighlightedIndex(prev => {
                      if (patientCityMatches.length === 0) return -1;
                      return prev > 0 ? prev - 1 : patientCityMatches.length - 1;
                    });
                  } else if (event.key === 'Enter') {
                    if (patientCitySearchOpen && patientCityHighlightedIndex >= 0 && patientCityMatches[patientCityHighlightedIndex]) {
                      event.preventDefault();
                      handleSelectPatientCity(patientCityMatches[patientCityHighlightedIndex]);
                    } else if (patientCityMatches.length === 1) {
                      event.preventDefault();
                      handleSelectPatientCity(patientCityMatches[0]);
                    }
                  } else if (event.key === 'Escape') {
                    event.preventDefault();
                    setPatientCitySearchOpen(false);
                    setPatientCityHighlightedIndex(-1);
                  }
                }}
                style={{ fontSize: '0.82rem', padding: '8px 10px' }}
              />
              {patientCitySearchOpen && patientCityQuery.trim().length >= 2 && (
                <div
                  id="patient-city-suggestions"
                  role="listbox"
                  aria-label="Pilihan kota atau kabupaten"
                  style={{ maxHeight: 180, overflowY: 'auto', border: '1px solid #DDD6FE', borderRadius: 8, background: 'white' }}
                >
                  {patientCityMatches.length > 0 ? patientCityMatches.map((city, idx) => (
                    <button
                      key={`${city.label}`}
                      id={`patient-city-option-${idx}`}
                      type="button"
                      role="option"
                      aria-selected={idx === patientCityHighlightedIndex || patientLocation?.label === city.label}
                      disabled={patientCityStatus === 'LOCATING'}
                      onMouseDown={(event) => event.preventDefault()}
                      onMouseEnter={() => setPatientCityHighlightedIndex(idx)}
                      onClick={() => handleSelectPatientCity(city)}
                      style={{
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'flex-start',
                        width: '100%',
                        padding: '8px 10px',
                        border: 0,
                        borderBottom: '1px solid #F1F5F9',
                        background: idx === patientCityHighlightedIndex ? '#F3E8FF' : 'white',
                        color: '#334155',
                        textAlign: 'left',
                        cursor: 'pointer'
                      }}
                    >
                      <span style={{ fontSize: '0.8rem', fontWeight: 600 }}>{city.name}</span>
                      <span style={{ fontSize: '0.7rem', color: '#64748B' }}>{city.provinceName}</span>
                    </button>
                  )) : (
                    <div role="status" style={{ padding: '9px 10px', fontSize: '0.75rem', color: '#64748B' }}>
                      Nama wilayah belum ditemukan dalam master administratif. Coba ketik nama kota/kabupaten resmi.
                    </div>
                  )}
                </div>
              )}
              <div className="location-helper">
                <span>Hanya membantu mengurutkan FKTP terdekat; asal rute tetap FKTP perujuk.</span>
                <button type="button" onClick={() => setGuideOpen(true)}>Info lokasi</button>
              </div>
              {patientCityStatus === 'LOCATING' && (
                <div role="status" style={{ fontSize: '0.72rem', color: '#6B21A8' }}>{patientCityMessage}</div>
              )}
              {patientCityStatus === 'SUCCESS' && patientLocation && (
                <div role="status" style={{ fontSize: '0.72rem', color: '#047857' }}>
                  Titik perkiraan pusat wilayah: <strong>{patientLocation.label}</strong> ({patientLocation.lat.toFixed(4)}, {patientLocation.lng.toFixed(4)})
                  {patientLocation.source === 'BUILTIN_ADMINISTRATIVE_CENTROID' ? ' [Koordinat Administratif]' : ' [Google Geocoder]'}. Bukan lokasi pasti pasien.
                  <button type="button" onClick={() => { setPatientLocation(null); setPatientCityQuery(''); setPatientCityStatus('IDLE'); setPatientCityMessage(''); }} style={{ marginLeft: 8, color: '#6B21A8', background: 'transparent', border: 0, textDecoration: 'underline', cursor: 'pointer' }}>
                    Hapus lokasi
                  </button>
                </div>
              )}
              {patientCityStatus === 'ERROR' && (
                <div role="alert" style={{ fontSize: '0.72rem', color: '#B45309' }}>{patientCityMessage}</div>
              )}
            </div>

            {gpsMessage && (
              <div style={{ marginTop: 6, fontSize: '0.72rem', color: gpsStatus === 'SUCCESS' ? '#059669' : '#B45309' }}>
                {gpsMessage}
              </div>
            )}
              </div>
            )}
          </div>

          {/* Primary Action Button: Cari Kandidat Rumah Sakit */}
          <button
            className="btn btn-primary"
            data-tour="search-button"
            style={{ 
              width: '100%', 
              marginTop: 10,
              padding: '10px 16px',
              fontSize: '0.88rem',
              fontWeight: 700,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 8,
              opacity: !canSearch ? 0.6 : 1,
              cursor: !canSearch ? 'not-allowed' : 'pointer'
            }}
            onClick={handleSearchRecommendations}
            disabled={!canSearch}
            title={
              !isOriginReady 
                ? (getSearchBlockedReason()?.title || 'Tentukan titik asal rujukan terlebih dahulu')
                : 'Klik untuk menghitung peringkat rekomendasi RS'
            }
          >
            <Search size={16} />
            <span>{loading ? 'Mencari kandidat faskes...' : 'Cari Kandidat Rumah Sakit'}</span>
          </button>

          {!canSearch && !loading && (() => {
            const blockedReason = getSearchBlockedReason();
            if (!blockedReason) return null;

            if (blockedReason.type === 'FKTP_LOADING') {
              return (
                <div style={{
                  marginTop: 8,
                  padding: '9px 12px',
                  background: '#F0F9FF',
                  border: '1px solid #BAE6FD',
                  borderRadius: 8,
                  fontSize: '0.74rem',
                  color: '#0369A1',
                  lineHeight: 1.45,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 8
                }}>
                  <Loader2 size={15} className="animate-spin" style={{ color: '#0284C7', flexShrink: 0 }} />
                  <div>
                    <div style={{ fontWeight: 700, color: '#0369A1' }}>{blockedReason.title}</div>
                    <div>{blockedReason.message}</div>
                  </div>
                </div>
              );
            }

            if (blockedReason.type === 'FKTP_ERROR') {
              return (
                <div style={{
                  marginTop: 8,
                  padding: '9px 12px',
                  background: '#FEF2F2',
                  border: '1px solid #FECACA',
                  borderRadius: 8,
                  fontSize: '0.74rem',
                  color: '#991B1B',
                  lineHeight: 1.45
                }}>
                  <div style={{ fontWeight: 700, display: 'flex', alignItems: 'center', gap: 5, marginBottom: 3, color: '#DC2626' }}>
                    <AlertTriangle size={13} color="#DC2626" />
                    <span>{blockedReason.title}</span>
                  </div>
                  <div>{blockedReason.message}</div>
                  <div style={{ marginTop: 8, display: 'flex', gap: 6 }}>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => setFktpReloadTrigger(prev => prev + 1)}
                      style={{ padding: '4px 8px', fontSize: '0.72rem' }}
                    >
                      <RotateCcw size={12} />
                      <span>Coba Muat Ulang</span>
                    </button>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={() => {
                        setSelectedFktpCode('SIMULATED_USER_PIN');
                        if (!customPinCoordinates) {
                          const centerLat = patientLocation?.lat || -6.1754;
                          const centerLng = patientLocation?.lng || 106.8272;
                          setCustomPinCoordinates({ lat: Number(centerLat.toFixed(5)), lng: Number(centerLng.toFixed(5)) });
                        }
                      }}
                      style={{ padding: '4px 8px', fontSize: '0.72rem', background: '#D97706', borderColor: '#B45309' }}
                    >
                      <MapPin size={12} />
                      <span>Gunakan Titik Pin Bebas</span>
                    </button>
                  </div>
                </div>
              );
            }

            return (
              <div style={{
                marginTop: 8,
                padding: '9px 12px',
                background: '#FFFBEB',
                border: '1px solid #FDE68A',
                borderRadius: 8,
                fontSize: '0.74rem',
                color: '#92400E',
                lineHeight: 1.45
              }}>
                <div style={{ fontWeight: 700, display: 'flex', alignItems: 'center', gap: 5, marginBottom: 3, color: '#B45309' }}>
                  <AlertTriangle size={13} color="#B45309" />
                  <span>{blockedReason.title || 'Perlu Titik Asal Rute'}</span>
                </div>
                <div>{blockedReason.message}</div>
                {blockedReason.actionType === 'USE_SIMULATED_PIN' && (
                  <div style={{ marginTop: 8, display: 'flex', gap: 6 }}>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={() => {
                        setSelectedFktpCode('SIMULATED_USER_PIN');
                        if (!customPinCoordinates) {
                          const centerLat = patientLocation?.lat || -6.1754;
                          const centerLng = patientLocation?.lng || 106.8272;
                          setCustomPinCoordinates({ lat: Number(centerLat.toFixed(5)), lng: Number(centerLng.toFixed(5)) });
                        }
                      }}
                      style={{ padding: '4px 8px', fontSize: '0.72rem', background: '#D97706', borderColor: '#B45309' }}
                    >
                      <MapPin size={12} />
                      <span>Aktifkan Titik Pin Bebas</span>
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={handleResetToKudus}
                      style={{ padding: '4px 8px', fontSize: '0.72rem' }}
                    >
                      <RotateCcw size={12} />
                      <span>Reset Kudus</span>
                    </button>
                  </div>
                )}
                {blockedReason.actionType === 'AUTO_SELECT_FIRST_FKTP' && fktpList.length > 0 && (
                  <div style={{ marginTop: 8 }}>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => setSelectedFktpCode(fktpList[0].code)}
                      style={{ padding: '4px 8px', fontSize: '0.72rem' }}
                    >
                      <span>Pilih {fktpList[0].name}</span>
                    </button>
                  </div>
                )}
              </div>
            );
          })()}
        </div>

        {/* Right Candidates & Map Panel */}
        <div className="portal-right-col">
          {/* View Mode Toggle Bar (Peta & Daftar | Hanya Daftar RS | Hanya Peta) */}
          <div className="portal-view-toggle-bar" data-tour="view-toggle">
            <div className="view-mode-pill-group" role="tablist" aria-label="Pilihan tampilan hasil rekomendasi">
              <button
                type="button"
                className={`view-mode-pill-btn ${viewMode === 'both' ? 'active' : ''}`}
                onClick={() => setViewMode('both')}
                role="tab"
                aria-selected={viewMode === 'both'}
              >
                <Layers size={14} />
                <span>Peta & Daftar</span>
              </button>
              <button
                type="button"
                className={`view-mode-pill-btn ${viewMode === 'list' ? 'active' : ''}`}
                onClick={() => setViewMode('list')}
                role="tab"
                aria-selected={viewMode === 'list'}
              >
                <Building2 size={14} />
                <span>Hanya Daftar RS</span>
              </button>
              <button
                type="button"
                className={`view-mode-pill-btn ${viewMode === 'map' ? 'active' : ''}`}
                onClick={() => setViewMode('map')}
                role="tab"
                aria-selected={viewMode === 'map'}
              >
                <MapPin size={14} />
                <span>Hanya Peta</span>
              </button>
            </div>
            {recommendations.length > 0 && (
              <span style={{ fontSize: '0.74rem', color: '#64748B' }}>
                {recommendations.length} rekomendasi ditemukan
              </span>
            )}
          </div>

          {/* Interactive Google Map with 3 Distinct Location Entities */}
          {viewMode !== 'list' && (
            <GoogleMapComponent
              originFktp={currentFktp}
              patientLocation={patientLocation}
              candidates={recommendations}
              selectedHospitalCode={selectedHospitalCode}
              onSelectHospital={(code) => setSelectedHospitalCode(code)}
              onMapClick={handleMapClick}
              viewMode={viewMode}
              referralType={referralType}
            />
          )}

          {/* Destination Hospital Filters (Collapsible Accordion) */}
          <div className="portal-accordion-box" style={{ marginTop: 12, marginBottom: 12 }}>
            <button
              type="button"
              className="portal-accordion-header"
              onClick={() => setDestFilterOpen(prev => !prev)}
              aria-expanded={destFilterOpen}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <Filter size={15} color="#475569" />
                <strong style={{ fontSize: '0.82rem', color: '#1E293B' }}>Filter Lanjutan RS Tujuan</strong>
                {(destProvince || destRegency || hospSearchQuery || bpjsOnlyFilter) && (
                  <span style={{ fontSize: '0.68rem', background: '#E0F2FE', color: '#0369A1', padding: '1px 6px', borderRadius: 4, fontWeight: 700 }}>
                    Filter Aktif
                  </span>
                )}
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                {destFilterOpen ? <ChevronUp size={16} color="#64748B" /> : <ChevronDown size={16} color="#64748B" />}
              </div>
            </button>

            {destFilterOpen && (
              <div className="portal-accordion-content" style={{ borderTop: '1px solid #E2E8F0', paddingTop: 8 }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', width: '100%', marginBottom: 6 }}>
                  {selectedProvince && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => {
                        setDestProvince(selectedProvince.name);
                        setDestRegency(selectedRegencyName || '');
                      }}
                      style={{ padding: '3px 8px', fontSize: '0.72rem', height: 'auto', background: '#F1F5F9', border: '1px solid #CBD5E1' }}
                      title="Samakan filter wilayah tujuan dengan wilayah asal FKTP"
                    >
                      <RotateCcw size={11} style={{ marginRight: 4 }} />
                      Samakan Wilayah Asal ({selectedRegencyName || selectedProvince.name})
                    </button>
                  )}
                </div>

                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, width: '100%' }}>
                  <div style={{ flex: '1 1 180px' }}>
                    <label style={{ fontSize: '0.72rem', color: '#64748B', display: 'block', marginBottom: 2 }}>Provinsi Tujuan</label>
                    <select
                      className="form-select"
                      value={destProvince}
                      onChange={(e) => {
                        setDestProvince(e.target.value);
                        setDestRegency('');
                      }}
                      style={{ fontSize: '0.82rem', padding: '6px 10px' }}
                    >
                      <option value="">Semua Provinsi / Nasional</option>
                      {regionsData.provinces.map(p => (
                        <option key={p.code} value={p.name}>{p.name}</option>
                      ))}
                    </select>
                  </div>

                  <div style={{ flex: '1 1 180px' }}>
                    <label style={{ fontSize: '0.72rem', color: '#64748B', display: 'block', marginBottom: 2 }}>Kabupaten / Kota Tujuan</label>
                    <select
                      className="form-select"
                      value={destRegency}
                      onChange={(e) => setDestRegency(e.target.value)}
                      disabled={!destProvince}
                      style={{ fontSize: '0.82rem', padding: '6px 10px' }}
                    >
                      <option value="">Semua Kab/Kota</option>
                      {destRegencies.map(r => (
                        <option key={r.name} value={r.name}>{r.name}</option>
                      ))}
                    </select>
                  </div>

                  <div style={{ flex: '2 1 220px' }}>
                    <label style={{ fontSize: '0.72rem', color: '#64748B', display: 'block', marginBottom: 2 }}>Nama / Kode RS</label>
                    <div style={{ display: 'flex', gap: 6 }}>
                      <input
                        type="text"
                        className="form-input"
                        placeholder="Contoh: Kariadi, Moewardi, RS-KDS..."
                        value={hospSearchQuery}
                        onChange={(e) => setHospSearchQuery(e.target.value)}
                        onKeyDown={(e) => { if (e.key === 'Enter' && canSearch) handleSearchRecommendations(); }}
                        style={{ fontSize: '0.82rem', padding: '6px 10px', flex: 1 }}
                      />
                      <button
                        className="btn btn-secondary"
                        onClick={handleSearchRecommendations}
                        disabled={!canSearch}
                        style={{ 
                          padding: '6px 12px', 
                          fontSize: '0.8rem', 
                          whiteSpace: 'nowrap',
                          opacity: !canSearch ? 0.6 : 1,
                          cursor: !canSearch ? 'not-allowed' : 'pointer'
                        }}
                        title={!canSearch ? 'Tentukan titik asal rute rujukan (FKTP / Titik Pin) terlebih dahulu' : 'Cari RS'}
                      >
                        <Search size={14} />
                        <span>Cari</span>
                      </button>
                    </div>
                  </div>
                </div>

                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 14, alignItems: 'center', width: '100%', marginTop: 6, paddingTop: 6, borderTop: '1px dashed #E2E8F0' }}>
                  <label style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontSize: '0.78rem', cursor: 'pointer', color: '#1E293B' }}>
                    <input
                      type="checkbox"
                      checked={bpjsOnlyFilter}
                      onChange={(e) => setBpjsOnlyFilter(e.target.checked)}
                    />
                    <span>Hanya Faskes Terdaftar BPJS</span>
                  </label>

                  {(destProvince || destRegency || hospSearchQuery || bpjsOnlyFilter) && (
                    <button
                      type="button"
                      onClick={() => {
                        setDestProvince('');
                        setDestRegency('');
                        setHospSearchQuery('');
                        setBpjsOnlyFilter(false);
                        // Run search after state updates are committed
                        setTimeout(() => handleSearchRecommendations(), 0);
                      }}
                      style={{
                        background: 'none',
                        border: 'none',
                        color: '#EF4444',
                        fontSize: '0.75rem',
                        cursor: 'pointer',
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 4,
                        marginLeft: 'auto',
                        padding: 0
                      }}
                    >
                      <RotateCcw size={12} />
                      <span>Reset Filter</span>
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Hospital Recommendations List (Disembunyikan jika Mode Hanya Peta aktif) */}
          <div className="recommendations-list-container">
          {viewMode !== 'map' ? (
            <>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: '#1E293B', margin: 0 }}>
                  Hasil rekomendasi ({recommendations.length})
                </h3>
                <InfoButton
                  title="Sistem Rekomendasi PETA-JKN"
                  content="Peringkat faskes rujukan dihitung secara multikriteria dinamis (DWS) berdasarkan jarak/waktu tempuh aktual, ketersediaan tempat tidur atau kuota spesialis, kelas faskes berjenjang, dan riwayat penerimaan rujukan. Rekomendasi bersifat Clinical Decision Support tanpa menggantikan kewenangan klinis dokter DPJP."
                />
                {searchLatencyMs != null && (
                  <span style={{ fontSize: '0.72rem', fontWeight: 600, padding: '2px 8px', borderRadius: 12, background: '#EFF6FF', color: '#1D4ED8', border: '1px solid #BFDBFE' }}>
                    ⚡ Dihitung dalam {searchLatencyMs} ms
                  </span>
                )}
              </div>
              {lastRefreshedAt && (
                <span style={{ fontSize: '0.72rem', color: '#059669', display: 'inline-block', marginTop: 2 }}>
                  ✓ Rekomendasi & rute diperbarui pukul {lastRefreshedAt} WIB
                </span>
              )}
            </div>
            <span style={{ fontSize: '0.75rem', color: '#64748B' }}>
              Peringkat bantuan · tinjau sebelum memilih
            </span>
          </div>

          {/* Stale Search Indicator Banner */}
          {isSearchStale && hasSearched && (
            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              gap: 12,
              background: '#FFFBEB',
              border: '1px solid #FCD34D',
              borderRadius: 8,
              padding: '10px 14px',
              marginBottom: 12,
              color: '#92400E'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.82rem', lineHeight: 1.4 }}>
                <AlertTriangle size={18} color="#D97706" style={{ flexShrink: 0 }} />
                <span>
                  <strong>Parameter pencarian telah diubah.</strong> Hasil di bawah masih mencerminkan kriteria pencarian sebelumnya.
                </span>
              </div>
              <button
                type="button"
                onClick={handleSearchRecommendations}
                disabled={!canSearch || loading}
                style={{
                  background: '#D97706',
                  color: 'white',
                  border: 'none',
                  borderRadius: 6,
                  padding: '6px 12px',
                  fontSize: '0.78rem',
                  fontWeight: 600,
                  cursor: !canSearch || loading ? 'not-allowed' : 'pointer',
                  whiteSpace: 'nowrap',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 6,
                  boxShadow: '0 1px 2px rgba(0,0,0,0.05)'
                }}
              >
                <RotateCcw size={13} />
                <span>Perbarui Hasil</span>
              </button>
            </div>
          )}

          <div className="recommendation-status" role="status">
            <CheckCircle2 size={14} aria-hidden="true" />
            <span>Hasil pencarian · belum membuat rujukan atau reservasi</span>
          </div>
          <div className="hospital-list" data-tour="results-list">
            {!hasSearched ? (
              !isOriginReady ? (
                <div className="card" style={{ textAlign: 'center', padding: '36px 20px', color: '#64748B' }}>
                  <MapPin size={36} style={{ margin: '0 auto 10px', color: '#0066B3' }} />
                  <div style={{ fontWeight: 700, color: '#1E293B', fontSize: '0.95rem' }}>
                    {getSearchBlockedReason()?.title || 'Tentukan Titik Asal untuk Memulai Rekomendasi'}
                  </div>
                  <div style={{ fontSize: '0.82rem', marginTop: 6, maxWidth: 500, margin: '6px auto 16px', lineHeight: 1.5 }}>
                    {getSearchBlockedReason()?.message}
                  </div>
                  <div style={{ display: 'flex', gap: 8, justifyContent: 'center', flexWrap: 'wrap' }}>
                    {getSearchBlockedReason()?.actionType === 'USE_SIMULATED_PIN' && (
                      <button
                        type="button"
                        className="btn btn-primary"
                        onClick={() => {
                          setSelectedFktpCode('SIMULATED_USER_PIN');
                          if (!customPinCoordinates) {
                            const centerLat = patientLocation?.lat || -6.1754;
                            const centerLng = patientLocation?.lng || 106.8272;
                            setCustomPinCoordinates({ lat: Number(centerLat.toFixed(5)), lng: Number(centerLng.toFixed(5)) });
                          }
                        }}
                        style={{ padding: '6px 16px', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: 6, background: '#D97706', borderColor: '#B45309' }}
                      >
                        <MapPin size={14} />
                        <span>Gunakan Titik Pin Bebas (Simulasi)</span>
                      </button>
                    )}
                    {getSearchBlockedReason()?.actionType === 'AUTO_SELECT_FIRST_FKTP' && fktpList.length > 0 && (
                      <button
                        type="button"
                        className="btn btn-primary"
                        onClick={() => setSelectedFktpCode(fktpList[0].code)}
                        style={{ padding: '6px 16px', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: 6 }}
                      >
                        <Building2 size={14} />
                        <span>Pilih {fktpList[0].name}</span>
                      </button>
                    )}
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={scrollToCatalog}
                      style={{ padding: '6px 14px', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: 6 }}
                      title="Buka direktori faskes nasional (tidak menghitung rute rujukan)"
                    >
                      <Search size={14} />
                      <span>Buka Katalog Direktori RS</span>
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={handleResetToKudus}
                      style={{ padding: '6px 14px', fontSize: '0.8rem' }}
                    >
                      <RotateCcw size={14} />
                      <span>Muat Skenario Demo Kudus</span>
                    </button>
                  </div>
                </div>
              ) : (
                <div className="card" style={{ textAlign: 'center', padding: '36px 20px', color: '#64748B' }}>
                  <Calculator size={36} style={{ margin: '0 auto 10px', color: '#0066B3' }} />
                  <div style={{ fontWeight: 700, color: '#1E293B', fontSize: '0.95rem' }}>
                    Siap Menghitung Rekomendasi Faskes
                  </div>
                  <div style={{ fontSize: '0.82rem', marginTop: 6, maxWidth: 460, margin: '6px auto 16px', lineHeight: 1.5 }}>
                    Parameter rujukan telah siap dari <strong>{currentFktp?.name || 'titik asal terpilih'}</strong>. Klik tombol <strong>Cari Kandidat Rumah Sakit</strong> di panel kiri atau tombol di bawah untuk menghitung skor kecocokan (DWS) berbasis aturan deterministik.
                  </div>
                  <div style={{ display: 'flex', gap: 8, justifyContent: 'center', flexWrap: 'wrap' }}>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={handleSearchRecommendations}
                      disabled={!canSearch}
                      style={{ padding: '6px 16px', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: 6 }}
                    >
                      <Search size={14} />
                      <span>Cari Rumah Sakit Sekarang</span>
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={handleResetToKudus}
                      style={{ padding: '6px 14px', fontSize: '0.8rem' }}
                    >
                      <RotateCcw size={14} />
                      <span>Muat Skenario Demo Kudus</span>
                    </button>
                  </div>
                </div>
              )
            ) : recommendations.length === 0 && !loading ? (
              <div className="card" style={{ textAlign: 'center', padding: '36px 20px', color: '#64748B' }}>
                {isUserPinMode && !isCustomPinValid ? (
                  <>
                    <MapPin size={36} style={{ margin: '0 auto 10px', color: '#D97706' }} />
                    <div style={{ fontWeight: 700, color: '#92400E', fontSize: '0.95rem' }}>
                      Titik Pin Awal Simulasi Belum Ditentukan
                    </div>
                    <div style={{ fontSize: '0.82rem', marginTop: 6, maxWidth: 460, margin: '6px auto 16px', lineHeight: 1.5 }}>
                      Anda berada dalam mode <strong>Titik Pin Asal Simulasi Bebas</strong> untuk wilayah <strong>{selectedRegencyName || selectedProvince?.name || 'terpilih'}</strong>. Silakan klik pada peta di sebelah kanan atau masukkan koordinat pada panel kiri untuk menentukan titik tolak rujukan.
                    </div>
                    <div style={{ display: 'flex', gap: 8, justifyContent: 'center', flexWrap: 'wrap' }}>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        onClick={handleResetToKudus}
                        style={{ padding: '6px 14px', fontSize: '0.8rem' }}
                      >
                        <RotateCcw size={14} />
                        <span>Kembali ke Skenario Kudus</span>
                      </button>
                    </div>
                  </>
                ) : !selectedFktpCode ? (
                  <>
                    <Globe2 size={36} style={{ margin: '0 auto 10px', color: '#94A3B8' }} />
                    <div style={{ fontWeight: 700, color: '#1E293B', fontSize: '0.95rem' }}>
                      Menunggu Pemilihan FKTP Perujuk
                    </div>
                    <div style={{ fontSize: '0.82rem', marginTop: 6, maxWidth: 460, margin: '6px auto 16px', lineHeight: 1.5 }}>
                      Perhitungan rekomendasi dan rute resmi memerlukan titik awal FKTP perujuk. Wilayah <strong>{selectedRegencyName || selectedProvince?.name || 'terpilih'}</strong> belum terhubung ke simulasi FKTP aktif. Lokasi pasien saat ini hanya bersifat advisory dan tidak menggantikan FKTP perujuk.
                    </div>
                    <div style={{ display: 'flex', gap: 8, justifyContent: 'center', flexWrap: 'wrap' }}>
                      <button
                        type="button"
                        className="btn btn-primary"
                        onClick={() => {
                          setSelectedFktpCode('SIMULATED_USER_PIN');
                          if (!customPinCoordinates) {
                            const centerLat = patientLocation?.lat || -6.1754;
                            const centerLng = patientLocation?.lng || 106.8272;
                            setCustomPinCoordinates({ lat: Number(centerLat.toFixed(5)), lng: Number(centerLng.toFixed(5)) });
                          }
                        }}
                        style={{ padding: '6px 14px', fontSize: '0.8rem', background: '#D97706', borderColor: '#B45309' }}
                      >
                        <MapPin size={14} />
                        <span>Gunakan Titik Pin Bebas</span>
                      </button>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        onClick={handleResetToKudus}
                        style={{ padding: '6px 14px', fontSize: '0.8rem' }}
                      >
                        <RotateCcw size={14} />
                        <span>Muat Skenario Demo Kudus</span>
                      </button>
                      <button
                        type="button"
                        className="btn btn-secondary"
                        onClick={scrollToCatalog}
                        style={{ padding: '6px 14px', fontSize: '0.8rem' }}
                      >
                        <Search size={14} />
                        <span>Cari di Katalog Fasilitas</span>
                      </button>
                    </div>
                  </>
                ) : (
                  <>
                    <Activity size={36} style={{ margin: '0 auto 10px', color: '#94A3B8' }} />
                    <div style={{ fontWeight: 700, color: '#1E293B', fontSize: '0.95rem' }}>
                      Tidak Ada Rumah Sakit Rujukan Ditemukan
                    </div>
                    <div style={{ fontSize: '0.82rem', marginTop: 6, maxWidth: 460, margin: '6px auto 16px', lineHeight: 1.5 }}>
                      Tidak ada kandidat rujukan aktif yang cocok dengan filter untuk layanan <strong>{currentService?.name}</strong>. Sesuaikan filter wilayah atau gunakan pencarian katalog di bawah untuk menelusuri profil fasilitas.
                    </div>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => {
                        setDestProvince('');
                        setDestRegency('');
                        setHospSearchQuery('');
                        setBpjsOnlyFilter(false);
                        // Run search after state updates are committed
                        setTimeout(() => handleSearchRecommendations(), 0);
                      }}
                      style={{ padding: '6px 14px', fontSize: '0.8rem', margin: '0 auto' }}
                    >
                      <RotateCcw size={14} />
                      <span>Reset Filter Pencarian RS</span>
                    </button>
                  </>
                )}
              </div>
            ) : null}

            {recommendations.map((cand, idx) => {
              const hosp = cand.hospital || {};
              const breakdown = cand.breakdown || {};
              const isComparisonCandidate = cand.rank === 0 || breakdown.safeguard_category === 'RUTE_TIDAK_TERSEDIA' || breakdown.duration_minutes == null || breakdown.total_dws_score == null || breakdown.capacity_status === 'UNAVAILABLE' || breakdown.data_provenance === 'KATALOG_DIREKTORI';
              const isCatalog = breakdown.capacity_status === 'UNAVAILABLE' || breakdown.total_dws_score == null || breakdown.data_provenance === 'KATALOG_DIREKTORI' || isComparisonCandidate;
              const bpjsStatus = hosp.bpjs_contract_status || 'UNKNOWN';
              const isBpjsVerified = bpjsStatus === 'VERIFIED';
              const isLocked = breakdown.is_locked_by_safeguard;
              const isTop = idx === 0 && !isCatalog && !isLocked && breakdown.duration_minutes != null && !isComparisonCandidate;
              const isSelected = selectedHospitalCode === hosp.code;

              const prevCand = idx > 0 ? recommendations[idx - 1] : null;
              const prevIsComparison = prevCand ? (prevCand.rank === 0 || prevCand.breakdown?.safeguard_category === 'RUTE_TIDAK_TERSEDIA' || prevCand.breakdown?.duration_minutes == null || prevCand.breakdown?.total_dws_score == null || prevCand.breakdown?.capacity_status === 'UNAVAILABLE' || prevCand.breakdown?.data_provenance === 'KATALOG_DIREKTORI') : false;
              const isFirstComparison = isComparisonCandidate && (!prevCand || !prevIsComparison);
              const isFirstRanked = !isComparisonCandidate && idx === 0;

              return (
                <React.Fragment key={hosp.code}>
                  {isFirstRanked && (
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 10, padding: '4px 2px' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                        <span style={{ fontSize: '0.85rem', fontWeight: 700, color: '#0F172A' }}>
                          Opsi Rujukan Berperingkat
                        </span>
                        <span style={{ fontSize: '0.72rem', background: '#EFF6FF', color: '#1D4ED8', padding: '2px 8px', borderRadius: 12, fontWeight: 600 }}>
                          {recommendations.filter(c => c.rank > 0 && c.breakdown?.duration_minutes != null && c.breakdown?.safeguard_category !== 'RUTE_TIDAK_TERSEDIA' && c.breakdown?.total_dws_score != null).length} Faskes Aktif
                        </span>
                      </div>
                      <span style={{ fontSize: '0.72rem', color: '#64748B' }}>
                        Berdasarkan Waktu Tempuh &amp; Kapasitas
                      </span>
                    </div>
                  )}

                  {isFirstComparison && (
                    <div style={{ marginTop: 24, marginBottom: 12 }}>
                      <div style={{ padding: '12px 14px', background: '#F8FAFC', border: '1px solid #E2E8F0', borderLeft: '4px solid #64748B', borderRadius: 8 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontWeight: 700, fontSize: '0.85rem', color: '#1E293B' }}>
                          <Building2 size={16} color="#64748B" />
                          <span>Pembanding Katalog — Bukan Opsi Rujukan Operasional</span>
                        </div>
                        <p style={{ margin: '4px 0 0', fontSize: '0.74rem', color: '#64748B', lineHeight: 1.45 }}>
                          Fasilitas berikut tercatat pada direktori katalog nasional namun berada di luar radius operasional aman (&gt;250 km / rute darat tidak terhubung) dari FKTP pengirim. Ditampilkan sebagai referensi direktori pembanding tanpa peringkat DWS aktif.
                        </p>
                      </div>
                    </div>
                  )}

                  <div
                    className={`hospital-card ${isComparisonCandidate ? 'catalog comparison' : isCatalog ? 'catalog' : ''} ${isLocked ? 'locked' : ''} ${isTop ? 'recommended' : ''}`}
                    data-tour={isTop ? 'top-rec-card' : undefined}
                    style={{
                      borderColor: isSelected ? '#3B82F6' : undefined,
                      boxShadow: isSelected ? '0 0 0 2px rgba(59, 130, 246, 0.2)' : undefined
                    }}
                    tabIndex={0}
                    role="button"
                    aria-pressed={isSelected}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        setSelectedHospitalCode(hosp.code);
                      }
                    }}
                    onMouseEnter={() => setSelectedHospitalCode(hosp.code)}
                    onClick={() => setSelectedHospitalCode(hosp.code)}
                  >
                    <div className="hospital-card-header">
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 6, marginBottom: 6 }}>
                          {/* 1. Objective Rank Badge */}
                          <span style={{ 
                            fontSize: '0.72rem', 
                            fontWeight: 700, 
                            padding: '2px 8px', 
                            borderRadius: 4, 
                            background: isComparisonCandidate ? '#F1F5F9' : isTop ? '#EFF6FF' : '#F8FAFC', 
                            color: isComparisonCandidate ? '#64748B' : isTop ? '#1D4ED8' : '#475569', 
                            border: `1px solid ${isComparisonCandidate ? '#CBD5E1' : isTop ? '#BFDBFE' : '#E2E8F0'}` 
                          }}>
                            {isComparisonCandidate 
                              ? 'Pembanding Katalog (Non-Operasional)' 
                              : referralType === 'GAWAT_DARURAT'
                                ? (cand.rank === 1 ? '🚑 Peringkat #1 (Akses Darurat Tercepat)' : `🚑 Peringkat #${cand.rank} (Alternatif Darurat)`)
                                : cand.rank === 1 
                                  ? 'Peringkat #1 (Kesesuaian Tertinggi)' 
                                  : `Peringkat #${cand.rank}`}
                          </span>

                        {/* 2. Hospital Class */}
                        <span className="hospital-class-badge">{hosp.hospital_class || hosp.type || 'RS'}</span>

                        {/* 3. BPJS Partnership Status */}
                        {isBpjsVerified ? (
                          <span style={{ fontSize: '0.7rem', fontWeight: 600, padding: '2px 8px', borderRadius: 4, background: '#ECFDF5', color: '#065F46', border: '1px solid #A7F3D0' }}>
                            Katalog Terdaftar BPJS (Perlu Verifikasi PKS)
                          </span>
                        ) : (
                          <span style={{ fontSize: '0.7rem', fontWeight: 500, padding: '2px 8px', borderRadius: 4, background: '#F1F5F9', color: '#64748B', border: '1px solid #E2E8F0' }}>
                            Direktori Umum
                          </span>
                        )}

                        {/* 4. Coverage / Status */}
                        {!isCatalog ? (
                          <span style={{ fontSize: '0.7rem', fontWeight: 600, padding: '2px 8px', borderRadius: 4, background: '#F1F5F9', color: '#475569', border: '1px solid #CBD5E1' }}>
                            {breakdown.scenario_scope_label || (selectedRegencyName?.toLowerCase().includes('kudus') ? 'Konteks Simulasi: FKTP Kudus (Asal Rute)' : `Metrik Simulasi PETA-JKN (${selectedRegencyName || 'Regional'})`)}
                          </span>
                        ) : (
                          <span style={{ fontSize: '0.7rem', fontWeight: 500, padding: '2px 8px', borderRadius: 4, background: '#F8FAFC', color: '#64748B', border: '1px solid #E2E8F0' }}>
                            Katalog Terdaftar
                          </span>
                        )}

                        {/* 5. Safeguard Lock Tag if applicable */}
                        {isLocked && (
                          (breakdown.safeguard_category === 'RUTE_TIDAK_TERSEDIA' || breakdown.duration_minutes == null) ? (
                            <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#FEF3C7', color: '#92400E', border: '1px solid #FCD34D' }}>
                              Rute Darat Tidak Tersedia (Lintas Pulau / Jarak Jauh)
                            </span>
                          ) : (breakdown.safeguard_category === 'OVERCAPACITY_BOR' || (breakdown.bor != null && breakdown.bor >= 85)) ? (
                            <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#FEE2E2', color: '#991B1B', border: '1px solid #FCA5A5' }}>
                              Kapasitas Penuh (BOR {breakdown.bor != null ? `${breakdown.bor.toFixed(1)}%` : '≥85%'})
                            </span>
                          ) : (breakdown.safeguard_category === 'KUOTA_HABIS' || (breakdown.quota_remaining != null && breakdown.quota_remaining <= 0)) ? (
                            <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#FFEDD5', color: '#9A3412', border: '1px solid #FDBA74' }}>
                              Kuota Poli Habis (0 Slot)
                            </span>
                          ) : (
                            <span style={{ fontSize: '0.7rem', fontWeight: 700, padding: '2px 8px', borderRadius: 4, background: '#FEE2E2', color: '#991B1B', border: '1px solid #FCA5A5' }}>
                              Terkunci Safeguard
                            </span>
                          )
                        )}
                      </div>

                      <h4 className="hospital-name" style={{ margin: '0 0 4px', fontSize: '1.02rem', fontWeight: 700, color: '#0F172A' }}>
                        {hosp.name}
                      </h4>
                      <p style={{ fontSize: '0.78rem', color: '#64748B', margin: '0 0 6px 0' }}>
                        {hosp.address}{hosp.regency || hosp.regency_city || hosp.city ? ` • ${hosp.regency || hosp.regency_city || hosp.city}` : ''}{hosp.province ? `, ${hosp.province}` : ''}
                      </p>

                      {/* Primary Decision Drivers: Service Suitability & Top Ranking Driver */}
                      <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 6, marginTop: 4 }}>
                        {/* Status Kecocokan Layanan (Primer) */}
                        {(!isComparisonCandidate && !cand.service?.name?.includes('Katalog Publik') && hosp.coverage_status !== 'CATALOG_ONLY') ? (
                          <span style={{ 
                            display: 'inline-flex', 
                            alignItems: 'center', 
                            gap: 4, 
                            fontSize: '0.72rem', 
                            fontWeight: 600, 
                            color: '#15803D', 
                            background: '#F0FDF4', 
                            border: '1px solid #BBF7D0', 
                            padding: '2px 8px', 
                            borderRadius: 4 
                          }}>
                            <CheckCircle2 size={12} />
                            <span>Layanan Sesuai: {cand.service?.name || 'Spesialis Terpilih'} (Tercatat)</span>
                          </span>
                        ) : (
                          <span style={{ 
                            display: 'inline-flex', 
                            alignItems: 'center', 
                            gap: 4, 
                            fontSize: '0.72rem', 
                            fontWeight: 600, 
                            color: '#B45309', 
                            background: '#FFFBEB', 
                            border: '1px solid #FDE68A', 
                            padding: '2px 8px', 
                            borderRadius: 4 
                          }}>
                            <AlertTriangle size={12} />
                            <span>Layanan: Belum Terverifikasi di Direktori</span>
                          </span>
                        )}

                        {/* 1-2 Faktor Utama Penjelas Ranking (Primer) */}
                        {isComparisonCandidate ? (
                          <span style={{ fontSize: '0.72rem', fontWeight: 600, color: '#64748B', background: '#F8FAFC', border: '1px solid #E2E8F0', padding: '2px 8px', borderRadius: 4 }}>
                            Faktor Status: Pembanding Direktori (Non-Operasional)
                          </span>
                        ) : isLocked ? (
                          <span style={{ fontSize: '0.72rem', fontWeight: 600, color: '#991B1B', background: '#FEF2F2', border: '1px solid #FECACA', padding: '2px 8px', borderRadius: 4 }}>
                            Faktor Penentu: Terkunci Safeguard ({breakdown.safeguard_reason || 'Kapasitas Penuh / Kuota Habis'})
                          </span>
                        ) : referralType === 'RAWAT_INAP' ? (
                          <span style={{ fontSize: '0.72rem', fontWeight: 600, color: '#0369A1', background: '#F0F9FF', border: '1px solid #BAE6FD', padding: '2px 8px', borderRadius: 4 }}>
                            Faktor Utama: Ketersediaan BOR {breakdown.bor != null ? `${breakdown.bor.toFixed(1)}%` : '-'} · Waktu Tempuh {breakdown.duration_minutes != null ? `${breakdown.duration_minutes} mnt` : '-'} (Bobot BOR 60% + ETA 40%)
                          </span>
                        ) : referralType === 'GAWAT_DARURAT' ? (
                          <span style={{ fontSize: '0.72rem', fontWeight: 600, color: '#0369A1', background: '#F0F9FF', border: '1px solid #BAE6FD', padding: '2px 8px', borderRadius: 4 }}>
                            Faktor Utama: Akses Darurat (ETA {breakdown.duration_minutes != null ? `${breakdown.duration_minutes} mnt` : '-'}, Bobot 70%) · BOR RS {breakdown.bor != null ? `${breakdown.bor.toFixed(1)}%` : '-'}
                          </span>
                        ) : (
                          <span style={{ fontSize: '0.72rem', fontWeight: 600, color: '#0369A1', background: '#F0F9FF', border: '1px solid #BAE6FD', padding: '2px 8px', borderRadius: 4 }}>
                            Faktor Utama: Sisa Kuota Poli {breakdown.quota_remaining != null ? `${breakdown.quota_remaining} slot` : '-'} · Waktu Tempuh {breakdown.duration_minutes != null ? `${breakdown.duration_minutes} mnt` : '-'} (Bobot Kuota 35% + ETA 35%)
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Modest DWS Score Indicator */}
                    <div style={{ textAlign: 'right', flexShrink: 0, paddingLeft: 12 }}>
                      {isComparisonCandidate ? (
                        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end' }}>
                          <span style={{ fontSize: '0.95rem', fontWeight: 800, color: '#94A3B8' }}>RUTE N/A</span>
                          <span style={{ fontSize: '0.68rem', color: '#64748B', fontWeight: 600 }}>DWS Ditiadakan</span>
                          <span style={{ fontSize: '0.62rem', color: '#94A3B8', marginTop: 1 }}>Pembanding Direktori</span>
                        </div>
                      ) : !isCatalog ? (
                        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end' }}>
                          <span style={{ 
                            fontSize: '1.05rem', 
                            fontWeight: 800, 
                            color: isLocked ? '#DC2626' : breakdown.total_dws_score >= 75 ? '#0066B3' : '#475569' 
                          }}>
                            {breakdown.duration_minutes == null ? 'Rute N/A' : isLocked ? '0.0 pt' : `${breakdown.total_dws_score?.toFixed(1)} pt`}
                          </span>
                          <span style={{ fontSize: '0.68rem', color: '#64748B', fontWeight: 600 }}>
                            Skor DWS (Maks 100)
                          </span>
                          <span style={{ fontSize: '0.62rem', color: '#94A3B8', display: 'block', marginTop: 1 }}>
                            Kesesuaian Aturan Rujukan
                          </span>
                        </div>
                      ) : (
                        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end' }}>
                          <span style={{ fontSize: '0.9rem', fontWeight: 700, color: '#64748B' }}>KATALOG</span>
                          <span style={{ fontSize: '0.68rem', color: '#94A3B8' }}>Katalog Statis</span>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Operational Metrics & Provenance */}
                  <div className="metrics-row" style={{ marginTop: 12 }}>
                    {referralType === 'RAWAT_INAP' ? (
                      <>
                        {/* 1. Rute dari FKTP */}
                        <div className="metric-item">
                          <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                            <span className="metric-label">Rute dari FKTP</span>
                            <InfoButton
                              title="Rute & Jarak Tempuh"
                              content="Waktu tempuh dan jarak dihitung dari titik FKTP asal (atau pin rujukan) ke rumah sakit menggunakan rute darat nyata."
                            />
                          </div>
                          {breakdown.duration_minutes != null ? (
                            <>
                              <span className="metric-value">
                                {breakdown.duration_minutes} mnt ({breakdown.road_distance_km || breakdown.distance_km || '-'} km)
                              </span>
                              <span style={{ fontSize: '0.68rem', color: breakdown.routing_engine?.includes('Heuristik') ? '#D97706' : '#64748B' }}>
                                {breakdown.route_provenance || (
                                  breakdown.routing_engine?.includes('Google') 
                                    ? 'Google Routes (Trafik aktual)' 
                                    : breakdown.routing_engine?.includes('Cache')
                                      ? 'Rute jalan terverifikasi'
                                      : 'Estimasi jalan simulasi'
                                )}
                              </span>
                            </>
                          ) : (
                            <>
                              <span className="metric-value" style={{ color: '#DC2626', fontSize: '0.8rem' }}>
                                Rute Tidak Tersedia
                              </span>
                              <span style={{ fontSize: '0.68rem', color: '#DC2626' }}>
                                {breakdown.route_provenance || (breakdown.distance_km != null && breakdown.distance_km > 250
                                  ? `Jarak ${breakdown.distance_km.toFixed(0)} km (> 250 km)`
                                  : 'Lintas pulau tanpa rute darat')}
                              </span>
                            </>
                          )}
                        </div>

                        {/* 2. Kapasitas Kamar Rawat (TT Kosong & BOR) */}
                        <div className="metric-item">
                          <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                            <span className="metric-label">Kapasitas Kamar Rawat</span>
                            <InfoButton
                              title="Kapasitas Kamar Rawat Inap"
                              content="Menampilkan ketersediaan tempat tidur (TT) kosong dan BOR rumah sakit. Kuota poliklinik rawat jalan tidak dinilai pada rujukan rawat inap."
                            />
                          </div>
                          {!isCatalog && cand.siranap_summary ? (
                            <>
                              <span className="metric-value" style={{ color: cand.siranap_summary.bor >= 85 ? '#DC2626' : '#059669' }}>
                                {cand.siranap_summary.available_beds ?? (cand.siranap_summary.total_beds ? Math.max(0, cand.siranap_summary.total_beds - (cand.siranap_summary.occupied_beds || 0)) : '-')} TT Kosong
                              </span>
                              <span style={{ fontSize: '0.68rem', color: '#64748B' }}>
                                Total {cand.siranap_summary.total_beds || '-'} TT • BOR {cand.siranap_summary.bor != null ? `${cand.siranap_summary.bor}%` : '-'}
                              </span>
                            </>
                          ) : !isCatalog && breakdown.bor != null ? (
                            <>
                              <span className="metric-value" style={{ color: breakdown.bor >= 85 ? '#DC2626' : '#059669' }}>
                                BOR {breakdown.bor}%
                              </span>
                              <span style={{ fontSize: '0.68rem', color: '#64748B' }}>
                                {breakdown.bor >= 85 ? 'BOR Melebihi Batas (≥85%)' : 'Kapasitas Kamar Tersedia'}
                              </span>
                            </>
                          ) : (
                            <>
                              <span className="metric-value" style={{ color: '#64748B', fontSize: '0.85rem' }}>
                                Belum Terhubung
                              </span>
                              <span style={{ fontSize: '0.68rem', color: '#94A3B8' }}>
                                Katalog Statis
                              </span>
                            </>
                          )}
                        </div>

                        {/* 3. Safeguard BOR RS */}
                        <div className="metric-item">
                          <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                            <span className="metric-label">Safeguard BOR RS</span>
                            <InfoButton
                              title="Safeguard Keterisian RS"
                              content="Batas aman keterisian total RS. Fasilitas dengan BOR ≥85% dikunci secara otomatis guna mencegah overcapacity rawat inap."
                            />
                          </div>
                          {!isCatalog && breakdown.bor != null ? (
                            <>
                              <span className="metric-value" style={{ color: breakdown.bor >= 85 ? '#DC2626' : '#059669' }}>
                                {breakdown.bor >= 85 ? 'Terkunci (≥85%)' : 'Lolos Safeguard (<85%)'}
                              </span>
                              <span style={{ fontSize: '0.68rem', color: breakdown.bor >= 85 ? '#DC2626' : '#64748B', fontWeight: breakdown.bor >= 85 ? 600 : 400 }}>
                                {breakdown.bor >= 85 ? 'Overcapacity (≥85%)' : `BOR Total ${breakdown.bor}%`}
                              </span>
                            </>
                          ) : (
                            <>
                              <span className="metric-value" style={{ color: '#64748B', fontSize: '0.85rem' }}>
                                Belum Terhubung
                              </span>
                              <span style={{ fontSize: '0.68rem', color: '#94A3B8' }}>
                                Katalog Statis
                              </span>
                            </>
                          )}
                        </div>
                      </>
                    ) : referralType === 'GAWAT_DARURAT' ? (
                      <>
                        {/* 1. Waktu Tempuh Darurat (Bobot 70%) */}
                        <div className="metric-item">
                          <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                            <span className="metric-label">Waktu Tempuh Darurat</span>
                            <InfoButton
                              title="Waktu Tempuh Darurat (Bobot 70%)"
                              content="Pada kondisi darurat, kecepatan akses fisik menjadi faktor krusial dengan bobot 70% dalam skor DWS."
                            />
                          </div>
                          {breakdown.duration_minutes != null ? (
                            <>
                              <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                                <span className="metric-value" style={{ color: breakdown.duration_minutes <= 30 ? '#059669' : breakdown.duration_minutes <= 60 ? '#D97706' : '#DC2626' }}>
                                  {breakdown.duration_minutes} mnt ({breakdown.road_distance_km || breakdown.distance_km || '-'} km)
                                </span>
                                {(() => {
                                  const prov = breakdown.route_data_provenance || breakdown.route_provenance;
                                  const isHeuristic = prov === 'HEURISTIC_ESTIMATE' || breakdown.traffic_condition === 'ESTIMASI_SIMULASI';
                                  const cond = breakdown.traffic_condition || breakdown.traffic_status;

                                  if (isHeuristic) {
                                    return (
                                      <span style={{
                                        fontSize: '0.65rem',
                                        fontWeight: 600,
                                        padding: '1px 6px',
                                        borderRadius: 3,
                                        background: '#F1F5F9',
                                        color: '#475569',
                                        border: '1px solid #CBD5E1'
                                      }}>
                                        Trafik Belum Tersedia
                                      </span>
                                    );
                                  }
                                  if (cond === 'PADAT') {
                                    return (
                                      <span style={{
                                        fontSize: '0.65rem',
                                        fontWeight: 700,
                                        padding: '1px 6px',
                                        borderRadius: 3,
                                        background: '#FEE2E2',
                                        color: '#991B1B',
                                        border: '1px solid #FCA5A5'
                                      }}>
                                        Padat
                                      </span>
                                    );
                                  }
                                  if (cond === 'RAMAI_LANCAR') {
                                    return (
                                      <span style={{
                                        fontSize: '0.65rem',
                                        fontWeight: 700,
                                        padding: '1px 6px',
                                        borderRadius: 3,
                                        background: '#FEF3C7',
                                        color: '#92400E',
                                        border: '1px solid #FDE68A'
                                      }}>
                                        Ramai Lancar
                                      </span>
                                    );
                                  }
                                  if (cond === 'LANCAR') {
                                    return (
                                      <span style={{
                                        fontSize: '0.65rem',
                                        fontWeight: 700,
                                        padding: '1px 6px',
                                        borderRadius: 3,
                                        background: '#EFF6FF',
                                        color: '#1E40AF',
                                        border: '1px solid #BFDBFE'
                                      }}>
                                        Lancar
                                      </span>
                                    );
                                  }
                                  return null;
                                })()}
                              </div>
                              <span style={{ fontSize: '0.68rem', color: '#64748B' }}>
                                {breakdown.traffic_delay_minutes > 0 ? `+${breakdown.traffic_delay_minutes} mnt macet • ` : ''}
                                {(() => {
                                  const prov = breakdown.route_data_provenance || breakdown.route_provenance;
                                  if (prov === 'LIVE_TRAFFIC_ESTIMATE') return 'Google Routes Live Traffic';
                                  if (prov === 'CACHED_TRAFFIC_ESTIMATE') return 'Google Routes (Trafik Tersimpan)';
                                  if (prov === 'NON_TRAFFIC_ROUTE_ESTIMATE') return 'Rute Darat Standar';
                                  if (prov === 'HEURISTIC_ESTIMATE') return 'Estimasi Jarak Lurus (Trafik N/A)';
                                  return prov || (breakdown.routing_engine?.includes('Google') ? 'Google Routes' : 'Estimasi darurat');
                                })()}
                              </span>
                            </>
                          ) : (
                            <>
                              <span className="metric-value" style={{ color: '#DC2626', fontSize: '0.8rem' }}>
                                Rute Tidak Tersedia
                              </span>
                              <span style={{ fontSize: '0.68rem', color: '#DC2626' }}>
                                Tidak dapat dijangkau rute darat
                              </span>
                            </>
                          )}
                        </div>

                        {/* 2. Kesiapan Layanan IGD */}
                        <div className="metric-item">
                          <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                            <span className="metric-label">Kesiapan Layanan IGD</span>
                            <InfoButton
                              title="Prosedur Kesiapan Layanan IGD"
                              content="PETA-JKN belum terhubung langsung ke telemetry bed live IGD. Dokter/petugas wajib mengonfirmasi via telepon sebelum merujuk pasien gawat darurat."
                            />
                          </div>
                          <span className="metric-value" style={{ color: '#0369A1', fontSize: '0.82rem', fontWeight: 700 }}>
                            {hosp.phone ? `☎ ${hosp.phone}` : 'Hubungi IGD RS'}
                          </span>
                          <span style={{ fontSize: '0.68rem', color: '#DC2626', fontWeight: 600 }}>
                            Wajib konfirmasi telepon langsung
                          </span>
                        </div>

                        {/* 3. Safeguard BOR RS (Bobot 30%) */}
                        <div className="metric-item">
                          <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                            <span className="metric-label">Safeguard BOR RS (30%)</span>
                            <InfoButton
                              title="Safeguard Keterisian Total RS"
                              content="Keterisian total rumah sakit diperhitungkan 30% untuk meminimalkan penumpukan di RS yang sedang overload (BOR ≥85%). Kuota poliklinik tidak dinilai (0%)."
                            />
                          </div>
                          {!isCatalog && breakdown.bor != null ? (
                            <>
                              <span className="metric-value" style={{ color: breakdown.bor >= 85 ? '#DC2626' : '#059669' }}>
                                BOR {breakdown.bor}%
                              </span>
                              <span style={{ fontSize: '0.68rem', color: breakdown.bor >= 85 ? '#DC2626' : '#64748B', fontWeight: breakdown.bor >= 85 ? 600 : 400 }}>
                                {breakdown.bor >= 85 ? 'Overcapacity (≥85%)' : 'Kapasitas RS Aman'}
                              </span>
                            </>
                          ) : (
                            <>
                              <span className="metric-value" style={{ color: '#64748B', fontSize: '0.85rem' }}>
                                Belum Terhubung
                              </span>
                              <span style={{ fontSize: '0.68rem', color: '#94A3B8' }}>
                                Katalog Statis
                              </span>
                            </>
                          )}
                        </div>
                      </>
                    ) : (
                      <>
                        {/* 1. Rute dari FKTP (Rawat Jalan) */}
                        <div className="metric-item">
                          <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                            <span className="metric-label">Rute dari FKTP</span>
                            <InfoButton
                              title="Rute & Jarak Tempuh"
                              content="Waktu tempuh dan jarak dihitung dari titik FKTP asal (atau pin rujukan) ke rumah sakit menggunakan rute darat nyata."
                            />
                          </div>
                          {breakdown.duration_minutes != null ? (
                            <>
                              <span className="metric-value">
                                {breakdown.duration_minutes} mnt ({breakdown.road_distance_km || breakdown.distance_km || '-'} km)
                              </span>
                              <span style={{ fontSize: '0.68rem', color: breakdown.routing_engine?.includes('Heuristik') ? '#D97706' : '#64748B' }}>
                                {breakdown.route_provenance || (
                                  breakdown.routing_engine?.includes('Google') 
                                    ? 'Google Routes (Trafik aktual)' 
                                    : breakdown.routing_engine?.includes('Cache')
                                      ? 'Rute jalan terverifikasi'
                                      : 'Estimasi jalan simulasi'
                                )}
                              </span>
                            </>
                          ) : (
                            <>
                              <span className="metric-value" style={{ color: '#DC2626', fontSize: '0.8rem' }}>
                                Rute Tidak Tersedia
                              </span>
                              <span style={{ fontSize: '0.68rem', color: '#DC2626' }}>
                                {breakdown.route_provenance || (breakdown.distance_km != null && breakdown.distance_km > 250
                                  ? `Jarak ${breakdown.distance_km.toFixed(0)} km (> 250 km)`
                                  : 'Lintas pulau tanpa rute darat')}
                              </span>
                            </>
                          )}
                        </div>

                        {/* 2. Sisa Kuota Poli Rawat Jalan */}
                        <div className="metric-item">
                          <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                            <span className="metric-label">Sisa Kuota Poli Rawat Jalan</span>
                            <InfoButton
                              title="Kuota Pelayanan Spesialis"
                              content="Slot antrean poliklinik spesialis yang tersedia untuk tanggal rujukan. Kuota ini merupakan slot layanan rawat jalan, bukan tempat tidur rawat inap."
                            />
                          </div>
                          {!isCatalog && breakdown.quota_remaining != null ? (
                            <>
                              <span className="metric-value" style={{ color: breakdown.quota_remaining === 0 ? '#DC2626' : '#1E293B' }}>
                                {breakdown.quota_remaining} / {cand.service?.quota_total || 20}
                              </span>
                              <span style={{ fontSize: '0.68rem', color: breakdown.quota_remaining === 0 ? '#DC2626' : '#64748B' }}>
                                {breakdown.quota_remaining === 0 ? 'Kuota Habis (0 slot)' : 'Slot antrean poliklinik'}
                              </span>
                            </>
                          ) : (
                            <>
                              <span className="metric-value" style={{ color: '#64748B', fontSize: '0.85rem' }}>
                                Belum Terhubung
                              </span>
                              <span style={{ fontSize: '0.68rem', color: '#94A3B8' }}>
                                Katalog Statis
                              </span>
                            </>
                          )}
                        </div>

                        {/* 3. Keterisian Total RS (BOR) */}
                        <div className="metric-item">
                          <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                            <span className="metric-label">Keterisian Total RS (BOR)</span>
                            <InfoButton
                              title="Keterisian Total Rumah Sakit (BOR)"
                              content="Bed Occupancy Rate (BOR) keseluruhan faskes. Digunakan sebagai indikator penyeimbang beban antarfaskes (safeguard) agar RS tidak overload."
                            />
                          </div>
                          {!isCatalog && breakdown.bor != null ? (
                            <>
                              <span className="metric-value" style={{ color: breakdown.bor >= 85 ? '#DC2626' : breakdown.bor > 70 ? '#D97706' : '#059669' }}>
                                {breakdown.bor}%
                              </span>
                              <span style={{ fontSize: '0.68rem', color: breakdown.bor >= 85 ? '#DC2626' : '#64748B', fontWeight: breakdown.bor >= 85 ? 600 : 400 }}>
                                {breakdown.bor >= 85 ? 'Overcapacity (≥85%)' : 'Kapasitas Aman (<85%)'}
                              </span>
                            </>
                          ) : (
                            <>
                              <span className="metric-value" style={{ color: '#64748B', fontSize: '0.85rem' }}>
                                Belum Terhubung
                              </span>
                              <span style={{ fontSize: '0.68rem', color: '#94A3B8' }}>
                                Katalog Statis
                              </span>
                            </>
                          )}
                        </div>
                      </>
                    )}

                    {/* 4. Common Metric: Sumber & Provenance Data */}
                    <div className="metric-item">
                      <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                        <span className="metric-label">Sumber & Provenance</span>
                        <InfoButton
                          title="Transparansi Provenance Data"
                          content="PETA-JKN membedakan secara tegas data profil direktori resmi, data simulasi kapasitas internal, dan status faskes katalog untuk menjaga integritas klinis."
                        />
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 2, marginTop: 2 }}>
                        <span style={{ fontSize: '0.7rem', color: '#0F172A', fontWeight: 600 }}>
                          Profil: <span style={{ fontWeight: 500, color: '#334155' }}>{breakdown.profile_provenance || hosp.data_source || 'Katalog Direktori'}</span>
                        </span>
                        <span style={{ fontSize: '0.68rem', color: '#475569' }}>
                          Kapasitas: <span style={{ fontWeight: 500, color: '#2563EB' }}>{breakdown.capacity_provenance || (!isCatalog ? 'Simulasi PETA-JKN' : 'Katalog Statis')}</span>
                        </span>
                        <span style={{ fontSize: '0.65rem', color: '#64748B' }}>
                          Sinkron: {(hosp.source_updated_at || hosp.updated_at || '').substring(0, 10) || 'Data Statis'}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* IGD Telemetry & Safeguard Notice for Emergency Referrals */}
                  {referralType === 'GAWAT_DARURAT' && !isCatalog && (
                    <div style={{
                      marginTop: 8,
                      padding: '6px 10px',
                      background: '#F8FAFC',
                      border: '1px solid #E2E8F0',
                      borderRadius: 6,
                      fontSize: '0.71rem',
                      color: '#475569',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 6
                    }}>
                      <Info size={14} color="#0284C7" style={{ flexShrink: 0 }} />
                      <span>
                        <strong>Catatan Kesiapan IGD:</strong> Sistem belum terhubung ke feed live IGD RS. Ambang BOR ≥85% adalah safeguard kapasitas total RS, bukan jam layanan atau ketersediaan bed IGD. Wajib hubungi IGD RS langsung{hosp.phone ? ` (${hosp.phone})` : ''}.
                      </span>
                    </div>
                  )}

                  {/* PETA-JKN Inpatient Capacity Simulation (SIRANAP) Section */}
                  {cand.siranap_summary ? (() => {
                    const sSummary = cand.siranap_summary;
                    const cardKey = hosp.code || hosp.facility_id || `card-${idx}`;
                    const isRawatInap = referralType === 'RAWAT_INAP';
                    const isExpanded = isRawatInap || !!expandedBedSims[cardKey];
                    const bedClasses = sSummary.beds || sSummary.classes || [];
                    const borValue = sSummary.bor != null ? sSummary.bor : (sSummary.bor_percentage != null ? sSummary.bor_percentage : 0);

                    return (
                      <div style={{
                        marginTop: 10,
                        padding: '10px 14px',
                        background: '#F0F9FF',
                        border: '1px solid #BAE6FD',
                        borderRadius: 8
                      }}>
                        {/* Header & Progressive Disclosure Toggle */}
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 6, marginBottom: isExpanded ? 8 : 0 }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                            <BedDouble size={16} color="#0284C7" />
                            <span style={{ fontSize: '0.8rem', fontWeight: 700, color: '#0369A1' }}>
                              Simulasi kapasitas rawat inap PETA-JKN
                            </span>
                            <span style={{
                              fontSize: '0.66rem',
                              fontWeight: 700,
                              padding: '2px 7px',
                              borderRadius: 4,
                              background: '#FFF7ED',
                              color: '#9A3412',
                              border: '1px solid #FED7AA'
                            }}>
                              DATA SIMULASI — BUKAN DATA SIRANAP RESMI
                            </span>
                          </div>

                          {!isRawatInap && (
                            <button
                              type="button"
                              aria-expanded={isExpanded}
                              aria-controls={`bed-sim-details-${cardKey}`}
                              onClick={(e) => {
                                e.stopPropagation();
                                toggleBedSim(cardKey);
                              }}
                              onKeyDown={(e) => {
                                if (e.key === 'Escape' && isExpanded) {
                                  e.preventDefault();
                                  e.stopPropagation();
                                  toggleBedSim(cardKey);
                                }
                              }}
                              style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                gap: 4,
                                fontSize: '0.72rem',
                                fontWeight: 600,
                                color: '#0284C7',
                                background: '#E0F2FE',
                                border: '1px solid #BAE6FD',
                                borderRadius: 4,
                                padding: '3px 8px',
                                cursor: 'pointer'
                              }}
                            >
                              <span>{isExpanded ? 'Tutup Rincian' : `Buka Rincian (${sSummary.available_beds} TT Kosong)`}</span>
                              {isExpanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                            </button>
                          )}
                        </div>

                        {/* Collapsed summary for non-rawat-inap */}
                        {!isExpanded && !isRawatInap && (
                          <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: 8, fontSize: '0.72rem', color: '#475569', marginTop: 4 }}>
                            <span>Kosong (simulasi): <strong style={{ color: sSummary.available_beds > 0 ? '#059669' : '#DC2626' }}>{sSummary.available_beds} TT</strong></span>
                            <span>•</span>
                            <span>BOR simulasi: <strong>{borValue}%</strong></span>
                            <span>•</span>
                            <span>Total simulasi: <strong>{sSummary.total_beds} TT</strong></span>
                          </div>
                        )}

                        {/* Expanded Details */}
                        {isExpanded && (
                          <div id={`bed-sim-details-${cardKey}`}>
                            {/* Bed Summary Stats */}
                            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, fontSize: '0.74rem', color: '#334155', marginBottom: 8, marginTop: 4 }}>
                              <span>Total tempat tidur (simulasi): <strong>{sSummary.total_beds}</strong> TT</span>
                              <span>Terisi (simulasi): <strong>{sSummary.occupied_beds}</strong> TT</span>
                              <span>
                                Kosong pada simulasi:{' '}
                                <strong style={{ color: sSummary.available_beds > 0 ? '#059669' : '#DC2626' }}>
                                  {sSummary.available_beds} TT
                                </strong>
                              </span>
                              <span>BOR simulasi: <strong>{borValue}%</strong></span>
                              <span style={{ color: '#64748B' }}>
                                Waktu pembaruan sumber: Tidak ada (dihitung oleh simulasi PETA-JKN)
                              </span>
                              {breakdown.bor != null && Math.abs(breakdown.bor - borValue) > 0.05 && (
                                <div style={{ width: '100%', fontSize: '0.68rem', color: '#475569', background: '#F1F5F9', padding: '4px 8px', borderRadius: 4, marginTop: 4 }}>
                                  ℹ️ <strong>Konteks Metrik BOR:</strong> Angka ringkasan <strong>{breakdown.bor}%</strong> digunakan pada perhitungan bobot formula DWS, sedangkan angka rincian <strong>{borValue}%</strong> dihitung dari agregasi kamar simulasi ({sSummary.occupied_beds}/{sSummary.total_beds} TT).
                                </div>
                              )}
                            </div>

                            {/* Bed Classes Chips */}
                            {bedClasses.length > 0 && (
                              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 8 }}>
                                {bedClasses.map((cls, cIdx) => {
                                  const cName = cls.category_name || cls.room_class || `Kelas ${cIdx + 1}`;
                                  return (
                                    <div
                                      key={cIdx}
                                      style={{
                                        fontSize: '0.7rem',
                                        padding: '3px 8px',
                                        borderRadius: 6,
                                        background: cls.available_beds > 0 ? '#FFFFFF' : '#FEF2F2',
                                        border: `1px solid ${cls.available_beds > 0 ? '#CBD5E1' : '#FECACA'}`,
                                        display: 'flex',
                                        alignItems: 'center',
                                        gap: 4
                                      }}
                                    >
                                      <span style={{ fontWeight: 600, color: '#1E293B' }}>{cName} (simulasi):</span>
                                      <span style={{
                                        fontWeight: 700,
                                        color: cls.available_beds > 0 ? '#059669' : '#DC2626'
                                      }}>
                                        {cls.available_beds} kosong
                                      </span>
                                      <span style={{ color: '#94A3B8', fontSize: '0.65rem' }}>
                                        /{cls.total_beds}
                                      </span>
                                    </div>
                                  );
                                })}
                              </div>
                            )}

                            {/* Mandatory Hospital Confirmation Advisory */}
                            <div style={{
                              padding: '6px 10px',
                              background: '#FFFBEB',
                              border: '1px solid #FDE68A',
                              borderRadius: 6,
                              display: 'flex',
                              alignItems: 'center',
                              gap: 6,
                              fontSize: '0.71rem',
                              color: '#92400E'
                            }}>
                              <AlertTriangle size={14} style={{ flexShrink: 0, color: '#D97706' }} />
                              <span>
                                <strong>Wajib Konfirmasi:</strong> Hubungi rumah sakit langsung{hosp.phone ? ` (${hosp.phone})` : ''} sebelum rujukan rawat inap. Angka ini merupakan simulasi prototipe PETA-JKN, bukan data live SIRANAP Kemenkes atau SIMRS RS, dan bukan jaminan reservasi kamar.
                              </span>
                            </div>
                          </div>
                        )}
                      </div>
                    );
                  })() : referralType === 'RAWAT_INAP' && (
                    <div style={{
                      marginTop: 10,
                      padding: '8px 12px',
                      background: '#F8FAFC',
                      border: '1px solid #E2E8F0',
                      borderRadius: 6,
                      fontSize: '0.72rem',
                      color: '#64748B',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 6
                    }}>
                      <Info size={14} color="#64748B" style={{ flexShrink: 0 }} />
                      <span>
                        Simulasi rawat inap belum tersedia untuk faskes ini. Wajib hubungi pihak rumah sakit{hosp.phone ? ` (${hosp.phone})` : ''} untuk konfirmasi ketersediaan kamar rawat inap.
                      </span>
                    </div>
                  )}

                  {/* Human-readable Recommendation Reason Banner */}
                  {!isCatalog && (
                    <div className="rec-reason-banner" style={{
                      marginTop: 10,
                      background: isLocked ? '#FEF2F2' : '#F0FDF4',
                      border: `1px solid ${isLocked ? '#FECACA' : '#BBF7D0'}`,
                      color: isLocked ? '#991B1B' : '#166534'
                    }}>
                      {isLocked ? (
                        <AlertTriangle size={16} color="#DC2626" style={{ flexShrink: 0, marginTop: 1 }} />
                      ) : (
                        <CheckCircle2 size={16} color="#059669" style={{ flexShrink: 0, marginTop: 1 }} />
                      )}
                      <div>
                        <strong>{isLocked ? 'Catatan Safeguard: ' : 'Alasan Rekomendasi: '}</strong>
                        {cand.rank === 1 && !isLocked
                          ? `Kandidat peringkat #1 berdasarkan kecocokan tertinggi (${breakdown.total_dws_score?.toFixed(1)} pt) untuk jenis rujukan ${
                              referralType === 'RAWAT_INAP'
                                ? `Rawat Inap (prioritas kapasitas kamar BOR ${breakdown.bor}% & waktu tempuh ${breakdown.duration_minutes} mnt; kuota poli tidak dinilai).`
                                : referralType === 'GAWAT_DARURAT'
                                  ? `Gawat Darurat (prioritas waktu tempuh tercepat ${breakdown.duration_minutes} mnt [bobot 70%] & safeguard BOR ${breakdown.bor}% [bobot 30%]; kuota poli tidak dinilai; skor DWS bukan pengganti triase medis).`
                                  : `Rawat Jalan (sisa kuota ${breakdown.quota_remaining} slot, waktu tempuh ${breakdown.duration_minutes} mnt, dan BOR ${breakdown.bor}%).`
                            }`
                          : isLocked
                            ? (breakdown.safeguard_reason || (
                                breakdown.safeguard_category === 'RUTE_TIDAK_TERSEDIA' || breakdown.duration_minutes == null
                                  ? 'Fasilitas tidak dapat dipilih karena rute darat tidak tersedia (lintas pulau atau di luar radius operasional rujukan faskes asal).'
                                  : breakdown.safeguard_category === 'KUOTA_HABIS' || (breakdown.quota_remaining != null && breakdown.quota_remaining <= 0)
                                    ? 'Fasilitas dialihkan oleh safeguard karena kuota layanan rawat jalan telah penuh (0 slot tersisa).'
                                    : `Fasilitas dialihkan oleh sistem safeguard keselamatan pasien karena BOR (${breakdown.bor != null ? `${breakdown.bor}%` : 'kritis'}) melebihi ambang batas aman (≥85%).`
                              ))
                            : referralType === 'GAWAT_DARURAT'
                              ? `Alternatif rute darurat peringkat #${cand.rank} dengan estimasi waktu tempuh ${breakdown.duration_minutes || '-'} mnt dan BOR RS ${breakdown.bor}%. Kuota poli tidak dinilai.`
                              : referralType === 'RAWAT_INAP'
                                ? `Alternatif rawat inap peringkat #${cand.rank} dengan BOR RS ${breakdown.bor}% dan estimasi waktu tempuh ${breakdown.duration_minutes || '-'} mnt. Kuota poli tidak dinilai.`
                                : `Alternatif peringkat #${cand.rank} dengan waktu tempuh ${breakdown.duration_minutes || '-'} mnt, kuota ${breakdown.quota_remaining || 0} slot, dan BOR ${breakdown.bor}%.`}
                      </div>
                    </div>
                  )}

                  {/* Accordion Toggle for Detailed Technical Weights */}
                  {!isCatalog ? (
                    <div style={{ marginTop: 6 }} data-tour="dws-breakdown">
                      <button
                        type="button"
                        className="rec-details-toggle"
                        aria-expanded={!!expandedDetails[hosp.code]}
                        aria-controls={`dws-breakdown-${hosp.code}`}
                        onClick={() => setExpandedDetails(prev => ({ ...prev, [hosp.code]: !prev[hosp.code] }))}
                        onKeyDown={(e) => {
                          if (e.key === 'Escape' && expandedDetails[hosp.code]) {
                            e.preventDefault();
                            setExpandedDetails(prev => ({ ...prev, [hosp.code]: false }));
                          }
                        }}
                      >
                        <HelpCircle size={13} />
                        <span>{expandedDetails[hosp.code] ? 'Sembunyikan Rincian Bobot DWS & Rute' : 'Lihat Rincian Bobot DWS & Rute'}</span>
                        {expandedDetails[hosp.code] ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
                      </button>

                      {expandedDetails[hosp.code] && (
                        <div id={`dws-breakdown-${hosp.code}`} style={{ fontSize: '0.72rem', color: '#64748B', marginTop: 6, padding: '8px 12px', background: '#F8FAFC', borderRadius: 6, border: '1px solid #E2E8F0' }}>
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4, flexWrap: 'wrap', gap: 4 }}>
                            <span style={{ fontWeight: 700, color: '#1E293B' }}>
                              Rumus Berbobot DWS (Dynamic Weighted Scoring) Deterministik:
                            </span>
                            <span style={{ fontSize: '0.68rem', color: '#64748B', fontStyle: 'italic' }}>
                              Bobot Tetap Transparan · Bukan AI Klinis
                            </span>
                          </div>
                          {(() => {
                            const wEta = referralType === 'RAWAT_INAP' ? 0.40 : referralType === 'GAWAT_DARURAT' ? 0.70 : 0.35;
                            const wQuota = referralType === 'RAWAT_INAP' ? 0.00 : referralType === 'GAWAT_DARURAT' ? 0.00 : 0.35;
                            const wBor = referralType === 'RAWAT_INAP' ? 0.60 : referralType === 'GAWAT_DARURAT' ? 0.30 : 0.30;
                            return (
                              <div style={{ color: '#334155', lineHeight: 1.5, marginBottom: 6 }}>
                                <span>Waktu Tempuh ({Math.round(wEta * 100)}%): <strong>{breakdown.score_distance?.toFixed(1)}/100</strong> (+{((breakdown.score_distance || 0) * wEta).toFixed(1)} pt)</span> •{' '}
                                {wQuota > 0 ? (
                                  <>
                                    <span>Sisa Kuota ({Math.round(wQuota * 100)}%): <strong>{breakdown.score_quota?.toFixed(1)}/100</strong> (+{((breakdown.score_quota || 0) * wQuota).toFixed(1)} pt)</span> •{' '}
                                  </>
                                ) : (
                                  <>
                                    <span style={{ color: '#94A3B8' }}>Kuota Poli (0% / Tidak Dinilai)</span> •{' '}
                                  </>
                                )}
                                <span>Kapasitas BOR ({Math.round(wBor * 100)}%): <strong>{breakdown.score_bor?.toFixed(1)}/100</strong> (+{((breakdown.score_bor || 0) * wBor).toFixed(1)} pt)</span> ={' '}
                                <strong style={{ color: isLocked ? '#DC2626' : '#0066B3' }}>{isLocked ? '0.0 (Terkunci Safeguard)' : `${breakdown.total_dws_score?.toFixed(1)} pt`}</strong>
                              </div>
                            );
                          })()}
                          <div style={{ fontSize: '0.7rem', color: '#64748B', borderTop: '1px dashed #CBD5E1', paddingTop: 4 }}>
                            Routing Engine: <strong>{breakdown.routing_engine || 'Heuristik'}</strong> · Sumber Data: <strong>{hosp.data_source || 'Simulasi Regional'}</strong>
                          </div>
                        </div>
                      )}
                    </div>
                  ) : (
                    <div style={{ fontSize: '0.72rem', color: '#64748B', marginTop: 4, padding: '6px 10px', background: '#F8FAFC', borderRadius: 6, border: '1px solid #F1F5F9' }}>
                      <span>
                        ℹ️ <strong>Direktori Nasional:</strong> Skor DWS dan kuota ditiadakan secara transparan untuk mencegah estimasi kuota palsu (data kapasitas lokal belum terhubung ke prototipe).
                      </span>
                    </div>
                  )}

                  {/* Safeguard Alert or Action Button */}
                  {isComparisonCandidate ? (
                    <div style={{ marginTop: 10, padding: '10px 12px', background: '#F8FAFC', border: '1px solid #E2E8F0', borderRadius: 8, display: 'flex', alignItems: 'flex-start', gap: 8 }}>
                      <Info size={16} color="#64748B" style={{ marginTop: 2, flexShrink: 0 }} />
                      <div>
                        <div style={{ fontSize: '0.8rem', fontWeight: 700, color: '#475569' }}>
                          FASILITAS PEMBANDING DIREKTORI (DI LUAR JANGKAUAN OPERASIONAL)
                        </div>
                        <div style={{ fontSize: '0.74rem', color: '#64748B', marginTop: 2, lineHeight: 1.4 }}>
                          Fasilitas berada di luar radius rujukan aman (&gt;250 km atau lintas pulau tanpa rute darat terhubung). Dikecualikan dari pemeringkatan rujukan operasional untuk menjaga keselamatan dan rasionalitas rujukan berjenjang.
                        </div>
                      </div>
                    </div>
                  ) : isCatalog ? (
                    <div style={{ marginTop: 10, padding: '10px 12px', background: isBpjsVerified ? '#F0F9FF' : '#FFFBEB', border: `1px solid ${isBpjsVerified ? '#BAE6FD' : '#FDE68A'}`, borderRadius: 8 }}>
                      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
                        <Info size={16} color={isBpjsVerified ? '#0284C7' : '#B45309'} style={{ marginTop: 2, flexShrink: 0 }} />
                        <div>
                          <div style={{ fontSize: '0.8rem', fontWeight: 700, color: isBpjsVerified ? '#0369A1' : '#92400E' }}>
                            {isBpjsVerified ? 'TERDAFTAR DIREKTORI MITRA BPJS' : bpjsStatus === 'NOT_VERIFIED' ? 'STATUS KEMITRAAN BPJS TIDAK TERDAFTAR' : 'STATUS KEMITRAAN BPJS BELUM DIKETAHUI'}
                          </div>
                          <div style={{ fontSize: '0.74rem', color: isBpjsVerified ? '#0C4A6E' : '#78350F', marginTop: 2, lineHeight: 1.4 }}>
                            {isBpjsVerified
                              ? 'Fasilitas terdaftar sebagai mitra BPJS pada direktori nasional, namun data kapasitas lokal belum terhubung ke prototipe PETA-JKN. Reservasi kuota online tidak dapat dilakukan otomatis. Silakan lakukan rujukan manual melalui alur konvensional / bridging VClaim.'
                              : 'Data yang tersedia belum cukup untuk menyatakan fasilitas ini sebagai mitra BPJS aktif. Verifikasi status kepesertaan dan prosedur rujukan melalui kanal resmi sebelum digunakan dalam pelayanan JKN.'}
                          </div>
                        </div>
                      </div>
                    </div>
                  ) : isLocked ? (
                    // Task 13 — Clinical Autonomy: locked cards show BOTH the safeguard
                    // warning AND the Friction Log action button. The doctor is NEVER
                    // hard-blocked; they must provide written justification instead.
                    <div className="hospital-action-row" style={{ flexDirection: 'column', alignItems: 'stretch', gap: 10 }}>
                      {/* Safeguard warning — always visible on locked cards */}
                      <div className="safeguard-box danger" style={{ marginTop: 0 }}>
                        <ShieldAlert size={18} style={{ flexShrink: 0 }} />
                        <div>
                          <strong>SAFEGUARD SIMULASI AKTIF:</strong> {breakdown.safeguard_reason}. Sistem menyimulasikan pemblokiran rekomendasi dan reservasi rujukan ke faskes ini untuk mencegah beban berlebih (overcapacity).
                        </div>
                      </div>
                      {/* Action button — always rendered (Clinical Autonomy pillar) */}
                      <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                        <button
                          className="btn btn-primary"
                          data-tour="referral-action-btn"
                          onClick={() => openReservationModal(cand)}
                          disabled={isSearchStale || !kodeAlasan}
                          title={
                            isSearchStale
                              ? "Parameter pencarian telah berubah. Klik 'Perbarui Hasil' untuk menghitung ulang."
                              : !kodeAlasan
                              ? "Pilih alasan rujukan (kode terstruktur) di panel kiri sebelum melanjutkan."
                              : "Dokter dapat melanjutkan dengan mengisi Justifikasi Klinis (Friction Log) pada langkah berikutnya."
                          }
                          style={
                            isSearchStale || !kodeAlasan
                              ? { background: '#94A3B8', borderColor: '#94A3B8', cursor: 'not-allowed', color: '#FFFFFF' }
                              : { background: '#EA580C', borderColor: '#C2410C' }
                          }
                        >
                          <span>
                            {isSearchStale
                              ? 'Perlu Hitung Ulang (Hasil Stale)'
                              : !kodeAlasan
                              ? 'Pilih Alasan Rujukan Terlebih Dahulu'
                              : referralType === 'GAWAT_DARURAT'
                              ? 'Lanjutkan dengan Justifikasi Klinis ⚠'
                              : 'Lanjutkan dengan Friction Log ⚠'}
                          </span>
                          <ArrowRight size={16} />
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div className="hospital-action-row">
                      {referralType === 'GAWAT_DARURAT' ? (
                        <span style={{ fontSize: '0.78rem', color: '#0369A1', display: 'flex', alignItems: 'center', gap: 4, fontWeight: 600 }}>
                          <AlertTriangle size={15} color="#0284C7" /> Alur Triase IGD: Kuota poli tidak dinilai (Prioritas rute darurat)
                        </span>
                      ) : referralType === 'RAWAT_INAP' ? (
                        <span style={{ fontSize: '0.78rem', color: '#475569', display: 'flex', alignItems: 'center', gap: 4 }}>
                          <Info size={15} /> Estimasi {cand.siranap_summary?.available_beds ?? '-'} TT kosong (simulasi; konfirmasi IGD/admisi)
                        </span>
                      ) : (
                        <span style={{ fontSize: '0.78rem', color: '#475569', display: 'flex', alignItems: 'center', gap: 4 }}>
                          <Info size={15} /> Sisa {breakdown.quota_remaining ?? 0} kuota poli terjadwal pada data simulasi
                        </span>
                      )}

                      <button
                        className="btn btn-primary"
                        data-tour="referral-action-btn"
                        onClick={() => openReservationModal(cand)}
                        disabled={isSearchStale || !kodeAlasan}
                        title={
                          isSearchStale
                            ? "Parameter pencarian telah berubah. Klik 'Perbarui Hasil' di atas untuk menghitung ulang sebelum membuat draf rujukan."
                            : !kodeAlasan
                            ? "Pilih alasan rujukan (kode terstruktur) di panel kiri sebelum melanjutkan."
                            : ""
                        }
                        style={
                          isSearchStale
                            ? { background: '#94A3B8', borderColor: '#94A3B8', cursor: 'not-allowed', color: '#FFFFFF' }
                            : !kodeAlasan
                            ? { background: '#94A3B8', borderColor: '#94A3B8', cursor: 'not-allowed', color: '#FFFFFF' }
                            : isLocked
                            ? { background: '#EA580C', borderColor: '#C2410C' }
                            : {}
                        }
                      >
                        <span>
                          {isSearchStale
                            ? 'Perlu Hitung Ulang (Hasil Stale)'
                            : !kodeAlasan
                            ? 'Pilih Alasan Rujukan Terlebih Dahulu'
                            : isLocked
                            ? (referralType === 'GAWAT_DARURAT' ? 'Lanjutkan dengan Justifikasi Klinis ⚠' : 'Lanjutkan dengan Friction Log ⚠')
                            : actorRole === 'PETUGAS_FKTP'
                            ? (referralType === 'GAWAT_DARURAT' ? 'Buat Draf Pengantar Darurat (Simulasi)' : 'Buat Draf Rujukan (Simulasi)')
                            : (referralType === 'GAWAT_DARURAT' ? 'Uji Pengesahan Darurat DPJP (Simulasi)' : 'Uji Alur Pengesahan DPJP (Simulasi)')}
                        </span>
                        <ArrowRight size={16} />
                      </button>

                      {/* Task 7: Tanya AI — Ranking Explainer */}
                      {!isComparisonCandidate && !isCatalog && (() => {
                        const hospCode = hosp.code;
                        const ai = aiExplanations[hospCode] || { status: 'idle' };
                        const handleTanyaAI = async () => {
                          setAiExplanations(prev => ({ ...prev, [hospCode]: { status: 'loading' } }));
                          try {
                            const res = await explainRank({
                              hospital_name: hosp.name,
                              rank: cand.rank,
                              total_dws_score: breakdown.total_dws_score ?? null,
                              score_quota: breakdown.score_quota ?? null,
                              score_bor: breakdown.score_bor ?? null,
                              score_distance: breakdown.score_distance ?? null,
                              bor: breakdown.bor ?? hosp.bor ?? null,
                              quota_remaining: breakdown.quota_remaining ?? cand.service?.quota_remaining ?? null,
                              duration_minutes: breakdown.duration_minutes ?? null,
                              road_distance_km: breakdown.road_distance_km ?? breakdown.distance_km ?? null,
                              referral_type: referralType,
                              service_name: cand.service?.name || selectedServiceCode,
                              fktp_name: currentFktp?.name || null,
                            });
                            setAiExplanations(prev => ({
                              ...prev,
                              [hospCode]: { status: 'done', text: res.explanation, mode: res.mode, disclaimer: res.disclaimer },
                            }));
                          } catch (err) {
                            setAiExplanations(prev => ({
                              ...prev,
                              [hospCode]: { status: 'error', text: err.message },
                            }));
                          }
                        };
                        return (
                          <div style={{ marginTop: 10 }}>
                            {ai.status === 'idle' && (
                              <button
                                type="button"
                                onClick={handleTanyaAI}
                                style={{
                                  display: 'inline-flex', alignItems: 'center', gap: 6,
                                  padding: '5px 12px', borderRadius: 7, fontSize: '0.78rem',
                                  fontWeight: 700, cursor: 'pointer',
                                  background: '#F0FDF4', border: '1px solid #A7F3D0', color: '#065F46',
                                }}
                                aria-label={`Tanya AI mengapa ${hosp.name} mendapat peringkat ini`}
                              >
                                <span role="img" aria-hidden="true">🤖</span> Tanya AI — Mengapa peringkat ini?
                              </button>
                            )}
                            {ai.status === 'loading' && (
                              <div style={{ fontSize: '0.76rem', color: '#64748B', display: 'flex', alignItems: 'center', gap: 6 }}>
                                <svg style={{ width: 14, height: 14, animation: 'spin 1s linear infinite' }} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                  <circle cx="12" cy="12" r="10" strokeOpacity="0.25"/><path d="M12 2a10 10 0 0 1 10 10" strokeLinecap="round"/>
                                </svg>
                                AI sedang menjelaskan...
                              </div>
                            )}
                            {ai.status === 'done' && (
                              <div style={{
                                marginTop: 4, padding: '10px 13px',
                                background: '#F0FDF4', border: '1px solid #A7F3D0', borderRadius: 8,
                                fontSize: '0.78rem', lineHeight: 1.6, color: '#065F46',
                              }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 5, marginBottom: 5,
                                  fontSize: '0.66rem', fontWeight: 800, color: '#065F46', textTransform: 'uppercase', letterSpacing: '0.4px' }}>
                                  <span role="img" aria-hidden="true">🤖</span>
                                  Penjelasan AI — bukan keputusan klinis.
                                  {ai.mode === 'fallback' && <span style={{ color: '#64748B', fontWeight: 500, marginLeft: 4 }}>(template)</span>}
                                </div>
                                <p style={{ margin: 0 }}>{ai.text}</p>
                                <button
                                  type="button"
                                  onClick={() => setAiExplanations(prev => ({ ...prev, [hospCode]: { status: 'idle' } }))}
                                  style={{ marginTop: 6, fontSize: '0.68rem', color: '#047857', background: 'none', border: 'none', cursor: 'pointer', padding: 0, textDecoration: 'underline' }}
                                >
                                  Tutup
                                </button>
                              </div>
                            )}
                            {ai.status === 'error' && (
                              <div style={{ fontSize: '0.74rem', color: '#991B1B', marginTop: 4 }}>
                                Gagal: {ai.text}
                                <button type="button" onClick={handleTanyaAI}
                                  style={{ marginLeft: 8, cursor: 'pointer', color: '#DC2626', background: 'none', border: 'none', fontWeight: 700 }}>
                                  Coba lagi
                                </button>
                              </div>
                            )}
                          </div>
                        );
                      })()}
                    </div>
                  )}
                </div>
              </React.Fragment>
            );
            })}
          </div>
        </>
      ) : (
        <div className="card" style={{ textAlign: 'center', padding: '24px 20px', background: '#F8FAFC', border: '1px dashed #CBD5E1', marginTop: 14, borderRadius: 10 }}>
          <MapPin size={32} color="#0066B3" style={{ margin: '0 auto 8px' }} />
          <div style={{ fontWeight: 700, color: '#1E293B', fontSize: '0.92rem' }}>
            Mode Hanya Peta Aktif
          </div>
          <p style={{ margin: '6px auto 14px', maxWidth: 440, fontSize: '0.8rem', color: '#64748B', lineHeight: 1.5 }}>
            Daftar kartu disembunyikan agar visualisasi peta lebih luas. Anda dapat mengklik marker faskes pada peta untuk melihat detail, atau beralih ke mode <strong>"Peta & Daftar"</strong> / <strong>"Hanya Daftar RS"</strong>.
          </p>
          <div style={{ display: 'flex', gap: 8, justifyContent: 'center', flexWrap: 'wrap' }}>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setViewMode('both')}
              style={{ padding: '6px 14px', fontSize: '0.8rem' }}
            >
              <Layers size={14} />
              <span>Buka Peta & Daftar</span>
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => setViewMode('list')}
              style={{ padding: '6px 14px', fontSize: '0.8rem' }}
            >
              <Building2 size={14} />
              <span>Lihat Hanya Daftar RS</span>
            </button>
          </div>
        </div>
      )}
          </div>
        </div>
      </div>

      {/* 
        ========================================================================
        SECONDARY SECTION: National Facility Directory Catalog (Read-Only)
        ========================================================================
        Provides static, non-reservable national hospital catalog exploration.
        Transparently communicates:
        - No dynamic DWS scores
        - No live real-time quotas
        - No direct referral booking (must use Stage 1 & 2 simulation above)
      */}
      <div 
        id="national-catalog-search-section" 
        className="card"
        style={{ marginTop: 28, background: '#FFFFFF', borderRadius: 12, border: '1px solid #E2E8F0', padding: 24, boxShadow: '0 2px 8px rgba(0, 0, 0, 0.04)' }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 12, marginBottom: 16 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div style={{ padding: 8, background: '#EBF5FB', borderRadius: 8, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Building2 size={24} color="#0066B3" />
            </div>
            <div>
              <h3 style={{ fontSize: '1.05rem', fontWeight: 800, color: '#0F172A', margin: 0 }}>
                Cari RS di Direktori
              </h3>
              <p style={{ fontSize: '0.8rem', color: '#64748B', margin: '3px 0 0' }}>
                Telusuri fasilitas yang tercatat pada cakupan katalog saat ini. Hasil katalog bersifat informatif dan tidak otomatis menjadi kandidat rujukan.
              </p>
            </div>
          </div>
        </div>

        {/* Transparency Banner: Not active referral booking */}
        <div style={{ background: '#FFFBEB', border: '1px solid #FDE68A', borderRadius: 8, padding: '12px 14px', marginBottom: 20 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
            <Info size={16} color="#B45309" />
            <strong style={{ fontSize: '0.82rem', color: '#92400E' }}>
              Katalog Informasi Fasilitas
            </strong>
          </div>
          <div style={{ fontSize: '0.76rem', color: '#78350F', lineHeight: 1.5 }}>
            Pencarian di bawah ini menampilkan fasilitas yang tersedia dalam katalog, sebagai referensi profil, kelas, lokasi, dan kontak.
            Bagian ini <strong>tidak menghitung Dynamic Weight Score (DWS)</strong>, <strong>tidak terhubung kuota poli real-time</strong>, dan <strong>tidak melayani reservasi tiket rujukan</strong>.
            Cakupan dan kemutakhiran data mengikuti sumber yang tercantum pada masing-masing fasilitas. Untuk perutean rujukan aktif, gunakan bagian <em>Portal Rujukan FKTP</em> di atas.
          </div>
        </div>

        {/* Search Filters */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12, marginBottom: 16 }}>
          {/* Query text */}
          <div style={{ gridColumn: 'span 2', minWidth: 260 }}>
            <label className="form-label" style={{ fontSize: '0.74rem' }}>
              Pencarian (Nama RS, Alamat, atau Kode)
            </label>
            <div style={{ position: 'relative' }}>
              <Search size={15} color="#94A3B8" style={{ position: 'absolute', left: 10, top: 10 }} />
              <input
                type="text"
                className="form-input"
                style={{ paddingLeft: 32, fontSize: '0.82rem' }}
                placeholder="Contoh: RSUD, Hasan Sadikin, Al-Ihsan, Soetomo..."
                value={catalogSearchQ}
                onChange={(e) => setCatalogSearchQ(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleCatalogSearch()}
              />
            </div>
          </div>

          {/* Province */}
          <div>
            <label className="form-label" style={{ fontSize: '0.74rem' }}>Provinsi</label>
            <select
              className="form-select"
              style={{ fontSize: '0.82rem' }}
              value={catalogProvince}
              onChange={(e) => {
                setCatalogProvince(e.target.value);
                setCatalogRegency('');
              }}
            >
              <option value="">Semua Provinsi</option>
              {regionsData.provinces.map(p => (
                <option key={p.code} value={p.name}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>

          {/* Regency / City */}
          <div>
            <label className="form-label" style={{ fontSize: '0.74rem' }}>Kabupaten / Kota</label>
            <select
              className="form-select"
              style={{ fontSize: '0.82rem' }}
              value={catalogRegency}
              onChange={(e) => setCatalogRegency(e.target.value)}
              disabled={!catalogProvince || catalogProvince === 'Semua Provinsi'}
            >
              <option value="">Semua Kabupaten / Kota</option>
              {catalogRegenciesList.map(r => (
                <option key={r.name} value={r.name}>
                  {r.name} ({r.facility_count || 0} RS)
                </option>
              ))}
            </select>
          </div>

          {/* Hospital Class */}
          <div>
            <label className="form-label" style={{ fontSize: '0.74rem' }}>Kelas Rumah Sakit</label>
            <select
              className="form-select"
              style={{ fontSize: '0.82rem' }}
              value={catalogHospitalClass}
              onChange={(e) => setCatalogHospitalClass(e.target.value)}
            >
              <option value="">Semua Kelas</option>
              <option value="A">Kelas A (Rujukan Tertinggi)</option>
              <option value="B">Kelas B (Rujukan Regional)</option>
              <option value="C">Kelas C (Rujukan Dasar)</option>
              <option value="D">Kelas D</option>
            </select>
          </div>
        </div>

        {/* Checkbox and Action Buttons */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12, marginBottom: 20 }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.8rem', color: '#334155', cursor: 'pointer' }}>
            <input
              type="checkbox"
              checked={catalogBpjsOnly}
              onChange={(e) => setCatalogBpjsOnly(e.target.checked)}
              style={{ width: 16, height: 16, cursor: 'pointer' }}
            />
            <span>Hanya tampilkan faskes mitra BPJS Kesehatan</span>
          </label>

          <div style={{ display: 'flex', gap: 8 }}>
            <button
              type="button"
              className="btn btn-outline"
              onClick={handleCatalogReset}
              disabled={catalogLoading}
              style={{ padding: '7px 14px', fontSize: '0.78rem' }}
            >
              <RotateCcw size={14} />
              <span>Reset Filter</span>
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={handleCatalogSearch}
              disabled={catalogLoading}
              style={{ padding: '7px 18px', fontSize: '0.78rem' }}
            >
              <Search size={14} />
              <span>{catalogLoading ? 'Mencari...' : 'Cari di Katalog'}</span>
            </button>
          </div>
        </div>

        {/* Search Error */}
        {catalogError && (
          <div style={{ padding: 12, background: '#FEF2F2', border: '1px solid #FECACA', borderRadius: 8, color: '#DC2626', fontSize: '0.82rem', marginBottom: 16 }}>
            {catalogError}
          </div>
        )}

        {/* Results Container */}
        <div>
          {catalogLoading && (
            <div style={{ textAlign: 'center', padding: '36px 16px', color: '#64748B' }}>
              <Activity size={24} className="animate-spin" style={{ margin: '0 auto 8px', color: '#0066B3' }} />
                <div style={{ fontSize: '0.84rem' }}>Memuat data fasilitas dari katalog...</div>
            </div>
          )}

          {!catalogLoading && catalogSearched && catalogResults.length === 0 && (
            <div style={{ textAlign: 'center', padding: '36px 16px', background: '#F8FAFC', borderRadius: 8, border: '1px dashed #CBD5E1', color: '#64748B' }}>
              <Building2 size={32} style={{ margin: '0 auto 8px', color: '#94A3B8' }} />
              <div style={{ fontWeight: 700, color: '#334155', fontSize: '0.9rem' }}>
                Tidak Ada Fasilitas Ditemukan
              </div>
              <div style={{ fontSize: '0.78rem', marginTop: 4 }}>
                Coba sesuaikan kata kunci atau ubah filter wilayah / kelas rumah sakit.
              </div>
            </div>
          )}

          {!catalogLoading && !catalogSearched && catalogResults.length === 0 && (
            <div style={{ textAlign: 'center', padding: '28px 16px', background: '#F8FAFC', borderRadius: 8, border: '1px dashed #CBD5E1', color: '#64748B' }}>
              <Search size={28} style={{ margin: '0 auto 8px', color: '#94A3B8' }} />
              <div style={{ fontWeight: 600, color: '#334155', fontSize: '0.84rem' }}>
                Katalog Fasilitas Siap Dicari
              </div>
              <div style={{ fontSize: '0.76rem', marginTop: 4 }}>
                Ketik nama faskes atau pilih provinsi di atas, lalu klik <strong>"Cari di Katalog"</strong>.
              </div>
            </div>
          )}

          {!catalogLoading && catalogResults.length > 0 && (
            <>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                <span style={{ fontSize: '0.82rem', fontWeight: 700, color: '#1E293B' }}>
                  Hasil Pencarian Katalog ({catalogTotal} faskes terdata, menampilkan {catalogResults.length})
                </span>
                <span style={{ fontSize: '0.72rem', color: '#64748B' }}>
                  Cakupan data mengikuti hasil katalog
                </span>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: 14 }}>
                {catalogResults.map((fac) => {
                  const bpjsStatus = fac.bpjs_contract_status || 'UNKNOWN';
                  const isBPJS = bpjsStatus === 'VERIFIED';
                  const bpjsLabel = isBPJS
                    ? 'TERDAFTAR DIREKTORI MITRA BPJS'
                    : bpjsStatus === 'NOT_VERIFIED'
                      ? 'STATUS KEMITRAAN BPJS BELUM TERDAFTAR'
                      : 'STATUS KEMITRAAN BELUM DIVERIFIKASI';
                  const hasCoords = fac.coordinate_status === 'VERIFIED' && !!(fac.location && fac.location.coordinates);
                  const sourceLabel = fac.source_system || fac.data_source || 'Sumber tidak dicantumkan';
                  const sourceUpdatedAt = fac.source_updated_at || fac.updated_at || fac.imported_at;
                  const sourceDate = sourceUpdatedAt && !Number.isNaN(new Date(sourceUpdatedAt).getTime())
                    ? new Date(sourceUpdatedAt).toLocaleDateString('id-ID')
                    : 'tanggal pembaruan tidak tersedia';
                  const hospClass = fac.hospital_class ? fac.hospital_class.replace(/Kelas\s*/i, '') : '-';

                  return (
                    <div
                      key={fac.facility_id || fac.code}
                      style={{
                        background: '#FAFAFA',
                        borderRadius: 8,
                        border: '1px solid #E2E8F0',
                        padding: 14,
                        display: 'flex',
                        flexDirection: 'column',
                        justifyContent: 'space-between',
                        gap: 10
                      }}
                    >
                      <div>
                        {/* Badges */}
                        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap', marginBottom: 8 }}>
                          <span style={{ fontSize: '0.68rem', fontWeight: 800, background: '#0066B3', color: 'white', padding: '2px 6px', borderRadius: 4 }}>
                            KELAS {hospClass}
                          </span>
                          <span style={{
                            fontSize: '0.68rem',
                            fontWeight: 700,
                            background: isBPJS ? '#ECFDF5' : '#F1F5F9',
                            color: isBPJS ? '#047857' : '#64748B',
                            border: `1px solid ${isBPJS ? '#A7F3D0' : '#CBD5E1'}`,
                            padding: '2px 6px',
                            borderRadius: 4
                          }}>
                            {bpjsLabel}
                          </span>
                          {hasCoords && (
                            <span style={{ fontSize: '0.68rem', color: '#059669', background: '#F0FDF4', padding: '2px 6px', borderRadius: 4, display: 'inline-flex', alignItems: 'center', gap: 3 }}>
                              <MapPin size={10} />
                              <span>Koordinat terverifikasi</span>
                            </span>
                          )}
                          <span style={{ fontSize: '0.66rem', color: '#64748B', background: '#E2E8F0', padding: '2px 5px', borderRadius: 4, marginLeft: 'auto', fontFamily: 'monospace' }}>
                            {fac.code || fac.facility_id}
                          </span>
                        </div>

                        {/* Name */}
                        <h4 style={{ fontSize: '0.92rem', fontWeight: 700, color: '#0F172A', margin: '0 0 6px' }}>
                          {fac.name}
                        </h4>

                        {/* Location Details */}
                        <div style={{ fontSize: '0.76rem', color: '#475569', lineHeight: 1.4, marginBottom: 4 }}>
                          {fac.address || 'Alamat belum tercatat'}
                        </div>
                        <div style={{ fontSize: '0.74rem', color: '#64748B' }}>
                          <strong>{fac.regency_city}</strong>, {fac.province}
                        </div>
                        {fac.phone && (
                          <div style={{ fontSize: '0.72rem', color: '#64748B', marginTop: 4 }}>
                            Telp: {fac.phone}
                          </div>
                        )}
                      </div>

                      {/* Read-Only Notice Badge */}
                      <div style={{ borderTop: '1px solid #E2E8F0', paddingTop: 8, display: 'flex', flexDirection: 'column', gap: 3, fontSize: '0.7rem', color: '#64748B' }}>
                        <span>Sumber: {sourceLabel} · Pembaruan/impor: {sourceDate}</span>
                        <span style={{ color: '#64748B' }}>Informasi katalog saja · Tidak mendukung reservasi</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </>
          )}
        </div>
      </div>

      {guideOpen && (
        <div
          className="modal-overlay referral-guide-overlay"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setGuideOpen(false);
          }}
        >
          <section className="modal-content referral-guide-modal" role="dialog" aria-modal="true" aria-labelledby="referral-guide-title" style={{ maxWidth: 680 }}>
            <div className="modal-header">
              <div>
                <h2 id="referral-guide-title" className="modal-title">Panduan & Tata Kelola Portal Rujukan</h2>
                <span className="referral-guide-subtitle">Alur operasional, transparansi metode DWS, dan FAQ regulasi rujukan JKN.</span>
              </div>
              <button
                ref={guideCloseButtonRef}
                type="button"
                className="referral-guide-close"
                onClick={() => setGuideOpen(false)}
                aria-label="Tutup panduan"
              >
                <X size={18} />
              </button>
            </div>

            <div className="referral-guide-tabs">
              <button
                type="button"
                className={`referral-guide-tab ${guideTab === 'flow' ? 'active' : ''}`}
                onClick={() => setGuideTab('flow')}
              >
                Alur Penggunaan
              </button>
              <button
                type="button"
                className={`referral-guide-tab ${guideTab === 'dws' ? 'active' : ''}`}
                onClick={() => setGuideTab('dws')}
              >
                Metode DWS & Batasan AI
              </button>
              <button
                type="button"
                className={`referral-guide-tab ${guideTab === 'faq' ? 'active' : ''}`}
                onClick={() => setGuideTab('faq')}
              >
                FAQ Rujukan JKN
              </button>
            </div>

            <div className="modal-body referral-guide-body">
              {guideTab === 'flow' && (
                <>
                  <ol className="referral-guide-steps">
                    <li><strong>Pilih wilayah dan FKTP perujuk.</strong><span>FKTP menjadi titik awal perhitungan rute ke rumah sakit.</span></li>
                    <li><strong>Pilih layanan yang dibutuhkan.</strong><span>Lokasi pasien boleh dikosongkan; nama kota hanya membantu mengurutkan FKTP terdekat.</span></li>
                    <li><strong>Cari dan tinjau rekomendasi.</strong><span>Periksa layanan, rute, kapasitas, sumber, dan status data. Skor hanya membantu menyusun urutan; keputusan klinis tetap pada dokter.</span></li>
                    <li><strong>Lanjutkan sesuai kebutuhan.</strong><span>Tombol reservasi pada prototipe menjalankan simulasi. Pencarian saja belum menerbitkan rujukan atau mengunci kuota.</span></li>
                  </ol>

                  <div className="referral-guide-note">
                    <strong>Tentang lokasi pasien</strong>
                    <p>GPS atau kota/kabupaten bersifat opsional. Pencarian kota memakai perkiraan pusat wilayah, bukan alamat atau posisi pasti. Jika Geocoding tidak tersedia, pilih FKTP secara manual atau gunakan GPS. Rute rujukan tetap dimulai dari FKTP.</p>
                  </div>

                  <div className="referral-guide-demo-note">
                    <strong>Mode prototipe</strong>
                    <p>Gunakan data contoh. Kapasitas dan reservasi yang tampil pada skenario demo bukan konfirmasi operasional dari BPJS atau rumah sakit.</p>
                  </div>
                </>
              )}

              {guideTab === 'dws' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  <div style={{ background: '#F0F9FF', border: '1px solid #BAE6FD', padding: 14, borderRadius: 8 }}>
                    <strong style={{ color: '#0369A1', fontSize: '0.86rem', display: 'block', marginBottom: 6 }}>
                      Formula DWS (Dynamic Weighted Scoring) - Deterministik & Kontekstual
                    </strong>
                    <p style={{ margin: 0, fontSize: '0.78rem', color: '#0C4A6E', lineHeight: 1.5 }}>
                      Peringkat rekomendasi rumah sakit dihitung secara deterministik matematis menggunakan bobot yang disesuaikan dengan jenis rujukan:
                    </p>
                    <ul style={{ margin: '8px 0 0', paddingLeft: 18, fontSize: '0.78rem', color: '#0C4A6E', lineHeight: 1.5 }}>
                      <li><strong>Rawat Jalan:</strong> 35% Kuota Poli + 35% Waktu Tempuh (ETA) + 30% Keterisian TT (BOR). Memprioritaskan pemerataan antrean poli dan akses tempuh terdekat.</li>
                      <li><strong>Rawat Inap:</strong> 60% Keterisian TT (BOR) + 40% Waktu Tempuh (ETA). Kuota poli rawat jalan 0% / tidak dinilai karena pasien memerlukan tempat tidur bangsal/kamar inap.</li>
                      <li><strong>Gawat Darurat:</strong> 70% Waktu Tempuh (ETA) + 30% Keterisian TT (BOR). Prioritas mutlak kecepatan akses kedaruratan IGD terdekat; kuota poli rawat jalan 0% / tidak dinilai.</li>
                    </ul>
                  </div>

                  <div style={{ background: '#FEF2F2', border: '1px solid #FECACA', padding: 14, borderRadius: 8 }}>
                    <strong style={{ color: '#DC2626', fontSize: '0.86rem', display: 'block', marginBottom: 6 }}>
                      Safeguard Overcapacity (BOR &ge; 85%)
                    </strong>
                    <p style={{ margin: 0, fontSize: '0.78rem', color: '#991B1B', lineHeight: 1.5 }}>
                      Jika BOR rumah sakit mencapai 85% atau lebih, sistem otomatis mengunci rekomendasi (skor 0.0) dan memblokir reservasi. Ini melindungi hak pasien dari penolakan di IGD/bangsal dan mencegah kelebihan beban di RS rujukan.
                    </p>
                  </div>

                  <div style={{ background: '#F8FAFC', border: '1px solid #E2E8F0', padding: 14, borderRadius: 8 }}>
                    <strong style={{ color: '#1E293B', fontSize: '0.86rem', display: 'block', marginBottom: 6 }}>
                      ✈️ PETA-JKN sebagai Autopilot Co-Pilot Navigasi Rujukan
                    </strong>
                    <p style={{ margin: '0 0 10px', fontSize: '0.78rem', color: '#334155', lineHeight: 1.6, fontStyle: 'italic', borderLeft: '3px solid #0066B3', paddingLeft: 10 }}>
                      "PETA-JKN bekerja layaknya sistem navigasi pesawat terbang (Autopilot Co-Pilot):
                      <strong> Predictive AI</strong> menghitung cuaca dan jalur (Jarak, Kuota, BOR),
                      <strong> Generative AI</strong> sebagai kopilot regulasi, dan
                      <strong> Safeguard Atomic Lock</strong> sebagai rem darurat pencegah tabrakan (overcapacity/double-booking)."
                    </p>
                    <ul style={{ margin: 0, paddingLeft: 18, fontSize: '0.77rem', color: '#475569', lineHeight: 1.6 }}>
                      <li><strong>Predictive AI (DWS deterministik):</strong> Menghitung skor matematis berbasis Jarak ETA, Kuota Poli, dan BOR RS — seperti autopilot yang membaca kondisi cuaca dan lalu lintas udara secara real-time.</li>
                      <li><strong>Generative AI (Gemini Kopilot):</strong> Menjelaskan rekomendasi, merangkum sinyal risiko, dan menjawab pertanyaan navigasi portal — seperti kopilot yang membaca peta penerbangan dan regulasi ruang udara.</li>
                      <li><strong>Safeguard Atomic Lock:</strong> Mengunci faskes overcapacity (BOR ≥ 85%) dan mencegah double-booking kuota — seperti sistem rem darurat TCAS yang mencegah tabrakan antar pesawat.</li>
                      <li><strong>Pilot tetap dokter Anda (DPJP):</strong> Semua keputusan klinis dan pengesahan rujukan sepenuhnya berada di tangan dokter perujuk. PETA-JKN hanya menyediakan peta navigasi — bukan autopilot penuh.</li>
                    </ul>
                  </div>

                  <div style={{ background: '#F8FAFC', border: '1px solid #E2E8F0', padding: 14, borderRadius: 8 }}>
                    <strong style={{ color: '#1E293B', fontSize: '0.86rem', display: 'block', marginBottom: 6 }}>
                      Batasan Kopilot AI (Asisten Gemini)
                    </strong>
                    <p style={{ margin: 0, fontSize: '0.78rem', color: '#475569', lineHeight: 1.5 }}>
                      Asisten Gemini pada PETA-JKN bertindak sebagai <em>kopilot navigasi operasional</em> — memandu penggunaan fitur, menjelaskan formula DWS, merangkum sinyal risiko, dan menjawab pertanyaan teknis portal. Asisten <strong>TIDAK</strong> melakukan triase klinis, tidak menentukan diagnosis, tidak memberikan anjuran terapi, dan tidak menggantikan keputusan dokter perujuk (DPJP).
                    </p>
                  </div>
                </div>
              )}

              {guideTab === 'faq' && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  <div style={{ fontSize: '0.84rem', color: '#1E293B', fontWeight: 700 }}>
                    Tanya Jawab Esensial Seputar Alur & Regulasi Rujukan JKN (23 Butir FAQ):
                  </div>

                  {/* Search bar & Category filter */}
                  <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                    <div style={{ position: 'relative', flex: 1 }}>
                      <Search size={15} color="#94A3B8" style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)' }} />
                      <input
                        type="text"
                        placeholder="Cari topik FAQ (alur, skor, kuota, BOR, tiket, kiosk, AI...)"
                        value={faqSearchQuery}
                        onChange={(e) => setFaqSearchQuery(e.target.value)}
                        className="form-input"
                        style={{ paddingLeft: 32, fontSize: '0.8rem', height: 34, width: '100%' }}
                      />
                    </div>
                    {faqSearchQuery && (
                      <button
                        type="button"
                        className="btn btn-secondary"
                        onClick={() => setFaqSearchQuery('')}
                        style={{ padding: '6px 10px', fontSize: '0.75rem', height: 34 }}
                      >
                        Reset
                      </button>
                    )}
                  </div>

                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                    {FAQ_CATEGORIES.map(cat => (
                      <button
                        key={cat.id}
                        type="button"
                        onClick={() => setFaqActiveCategory(cat.id)}
                        style={{
                          padding: '4px 10px',
                          borderRadius: 16,
                          fontSize: '0.72rem',
                          fontWeight: faqActiveCategory === cat.id ? 700 : 500,
                          background: faqActiveCategory === cat.id ? '#0066B3' : '#F1F5F9',
                          color: faqActiveCategory === cat.id ? '#FFFFFF' : '#475569',
                          border: `1px solid ${faqActiveCategory === cat.id ? '#0066B3' : '#CBD5E1'}`,
                          cursor: 'pointer',
                          transition: 'all 0.15s ease'
                        }}
                      >
                        {cat.label}
                      </button>
                    ))}
                  </div>

                  {/* Filtered FAQs List */}
                  {(() => {
                    const filteredFaqs = FAQ_ITEMS.filter(item => {
                      const matchesCategory = faqActiveCategory === 'ALL' || item.category === faqActiveCategory;
                      const qLower = item.q.toLowerCase();
                      const aLower = item.a.toLowerCase();
                      const sLower = faqSearchQuery.toLowerCase().trim();
                      const matchesQuery = !sLower || qLower.includes(sLower) || aLower.includes(sLower);
                      return matchesCategory && matchesQuery;
                    });

                    if (filteredFaqs.length === 0) {
                      return (
                        <div style={{ textAlign: 'center', padding: '24px 16px', background: '#F8FAFC', borderRadius: 8, border: '1px dashed #CBD5E1', color: '#64748B', fontSize: '0.8rem' }}>
                          Tidak ditemukan tanya-jawab yang sesuai dengan pencarian "<strong>{faqSearchQuery}</strong>" pada kategori ini.
                        </div>
                      );
                    }

                    return (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 10, maxHeight: 420, overflowY: 'auto', paddingRight: 4 }}>
                        {filteredFaqs.map(item => (
                          <div key={item.id} style={{ background: '#F8FAFC', border: '1px solid #E2E8F0', padding: 12, borderRadius: 8 }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 6, marginBottom: 4 }}>
                              <strong style={{ color: '#0066B3', fontSize: '0.82rem', lineHeight: 1.4 }}>
                                {item.q}
                              </strong>
                              <span style={{ fontSize: '0.64rem', padding: '2px 6px', background: '#E0F2FE', color: '#0369A1', borderRadius: 4, fontWeight: 700, flexShrink: 0 }}>
                                {FAQ_CATEGORIES.find(c => c.id === item.category)?.label || item.category}
                              </span>
                            </div>
                            <span style={{ fontSize: '0.76rem', color: '#475569', lineHeight: 1.5, display: 'block' }}>
                              {item.a}
                            </span>
                          </div>
                        ))}
                      </div>
                    );
                  })()}
                </div>
              )}
            </div>

            <div className="modal-footer">
              <button type="button" className="btn btn-primary" onClick={() => setGuideOpen(false)}>Tutup Panduan</button>
            </div>
          </section>
        </div>
      )}

      {/* Confirmation Modal */}
      {modalOpen && targetCandidate && (
        <div className="modal-overlay">
          <div className="modal-content" style={{
            maxWidth: 540,
            maxHeight: '92vh',
            display: 'flex',
            flexDirection: 'column',
            overflow: 'hidden',
          }}>
            <div className="modal-header">
              <div>
                <h4 className="modal-title" style={{ margin: 0 }}>
                  {actorRole === 'PETUGAS_FKTP'
                    ? (referralType === 'GAWAT_DARURAT' ? 'Tahap 3: Draf Pengantar Rujukan Darurat (Simulasi)' : 'Tahap 3: Draf Usulan Rujukan (Pra-Klinis)')
                    : (referralType === 'GAWAT_DARURAT' ? 'Tahap 3: Pengesahan Rujukan Darurat DPJP (Simulasi Prototipe)' : 'Tahap 3: Pengesahan Rujukan Klinis (Simulasi Prototipe)')}
                </h4>
                <span style={{ fontSize: '0.72rem', color: '#64748B' }}>
                  {actorRole === 'PETUGAS_FKTP'
                    ? (referralType === 'GAWAT_DARURAT'
                        ? 'Pencatatan rujukan darurat untuk koordinasi triase IGD (kuota poliklinik tidak dikurangi)'
                        : 'Pencatatan usulan rujukan oleh petugas FKTP untuk ditinjau DPJP (kuota belum dikurangi)')
                    : (referralType === 'GAWAT_DARURAT'
                        ? 'Peralihan rekomendasi rute darurat ke pengesahan DPJP & penerbitan e-boarding pass administratif (tanpa penahanan kuota poli)'
                        : 'Peralihan rekomendasi ke pengesahan DPJP dan penahanan kuota sementara simulasi (TTL 120 Menit)')}
                </span>
              </div>
              <button 
                onClick={handleCloseModal}
                disabled={reserving}
                style={{ background: 'none', border: 'none', fontSize: '1.2rem', cursor: reserving ? 'not-allowed' : 'pointer', color: '#64748B' }}
              >
                ✕
              </button>
            </div>

            <div className="modal-body" style={{ flex: 1, overflowY: 'auto', padding: '20px 24px' }}>
              {/* Simulation Environment Notice */}
              <div style={{ background: '#EFF6FF', border: '1px solid #BFDBFE', padding: '10px 12px', borderRadius: 8, marginBottom: 14 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
                  <Info size={16} color="#1D4ED8" />
                  <strong style={{ fontSize: '0.82rem', color: '#1D4ED8' }}>Mode Simulasi Prototipe (Database: peta_jkn_db)</strong>
                </div>
                <div style={{ fontSize: '0.74rem', color: '#1E40AF', lineHeight: 1.4 }}>
                  Data rujukan ini akan disimpan ke database simulasi prototipe lokal dan <strong>BUKAN sistem resmi operasional BPJS Kesehatan (VClaim/HFIS) atau Kemenkes SATUSEHAT</strong>. Tidak menggunakan NIK atau nomor kartu BPJS mentah.
                </div>
              </div>

              {/* Reservation Error Banner */}
              {reservationError && (
                <div style={{
                  background: '#FEE2E2',
                  border: '1px solid #FCA5A5',
                  color: '#991B1B',
                  borderRadius: 8,
                  padding: '10px 14px',
                  marginBottom: 14,
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: 8,
                  fontSize: '0.8rem',
                  lineHeight: 1.4
                }}>
                  <AlertCircle size={18} color="#DC2626" style={{ flexShrink: 0, marginTop: 2 }} />
                  <div>
                    <div style={{ fontWeight: 700 }}>Reservasi Gagal: {reservationError}</div>
                    <div style={{ fontSize: '0.74rem', color: '#7F1D1D', marginTop: 2 }}>
                      Status Kuota: Kuota poliklinik tidak berkurang atau telah dipulihkan secara otomatis oleh safeguard PETA-JKN.
                    </div>
                  </div>
                </div>
              )}

              {/* Cross-Region Referral Banner */}
              {targetCandidate.breakdown?.is_cross_region && (
                <div style={{ background: '#FFFBEB', border: '1px solid #FDE68A', padding: '10px 12px', borderRadius: 8, marginBottom: 14 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
                    <Globe2 size={16} color="#B45309" />
                    <strong style={{ fontSize: '0.82rem', color: '#B45309' }}>Rujukan Antar-Wilayah (Lintas Kab/Kota)</strong>
                  </div>
                  <div style={{ fontSize: '0.74rem', color: '#78350F', lineHeight: 1.4 }}>
                    Pasien dirujuk keluar dari wilayah asal FKTP (<strong>{currentFktp?.regency_city}</strong> ➔ <strong>{targetCandidate.hospital?.regency_city || targetCandidate.hospital?.city}</strong>). Pastikan alasan medis rujukan lintas wilayah (misal: keterbatasan faskes/sarana lokal) telah sesuai regulasi JKN.
                  </div>
                </div>
              )}

              {/* Patient Identity & Clinical Inputs (Stage 3 - UU PDP No. 27/2022) */}
              <div style={{ background: '#F8FAFC', padding: 14, borderRadius: 10, border: '1px solid #CBD5E1', marginBottom: 14 }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8, flexWrap: 'wrap', gap: 4 }}>
                  <span style={{ fontSize: '0.78rem', fontWeight: 700, color: '#1E293B' }}>
                    Data Pasien & Konteks Klinis
                  </span>
                  <span style={{ fontSize: '0.68rem', color: '#059669', background: '#ECFDF5', border: '1px solid #A7F3D0', padding: '2px 6px', borderRadius: 4, fontWeight: 600 }}>
                    Kepatuhan UU PDP No. 27/2022
                  </span>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 10, marginBottom: 8 }}>
                  <div>
                    <label style={{ fontSize: '0.72rem', color: '#475569', display: 'block', marginBottom: 3, fontWeight: 600 }}>
                      ID Pasien / No. RM (Pseudonim) *
                    </label>
                    <input
                      type="text"
                      className="form-input"
                      value={patientId}
                      onChange={(e) => setPatientId(e.target.value)}
                      placeholder="Misal: RM-2026-0042 (bukan NIK)"
                      style={{ fontSize: '0.8rem', padding: '6px 10px', width: '100%' }}
                    />
                    <span style={{ fontSize: '0.66rem', color: '#64748B' }}>Dilarang memasukkan NIK atau nomor kartu BPJS mentah.</span>
                  </div>

                  <div>
                    <label style={{ fontSize: '0.72rem', color: '#475569', display: 'block', marginBottom: 3, fontWeight: 600 }}>
                      {actorRole === 'PETUGAS_FKTP' ? 'Dokter Penanggung Jawab (DPJP) yang Bertugas *' : 'Dokter Perujuk (DPJP FKTP) *'}
                    </label>
                    <input
                      type="text"
                      className="form-input"
                      value={doctorName}
                      onChange={(e) => setDoctorName(e.target.value)}
                      placeholder="Nama dokter perujuk"
                      style={{ fontSize: '0.8rem', padding: '6px 10px', width: '100%' }}
                    />
                  </div>
                </div>

                <div>
                  <label style={{ fontSize: '0.72rem', color: '#475569', display: 'block', marginBottom: 3, fontWeight: 600 }}>
                    Diagnosis / Indikasi Klinis
                  </label>
                  <input
                    type="text"
                    className="form-input"
                    value={diagnosis}
                    onChange={(e) => setDiagnosis(e.target.value)}
                    placeholder="Ringkasan indikasi klinis rujukan, misal: Evaluasi kardiologi terarah"
                    style={{ fontSize: '0.8rem', padding: '6px 10px', width: '100%' }}
                  />
                </div>

                <div style={{ marginTop: 10 }}>
                  {/* Task 1 PHASE 4: replaced textarea with structured reason display */}
                  <label style={{ fontSize: '0.72rem', color: '#475569', fontWeight: 600, display: 'block', marginBottom: 6 }}>
                    Alasan Rujukan (Kode Terstruktur)
                  </label>
                  {kodeAlasan ? (
                    <div style={{ padding: '8px 12px', background: '#EFF6FF', border: '1px solid #93C5FD', borderRadius: 6, fontSize: '0.8rem', color: '#0066B3', fontWeight: 600 }}>
                      {alasanOptions.find(o => o.value === kodeAlasan)?.label || kodeAlasan}
                      {butirPendukung && (
                        <div style={{ fontSize: '0.72rem', color: '#334155', fontWeight: 400, marginTop: 3 }}>
                          Catatan: {butirPendukung}
                        </div>
                      )}
                    </div>
                  ) : (
                    <div style={{ padding: '8px 12px', background: '#FEF2F2', border: '1px solid #FECACA', borderRadius: 6, fontSize: '0.78rem', color: '#DC2626', fontWeight: 600 }}>
                      ⚠ Belum dipilih — kembali ke formulir dan pilih alasan rujukan
                    </div>
                  )}
                </div>
              </div>

              {/* Task 13: Friction Log — shown ONLY when chosen hospital is safeguard-locked */}
              {targetCandidate?.breakdown?.is_locked_by_safeguard && (
                <div style={{
                  marginBottom: 16,
                  padding: '14px 16px',
                  background: '#FFF7ED',
                  border: '2px solid #F97316',
                  borderLeft: '5px solid #EA580C',
                  borderRadius: 8,
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 7, marginBottom: 6 }}>
                    <AlertTriangle size={16} color="#EA580C" style={{ flexShrink: 0 }} />
                    <strong style={{ fontSize: '0.84rem', color: '#9A3412' }}>
                      Safeguard Aktif — Justifikasi Klinis Wajib (Friction Log)
                    </strong>
                  </div>
                  <p style={{ fontSize: '0.76rem', color: '#7C2D12', marginBottom: 10, lineHeight: 1.5 }}>
                    Faskes ini dikunci sistem karena BOR ≥ 85% atau kuota habis.
                    Sebagai DSS yang menghormati otonomi klinisi, sistem <strong>tidak memblokir</strong> keputusan Anda.
                    Namun Anda wajib mendokumentasikan justifikasi klinis untuk audit kepatuhan BPJS.
                    <strong> Jangan cantumkan identitas pasien (PII).</strong>
                  </p>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                    <label style={{ fontSize: '0.78rem', fontWeight: 700, color: '#9A3412' }}>
                      Justifikasi Klinis Mengabaikan Safeguard <span style={{ color: '#DC2626' }}>*</span>
                    </label>
                    <span style={{
                      fontSize: '0.68rem',
                      color: frictionLogJustification.trim().length < 10 ? '#DC2626' : '#059669',
                      fontWeight: 700,
                    }}>
                      {frictionLogJustification.length}/1000
                      {frictionLogJustification.trim().length < 10 ? ' (minimal 10 karakter)' : ' ✓'}
                    </span>
                  </div>
                  <textarea
                    rows={3}
                    maxLength={1000}
                    className="form-input"
                    value={frictionLogJustification}
                    onChange={e => setFrictionLogJustification(e.target.value.slice(0, 1000))}
                    placeholder="Contoh: Tidak ada faskes alternatif yang tersedia dalam radius 30 km dengan layanan spesialis yang dibutuhkan. Kondisi pasien tidak memungkinkan perjalanan lebih jauh. — (Jangan cantumkan nama/NIK pasien)"
                    style={{
                      width: '100%',
                      fontSize: '0.8rem',
                      lineHeight: 1.45,
                      resize: 'vertical',
                      boxSizing: 'border-box',
                      borderColor: frictionLogJustification.trim().length < 10 ? '#F97316' : '#86EFAC',
                      borderWidth: '1.5px',
                    }}
                    aria-required="true"
                    aria-label="Justifikasi klinis mengabaikan safeguard"
                  />
                  {/* Safeguard lock reason display */}
                  <div style={{ marginTop: 6, fontSize: '0.72rem', color: '#9A3412', display: 'flex', alignItems: 'center', gap: 5 }}>
                    <span style={{ fontWeight: 700 }}>Alasan kunci:</span>
                    <span>{targetCandidate.breakdown?.safeguard_reason || `BOR ${targetCandidate.hospital?.bor?.toFixed(1) ?? '—'}% ≥ 85%`}</span>
                  </div>
                </div>
              )}

              {/* Summary of Data to be Persisted */}
              <div style={{ background: '#F8FAFC', padding: 14, borderRadius: 10, border: '1px solid #E2E8F0', marginBottom: 14 }}>
                <div style={{ fontSize: '0.74rem', fontWeight: 700, color: '#475569', marginBottom: 8, textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                  Ringkasan Rujukan & Data yang Akan Disimpan:
                </div>
                
                <div style={{ display: 'grid', gridTemplateColumns: 'minmax(110px, auto) 1fr', gap: '6px 12px', fontSize: '0.8rem' }}>
                  <span style={{ color: '#64748B' }}>Rumah Sakit:</span>
                  <strong style={{ color: '#0066B3' }}>{targetCandidate.hospital?.name} ({targetCandidate.hospital?.hospital_class})</strong>

                  <span style={{ color: '#64748B' }}>Jenis Rujukan:</span>
                  <span style={{ color: '#1E293B', fontWeight: 600 }}>
                    {referralType === 'RAWAT_INAP' ? 'Rawat Inap' : referralType === 'GAWAT_DARURAT' ? 'Gawat Darurat' : 'Rawat Jalan'}
                  </span>

                  <span style={{ color: '#64748B' }}>Poli Spesialis:</span>
                  <span style={{ color: '#1E293B', fontWeight: 600 }}>{targetCandidate.service?.name || selectedServiceCode}</span>

                  <span style={{ color: '#64748B' }}>Alasan Rujukan:</span>
                  <span style={{ color: kodeAlasan ? '#1E293B' : '#DC2626', fontWeight: 600 }}>
                    {kodeAlasan
                      ? (alasanOptions.find(o => o.value === kodeAlasan)?.label || kodeAlasan)
                      : '⚠ Belum dipilih'}
                  </span>

                  <span style={{ color: '#64748B' }}>FKTP Perujuk:</span>
                  <span style={{ color: '#1E293B' }}>{currentFktp?.name} ({selectedFktpCode})</span>

                  <span style={{ color: '#64748B' }}>Pasien (Pseudonim):</span>
                  <span style={{ color: '#1E293B', fontWeight: 600 }}>{patientId}</span>

                  <span style={{ color: '#64748B' }}>Kunci Idempotensi:</span>
                  <span style={{ fontFamily: 'monospace', fontSize: '0.72rem', color: '#6D28D9' }}>{reservationSessionKey}</span>

                  <span style={{ color: '#64748B' }}>Status Rujukan:</span>
                  <span style={{ color: actorRole === 'PETUGAS_FKTP' ? '#D97706' : '#059669', fontWeight: 700 }}>
                    {actorRole === 'PETUGAS_FKTP'
                      ? 'DRAF USULAN (Menunggu Pengesahan DPJP)'
                      : referralType === 'GAWAT_DARURAT'
                        ? 'DISAHKAN DARURAT (PENGANTAR TRIASE IGD SIMULASI)'
                        : 'DISAHKAN KLINIS & TERKUNCI SEMENTARA (SIMULASI)'}
                  </span>
                </div>
              </div>

              {/* TTL and Simulation Hold Protection */}
              {referralType === 'GAWAT_DARURAT' ? (
                <div style={{ background: '#EFF6FF', padding: 10, borderRadius: 8, border: '1px solid #BFDBFE', fontSize: '0.76rem', color: '#1E40AF' }}>
                  <AlertTriangle size={15} style={{ display: 'inline', verticalAlign: 'text-bottom', marginRight: 4 }} color="#0284C7" />
                  <strong>Alur Rujukan Gawat Darurat (Simulasi):</strong> Rujukan gawat darurat diprioritaskan langsung menuju triase IGD tanpa penahanan kuota poliklinik terjadwal (kuota poli 0% / tidak dinilai). Dokumen tiket e-boarding pass diterbitkan sebagai pengantar administratif simulasi. Wajib hubungi IGD rumah sakit rujukan{targetCandidate.hospital?.phone ? ` (${targetCandidate.hospital?.phone})` : ''} untuk koordinasi penanganan darurat pra-hospital/kedatangan.
                </div>
              ) : actorRole === 'PETUGAS_FKTP' ? (
                <div style={{ background: '#EFF6FF', padding: 10, borderRadius: 8, border: '1px solid #BFDBFE', fontSize: '0.76rem', color: '#1E40AF' }}>
                  <Clock size={15} style={{ display: 'inline', verticalAlign: 'text-bottom', marginRight: 4 }} />
                  <strong>Draf Usulan Rujukan:</strong> Kuota rumah sakit <em>belum dikurangi</em>. Tiket pasien akan berstatus DRAF dan memerlukan pengesahan medis DPJP sebelum dapat digunakan untuk admisi.
                </div>
              ) : (
                <div style={{ background: '#FFFBEB', padding: 10, borderRadius: 8, border: '1px solid #FDE68A', fontSize: '0.76rem', color: '#92400E' }}>
                  <Clock size={15} style={{ display: 'inline', verticalAlign: 'text-bottom', marginRight: 4 }} />
                  <strong>Penahanan Kuota Sementara Simulasi (TTL 120 Menit):</strong> Kuota RS pada database simulasi akan ditahan sementara selama 120 menit untuk persiapan kedatangan pasien. Jika kedaluwarsa tanpa admisi, kuota otomatis dipulihkan kembali ke data simulasi.
                </div>
              )}

              {referralType === 'RAWAT_INAP' && (
                <div style={{ marginTop: 10, background: '#FEF2F2', padding: 10, borderRadius: 8, border: '1px solid #FECACA', fontSize: '0.74rem', color: '#991B1B' }}>
                  <AlertTriangle size={15} style={{ display: 'inline', verticalAlign: 'text-bottom', marginRight: 4 }} />
                  <strong>Konfirmasi Kamar Rawat Inap:</strong> Pembuatan tiket rujukan rawat inap tidak otomatis mereservasi tempat tidur fisik rumah sakit. Pihak FKTP/DPJP wajib melakukan konfirmasi telepon ke rumah sakit rujukan{targetCandidate.hospital?.phone ? ` (${targetCandidate.hospital?.phone})` : ''}.
                </div>
              )}
            </div>

            <div className="modal-footer">
              <button
                className="btn btn-outline"
                onClick={handleCloseModal}
                disabled={reserving}
              >
                Batal
              </button>
              <button
                className="btn btn-primary"
                onClick={handleConfirmReservation}
                disabled={
                  reserving ||
                  !kodeAlasan ||
                  // Task 13: when hospital is safeguard-locked, friction log is mandatory
                  (targetCandidate?.breakdown?.is_locked_by_safeguard && frictionLogJustification.trim().length < 10)
                }
                title={
                  !kodeAlasan
                    ? 'Pilih alasan rujukan terlebih dahulu'
                    : (targetCandidate?.breakdown?.is_locked_by_safeguard && frictionLogJustification.trim().length < 10)
                      ? 'Isi justifikasi klinis (minimal 10 karakter) sebelum melanjutkan'
                      : undefined
                }
              >
                {actorRole === 'PETUGAS_FKTP' ? <FileText size={16} /> : <Lock size={16} />}
                <span>
                  {reserving 
                    ? (actorRole === 'PETUGAS_FKTP' ? 'Menyimpan Draf Usulan...' : 'Memproses Pengesahan Simulasi...') 
                    : (actorRole === 'PETUGAS_FKTP'
                        ? (referralType === 'GAWAT_DARURAT' ? 'Simpan Draf Pengantar Darurat' : 'Simpan Draf Usulan Rujukan')
                        : (referralType === 'GAWAT_DARURAT' ? 'Sahkan Rujukan Darurat (Simulasi)' : 'Sahkan Klinis & Tahan Kuota (Simulasi)'))}
                </span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Interactive Guided Tour Mascot Modal (Local fallback when not hosted at root App) */}
      {!onOpenTour && <GuidedTour isOpen={tourOpen} onClose={() => setTourOpen(false)} />}
    </div>
  );
}
