from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from enum import Enum

class ReferralReasonCode(str, Enum):
    """
    Kode alasan rujukan terstruktur (bukan teks bebas) — digunakan untuk analitik dan
    deteksi sinyal risiko. Mematuhi prinsip ZERO PII: tidak ada diagnosis klinis tersimpan.
    """
    LAYANAN_HANYA_DI_TUJUAN = "LAYANAN_HANYA_DI_TUJUAN"
    """Layanan/spesialisasi yang dibutuhkan hanya tersedia di faskes tujuan yang dipilih."""
    ALTERNATIF_TANPA_LAYANAN_ATAU_KUOTA = "ALTERNATIF_TANPA_LAYANAN_ATAU_KUOTA"
    """Semua faskes alternatif tidak memiliki layanan yang dibutuhkan atau kuota habis."""
    KAPASITAS_ALTERNATIF_PENUH_ATAU_DATA_USANG = "KAPASITAS_ALTERNATIF_PENUH_ATAU_DATA_USANG"
    """Kapasitas/BOR faskes alternatif penuh, atau data kapasitas terlalu usang untuk dipercaya."""
    TENAGA_ATAU_ALAT_ALTERNATIF_TIDAK_TERSEDIA = "TENAGA_ATAU_ALAT_ALTERNATIF_TIDAK_TERSEDIA"
    """Tenaga medis spesialis atau peralatan yang diperlukan tidak tersedia di alternatif."""
    GAWAT_DARURAT = "GAWAT_DARURAT"
    """Kondisi gawat darurat — pengecualian dari aturan R1 dan R2."""
    PERMINTAAN_PASIEN = "PERMINTAAN_PASIEN"
    """Atas permintaan pasien/keluarga memilih faskes tertentu."""
    LAINNYA = "LAINNYA"
    """Alasan lain yang tidak tercakup kode di atas (memerlukan catatan tambahan)."""


class ReferralStatus(str, Enum):
    DRAFT = "DRAFT"
    CLINICAL_APPROVED = "CLINICAL_APPROVED"
    RESERVED = "RESERVED"
    REJECTED_REVIEW_REQUIRED = "REJECTED_REVIEW_REQUIRED"
    CHECKED_IN = "CHECKED_IN"
    COMPLETED = "COMPLETED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"

class ReferralType(str, Enum):
    RAWAT_JALAN = "RAWAT_JALAN"
    RAWAT_INAP = "RAWAT_INAP"
    GAWAT_DARURAT = "GAWAT_DARURAT"

class ActorRole(str, Enum):
    PETUGAS_FKTP = "PETUGAS_FKTP"
    DOKTER_FKTP = "DOKTER_FKTP"
    PETUGAS_RS = "PETUGAS_RS"
    PENGELOLA_KAPASITAS_RS = "PENGELOLA_KAPASITAS_RS"
    ADMIN_SISTEM = "ADMIN_SISTEM"
    AUDITOR = "AUDITOR"

class TicketStatus(str, Enum):
    ACTIVE = "ACTIVE"
    USED = "USED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"

class CoordinateStatus(str, Enum):
    VERIFIED = "VERIFIED"
    UNVERIFIED = "UNVERIFIED"
    MISSING = "MISSING"
    INVALID = "INVALID"

class BPJSContractStatus(str, Enum):
    VERIFIED = "VERIFIED"
    NOT_VERIFIED = "NOT_VERIFIED"
    UNKNOWN = "UNKNOWN"

class DataMode(str, Enum):
    LIVE = "LIVE"
    SIMULATION = "SIMULATION"
    STALE = "STALE"
    UNAVAILABLE = "UNAVAILABLE"

class ServiceVerificationStatus(str, Enum):
    VERIFIED = "VERIFIED"
    UNKNOWN = "UNKNOWN"
    OUTDATED = "OUTDATED"

class CoverageStatus(str, Enum):
    NO_FACILITY_DATA = "NO_FACILITY_DATA"
    CATALOG_ONLY = "CATALOG_ONLY"
    LOCATION_VERIFIED = "LOCATION_VERIFIED"
    SERVICE_VERIFIED = "SERVICE_VERIFIED"
    CAPACITY_CONNECTED = "CAPACITY_CONNECTED"
    RESERVATION_ENABLED = "RESERVATION_ENABLED"
    DEMO_SIMULATION = "DEMO_SIMULATION"

