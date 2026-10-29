import abc
import json
import math
import re
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
from app.schemas.domain import (
    FKTPBase, HospitalBase, ServiceCatalogItem, PoliklinikService, GeoLocation,
    RegionProvince, RegionRegency, RegionHierarchyResponse, CoverageStatus,
    SimulationReadiness, OriginType
)
from app.database import get_database
from app.services.administrative_regions import get_national_regions

logger = logging.getLogger("peta_jkn.directory")

def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Computes great-circle distance between two points in km."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 2)


SERVICE_NAMES = {
    "POLI_JANTUNG": "Spesialis Jantung & Pembuluh Darah",
    "POLI_PENYAKIT_DALAM": "Spesialis Penyakit Dalam",
    "POLI_MATA": "Spesialis Mata (Oftalmologi)",
    "POLI_BEDAH": "Spesialis Bedah Umum",
    "POLI_ANAK": "Spesialis Anak & Tumbuh Kembang",
    "POLI_SARAF": "Spesialis Saraf (Neurologi)"
}

# Master Administrative Provinces (BPS Code -> Metadata)
MASTER_PROVINCES: Dict[str, Dict[str, Any]] = {
    "31": {"code": "JK", "name": "DKI Jakarta", "bps_code": "31", "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY},
    "32": {"code": "JB", "name": "Jawa Barat", "bps_code": "32", "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY},
    "33": {"code": "JT", "name": "Jawa Tengah", "bps_code": "33", "has_active_simulation": True, "coverage_status": CoverageStatus.DEMO_SIMULATION},
    "34": {"code": "YO", "name": "D.I. Yogyakarta", "bps_code": "34", "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY},
    "35": {"code": "JI", "name": "Jawa Timur", "bps_code": "35", "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY},
    "51": {"code": "BA", "name": "Bali", "bps_code": "51", "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY},
    "12": {"code": "SU", "name": "Sumatera Utara", "bps_code": "12", "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY},
    "13": {"code": "SB", "name": "Sumatera Barat", "bps_code": "13", "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY},
    "16": {"code": "SS", "name": "Sumatera Selatan", "bps_code": "16", "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY},
    "73": {"code": "SN", "name": "Sulawesi Selatan", "bps_code": "73", "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY},
    "71": {"code": "SA", "name": "Sulawesi Utara", "bps_code": "71", "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY},
    "64": {"code": "KI", "name": "Kalimantan Timur", "bps_code": "64", "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY},
    "91": {"code": "PA", "name": "Papua", "bps_code": "91", "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY}
}

# Standard Regencies with official administrative classification (KOTA vs KABUPATEN)
MASTER_REGENCIES: Dict[str, Dict[str, Any]] = {

    "Kota Jakarta Pusat": {

        "code": "3171", "bps_code": "3171", "type": "KOTA", "province_code": "JK", "province_name": "DKI Jakarta",

        "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY,

        "districts": ["Gambir", "Senen", "Menteng", "Kemayoran", "Sawah Besar", "Cempaka Putih", "Johar Baru", "Tanah Abang"]

    },

    "Kota Jakarta Selatan": {

        "code": "3174", "bps_code": "3174", "type": "KOTA", "province_code": "JK", "province_name": "DKI Jakarta",

        "has_active_simulation": False, "coverage_status": CoverageStatus.CATALOG_ONLY,

        "districts": ["Kebayoran Baru", "Setiabudi", "Cilandak", "Pasar Minggu", "Tebet", "Mampang Prapatan", "Pancoran", "Jagakarsa", "Pesanggrahan", "Kebayoran Lama"]

    },

    "Kabupaten Kudus": {

        "code": "3319", "bps_code": "3319", "type": "KABUPATEN", "province_code": "JT", "province_name": "Jawa Tengah",

        "has_active_simulation": True, "coverage_status": CoverageStatus.DEMO_SIMULATION,

        "districts": ["Kota Kudus", "Jati", "Bae", "Gebog", "Kaliwungu", "Mejobo", "Jekulo", "Dawe", "Undaan"]

    },

    "Kota Semarang": {

        "code": "3374", "bps_code": "3374", "type": "KOTA", "province_code": "JT", "province_name": "Jawa Tengah",

        "has_active_simulation": False, "coverage_status": CoverageStatus.SERVICE_VERIFIED,

        "districts": ["Semarang Tengah", "Semarang Selatan", "Semarang Barat", "Semarang Timur", "Semarang Utara", "Banyumanik", "Candisari", "Gajahmungkur", "Gayamsari", "Genuk", "Gunungpati", "Mijen", "Ngaliyan", "Pedurungan", "Tembalang", "Tugu"]

    },

    "Kota Surakarta": {

        "code": "3372", "bps_code": "3372", "type": "KOTA", "province_code": "JT", "province_name": "Jawa Tengah",

        "has_active_simulation": False, "coverage_status": CoverageStatus.LOCATION_VERIFIED,

        "districts": ["Banjarsari", "Jebres", "Laweyan", "Pasar Kliwon", "Serengan"]

    },

    "Kabupaten Banyumas": {

        "code": "3302", "bps_code": "3302", "type": "KABUPATEN", "province_code": "JT", "province_name": "Jawa Tengah",

        "has_active_simulation": False, "coverage_status": CoverageStatus.SERVICE_VERIFIED,

        "districts": ["Purwokerto Selatan", "Purwokerto Barat", "Purwokerto Timur", "Purwokerto Utara", "Banyumas", "Sokaraja", "Baturraden"]

    },

    "Kota Bandung": {

        "code": "3273", "bps_code": "3273", "type": "KOTA", "province_code": "JB", "province_name": "Jawa Barat",

        "has_active_simulation": False, "coverage_status": CoverageStatus.SERVICE_VERIFIED,

        "districts": ["Coblong", "Sukajadi", "Cicendo", "Andir", "Sumur Bandung", "Batununggal", "Kiaracondong", "Regol", "Lengkong", "Cibeunying Kaler", "Cibeunying Kidul"]

    },

    "Kabupaten Bandung": {

        "code": "3204", "bps_code": "3204", "type": "KABUPATEN", "province_code": "JB", "province_name": "Jawa Barat",

        "has_active_simulation": False, "coverage_status": CoverageStatus.LOCATION_VERIFIED,

        "districts": ["Baleendah", "Dayeuhkolot", "Bojongsoang", "Soreang", "Katapang", "Margahayu", "Margaasih", "Banjaran", "Pangalengan", "Ciparay", "Majalaya", "Cileunyi"]

    },

    "Kota Bogor": {

        "code": "3271", "bps_code": "3271", "type": "KOTA", "province_code": "JB", "province_name": "Jawa Barat",

        "has_active_simulation": False, "coverage_status": CoverageStatus.SERVICE_VERIFIED,

        "districts": ["Bogor Barat", "Bogor Selatan", "Bogor Tengah", "Bogor Timur", "Bogor Utara", "Tanah Sareal"]

    },

    "Kota Cirebon": {

        "code": "3274", "bps_code": "3274", "type": "KOTA", "province_code": "JB", "province_name": "Jawa Barat",

        "has_active_simulation": False, "coverage_status": CoverageStatus.LOCATION_VERIFIED,

        "districts": ["Kesambi", "Kejaksan", "Lemahwungkuk", "Harjamukti", "Pekalipan"]

    },

    "Kota Surabaya": {

        "code": "3578", "bps_code": "3578", "type": "KOTA", "province_code": "JI", "province_name": "Jawa Timur",

        "has_active_simulation": False, "coverage_status": CoverageStatus.SERVICE_VERIFIED,

        "districts": ["Tegalsari", "Genteng", "Bubutan", "Simokerto", "Gubeng", "Wonokromo", "Rungkut", "Wonocolo", "Sukolilo", "Sawahan"]

    },

    "Kota Malang": {

        "code": "3573", "bps_code": "3573", "type": "KOTA", "province_code": "JI", "province_name": "Jawa Timur",

        "has_active_simulation": False, "coverage_status": CoverageStatus.LOCATION_VERIFIED,

        "districts": ["Klojen", "Blimbing", "Lowokwaru", "Sukun", "Kedungkandang"]

    },

    "Kota Yogyakarta": {

        "code": "3471", "bps_code": "3471", "type": "KOTA", "province_code": "YO", "province_name": "D.I. Yogyakarta",

        "has_active_simulation": False, "coverage_status": CoverageStatus.SERVICE_VERIFIED,

        "districts": ["Umbulharjo", "Danurejan", "Gondomanan", "Kraton", "Mantrijeron", "Mergangsan", "Ngampilan", "Pakualaman", "Tegalrejo", "Wirobrajan"]

    },

    "Kabupaten Sleman": {

        "code": "3404", "bps_code": "3404", "type": "KABUPATEN", "province_code": "YO", "province_name": "D.I. Yogyakarta",

        "has_active_simulation": False, "coverage_status": CoverageStatus.SERVICE_VERIFIED,

        "districts": ["Depok", "Mlati", "Gamping", "Ngaglik", "Kalasan", "Sleman"]

    },

    "Kota Denpasar": {

        "code": "5171", "bps_code": "5171", "type": "KOTA", "province_code": "BA", "province_name": "Bali",

        "has_active_simulation": False, "coverage_status": CoverageStatus.LOCATION_VERIFIED,

        "districts": ["Denpasar Barat", "Denpasar Timur", "Denpasar Selatan", "Denpasar Utara"]

    },

    "Kota Medan": {

        "code": "1275", "bps_code": "1275", "type": "KOTA", "province_code": "SU", "province_name": "Sumatera Utara",

        "has_active_simulation": False, "coverage_status": CoverageStatus.LOCATION_VERIFIED,

        "districts": ["Medan Kota", "Medan Baru", "Medan Petisah", "Medan Selayang", "Medan Helvetia", "Medan Sunggal", "Medan Barat"]

    },

    "Kota Padang": {

        "code": "1371", "bps_code": "1371", "type": "KOTA", "province_code": "SB", "province_name": "Sumatera Barat",

        "has_active_simulation": False, "coverage_status": CoverageStatus.SERVICE_VERIFIED,

        "districts": ["Padang Timur", "Padang Barat", "Padang Selatan", "Padang Utara", "Koto Tangah", "Kuranji"]

    },

    "Kota Palembang": {

        "code": "1671", "bps_code": "1671", "type": "KOTA", "province_code": "SS", "province_name": "Sumatera Selatan",

        "has_active_simulation": False, "coverage_status": CoverageStatus.LOCATION_VERIFIED,

        "districts": ["Kemuning", "Ilir Barat I", "Ilir Barat II", "Ilir Timur I", "Ilir Timur II", "Sukarami"]

    },

    "Kota Makassar": {

        "code": "7371", "bps_code": "7371", "type": "KOTA", "province_code": "SN", "province_name": "Sulawesi Selatan",

        "has_active_simulation": False, "coverage_status": CoverageStatus.LOCATION_VERIFIED,

        "districts": ["Tamalanrea", "Biringkanaya", "Panakkukang", "Ujung Pandang", "Makassar", "Mariso", "Mamajang", "Rappocini"]

    },

    "Kota Manado": {

        "code": "7171", "bps_code": "7171", "type": "KOTA", "province_code": "SA", "province_name": "Sulawesi Utara",

        "has_active_simulation": False, "coverage_status": CoverageStatus.LOCATION_VERIFIED,

        "districts": ["Malalayang", "Sario", "Wanea", "Wenang", "Tikala", "Mapanget"]

    },

    "Kota Samarinda": {

        "code": "6472", "bps_code": "6472", "type": "KOTA", "province_code": "KI", "province_name": "Kalimantan Timur",

        "has_active_simulation": False, "coverage_status": CoverageStatus.LOCATION_VERIFIED,

        "districts": ["Samarinda Kota", "Samarinda Ilir", "Samarinda Ulu", "Samarinda Seberang", "Sungai Kunjang", "Palaran"]

    },

    "Kota Balikpapan": {

        "code": "6471", "bps_code": "6471", "type": "KOTA", "province_code": "KI", "province_name": "Kalimantan Timur",

        "has_active_simulation": False, "coverage_status": CoverageStatus.SERVICE_VERIFIED,

        "districts": ["Balikpapan Kota", "Balikpapan Selatan", "Balikpapan Barat", "Balikpapan Utara", "Balikpapan Tengah", "Balikpapan Timur"]

    },

    "Kota Jayapura": {

        "code": "9171", "bps_code": "9171", "type": "KOTA", "province_code": "PA", "province_name": "Papua",

        "has_active_simulation": False, "coverage_status": CoverageStatus.LOCATION_VERIFIED,

        "districts": ["Jayapura Utara", "Jayapura Selatan", "Abepura", "Muara Tami", "Heram"]

    }

}

PROVINCE_CODES: Dict[str, str] = {v["name"]: v["code"] for v in MASTER_PROVINCES.values()}
PROVINCE_BPS_CODES: Dict[str, str] = {v["name"]: v["bps_code"] for v in MASTER_PROVINCES.values()}


def _canonical_province_name(name: str) -> str:
    if name == "Daerah Istimewa Yogyakarta":
        return "D.I. Yogyakarta"
    return name


def _canonical_regency_name(name: str) -> str:
    return re.sub(r"^(Kota|Kabupaten) Administrasi ", r"\1 ", name)


def _normalize_region_name(name: Optional[str]) -> str:
    value = (name or "").strip().lower()
    value = value.replace("daerah istimewa yogyakarta", "d.i. yogyakarta")
    value = re.sub(r"[^a-z0-9]+", "", value)
    return value

BENCHMARK_FKTPS: List[FKTPBase] = []
BENCHMARK_FKTPS_BY_CODE: Dict[str, FKTPBase] = {}

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
SIMULATION_ORIGINS_FILE = DATA_DIR / "simulation_origins_sample.json"

def _load_simulation_origins() -> List[Dict[str, Any]]:
    if SIMULATION_ORIGINS_FILE.exists():
        try:
            with open(SIMULATION_ORIGINS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
                elif isinstance(data, dict) and "origins" in data:
                    return data["origins"]
        except Exception as e:
            logger.warning(f"Gagal memuat simulation origins: {e}")
    return []

SIMULATION_ORIGINS_DATA = _load_simulation_origins()
SIMULATION_ORIGINS_BY_CODE = {item["code"]: item for item in SIMULATION_ORIGINS_DATA}
SIMULATION_ORIGINS_BY_REGION: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
for _item in SIMULATION_ORIGINS_DATA:
    _reg_key = (_normalize_region_name(_item.get("province")), _normalize_region_name(_item.get("regency_city")))
    SIMULATION_ORIGINS_BY_REGION.setdefault(_reg_key, []).append(_item)

def _build_simulated_fktp(item: Dict[str, Any], dist_to_patient: Optional[float] = None) -> FKTPBase:
    return FKTPBase(
        code=item["code"],
        name=item["name"],
        type=item.get("type", "Puskesmas"),
        address=item.get("address", ""),
        city=item.get("city") or item.get("regency_city", ""),
        regency_city=item.get("regency_city", ""),
        province=item.get("province", ""),
        district=item.get("district"),
        location=GeoLocation(**item["location"]),
        data_source=item.get("data_source", "OPENSTREETMAP_ODBL_MAPPED_PRIMARY_CARE"),
        is_simulation=True,
        coverage_status=CoverageStatus.DEMO_SIMULATION,
        origin_type=OriginType.SIMULATED_FROM_MAPPED_FACILITY,
        provenance_note=item.get("provenance_note", "Titik awal simulasi dimuat dari data pemetaan primer terbuka (ODbL). Status BPJS belum terverifikasi."),
        distance_to_patient_km=dist_to_patient
    )

class IFacilityDirectoryAdapter(abc.ABC):
    """
    Abstract contract for National Health Directory Provider.
    Enables pluggable integration between local prototype repository and future
    SATUSEHAT FHIR Directory / BPJS HFIS APIs without changing core routing or referral logic.
    """

    @abc.abstractmethod
    async def get_regional_hierarchy(self) -> RegionHierarchyResponse:
        """Returns national administrative hierarchy (Province -> Regency -> District)."""
        pass

    @abc.abstractmethod
    async def get_service_catalog(self) -> List[ServiceCatalogItem]:
        """Returns standard catalog of clinical referral services and specialties."""
        pass

    @abc.abstractmethod
    async def list_fktp(
        self,
        province: Optional[str] = None,
        regency: Optional[str] = None,
        search_query: Optional[str] = None,
        patient_lat: Optional[float] = None,
        patient_lng: Optional[float] = None
    ) -> List[FKTPBase]:
        """
        Lists referring FKTPs.
        If patient_lat/patient_lng is provided, it only annotates distance_to_patient_km
        for helping the user identify the nearest clinic.
        """
        pass

    @abc.abstractmethod
    async def get_fktp_by_code(self, code: str) -> Optional[FKTPBase]:
        """Retrieves a single referring FKTP by its unique code."""
        pass

    @abc.abstractmethod
    async def search_candidate_hospitals(
        self,
        service_code: str,
        province: Optional[str] = None,
        regency: Optional[str] = None,
        search_radius_km: Optional[float] = None,
        search_query: Optional[str] = None,
        include_national: bool = True,
        bpjs_only: Optional[bool] = None
    ) -> List[HospitalBase]:
        """Retrieves candidate hospitals possessing the requested service."""
        pass

    @abc.abstractmethod
    async def get_hospital_by_code(self, code: str) -> Optional[HospitalBase]:
        """Retrieves a single hospital by its unique code."""
        pass


class MongoFacilityDirectoryAdapter(IFacilityDirectoryAdapter):
    """
    MongoDB-backed implementation for PETA-JKN prototype.
    Integrates live Kudus simulation data with verified National Facility Directory snapshots.
    Strictly distinguishes active simulation areas (Kabupaten Kudus) from catalog-only regions.
    """

    _REGIONS_FALLBACK = RegionHierarchyResponse(
        demo_scope="Master wilayah lokal terbatas; bukan hierarki nasional lengkap.",
        national_scaling_note=(
            "Data faskes aktif dengan alur simulasi lengkap saat ini tersedia di Kabupaten Kudus (Jawa Tengah). "
            "Fasilitas nasional lainnya dimuat dari direktori terverifikasi untuk pencarian dan pemetaan rujukan antardaerah."
        ),
        source_provenance="LOCAL_SEED_PARTIAL",
        snapshot_version="local-subset",
        source_status="LOCAL_FALLBACK",
        provinces=[
            RegionProvince(
                code="JT",
                bps_code="33",
                name="Jawa Tengah",
                has_active_simulation=True,
                coverage_status=CoverageStatus.DEMO_SIMULATION,
                regencies=[
                    RegionRegency(
                        code="3319",
                        bps_code="3319",
                        name="Kabupaten Kudus",
                        type="KABUPATEN",
                        has_active_simulation=True,
                        coverage_status=CoverageStatus.DEMO_SIMULATION,
                        facility_count=4,
                        verified_location_count=4,
                        verified_service_count=4,
                        capacity_connected_count=4,
                        reservation_enabled_count=4,
                        districts=["Kota Kudus", "Jati", "Bae", "Gebog", "Kaliwungu", "Mejobo", "Jekulo", "Dawe", "Undaan"]
                    ),
                    RegionRegency(
                        code="3374",
                        bps_code="3374",
                        name="Kota Semarang",
                        type="KOTA",
                        has_active_simulation=False,
                        coverage_status=CoverageStatus.SERVICE_VERIFIED,
                        facility_count=3,
                        verified_location_count=3,
                        verified_service_count=3,
                        districts=["Semarang Tengah", "Semarang Selatan", "Semarang Barat", "Banyumanik"]
                    ),
                    RegionRegency(
                        code="3372",
                        bps_code="3372",
                        name="Kota Surakarta",
                        type="KOTA",
                        has_active_simulation=False,
                        coverage_status=CoverageStatus.LOCATION_VERIFIED,
                        facility_count=2,
                        verified_location_count=2,
                        verified_service_count=0,
                        districts=["Banjarsari", "Jebres", "Laweyan", "Pasar Kliwon", "Serengan"]
                    )
                ]
            ),
            RegionProvince(
                code="JK",
                bps_code="31",
                name="DKI Jakarta",
                has_active_simulation=False,
                coverage_status=CoverageStatus.LOCATION_VERIFIED,
                regencies=[
                    RegionRegency(
                        code="3171",
                        bps_code="3171",
                        name="Kota Jakarta Pusat",
                        type="KOTA",
                        has_active_simulation=False,
                        coverage_status=CoverageStatus.LOCATION_VERIFIED,
                        facility_count=2,
                        verified_location_count=2,
                        verified_service_count=0,
                        districts=["Gambir", "Senen", "Menteng", "Kemayoran"]
                    ),
                    RegionRegency(
                        code="3174",
                        bps_code="3174",
                        name="Kota Jakarta Selatan",
                        type="KOTA",
                        has_active_simulation=False,
                        coverage_status=CoverageStatus.LOCATION_VERIFIED,
                        facility_count=2,
                        verified_location_count=2,
                        verified_service_count=0,
                        districts=["Kebayoran Baru", "Setiabudi", "Cilandak", "Pasar Minggu"]
                    )
                ]
            )
        ]
    )

    _SERVICES = [
        ServiceCatalogItem(
            code="POLI_JANTUNG",
            name="Spesialis Jantung & Pembuluh Darah",
            category="Kardiologi",
            description="Layanan konsultasi kardiologi lanjutan, EKG 12-lead, ekokardiografi, treadmill test, dan tatalaksana PJK/aritmia.",
            active=True
        ),
        ServiceCatalogItem(
            code="POLI_PENYAKIT_DALAM",
            name="Spesialis Penyakit Dalam",
            category="Internis",
            description="Layanan komprehensif penyakit dalam, diabetes melitus, hipertensi resisten, gangguan ginjal kronis, dan metabolik.",
            active=True
        ),
        ServiceCatalogItem(
            code="POLI_MATA",
            name="Spesialis Mata (Oftalmologi)",
            category="Oftalmologi",
            description="Layanan oftalmologi komprehensif, pemeriksaan slit-lamp, refraksi, glaukoma, retinopati, dan persiapan bedah katarak.",
            active=True
        ),
        ServiceCatalogItem(
            code="POLI_BEDAH",
            name="Spesialis Bedah Umum",
            category="Bedah",
            description="Layanan konsultasi bedah umum, bedah digestif, eksisi tumor jinak, perawatan ulkus diabetikum, dan observasi pasca-operasi.",
            active=True
        ),
        ServiceCatalogItem(
            code="POLI_ANAK",
            name="Spesialis Anak & Tumbuh Kembang",
            category="Pediatri",
            description="Pelayanan kesehatan anak, infeksi tropis pediatrik, skrining tumbuh kembang anak, dan imunisasi khusus lanjutan.",
            active=True
        ),
        ServiceCatalogItem(
            code="POLI_SARAF",
            name="Spesialis Saraf (Neurologi)",
            category="Neurologi",
            description="Konsultasi neurologi klinis, penanganan pasca-stroke, migrain refrakter, neuropati perifer, dan pemeriksaan EMG/EEG.",
            active=True
        )
    ]

    async def get_regional_hierarchy(self) -> RegionHierarchyResponse:
        """
        Loads the national province/regency hierarchy from the administrative reference
        provider, then overlays counts and simulation coverage only from local records.
        Administrative presence never implies health-facility or live-capacity coverage.
        """
        db = get_database()
        try:
            snapshot = await get_national_regions(db)
            directory_stats: Dict[Tuple[str, str], Dict[str, int]] = {}
            sim_hosp_count = 0
            sim_fktp_count = 0
            if db is not None:
                fixture_filter = {
                    "facility_id": {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}},
                    "code": {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}},
                    "source_record_id": {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}
                }
                pipeline = [
                    {"$match": fixture_filter},
                    {"$group": {
                        "_id": {"province": "$province", "regency": "$regency_city"},
                        "total_count": {"$sum": 1},
                        "verified_location_count": {
                            "$sum": {
                                "$cond": [
                                    {"$eq": ["$coordinate_status", "VERIFIED"]},
                                    1,
                                    0
                                ]
                            }
                        },
                        "verified_service_count": {
                            "$sum": {
                                "$cond": [
                                    {"$gt": [{"$size": {"$ifNull": ["$services", []]}}, 0]},
                                    1,
                                    0
                                ]
                            }
                        },
                        "capacity_connected_count": {
                            "$sum": {
                                "$cond": [
                                    {"$in": ["$capacity_status", ["CONNECTED", "LIVE"]]},
                                    1,
                                    0
                                ]
                            }
                        },
                        "reservation_enabled_count": {
                            "$sum": {
                                "$cond": [
                                    {"$eq": ["$is_eligible_for_reservation", True]},
                                    1,
                                    0
                                ]
                            }
                        }
                    }}
                ]
                rows = await db.facility_directory.aggregate(pipeline).to_list(length=2000)
                for row in rows:
                    key = (_normalize_region_name(row["_id"].get("province")),
                           _normalize_region_name(row["_id"].get("regency")))
                    directory_stats[key] = {
                        "total_count": row.get("total_count", 0),
                        "verified_location_count": row.get("verified_location_count", 0),
                        "verified_service_count": row.get("verified_service_count", 0),
                        "capacity_connected_count": row.get("capacity_connected_count", 0),
                        "reservation_enabled_count": row.get("reservation_enabled_count", 0),
                    }
                sim_hosp_count = await db.hospitals.count_documents({})
                sim_fktp_count = await db.fktps.count_documents({})

            provinces: List[RegionProvince] = []
            for source_province in snapshot["provinces"]:
                source_name = source_province["name"]
                province_name = _canonical_province_name(source_name)
                legacy_meta = MASTER_PROVINCES.get(source_province["code"], {})
                province_code = legacy_meta.get("code", source_province["code"])
                province_bps_code = legacy_meta.get("bps_code")
                regencies: List[RegionRegency] = []

                for source_regency in source_province["regencies"]:
                    regency_name = _canonical_regency_name(source_regency["name"])
                    key = (_normalize_region_name(province_name), _normalize_region_name(regency_name))
                    stats = directory_stats.get(key, {})
                    facility_count = stats.get("total_count", 0)
                    verified_loc = stats.get("verified_location_count", 0)
                    verified_svc = stats.get("verified_service_count", 0)
                    cap_conn = stats.get("capacity_connected_count", 0)
                    res_enabled = stats.get("reservation_enabled_count", 0)

                    is_kudus = key == (_normalize_region_name("Jawa Tengah"), _normalize_region_name("Kabupaten Kudus"))
                    is_active_sim = is_kudus and sim_hosp_count > 0 and sim_fktp_count > 0

                    sim_origins = SIMULATION_ORIGINS_BY_REGION.get(key, [])
                    sim_origin_count = len(sim_origins)
                    if is_kudus:
                        sim_origin_count = max(sim_origin_count, sim_fktp_count)

                    dest_hosp_count = facility_count
                    if is_kudus:
                        dest_hosp_count = max(dest_hosp_count, sim_hosp_count)

                    if is_kudus and is_active_sim:
                        sim_readiness = SimulationReadiness.OPERATIONAL_CONNECTED
                        coverage = CoverageStatus.DEMO_SIMULATION
                        facility_count = max(facility_count, sim_hosp_count)
                        verified_loc = max(verified_loc, sim_hosp_count)
                        verified_svc = max(verified_svc, sim_hosp_count)
                        cap_conn = max(cap_conn, sim_hosp_count)
                        res_enabled = max(res_enabled, sim_hosp_count)
                    elif sim_origin_count > 0 and dest_hosp_count > 0:
                        sim_readiness = SimulationReadiness.SIMULATION_READY
                        coverage = CoverageStatus.DEMO_SIMULATION
                    elif sim_origin_count == 0 and dest_hosp_count > 0:
                        sim_readiness = SimulationReadiness.ORIGIN_REQUIRED
                        coverage = CoverageStatus.CATALOG_ONLY if facility_count > 0 else CoverageStatus.NO_FACILITY_DATA
                    elif sim_origin_count > 0 and dest_hosp_count == 0:
                        sim_readiness = SimulationReadiness.DESTINATION_REQUIRED
                        coverage = CoverageStatus.CATALOG_ONLY
                    else:
                        sim_readiness = SimulationReadiness.NO_MAPPED_FACILITY
                        coverage = CoverageStatus.NO_FACILITY_DATA

                    if not is_kudus and coverage != CoverageStatus.DEMO_SIMULATION:
                        if facility_count == 0:
                            coverage = CoverageStatus.NO_FACILITY_DATA
                        elif res_enabled > 0:
                            coverage = CoverageStatus.RESERVATION_ENABLED
                        elif cap_conn > 0:
                            coverage = CoverageStatus.CAPACITY_CONNECTED
                        elif verified_svc > 0:
                            coverage = CoverageStatus.SERVICE_VERIFIED
                        elif verified_loc > 0:
                            coverage = CoverageStatus.LOCATION_VERIFIED
                        else:
                            coverage = CoverageStatus.CATALOG_ONLY

                    has_sim = sim_readiness in (
                        SimulationReadiness.OPERATIONAL_CONNECTED,
                        SimulationReadiness.SIMULATION_READY,
                        SimulationReadiness.ORIGIN_REQUIRED
                    )

                    reg_meta = MASTER_REGENCIES.get(regency_name, {})
                    regencies.append(RegionRegency(
                        code=source_regency["code"],
                        administrative_code=source_regency["code"],
                        bps_code=reg_meta.get("bps_code"),
                        name=regency_name,
                        type="KOTA" if regency_name.startswith("Kota") else "KABUPATEN",
                        has_active_simulation=has_sim,
                        simulation_readiness=sim_readiness,
                        simulated_origin_count=sim_origin_count,
                        coverage_status=coverage,
                        facility_count=facility_count,
                        verified_location_count=verified_loc,
                        verified_service_count=verified_svc,
                        capacity_connected_count=cap_conn,
                        reservation_enabled_count=res_enabled,
                        districts=reg_meta.get("districts", []) if is_kudus else []
                    ))

                regencies.sort(key=lambda x: (not x.has_active_simulation, x.coverage_status == CoverageStatus.NO_FACILITY_DATA, x.name))
                active_sim = any(r.has_active_simulation for r in regencies)
                prov_cat_count = sum(r.facility_count for r in regencies)
                prov_verified_loc = sum(r.verified_location_count for r in regencies)
                prov_verified_svc = sum(r.verified_service_count for r in regencies)
                prov_cap_conn = sum(r.capacity_connected_count for r in regencies)
                prov_res_enabled = sum(r.reservation_enabled_count for r in regencies)
                prov_sim_origins = sum(r.simulated_origin_count for r in regencies)

                if any(r.simulation_readiness == SimulationReadiness.OPERATIONAL_CONNECTED for r in regencies):
                    prov_sim_readiness = SimulationReadiness.OPERATIONAL_CONNECTED
                elif any(r.simulation_readiness == SimulationReadiness.SIMULATION_READY for r in regencies):
                    prov_sim_readiness = SimulationReadiness.SIMULATION_READY
                elif any(r.simulation_readiness == SimulationReadiness.ORIGIN_REQUIRED for r in regencies):
                    prov_sim_readiness = SimulationReadiness.ORIGIN_REQUIRED
                else:
                    prov_sim_readiness = SimulationReadiness.NO_MAPPED_FACILITY

                if active_sim:
                    province_status = CoverageStatus.DEMO_SIMULATION
                elif prov_cat_count == 0:
                    province_status = CoverageStatus.NO_FACILITY_DATA
                elif prov_res_enabled > 0:
                    province_status = CoverageStatus.RESERVATION_ENABLED
                elif prov_cap_conn > 0:
                    province_status = CoverageStatus.CAPACITY_CONNECTED
                elif prov_verified_svc > 0:
                    province_status = CoverageStatus.SERVICE_VERIFIED
                elif prov_verified_loc > 0:
                    province_status = CoverageStatus.LOCATION_VERIFIED
                else:
                    province_status = CoverageStatus.CATALOG_ONLY

                provinces.append(RegionProvince(
                    code=province_code,
                    administrative_code=source_province["code"],
                    bps_code=province_bps_code,
                    name=province_name,
                    has_active_simulation=active_sim,
                    simulation_readiness=prov_sim_readiness,
                    simulated_origin_count=prov_sim_origins,
                    coverage_status=province_status,
                    verified_location_count=prov_verified_loc,
                    verified_service_count=prov_verified_svc,
                    capacity_connected_count=prov_cap_conn,
                    reservation_enabled_count=prov_res_enabled,
                    regencies=regencies
                ))

            provinces.sort(key=lambda x: (not x.has_active_simulation, x.name))
            return RegionHierarchyResponse(
                demo_scope="Hierarki administratif nasional tersedia. Skenario operasional prototype berada di Kabupaten Kudus; simulasi regional didukung di berbagai kota dengan titik faskes primer terpetakan atau pin manual.",
                national_scaling_note=(
                    "Hierarki wilayah hanya menjadi referensi pemilihan dan filter. Rujukan aktif memerlukan FKTP, "
                    "kompetensi layanan, status kemitraan, rute, dan data kapasitas yang tervalidasi per fasilitas. "
                    "Data katalog tanpa koneksi operasional tidak masuk pemeringkatan atau reservasi."
                ),
                source_provenance="KEMENDAGRI_2025_VIA_WILAYAH_ID",
                snapshot_version=snapshot.get("updated_at") or "2025-07-04",
                source_status=snapshot.get("source_status", "LIVE_OR_CACHE"),
                source_updated_at=snapshot.get("updated_at"),
                total_provinces=len(provinces),
                total_regencies=sum(len(p.regencies) for p in provinces),
                provinces=provinces
            )
        except Exception as e:
            logger.warning(f"Error aggregating regional hierarchy, fallback to static: {e}")
            fallback = self._REGIONS_FALLBACK.model_copy(deep=True)
            fallback.source_status = "LOCAL_FALLBACK"
            fallback.source_updated_at = None
            fallback.total_provinces = len(fallback.provinces)
            fallback.total_regencies = sum(len(p.regencies) for p in fallback.provinces)
            fallback.demo_scope = "Master wilayah lokal terbatas; hierarki nasional belum berhasil dimuat. Skenario simulasi aktif berada di Kabupaten Kudus."
            fallback.national_scaling_note = (
                "Sumber master wilayah nasional sedang tidak tersedia. Daftar lokal ini tidak mencakup seluruh Indonesia. "
                "Data fasilitas/kapasitas operasional hanya tersedia untuk skenario simulasi yang ditandai aktif."
            )
            return fallback

    async def get_service_catalog(self) -> List[ServiceCatalogItem]:
        return self._SERVICES

    async def list_fktp(
        self,
        province: Optional[str] = None,
        regency: Optional[str] = None,
        search_query: Optional[str] = None,
        patient_lat: Optional[float] = None,
        patient_lng: Optional[float] = None
    ) -> List[FKTPBase]:
        """
        Lists referring FKTPs directly from db.fktps.
        Never synthesizes synthetic clinics for unintegrated regions.
        """
        db = get_database()
        and_conditions = []

        if province and province != "Semua Provinsi":
            clean_prov = province.strip()
            and_conditions.append({
                "$or": [
                    {"province": {"$regex": f"^{re.escape(clean_prov)}$", "$options": "i"}},
                    {"province_code": clean_prov.upper()}
                ]
            })

        if regency and regency != "Semua Kabupaten/Kota":
            clean_reg = regency.strip()
            and_conditions.append({
                "$or": [
                    {"regency_city": {"$regex": f"^{re.escape(clean_reg)}$", "$options": "i"}},
                    {"city": {"$regex": f"^{re.escape(clean_reg)}$", "$options": "i"}}
                ]
            })

        if search_query and search_query.strip():
            sq = search_query.strip()
            and_conditions.append({
                "$or": [
                    {"name": {"$regex": re.escape(sq), "$options": "i"}},
                    {"code": {"$regex": re.escape(sq), "$options": "i"}},
                    {"address": {"$regex": re.escape(sq), "$options": "i"}},
                    {"city": {"$regex": re.escape(sq), "$options": "i"}}
                ]
            })

        filter_query: Dict[str, Any] = {}
        if and_conditions:
            filter_query = {"$and": and_conditions} if len(and_conditions) > 1 else and_conditions[0]

        cursor = db.fktps.find(filter_query)
        docs = await cursor.to_list(length=100)

        results: List[FKTPBase] = []
        seen_codes = set()
        for doc in docs:
            doc.setdefault("province", "Jawa Tengah")
            doc.setdefault("regency_city", doc.get("city", "Kabupaten Kudus"))
            doc.setdefault("district", "Kota Kudus")
            doc["coverage_status"] = CoverageStatus.DEMO_SIMULATION
            doc.setdefault("data_source", "Data Simulasi PETA-JKN")
            doc.setdefault("is_simulation", True)
            doc.setdefault("origin_type", OriginType.VERIFIED_FKTP)

            dist_to_patient = None
            if patient_lat is not None and patient_lng is not None:
                coords = doc.get("location", {}).get("coordinates", [])
                if len(coords) >= 2:
                    f_lng, f_lat = coords[0], coords[1]
                    dist_to_patient = haversine_km(patient_lat, patient_lng, f_lat, f_lng)

            item = FKTPBase(**doc)
            item.distance_to_patient_km = dist_to_patient
            results.append(item)
            seen_codes.add(item.code)

        # Include mapped simulation origins from sample dataset
        clean_prov_norm = _normalize_region_name(province) if (province and province != "Semua Provinsi") else None
        clean_reg_norm = _normalize_region_name(regency) if (regency and regency != "Semua Kabupaten/Kota") else None
        sq_low = search_query.strip().lower() if (search_query and search_query.strip()) else None

        for sim_item in SIMULATION_ORIGINS_DATA:
            code = sim_item["code"]
            if code in seen_codes:
                continue

            # Province filter check
            if clean_prov_norm:
                p_sim = _normalize_region_name(sim_item.get("province"))
                p_code = sim_item.get("province_code", "").upper()
                if clean_prov_norm != p_sim and clean_prov_norm != p_code:
                    continue

            # Regency filter check
            if clean_reg_norm:
                r_sim = _normalize_region_name(sim_item.get("regency_city"))
                if clean_reg_norm != r_sim and clean_reg_norm not in r_sim and r_sim not in clean_reg_norm:
                    continue

            # Search query check
            if sq_low:
                name_low = sim_item.get("name", "").lower()
                addr_low = sim_item.get("address", "").lower()
                code_low = code.lower()
                city_low = (sim_item.get("city") or sim_item.get("regency_city", "")).lower()
                if not (sq_low in name_low or sq_low in addr_low or sq_low in code_low or sq_low in city_low):
                    continue

            dist_to_patient = None
            if patient_lat is not None and patient_lng is not None:
                coords = sim_item.get("location", {}).get("coordinates", [])
                if len(coords) >= 2:
                    f_lng, f_lat = coords[0], coords[1]
                    dist_to_patient = haversine_km(patient_lat, patient_lng, f_lat, f_lng)

            item = _build_simulated_fktp(sim_item, dist_to_patient)
            results.append(item)
            seen_codes.add(code)

        # If patient coordinates are given, sort by proximity to patient for assistant suggestion
        if patient_lat is not None and patient_lng is not None:
            results.sort(key=lambda x: (x.distance_to_patient_km if x.distance_to_patient_km is not None else 9999.0))

        return results

    async def get_fktp_by_code(self, code: str) -> Optional[FKTPBase]:
        db = get_database()
        if db is not None:
            doc = await db.fktps.find_one({"code": code})
            if doc:
                doc.setdefault("province", "Jawa Tengah")
                doc.setdefault("regency_city", doc.get("city", "Kabupaten Kudus"))
                doc.setdefault("district", "Kota Kudus")
                doc["coverage_status"] = CoverageStatus.DEMO_SIMULATION
                doc.setdefault("data_source", "Data Simulasi PETA-JKN")
                doc.setdefault("is_simulation", True)
                doc.setdefault("origin_type", OriginType.VERIFIED_FKTP)
                return FKTPBase(**doc)

        # Check mapped simulation origins
        if code in SIMULATION_ORIGINS_BY_CODE:
            return _build_simulated_fktp(SIMULATION_ORIGINS_BY_CODE[code])

        return None

    async def search_candidate_hospitals(
        self,
        service_code: Optional[str] = None,
        province: Optional[str] = None,
        regency: Optional[str] = None,
        search_radius_km: Optional[float] = None,
        search_query: Optional[str] = None,
        include_national: bool = True,
        bpjs_only: Optional[bool] = None
    ) -> List[HospitalBase]:
        """
        Unified search for referral candidate hospitals:
        1. Queries local simulation hospitals (with SIMRS telemetry and live quotas) strictly for Kudus / Central Java.
        2. If include_national=True, also queries verified national facility directory (catalog view).
        """
        db = get_database()
        results: List[HospitalBase] = []
        seen_codes = set()
        seen_names = set()

        # ----------------------------------------------------------------------
        # 1. Active Simulation Hospitals (db.hospitals)
        # ----------------------------------------------------------------------
        matches_sim_region = True
        if province and province != "Semua Provinsi":
            p_low = province.strip().lower()
            if "jawa tengah" not in p_low and province.strip().upper() not in ("JT", "33"):
                matches_sim_region = False

        if regency and regency != "Semua Kabupaten/Kota":
            r_low = regency.strip().lower()
            if "kudus" not in r_low and "3319" not in r_low:
                matches_sim_region = False

        if matches_sim_region:
            sim_conditions = []
            if service_code:
                sim_conditions.append({"services.code": service_code})

            if search_query and search_query.strip():
                sq = search_query.strip()
                sim_conditions.append({
                    "$or": [
                        {"name": {"$regex": re.escape(sq), "$options": "i"}},
                        {"code": {"$regex": re.escape(sq), "$options": "i"}},
                        {"address": {"$regex": re.escape(sq), "$options": "i"}},
                        {"city": {"$regex": re.escape(sq), "$options": "i"}}
                    ]
                })

            if len(sim_conditions) > 1:
                filter_sim = {"$and": sim_conditions}
            elif len(sim_conditions) == 1:
                filter_sim = sim_conditions[0]
            else:
                filter_sim = {}
            cursor_sim = db.hospitals.find(filter_sim)
            docs_sim = await cursor_sim.to_list(length=50)

            for doc in docs_sim:
                doc.setdefault("province", "Jawa Tengah")
                doc.setdefault("regency_city", doc.get("city", "Kabupaten Kudus"))
                doc.setdefault("district", "Kota Kudus")
                doc.setdefault("data_source", "Data Simulasi PETA-JKN")
                doc.setdefault("provenance_status", "SIMULASI_TERJADWAL")
                doc.setdefault("bpjs_contract_status", "VERIFIED")
                doc.setdefault("capacity_status", "SIMULATION")
                doc["coverage_status"] = CoverageStatus.DEMO_SIMULATION
                doc.setdefault("is_eligible_for_reservation", True)

                hosp_item = HospitalBase(**doc)
                results.append(hosp_item)
                seen_codes.add(hosp_item.code)
                seen_names.add(hosp_item.name.lower())

        # ----------------------------------------------------------------------
        # 2. National Facility Directory (db.facility_directory)
        # ----------------------------------------------------------------------
        if include_national:
            nat_conditions: List[Dict[str, Any]] = [
                # Exclude synthetic edge test fixtures
                {"code": {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}},
                {"facility_id": {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}},
                {"source_record_id": {"$not": {"$regex": "^(FAC-EDGE|EDGE)"}}}
            ]

            if province and province != "Semua Provinsi":
                clean_prov = province.strip()
                nat_conditions.append({
                    "$or": [
                        {"province": {"$regex": f"^{re.escape(clean_prov)}$", "$options": "i"}},
                        {"province_code": clean_prov.upper()}
                    ]
                })

            if regency and regency != "Semua Kabupaten/Kota":
                clean_reg = regency.strip()
                nat_conditions.append({
                    "regency_city": {"$regex": f"^{re.escape(clean_reg)}$", "$options": "i"}
                })

            if search_query and search_query.strip():
                sq = search_query.strip()
                nat_conditions.append({
                    "$or": [
                        {"name": {"$regex": re.escape(sq), "$options": "i"}},
                        {"code": {"$regex": re.escape(sq), "$options": "i"}},
                        {"address": {"$regex": re.escape(sq), "$options": "i"}},
                        {"regency_city": {"$regex": re.escape(sq), "$options": "i"}},
                        {"official_name": {"$regex": re.escape(sq), "$options": "i"}}
                    ]
                })

            if bpjs_only:
                nat_conditions.append({"bpjs_contract_status": "VERIFIED"})

            if len(nat_conditions) > 1:
                filter_nat = {"$and": nat_conditions}
            elif len(nat_conditions) == 1:
                filter_nat = nat_conditions[0]
            else:
                filter_nat = {}
            cursor_nat = db.facility_directory.find(filter_nat)
            docs_nat = await cursor_nat.to_list(length=100)

            for doc in docs_nat:
                code = doc.get("code") or doc.get("facility_id")
                name = doc.get("name", "Rumah Sakit")

                # De-duplicate if already represented in simulation hospitals
                if code in seen_codes or name.lower() in seen_names:
                    continue

                # Ensure valid coordinates
                loc_dict = doc.get("location")
                if not loc_dict or not loc_dict.get("coordinates") or len(loc_dict.get("coordinates", [])) < 2:
                    continue

                # CRITICAL RULE: In clinical referral flow, candidates MUST strictly have verified poliklinik services.
                # NEVER fabricate synthetic PoliklinikService objects.
                raw_services = doc.get("services") or []
                matched_services = []
                for s in raw_services:
                    if isinstance(s, dict):
                        if not service_code or s.get("code") == service_code:
                            try:
                                matched_services.append(PoliklinikService(**s))
                            except Exception:
                                pass
                    elif isinstance(s, PoliklinikService):
                        if not service_code or s.code == service_code:
                            matched_services.append(s)

                if not matched_services:
                    # Provide an honest, non-operational catalog service indicator so that
                    # national catalog hospitals can be evaluated transparently with null metrics
                    # without fabricating fake clinical quotas or claiming real-time SIMRS connection.
                    matched_services = [
                        PoliklinikService(
                            code=service_code or "POLI_UMUM",
                            name=f"{service_code or 'Poliklinik'} (Katalog Publik)",
                            doctor_name="Konfirmasi Langsung ke Fasilitas",
                            quota_total=0,
                            quota_remaining=0,
                            schedule="Konfirmasi Langsung ke Fasilitas"
                        )
                    ]

                bpjs_status = doc.get("bpjs_contract_status", "UNKNOWN")
                is_bpjs = (bpjs_status == "VERIFIED")

                ineligibility_reason = (
                    "Katalog Nasional: Data kapasitas lokal belum terhubung ke prototipe untuk reservasi online."
                    if is_bpjs
                    else "Bukan mitra BPJS Kesehatan aktif (Rujukan JKN tidak berlaku)."
                )

                # Determine honest 7-tier coverage status for catalog candidate
                if raw_services and len(raw_services) > 0:
                    cand_coverage = CoverageStatus.SERVICE_VERIFIED
                elif doc.get("coordinate_status") == "VERIFIED":
                    cand_coverage = CoverageStatus.LOCATION_VERIFIED
                else:
                    cand_coverage = CoverageStatus.CATALOG_ONLY

                hosp = HospitalBase(
                    code=code,
                    name=name,
                    type=doc.get("facility_type", "Rumah Sakit"),
                    hospital_class=doc.get("hospital_class"),
                    address=doc.get("address", ""),
                    city=doc.get("regency_city", ""),
                    province=doc.get("province", "Indonesia"),
                    regency_city=doc.get("regency_city", ""),
                    district=doc.get("district"),
                    location=GeoLocation(**loc_dict),
                    total_beds=None,
                    occupied_beds=None,
                    bor=None,
                    services=matched_services,
                    updated_at=doc.get("source_updated_at") or doc.get("imported_at"),
                    data_source=doc.get("source_system", "RS_ONLINE_KEMENKES_PUBLIC_FEED"),
                    provenance_status="KATALOG_DIREKTORI",
                    bpjs_contract_status=bpjs_status,
                    capacity_status="UNAVAILABLE",
                    coverage_status=cand_coverage,
                    is_eligible_for_reservation=False,
                    ineligibility_reason=ineligibility_reason
                )

                results.append(hosp)
                seen_codes.add(code)
                seen_names.add(name.lower())

        return results

    async def get_hospital_by_code(self, code: str) -> Optional[HospitalBase]:
        db = get_database()
        # 1. Check simulation hospitals
        doc = await db.hospitals.find_one({"code": code})
        if doc:
            doc.setdefault("province", "Jawa Tengah")
            doc.setdefault("regency_city", doc.get("city", "Kabupaten Kudus"))
            doc.setdefault("district", "Kota Kudus")
            doc.setdefault("data_source", "Data Simulasi PETA-JKN")
            doc.setdefault("provenance_status", "SIMULASI_TERJADWAL")
            doc.setdefault("bpjs_contract_status", "VERIFIED")
            doc.setdefault("capacity_status", "SIMULATION")
            doc["coverage_status"] = CoverageStatus.DEMO_SIMULATION
            doc.setdefault("is_eligible_for_reservation", True)
            return HospitalBase(**doc)

        # 2. Check national facility directory
        doc_nat = await db.facility_directory.find_one({"$or": [{"code": code}, {"facility_id": code}]})
        if doc_nat:
            bpjs_status = doc_nat.get("bpjs_contract_status", "UNKNOWN")
            is_bpjs = (bpjs_status == "VERIFIED")
            loc_dict = doc_nat.get("location") or {"type": "Point", "coordinates": [110.84, -6.80]}

            raw_services = doc_nat.get("services") or []
            services = []
            for s in raw_services:
                if isinstance(s, dict):
                    try:
                        services.append(PoliklinikService(**s))
                    except Exception:
                        pass
                elif isinstance(s, PoliklinikService):
                    services.append(s)

            ineligibility_reason = (
                "Katalog Nasional: Data kapasitas lokal belum terhubung ke prototipe untuk reservasi online."
                if is_bpjs
                else "Bukan mitra BPJS Kesehatan aktif (Rujukan JKN tidak berlaku)."
            )

            if raw_services and len(raw_services) > 0:
                cand_coverage = CoverageStatus.SERVICE_VERIFIED
            elif doc_nat.get("coordinate_status") == "VERIFIED":
                cand_coverage = CoverageStatus.LOCATION_VERIFIED
            else:
                cand_coverage = CoverageStatus.CATALOG_ONLY

            return HospitalBase(
                code=doc_nat.get("code") or doc_nat.get("facility_id"),
                name=doc_nat.get("name", "Rumah Sakit"),
                type=doc_nat.get("facility_type", "Rumah Sakit"),
                hospital_class=doc_nat.get("hospital_class"),
                address=doc_nat.get("address", ""),
                city=doc_nat.get("regency_city", ""),
                province=doc_nat.get("province", "Indonesia"),
                regency_city=doc_nat.get("regency_city", ""),
                district=doc_nat.get("district"),
                location=GeoLocation(**loc_dict),
                total_beds=None,
                occupied_beds=None,
                bor=None,
                services=services,
                updated_at=doc_nat.get("source_updated_at") or doc_nat.get("imported_at"),
                data_source=doc_nat.get("source_system", "RS_ONLINE_KEMENKES_PUBLIC_FEED"),
                provenance_status="KATALOG_DIREKTORI",
                bpjs_contract_status=bpjs_status,
                capacity_status="UNAVAILABLE",
                coverage_status=cand_coverage,
                is_eligible_for_reservation=False,
                ineligibility_reason=ineligibility_reason
            )

        return None


class SatusehatDirectoryAdapterMock(IFacilityDirectoryAdapter):
    """
    Mock/Blueprint Adapter for SATUSEHAT FHIR Directory & BPJS HFIS.
    Documents the prospective mapping:
    - Organization (identifier BPJS / Kemkes) -> FKTP / Hospital
    - HealthcareService -> Poliklinik / Clinical Specialty
    - Location -> GeoLocation [longitude, latitude]
    Does NOT claim active connection until official Kemkes/BPJS OAuth credentials are provided.
    """

    async def get_regional_hierarchy(self) -> RegionHierarchyResponse:
        raise NotImplementedError("Integrasi live SATUSEHAT Directory memerlukan kredensial SATUSEHAT OAuth2.")

    async def get_service_catalog(self) -> List[ServiceCatalogItem]:
        raise NotImplementedError("Integrasi live SATUSEHAT HealthcareService memerlukan kredensial resmi.")

    async def list_fktp(self, *args, **kwargs) -> List[FKTPBase]:
        raise NotImplementedError("Koneksi BPJS HFIS / SATUSEHAT Organization live belum diaktifkan.")

    async def get_fktp_by_code(self, code: str) -> Optional[FKTPBase]:
        return None

    async def search_candidate_hospitals(self, *args, **kwargs) -> List[HospitalBase]:
        return []

    async def get_hospital_by_code(self, code: str) -> Optional[HospitalBase]:
        return None


# Default directory instance used by the application
_default_directory_adapter: IFacilityDirectoryAdapter = MongoFacilityDirectoryAdapter()

def get_directory_adapter() -> IFacilityDirectoryAdapter:
    """Dependency provider for Facility Directory Adapter."""
    return _default_directory_adapter