class SimulationReadiness(str, Enum):
    SIMULATION_READY = "SIMULATION_READY"
    ORIGIN_REQUIRED = "ORIGIN_REQUIRED"
    DESTINATION_REQUIRED = "DESTINATION_REQUIRED"
    NO_MAPPED_FACILITY = "NO_MAPPED_FACILITY"
    OPERATIONAL_CONNECTED = "OPERATIONAL_CONNECTED"

class OriginType(str, Enum):
    VERIFIED_FKTP = "VERIFIED_FKTP"
    SIMULATED_FROM_MAPPED_FACILITY = "SIMULATED_FROM_MAPPED_FACILITY"
    SIMULATED_USER_PIN = "SIMULATED_USER_PIN"
    LOKASI_AMBULANS = "LOKASI_AMBULANS"
    UNAVAILABLE = "UNAVAILABLE"

class GeoLocation(BaseModel):
    type: str = "Point"
    coordinates: List[float]  # [longitude, latitude]

class PoliklinikService(BaseModel):
    code: str
    name: str
    doctor_name: str
    quota_total: int
    quota_remaining: int
    schedule: str = "08:00 - 14:00"

class HospitalBase(BaseModel):
    code: str
    name: str
    type: str  # Tipe A, B, C, D
    address: str
    city: str
    province: str = "Jawa Tengah"
    regency_city: str = "Kabupaten Kudus"
    district: Optional[str] = "Kota Kudus"
    location: GeoLocation
    total_beds: Optional[int] = None
    occupied_beds: Optional[int] = None
    bor: Optional[float] = None
    services: List[PoliklinikService] = []
    updated_at: Optional[datetime] = None
    data_source: str = "Data Simulasi PETA-JKN"
    provenance_status: str = "SIMULASI_TERJADWAL"
    bpjs_contract_status: Optional[str] = "VERIFIED"
    capacity_status: Optional[str] = "SIMULATION"
    coverage_status: CoverageStatus = CoverageStatus.CATALOG_ONLY
    is_eligible_for_reservation: bool = True
    ineligibility_reason: Optional[str] = None
    is_cross_region: bool = False
    coordinate_status: Optional[str] = "UNVERIFIED"
    source_updated_at: Optional[datetime] = None
    imported_at: Optional[datetime] = None
    kode_rs: Optional[str] = None
    siranap_summary: Optional[Dict[str, Any]] = None

class FKTPBase(BaseModel):
    code: str
    name: str
    type: str  # Puskesmas, Klinik Pratama, Titik Peta Simulasi
    address: str
    city: str
    province: str = "Jawa Tengah"
    regency_city: str = "Kabupaten Kudus"
    district: Optional[str] = "Kota Kudus"
    location: GeoLocation
    distance_to_patient_km: Optional[float] = None
    coverage_status: CoverageStatus = CoverageStatus.DEMO_SIMULATION
    data_source: Optional[str] = "SIMULATION"
    is_simulation: bool = True
    origin_type: OriginType = OriginType.VERIFIED_FKTP
    provenance_note: Optional[str] = None
    coordinate_status: Optional[str] = "UNVERIFIED"
    source_updated_at: Optional[datetime] = None
    imported_at: Optional[datetime] = None

class RegionDistrict(BaseModel):
    name: str

class RegionRegency(BaseModel):
    name: str
    code: Optional[str] = None
    administrative_code: Optional[str] = None
    bps_code: Optional[str] = None
    type: str = "KABUPATEN"  # KOTA or KABUPATEN
    has_active_simulation: bool = False
    simulation_readiness: SimulationReadiness = SimulationReadiness.NO_MAPPED_FACILITY
    coverage_status: CoverageStatus = CoverageStatus.NO_FACILITY_DATA
    facility_count: Optional[int] = 0
    verified_location_count: Optional[int] = 0
    verified_service_count: Optional[int] = 0
    capacity_connected_count: Optional[int] = 0
    reservation_enabled_count: Optional[int] = 0
    simulated_origin_count: Optional[int] = 0
    districts: List[str] = []

class RegionProvince(BaseModel):
    code: str
    administrative_code: Optional[str] = None
    bps_code: Optional[str] = None
    name: str
    has_active_simulation: bool = False
    simulation_readiness: SimulationReadiness = SimulationReadiness.NO_MAPPED_FACILITY
    coverage_status: CoverageStatus = CoverageStatus.NO_FACILITY_DATA
    facility_count: Optional[int] = 0
    verified_location_count: Optional[int] = 0
    verified_service_count: Optional[int] = 0
    capacity_connected_count: Optional[int] = 0
    reservation_enabled_count: Optional[int] = 0
    simulated_origin_count: Optional[int] = 0
    regencies: List[RegionRegency] = []

class RegionHierarchyResponse(BaseModel):
    demo_scope: str = "Data simulasi - Kudus dan sekitarnya"
    national_scaling_note: str = "Wilayah tanpa simulasi lokal memerlukan konektor direktori faskes nasional (SATUSEHAT / BPJS HFIS)."
    source_provenance: str = "KEMENDAGRI_2025_VIA_WILAYAH_ID"
    snapshot_version: str = "2025-07-04"
    source_status: str = "LIVE_OR_CACHE"
    source_updated_at: Optional[str] = None
    total_provinces: int = 0
    total_regencies: int = 0
    provinces: List[RegionProvince]

class ServiceCatalogItem(BaseModel):
    code: str
    name: str
    category: str
    description: str
    active: bool = True

class CuplikanKandidat(BaseModel):
    """
    Snapshot kondisi satu kandidat faskes pada saat keputusan rujukan dibuat.
    Digunakan oleh Risk Engine untuk mendeteksi R2 (Alternatif Lebih Baik Diabaikan)
    dan R5 (Data Usang). Tidak menyimpan PII — hanya kode faskes dan metrik agregat.
    """
    rank: int = Field(..., description="Peringkat DWS kandidat saat keputusan (1 = terbaik)")
    hospital_code: str = Field(..., description="Kode internal faskes kandidat")
    hospital_name: str = Field(..., description="Nama tampilan faskes kandidat")
    total_dws_score: Optional[float] = Field(None, description="Skor DWS total (0–1)")
    score_quota: Optional[float] = Field(None, description="Skor komponen kuota (0–1)")
    score_bor: Optional[float] = Field(None, description="Skor komponen BOR (0–1)")
    score_distance: Optional[float] = Field(None, description="Skor komponen jarak/ETA (0–1)")
    bor: Optional[float] = Field(None, description="BOR (%) saat pengambilan keputusan")
    quota_remaining: Optional[int] = Field(None, description="Sisa kuota poliklinik saat keputusan")
    road_distance_km: Optional[float] = Field(None, description="Jarak jalan raya dari FKTP (km)")
    duration_minutes: Optional[float] = Field(None, description="Estimasi waktu tempuh (menit)")
    data_age_minutes: Optional[float] = Field(None, description="Umur data kapasitas saat keputusan (menit)")
    capacity_data_source: Optional[str] = Field(None, description="Sumber data kapasitas: live/cache/simulasi/sampel_siranap/fallback")
    is_selected: bool = Field(False, description="True bila ini faskes yang akhirnya dipilih dokter")
    is_locked_by_safeguard: bool = Field(False, description="True bila kandidat ini dikunci oleh safeguard BOR")
    snapshot_at: Optional[str] = Field(None, description="Timestamp ISO saat snapshot diambil")


class ReferralCreateRequest(BaseModel):
    fktp_code: str
    patient_pseudonym: str = Field(..., description="ID pseudonim pasien sintetis (misal: Pasien-JKN-409)")
    service_code: str
    hospital_code: str
    # --- Structured referral reason (menggantikan free-text referral_reason) ---
    kode_alasan: ReferralReasonCode = Field(
        ...,
        description="Kode alasan rujukan terstruktur (wajib). Dipilih dari enum ReferralReasonCode."
    )
    butir_pendukung: Optional[Dict[str, Any]] = Field(
        None,
        description=(
            "Data pendukung alasan rujukan dalam format JSON terstruktur (opsional). "
            "Contoh: {\"alternatif_dipertimbangkan\": [\"RS-KDS-02\"], \"kuota_sisa_alternatif\": 0, "
            "\"catatan_tambahan\": \"Hanya untuk LAINNYA — tidak boleh mengandung PII\"}. "
            "Untuk kode LAINNYA: sertakan catatan singkat non-klinis di butir_pendukung.catatan_tambahan."
        )
    )
    cuplikan_kandidat: Optional[List[CuplikanKandidat]] = Field(
        None,
        description=(
            "Snapshot daftar kandidat rekomendasi DWS pada saat dokter membuat keputusan rujukan. "
            "Digunakan Risk Engine (Task 2) untuk mendeteksi R2 dan R5. "
            "Kirim semua kandidat yang ditampilkan UI, termasuk yang tidak dipilih."
        )
    )
    clinical_notes: str = Field("", description="Catatan klinis ringkas (hanya untuk faskes berwenang, tidak masuk analitik)")
    is_safeguard_override: bool = False
    override_reason: Optional[str] = None
    # Task 13 — Friction Log: wajib diisi bila is_safeguard_override=True (BOR ≥ 85% atau kuota 0)
    friction_log_justification: Optional[str] = Field(
        None,
        max_length=1000,
        description=(
            "Justifikasi klinis mengapa safeguard BOR/kuota diabaikan (Friction Log). "
            "WAJIB diisi bila is_safeguard_override=True. "
            "Tidak boleh mengandung identitas pasien (PII). "
            "Disimpan untuk audit kepatuhan BPJS verifikator."
        )
    )
    idempotency_key: Optional[str] = None
    simulation_mode: bool = False
    origin_type: Optional[OriginType] = None
    origin_name: Optional[str] = None
    origin_coordinates: Optional[List[float]] = None
    referral_type: Optional[ReferralType] = ReferralType.RAWAT_JALAN
    actor_role: Optional[ActorRole] = ActorRole.DOKTER_FKTP
    is_draft_only: bool = False

class ReferralRejectRequest(BaseModel):
    hospital_code: str = Field(..., description="Kode rumah sakit penerima yang menolak")
    rejection_reason: str = Field(..., description="Alasan penolakan fasilitas (misal: Ruang Perawatan / ICU Penuh)")
    officer_id: Optional[str] = Field("PETUGAS-RS-01", description="ID petugas penerima")

class ReferralApproveRequest(BaseModel):
    doctor_name: Optional[str] = Field("dr. DPJP Perujuk", description="Nama dokter yang mengesahkan rujukan")
    actor_role: Optional[ActorRole] = Field(ActorRole.DOKTER_FKTP, description="Role pengesah klinis")

class RecommendationRequest(BaseModel):
    fktp_code: str = Field(..., description="Kode FKTP perujuk atau identifier titik awal (misal: SIMULATED_USER_PIN)")
    service_code: str = Field(..., description="Kode poliklinik/layanan yang dibutuhkan")
    referral_type: Optional[str] = "RAWAT_JALAN"
    urgency_level: str = "REGULER"  # REGULER / PRIORITAS
    max_candidates: int = 5
    search_radius_km: Optional[float] = None
    patient_coordinates: Optional[List[float]] = Field(
        None,
        description="Koordinat posisi pasien [lng, lat] opsional hanya untuk bantuan jarak ke FKTP. TIDAK digunakan sebagai asal rute rujukan."
    )
    province: Optional[str] = None
    regency_city: Optional[str] = None
    search_query: Optional[str] = None
    include_national: bool = False
    bpjs_only: Optional[bool] = None
    simulation_mode: bool = False
    origin_type: Optional[OriginType] = None
    origin_name: Optional[str] = None
    origin_coordinates: Optional[List[float]] = Field(
        None,
        description="Koordinat titik asal [lng, lat] bila menggunakan SIMULATED_USER_PIN atau titik simulasi"
    )

class ScoreBreakdown(BaseModel):
    distance_km: Optional[float] = None  # Alias for road distance in km for backward compatibility
    straight_line_km: float = 0.0  # Haversine geodesic distance from referring FKTP
    road_distance_km: Optional[float] = None  # Actual road driving distance from referring FKTP
    duration_minutes: Optional[float] = None  # Estimated travel time from referring FKTP
    baseline_duration_minutes: Optional[float] = None  # Free-flow baseline travel time without congestion
    traffic_delay_minutes: Optional[float] = None  # Estimated delay caused by traffic congestion
    calculated_at: Optional[str] = None  # ISO timestamp when route was calculated or cached
    cache_age_seconds: Optional[float] = None  # Cache age in seconds (0.0 if live)
    traffic_status: str  # "LANCAR", "RAMAI_LANCAR", "PADAT", "ESTIMASI_SIMULASI", "LINTAS_PULAU_TIDAK_TERSEDIA", "ESTIMASI_FALLBACK"
    traffic_condition: Optional[str] = None  # Unified alias matching traffic_status
    routing_engine: str = "ESTIMASI_FALLBACK"  # "GOOGLE_ROUTES_V2", "GOOGLE_DISTANCE_MATRIX", "ESTIMASI_FALLBACK"
    data_provenance: str = "SIMULASI_TERJADWAL"  # Capacity/facility provenance
    route_data_provenance: Optional[str] = None  # Standardized enum: "LIVE_TRAFFIC_ESTIMATE", "CACHED_TRAFFIC_ESTIMATE", "NON_TRAFFIC_ROUTE_ESTIMATE", "HEURISTIC_ESTIMATE", "ROUTE_UNAVAILABLE"
    encoded_polyline: Optional[str] = None  # Google encoded road polyline string for real road geometry
    speed_reading_intervals: Optional[List[Dict[str, Any]]] = None  # Multi-segment traffic speed intervals (NORMAL, SLOW, TRAFFIC_JAM)
    traffic_segment_summary: Optional[Dict[str, Any]] = None  # Aggregated segment breakdown metrics
    last_data_sync: Optional[datetime] = None
    eligibility_notes: List[str] = []
    quota_remaining: Optional[int] = None
    bor: Optional[float] = None
    score_distance: Optional[float] = None
    score_quota: Optional[float] = None
    score_bor: Optional[float] = None
    total_dws_score: Optional[float] = None
    is_locked_by_safeguard: bool = False
    safeguard_reason: Optional[str] = None
    safeguard_category: Optional[str] = None  # "OVERCAPACITY_BOR", "KUOTA_HABIS", "RUTE_TIDAK_TERSEDIA", "KATALOG_NON_RESERVASI", "BUKAN_MITRA_BPJS"
    scenario_scope_label: Optional[str] = None  # e.g. "Skenario Pilot Kudus", "Metrik Simulasi PETA-JKN (Kota Balikpapan)"
    scenario_origin_name: Optional[str] = None  # e.g. "Puskesmas Klandasan Ilir"
    profile_provenance: Optional[str] = None  # e.g. "RS Online Kemenkes (Feed Publik)", "Katalog Direktori Nasional"
    capacity_provenance: Optional[str] = None  # e.g. "Simulasi PETA-JKN (Nilai sintetis regional)", "Katalog Statis"
    route_provenance: Optional[str] = None  # e.g. "Google Routes API", "Estimasi Jarak Fallback"
    is_eligible_for_reservation: bool = True
    capacity_status: str = "SIMULATION"
    is_cross_region: bool = False
    dws_policy_version: str = "DWS-2026-V1"
    dws_weights: Optional[Dict[str, float]] = None
    formula_explanation: Optional[str] = None
    origin_type: Optional[OriginType] = None
    simulation_mode: bool = False

class HospitalRecommendation(BaseModel):
    hospital: HospitalBase
    service: PoliklinikService
    breakdown: ScoreBreakdown
    rank: int
    recommendation_label: str  # "REKOMENDASI UTAMA", "ALTERNATIF OPTIMAL", "TERKUNCI / BOR TINGGI"
    siranap_summary: Optional[Dict[str, Any]] = None

class TicketCheckInRequest(BaseModel):
    token: str = Field(..., description="Opaque token tiket rujukan digital")
    officer_id: str = "PETUGAS-ADM-01"
    hospital_code: str

class CapacityUpdateRequest(BaseModel):
    hospital_code: str
    service_code: Optional[str] = None
    occupied_beds: Optional[int] = None
    total_beds: Optional[int] = None
    quota_remaining: Optional[int] = None
    bor_percentage: Optional[float] = None

# ==============================================================================
# NATIONAL FACILITY DIRECTORY & OPERATIONAL CAPACITY SCHEMAS
# ==============================================================================

class FacilityDirectoryRecord(BaseModel):
    facility_id: str = Field(..., description="ID internal fasilitas yang stabil (misal: FAC-KEMENKES-331901)")
    source_system: str = Field(..., description="Sistem asal (RS_ONLINE_KEMENKES, SATUSEHAT_MASTER, BPJS_HFIS, SIMULASI_LOKAL)")
    source_record_id: str = Field(..., description="ID asli rekaman dari sistem sumber")
    code: str = Field(..., description="Kode faskes resmi (e.g. 3319011 atau RS-KDS-01)")
    name: str = Field(..., description="Nama tampilan faskes ternormalisasi")
    official_name: Optional[str] = Field(None, description="Nama mentah resmi dari sumber data")
    facility_type: str = Field("Rumah Sakit Umum", description="Jenis faskes (RSU, RS Khusus, Puskesmas, Klinik)")
    hospital_class: Optional[str] = Field("C", description="Kelas faskes (Kelas A, B, C, D, Belum Ditetapkan)")
    province: str = Field(..., description="Provinsi")
    regency_city: str = Field(..., description="Kabupaten / Kota")
    district: Optional[str] = Field(None, description="Kecamatan")
    address: str = Field(..., description="Alamat lengkap fasilitas")
    phone: Optional[str] = Field(None, description="Nomor kontak publik")
    email: Optional[str] = Field(None, description="Email kontak resmi")
    location: Optional[GeoLocation] = Field(None, description="Koordinat GeoJSON [lng, lat]")
    coordinate_status: CoordinateStatus = Field(CoordinateStatus.UNVERIFIED, description="Status keabsahan koordinat")
    operational_status: str = Field("AKTIF", description="Status operasional (AKTIF, TUTUP_SEMENTARA, TIDAK_AKTIF)")
    bpjs_contract_status: BPJSContractStatus = Field(BPJSContractStatus.UNKNOWN, description="Status kerjasama BPJS resmi")
    source_updated_at: Optional[datetime] = Field(None, description="Waktu terakhir sumber memperbarui data")
    imported_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Waktu data diimpor")
    directory_status: str = Field("ACTIVE", description="ACTIVE, REVIEW_REQUIRED, INACTIVE")
    provenance: Dict[str, Any] = Field(default_factory=dict, description="Metadata audit provenance sumber")
    capacity_summary: Optional[Dict[str, Any]] = Field(None, description="Ringkasan kapasitas operasional terkini")
    services: Optional[List[Dict[str, Any]]] = Field(None, description="Daftar layanan / poliklinik terverifikasi")

class FacilityServiceRecord(BaseModel):
    facility_id: str = Field(..., description="ID internal faskes")
    service_code: str = Field(..., description="Kode layanan terstandar (misal: POLI_JANTUNG)")
    service_name: str = Field(..., description="Nama spesialisasi / poliklinik")
    verification_status: ServiceVerificationStatus = Field(ServiceVerificationStatus.UNKNOWN)
    source_system: str
    source_updated_at: Optional[datetime] = None
    imported_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CapacitySnapshot(BaseModel):
    facility_id: str
    service_code: Optional[str] = None
    total_beds: Optional[int] = None
    occupied_beds: Optional[int] = None
    bor: Optional[float] = None
    quota_total: Optional[int] = None
    quota_remaining: Optional[int] = None
    data_mode: DataMode = Field(DataMode.UNAVAILABLE, description="LIVE, SIMULATION, STALE, UNAVAILABLE")
    source_system: str = "UNAVAILABLE"
    observed_at: Optional[datetime] = None
    received_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    valid_until: Optional[datetime] = None
    provenance: Dict[str, Any] = Field(default_factory=dict)

class FacilityDirectoryQuery(BaseModel):
    search: Optional[str] = None
    province: Optional[str] = None
    regency_city: Optional[str] = None
    hospital_class: Optional[str] = None
    facility_type: Optional[str] = None
    bpjs_only: Optional[bool] = None
    coordinate_status: Optional[CoordinateStatus] = None
    bbox: Optional[str] = Field(None, description="Bounding box 'min_lng,min_lat,max_lng,max_lat'")
    page: int = 1
    limit: int = 20

class FacilityDirectoryListResponse(BaseModel):
    items: List[FacilityDirectoryRecord]
    total: int
    page: int
    limit: int
    total_pages: int
    filters_applied: Dict[str, Any] = Field(default_factory=dict)
    provenance_summary: Dict[str, Any] = Field(default_factory=dict)

# ==============================================================================
# SIRANAP (KEMKES) BED AVAILABILITY SCHEMAS (DUAL-MODE: SIMULATION & OFFICIAL)
# ==============================================================================

class SiranapBedItem(BaseModel):
    category_name: str = Field(..., description="Nama kategori/kelas tempat tidur (misal: Kelas I, ICU, VIP, Isolasi)")
    room_name: Optional[str] = Field(None, description="Nama ruangan jika dilaporkan oleh RS")
    total_beds: int = Field(0, description="Total kapasitas tempat tidur terdaftar")
    available_beds: int = Field(0, description="Jumlah tempat tidur kosong / siap pakai")
    occupied_beds: int = Field(0, description="Jumlah tempat tidur terisi")
    source_updated_at: Optional[datetime] = Field(None, description="Waktu terakhir diperbarui oleh RS di sistem sumber")
    source_updated_text: Optional[str] = Field(None, description="Keterangan teks pembaruan sumber")

class SiranapFacilitySnapshot(BaseModel):
    facility_id: str = Field(..., description="ID faskes internal atau direktori nasional")
    hospital_code: str = Field(..., description="Kode identitas RS di sistem PETA-JKN (e.g. RS-KDS-01)")
    kode_rs: Optional[str] = Field(None, description="Kode registrasi faskes resmi Kemenkes (7 digit e.g. 3319011)")
    hospital_name: str = Field(..., description="Nama rumah sakit")
    hospital_class: Optional[str] = Field("B", description="Kelas rumah sakit (A, B, C, D)")
    province: Optional[str] = Field(None, description="Provinsi lokasi faskes")
    regency_city: Optional[str] = Field(None, description="Kabupaten / Kota lokasi faskes")
    address: Optional[str] = Field(None, description="Alamat rumah sakit")
    phone: Optional[str] = Field(None, description="Nomor telepon kontak konfirmasi kamar rawat inap")
    data_mode: DataMode = Field(DataMode.SIMULATION, description="LIVE, SIMULATION, STALE, UNAVAILABLE")
    source_system: str = Field("PETAJKN_SIRANAP_SIMULATION", description="PETAJKN_SIRANAP_SIMULATION atau KEMKES_SIRANAP_RESMI")
    is_simulation: bool = Field(True, description="True bila menggunakan data simulasi prototipe")
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Waktu snapshot diambil oleh PETA-JKN")
    source_updated_at: Optional[datetime] = Field(None, description="Waktu RS terakhir memperbarui ketersediaan di SIRANAP")
    freshness_status: str = Field("SIMULATED", description="FRESH, STALE, SIMULATED, UNAVAILABLE")
    total_beds: int = Field(0, description="Total tempat tidur operasional")
    available_beds: int = Field(0, description="Total tempat tidur kosong/tersedia")
    occupied_beds: int = Field(0, description="Total tempat tidur terisi")
    bor: Optional[float] = Field(None, description="Persentase Bed Occupancy Rate (BOR)")
    beds: List[SiranapBedItem] = Field(default_factory=list, description="Rincian tempat tidur per kelas / kategori")
    confirmation_advisory: str = Field(
        "Angka ini hanya simulasi. Konfirmasi kapasitas dan ketersediaan tempat tidur langsung kepada pihak rumah sakit.",
        description="Peringatan wajib bagi petugas kesehatan perujuk"
    )
    external_url: Optional[str] = Field(None, description="Tautan publik ke halaman rincian SIRANAP faskes")
    disclaimer: str = Field(
        "SIMULASI PETA-JKN: angka sintetis untuk demonstrasi, bukan data dari SIRANAP Kemenkes dan bukan kondisi aktual rumah sakit.",
        description="Pernyataan batas fungsi sistem"
    )

class SiranapStatusResponse(BaseModel):
    mode: str = Field(..., description="Mode aktif: 'simulation' atau 'official'")
    enabled: bool = Field(..., description="Status pengaktifan konektor resmi")
    active_provider: str = Field(..., description="Nama penyedia data aktif")
    upstream_url: str = Field(..., description="URL endpoint sumber SIRANAP")
    cache_ttl_seconds: int = Field(..., description="Durasi cache server-side")
    circuit_breaker_status: str = Field(..., description="Status circuit breaker")
    total_hospitals_mapped: int = Field(..., description="Jumlah rumah sakit yang terpetakan")
    disclaimer: str = Field(..., description="Penjelasan operasional dan batasan")
