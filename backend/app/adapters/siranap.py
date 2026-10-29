import abc
import asyncio
import hashlib
import random
import re
import time
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any, Tuple
import requests

from app.config import settings
from app.schemas.domain import (
    SiranapFacilitySnapshot, SiranapBedItem, DataMode
)

logger = logging.getLogger("peta_jkn.siranap")

# Known official Kemenkes hospital registration codes (7 digits) for pilot area Kudus
KUDUS_HOSPITAL_MAPPINGS: Dict[str, Dict[str, Any]] = {
    "RS-KDS-01": {
        "kode_rs": "3319011",
        "hospital_name": "RSUD dr. Loekmono Hadi",
        "hospital_class": "B",
        "address": "Jl. dr. Lukmonohadi No. 19, Kudus",
        "phone": "(0291) 431831",
        "city": "Kudus",
        "regency_city": "Kabupaten Kudus",
        "district": "Kota Kudus",
        "coordinates": [110.8351, -6.8087],
        "default_bor": 90.0,
        "default_total_beds": 350
    },
    "RS-KDS-02": {
        "kode_rs": "3319022",
        "hospital_name": "RSU 'Aisyiyah Kudus",
        "hospital_class": "C",
        "address": "Jl. H.M. Subchan ZE No. 54, Kudus",
        "phone": "(0291) 437780",
        "city": "Kudus",
        "regency_city": "Kabupaten Kudus",
        "district": "Kota Kudus",
        "coordinates": [110.8475, -6.8142],
        "default_bor": 45.0,
        "default_total_beds": 160
    },
    "RS-KDS-03": {
        "kode_rs": "3319032",
        "hospital_name": "RS Mardirahayu Kudus",
        "hospital_class": "B",
        "address": "Jl. AKBP R. Agil Kusumadya No. 110, Kudus",
        "phone": "(0291) 434707",
        "city": "Kudus",
        "regency_city": "Kabupaten Kudus",
        "district": "Jati",
        "coordinates": [110.8250, -6.8280],
        "default_bor": 70.0,
        "default_total_beds": 280
    },
    "RS-KDS-04": {
        "kode_rs": "3319043",
        "hospital_name": "RS Kumalasiwi Mijen Kudus",
        "hospital_class": "D",
        "address": "Jl. Jepara - Kudus KM 8, Mijen",
        "phone": "(0291) 441011",
        "city": "Kudus",
        "regency_city": "Kabupaten Kudus",
        "district": "Kaliwungu",
        "coordinates": [110.7920, -6.8390],
        "default_bor": 38.9,
        "default_total_beds": 90
    }
}

# Reverse lookup by 7-digit kode_rs
KODE_RS_TO_HOSPITAL_CODE: Dict[str, str] = {
    v["kode_rs"]: k for k, v in KUDUS_HOSPITAL_MAPPINGS.items()
}


def allocate_integers(total: int, weights: list) -> list:
    """Largest Remainder Method (Hare-Niemeyer) for exact integer distribution."""
    floats = [total * w for w in weights]
    floored = [int(f) for f in floats]
    remainder = total - sum(floored)
    fractions = sorted(range(len(weights)), key=lambda i: floats[i] - floored[i], reverse=True)
    for i in range(remainder):
        floored[fractions[i]] += 1
    return floored


def generate_simulated_bed_snapshot(
    facility_id: str,
    hospital_code: str,
    hospital_name: str,
    kode_rs: Optional[str] = None,
    hospital_class: Optional[str] = "C",
    province: Optional[str] = None,
    regency_city: Optional[str] = None,
    address: Optional[str] = None,
    phone: Optional[str] = None,
    custom_total_beds: Optional[int] = None,
    custom_bor: Optional[float] = None,
) -> SiranapFacilitySnapshot:
    """
    Deterministic simulated bed inventory generator using SHA-256 seed.
    Shared across Portal FKTP recommendations and Capacity Monitoring.
    Guarantees:
      - total_beds = occupied_beds + available_beds
      - sum(beds.total_beds) == total_beds
      - sum(beds.occupied_beds) == occupied_beds
      - bor = round(occupied / total * 100, 1)
      - Non-negative integers
      - source_updated_at is None
      - Transparent simulation provenance
    """
    identity = str(hospital_code or kode_rs or facility_id or hospital_name or "unknown")
    rng = random.Random(int(hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16], 16))

    if custom_total_beds is not None and custom_total_beds > 0:
        total_beds = custom_total_beds
    else:
        total_beds = rng.randint(40, 320)

    if custom_bor is not None and custom_bor >= 0:
        occupied = int(round(total_beds * (custom_bor / 100.0)))
        occupied = max(0, min(total_beds, occupied))
    else:
        occupied = rng.randint(round(total_beds * 0.25), round(total_beds * 0.82))

    available = total_beds - occupied
    bor = round((occupied / total_beds) * 100.0, 1) if total_beds > 0 else 0.0

    class_names = ["Kelas I", "Kelas II", "Kelas III", "ICU"]
    class_weights = [0.20, 0.25, 0.45, 0.10]

    bed_totals = allocate_integers(total_beds, class_weights)
    occ_weights = [bed_totals[i] / total_beds if total_beds > 0 else 0.25 for i in range(4)]
    bed_occs = allocate_integers(occupied, occ_weights)

    beds_list: List[SiranapBedItem] = []
    for c_idx, c_name in enumerate(class_names):
        c_tot = bed_totals[c_idx]
        c_occ = min(c_tot, bed_occs[c_idx])
        c_avail = c_tot - c_occ
        beds_list.append(SiranapBedItem(
            category_name=c_name,
            room_name=None,
            total_beds=c_tot,
            available_beds=c_avail,
            occupied_beds=c_occ,
            source_updated_at=None,
            source_updated_text="Nilai simulasi PETA-JKN"
        ))

    phone_disp = f" ({phone})" if phone and phone != "-" else ""
    return SiranapFacilitySnapshot(
        facility_id=facility_id,
        hospital_code=hospital_code,
        kode_rs=kode_rs,
        hospital_name=hospital_name,
        hospital_class=hospital_class or "C",
        province=province,
        regency_city=regency_city,
        address=address or "-",
        phone=phone or "-",
        data_mode=DataMode.SIMULATION,
        source_system="PETAJKN_SIRANAP_SIMULATION",
        is_simulation=True,
        fetched_at=datetime.now(timezone.utc),
        source_updated_at=None,
        freshness_status="SIMULATED",
        total_beds=total_beds,
        available_beds=available,
        occupied_beds=occupied,
        bor=bor,
        beds=beds_list,
        confirmation_advisory=f"Simulasi kapasitas rawat inap PETA-JKN (BOR {bor:.1f}%). Wajib konfirmasi langsung ke nomor rumah sakit{phone_disp} sebelum rujukan.",
        external_url=None,
        disclaimer="SIMULASI PETA-JKN: angka sintetis untuk demonstrasi, bukan data dari SIRANAP Kemenkes dan bukan kondisi aktual rumah sakit."
    )


class ISiranapProvider(abc.ABC):
    """
    Abstract contract for SIRANAP (Sistem Informasi Rawat Inap Kemenkes) integration.
    Guarantees interchangeable Simulation and Official implementations.
    """

    @abc.abstractmethod
    async def get_hospital_beds(
        self,
        hospital_identifier: str,
        hospital_meta: Optional[Any] = None
    ) -> Optional[SiranapFacilitySnapshot]:
        """
        Retrieves bed availability by hospital identifier (e.g. 'RS-KDS-01' or '3319011').
        Optionally enriches from hospital_meta if provided.
        Returns None if hospital is not recognized.
        """
        pass

    @abc.abstractmethod
    async def list_hospitals(self, regency_code: Optional[str] = "3319") -> List[SiranapFacilitySnapshot]:
        """
        Lists hospital bed availability snapshots for a given regency code (default 3319 = Kudus).
        """
        pass

    @abc.abstractmethod
    def get_circuit_breaker_status(self) -> str:
        """Returns the current circuit breaker status ('CLOSED', 'OPEN', 'HALF_OPEN', 'NOT_APPLICABLE')."""
        pass

    @abc.abstractmethod
    def get_mode(self) -> str:
        """Returns provider mode identifier: 'simulation' or 'official'."""
        pass

    @abc.abstractmethod
    def is_enabled(self) -> bool:
        """Returns True if official upstream connector is actively enabled."""
        pass


class SiranapSimulationProvider(ISiranapProvider):
    """
    Mode A: High-fidelity deterministic prototype simulator.
    Provides realistic bed counts and BOR matching Kudus pilot hospitals
    as well as any catalog hospital, without falsely claiming to be live
    hospital operational data.
    """

    def __init__(self):
        self._snapshots: Dict[str, SiranapFacilitySnapshot] = {}
        self._initialize_simulation_data()

    def _initialize_simulation_data(self):
        now = datetime.now(timezone.utc)

        # 1. RS-KDS-01 (RSUD dr. Loekmono Hadi) - High BOR (90%)
        # Total: 350 beds, Occupied: 315, Available: 35
        self._snapshots["RS-KDS-01"] = SiranapFacilitySnapshot(
            facility_id="KDS-HOSP-01",
            hospital_code="RS-KDS-01",
            kode_rs="3319011",
            hospital_name="RSUD dr. Loekmono Hadi",
            hospital_class="B",
            province="Jawa Tengah",
            regency_city="Kabupaten Kudus",
            address="Jl. dr. Lukmonohadi No. 19, Kudus",
            phone="(0291) 431831",
            data_mode=DataMode.SIMULATION,
            source_system="PETAJKN_SIRANAP_SIMULATION",
            is_simulation=True,
            fetched_at=now,
            source_updated_at=None,
            freshness_status="SIMULATED",
            total_beds=350,
            available_beds=35,
            occupied_beds=315,
            bor=90.0,
            beds=[
                SiranapBedItem(category_name="Kelas I", room_name="Ruang Melati", total_beds=50, available_beds=5, occupied_beds=45, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="Kelas II", room_name="Ruang Cempaka", total_beds=80, available_beds=7, occupied_beds=73, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="Kelas III", room_name="Ruang Mawar", total_beds=160, available_beds=18, occupied_beds=142, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="ICU (Intensive Care Unit)", room_name="ICU Sentral", total_beds=20, available_beds=1, occupied_beds=19, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="VIP", room_name="Paviliun Wijayakusuma", total_beds=25, available_beds=2, occupied_beds=23, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="Isolasi Tekanan Negatif", room_name="Ruang Isolasi Terpadu", total_beds=15, available_beds=2, occupied_beds=13, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
            ],
            confirmation_advisory="Simulasi kapasitas rawat inap PETA-JKN (BOR 90.0%). Wajib konfirmasi ketersediaan kamar ke nomor RS (0291) 431831 sebelum mengirim rujukan rawat inap.",
            external_url=None,
            disclaimer="SIMULASI PETA-JKN: angka sintetis untuk demonstrasi, bukan data dari SIRANAP Kemenkes dan bukan kondisi aktual rumah sakit."
        )

        # 2. RS-KDS-02 (RSU 'Aisyiyah Kudus) - Optimal Alternative (BOR 45%)
        # Total: 160 beds, Occupied: 72, Available: 88
        self._snapshots["RS-KDS-02"] = SiranapFacilitySnapshot(
            facility_id="KDS-HOSP-02",
            hospital_code="RS-KDS-02",
            kode_rs="3319022",
            hospital_name="RSU 'Aisyiyah Kudus",
            hospital_class="C",
            province="Jawa Tengah",
            regency_city="Kabupaten Kudus",
            address="Jl. H.M. Subchan ZE No. 54, Kudus",
            phone="(0291) 437780",
            data_mode=DataMode.SIMULATION,
            source_system="PETAJKN_SIRANAP_SIMULATION",
            is_simulation=True,
            fetched_at=now,
            source_updated_at=None,
            freshness_status="SIMULATED",
            total_beds=160,
            available_beds=88,
            occupied_beds=72,
            bor=45.0,
            beds=[
                SiranapBedItem(category_name="Kelas I", room_name="Ruang Khadijah", total_beds=30, available_beds=18, occupied_beds=12, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="Kelas II", room_name="Ruang Fatimah", total_beds=40, available_beds=24, occupied_beds=16, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="Kelas III", room_name="Ruang Aisyah", total_beds=70, available_beds=36, occupied_beds=34, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="ICU (Intensive Care Unit)", room_name="ICU RSU Aisyiyah", total_beds=10, available_beds=4, occupied_beds=6, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="VIP", room_name="Paviliun Madinah", total_beds=10, available_beds=6, occupied_beds=4, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
            ],
            confirmation_advisory="Simulasi kapasitas rawat inap PETA-JKN (BOR 45.0%). Disarankan konfirmasi admisi ke (0291) 437780 untuk verifikasi kelas kamar yang dituju.",
            external_url=None,
            disclaimer="SIMULASI PETA-JKN: angka sintetis untuk demonstrasi, bukan data dari SIRANAP Kemenkes dan bukan kondisi aktual rumah sakit."
        )

        # 3. RS-KDS-03 (RS Mardirahayu Kudus) - Moderate BOR (70%)
        # Total: 280 beds, Occupied: 196, Available: 84
        self._snapshots["RS-KDS-03"] = SiranapFacilitySnapshot(
            facility_id="KDS-HOSP-03",
            hospital_code="RS-KDS-03",
            kode_rs="3319032",
            hospital_name="RS Mardirahayu Kudus",
            hospital_class="B",
            province="Jawa Tengah",
            regency_city="Kabupaten Kudus",
            address="Jl. AKBP R. Agil Kusumadya No. 110, Kudus",
            phone="(0291) 434707",
            data_mode=DataMode.SIMULATION,
            source_system="PETAJKN_SIRANAP_SIMULATION",
            is_simulation=True,
            fetched_at=now,
            source_updated_at=None,
            freshness_status="SIMULATED",
            total_beds=280,
            available_beds=84,
            occupied_beds=196,
            bor=70.0,
            beds=[
                SiranapBedItem(category_name="Kelas I", room_name="Ruang Kana", total_beds=50, available_beds=14, occupied_beds=36, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="Kelas II", room_name="Ruang Galilea", total_beds=70, available_beds=20, occupied_beds=50, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="Kelas III", room_name="Ruang Betlehem", total_beds=120, available_beds=42, occupied_beds=78, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="ICU (Intensive Care Unit)", room_name="ICU Terpadu", total_beds=15, available_beds=2, occupied_beds=13, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="VIP", room_name="Paviliun Tiberias", total_beds=25, available_beds=6, occupied_beds=19, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
            ],
            confirmation_advisory="Simulasi kapasitas rawat inap PETA-JKN (BOR 70.0%). Hubungi admisi rawat inap RS Mardi Rahayu di (0291) 434707 sebelum memproses transfer pasien.",
            external_url=None,
            disclaimer="SIMULASI PETA-JKN: angka sintetis untuk demonstrasi, bukan data dari SIRANAP Kemenkes dan bukan kondisi aktual rumah sakit."
        )

        # 4. RS-KDS-04 (RS Kumalasiwi Mijen Kudus) - Low BOR (38.9%)
        # Total: 90 beds, Occupied: 35, Available: 55
        self._snapshots["RS-KDS-04"] = SiranapFacilitySnapshot(
            facility_id="KDS-HOSP-04",
            hospital_code="RS-KDS-04",
            kode_rs="3319043",
            hospital_name="RS Kumalasiwi Mijen Kudus",
            hospital_class="D",
            province="Jawa Tengah",
            regency_city="Kabupaten Kudus",
            address="Jl. Jepara - Kudus KM 8, Mijen",
            phone="(0291) 441011",
            data_mode=DataMode.SIMULATION,
            source_system="PETAJKN_SIRANAP_SIMULATION",
            is_simulation=True,
            fetched_at=now,
            source_updated_at=None,
            freshness_status="SIMULATED",
            total_beds=90,
            available_beds=55,
            occupied_beds=35,
            bor=38.9,
            beds=[
                SiranapBedItem(category_name="Kelas I", room_name="Ruang Anggrek", total_beds=15, available_beds=10, occupied_beds=5, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="Kelas II", room_name="Ruang Bougenville", total_beds=25, available_beds=15, occupied_beds=10, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="Kelas III", room_name="Ruang Flamboyan", total_beds=45, available_beds=26, occupied_beds=19, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
                SiranapBedItem(category_name="VIP", room_name="Ruang VIP Kumala", total_beds=5, available_beds=4, occupied_beds=1, source_updated_at=None, source_updated_text="Nilai simulasi PETA-JKN"),
            ],
            confirmation_advisory="Simulasi kapasitas rawat inap PETA-JKN (BOR 38.9%). Hubungi (0291) 441011 untuk konfirmasi ketersediaan dokter jaga rawat inap.",
            external_url=None,
            disclaimer="SIMULASI PETA-JKN: angka sintetis untuk demonstrasi, bukan data dari SIRANAP Kemenkes dan bukan kondisi aktual rumah sakit."
        )

    async def get_hospital_beds(
        self,
        hospital_identifier: str,
        hospital_meta: Optional[Any] = None
    ) -> Optional[SiranapFacilitySnapshot]:
        # 1. Support either PETA-JKN code (RS-KDS-01) or official kode_rs (3319011) in presets
        hosp_code = hospital_identifier
        if hospital_identifier in KODE_RS_TO_HOSPITAL_CODE:
            hosp_code = KODE_RS_TO_HOSPITAL_CODE[hospital_identifier]

        if hosp_code in self._snapshots:
            return self._snapshots[hosp_code]

        # 2. If hospital_meta is passed in (e.g. from recommendation candidate)
        if hospital_meta is not None:
            if isinstance(hospital_meta, dict):
                fac_id = str(hospital_meta.get("facility_id") or hospital_meta.get("code") or hospital_identifier)
                code = str(hospital_meta.get("code") or hospital_identifier)
                name = hospital_meta.get("name") or hospital_meta.get("official_name") or f"Rumah Sakit ({hospital_identifier})"
                k_rs = hospital_meta.get("kode_rs")
                h_cls = hospital_meta.get("hospital_class") or "C"
                prov = hospital_meta.get("province")
                reg_city = hospital_meta.get("regency_city")
                addr = hospital_meta.get("address")
                phone = hospital_meta.get("phone")
                c_bor = hospital_meta.get("bor")
                c_beds = hospital_meta.get("total_beds")
            else:
                fac_id = str(getattr(hospital_meta, "facility_id", None) or getattr(hospital_meta, "code", hospital_identifier))
                code = str(getattr(hospital_meta, "code", hospital_identifier))
                name = getattr(hospital_meta, "name", None) or getattr(hospital_meta, "official_name", None) or f"Rumah Sakit ({hospital_identifier})"
                k_rs = getattr(hospital_meta, "kode_rs", None)
                h_cls = getattr(hospital_meta, "hospital_class", None) or "C"
                prov = getattr(hospital_meta, "province", None)
                reg_city = getattr(hospital_meta, "regency_city", None)
                addr = getattr(hospital_meta, "address", None)
                phone = getattr(hospital_meta, "phone", None)
                c_bor = getattr(hospital_meta, "bor", None)
                c_beds = getattr(hospital_meta, "total_beds", None)

            snap = generate_simulated_bed_snapshot(
                facility_id=fac_id,
                hospital_code=code,
                hospital_name=name,
                kode_rs=k_rs,
                hospital_class=h_cls,
                province=prov,
                regency_city=reg_city,
                address=addr,
                phone=phone,
                custom_total_beds=c_beds,
                custom_bor=c_bor
            )
            self._snapshots[code] = snap
            if k_rs:
                self._snapshots[k_rs] = snap
            return snap

        # 3. Check MongoDB catalog if available
        try:
            from app.database import get_database
            db = get_database()
            if db is not None:
                doc = await db.facility_directory.find_one({
                    "$or": [
                        {"code": hospital_identifier},
                        {"facility_id": hospital_identifier},
                        {"kode_rs": hospital_identifier}
                    ]
                })
                if not doc:
                    doc = await db.hospitals.find_one({
                        "$or": [
                            {"code": hospital_identifier},
                            {"facility_id": hospital_identifier},
                            {"kode_rs": hospital_identifier}
                        ]
                    })
                if doc:
                    fac_id = str(doc.get("facility_id") or doc.get("code") or hospital_identifier)
                    code = str(doc.get("code") or hospital_identifier)
                    name = doc.get("name") or doc.get("official_name") or f"Rumah Sakit ({hospital_identifier})"
                    k_rs = doc.get("kode_rs")
                    h_cls = doc.get("hospital_class") or "C"
                    prov = doc.get("province")
                    reg_city = doc.get("regency_city")
                    addr = doc.get("address")
                    phone = doc.get("phone")
                    c_bor = doc.get("bor")
                    c_beds = doc.get("total_beds")

                    snap = generate_simulated_bed_snapshot(
                        facility_id=fac_id,
                        hospital_code=code,
                        hospital_name=name,
                        kode_rs=k_rs,
                        hospital_class=h_cls,
                        province=prov,
                        regency_city=reg_city,
                        address=addr,
                        phone=phone,
                        custom_total_beds=c_beds,
                        custom_bor=c_bor
                    )
                    self._snapshots[code] = snap
                    if k_rs:
                        self._snapshots[k_rs] = snap
                    return snap
        except Exception as e:
            logger.debug(f"Catalog lookup skipped for {hospital_identifier}: {e}")

        # 4. Unknown hospital identifier not found in catalog or presets
        return None

    async def list_hospitals(self, regency_code: Optional[str] = "3319") -> List[SiranapFacilitySnapshot]:
        # Return all 4 Kudus pilot snapshots
        return [
            self._snapshots["RS-KDS-01"],
            self._snapshots["RS-KDS-02"],
            self._snapshots["RS-KDS-03"],
            self._snapshots["RS-KDS-04"],
        ]

    def get_circuit_breaker_status(self) -> str:
        return "NOT_APPLICABLE (SIMULATION_MODE)"

    def get_mode(self) -> str:
        return "simulation"

    def is_enabled(self) -> bool:
        return False


def parse_siranap_detail_html(html_content: str, kode_rs: str) -> Dict[str, Any]:
    """
    Dependency-free, robust regular-expression parser for SIRANAP hospital bed detail pages.
    Extracts hospital header (name, address, phone) and individual bed categories.
    """
    # 1. Hospital name and address
    hosp_name_m = re.search(
        r'<div class="col-11 col-md-11\s*">\s*<p class="mb-0"[^>]*>\s*([^<\n\r]+?)\s*<br/>\s*<small>([^<\n\r]+?)</small>',
        html_content
    )
    hosp_name = hosp_name_m.group(1).strip() if hosp_name_m else "Rumah Sakit"
    hosp_addr = hosp_name_m.group(2).strip() if hosp_name_m else ""

    # 2. Telephone
    phone_m = re.search(r'<i class="fa fa-phone"[^>]*>&nbsp;\s*([\d\- ]+?)</i>', html_content)
    phone = phone_m.group(1).strip() if phone_m else None

    # 3. Bed cards
    pattern = re.compile(
        r'<p class="mb-0">\s*([^<\n\r]+?)\s*<br>\s*<small>Update\s+([\d\-: ]+?)</small>\s*</p>.*?'
        r'Tempat Tidur</b></div>\s*<div style="font-size:20px">(\d+)</div>.*?'
        r'Kosong</b></div>\s*<div style="font-size:20px">(\d+)</div>',
        re.DOTALL
    )

    beds: List[SiranapBedItem] = []
    total_beds = 0
    total_avail = 0
    latest_update: Optional[datetime] = None

    for m in pattern.finditer(html_content):
        cat = m.group(1).strip()
        update_str = m.group(2).strip()
        tot = int(m.group(3))
        avail = int(m.group(4))
        occupied = max(0, tot - avail)

        # Parse date DD-MM-YYYY HH:mm:ss
        update_dt = None
        try:
            update_dt = datetime.strptime(update_str, "%d-%m-%Y %H:%M:%S").replace(tzinfo=timezone.utc)
            if latest_update is None or update_dt > latest_update:
                latest_update = update_dt
        except Exception:
            pass

        beds.append(SiranapBedItem(
            category_name=cat,
            total_beds=tot,
            available_beds=avail,
            occupied_beds=occupied,
            source_updated_at=update_dt,
            source_updated_text=f"Update {update_str}"
        ))
        total_beds += tot
        total_avail += avail

    occupied_beds = max(0, total_beds - total_avail)
    bor = round((occupied_beds / float(total_beds)) * 100.0, 1) if total_beds > 0 else 0.0

    return {
        "kode_rs": kode_rs,
        "hospital_name": hosp_name,
        "address": hosp_addr,
        "phone": phone,
        "total_beds": total_beds,
        "available_beds": total_avail,
        "occupied_beds": occupied_beds,
        "bor": bor,
        "latest_update": latest_update,
        "beds": beds
    }


class SiranapOfficialProvider(ISiranapProvider):
    """
    Mode B: Standby official SIRANAP connector.
    Equipped with circuit breaker, rate limiting, 15-minute server-side cache,
    and stale data threshold detection (>24 hours).
    Activated only when SIRANAP_ENABLED=True and SIRANAP_MODE='official'.
    """

    def __init__(self):
        self._circuit_state: str = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
        self._failure_count: int = 0
        self._failure_threshold: int = 3
        self._last_failure_time: float = 0.0
        self._cooldown_seconds: float = 60.0
        self._last_request_time: float = 0.0
        self._rate_limit_delay: float = settings.SIRANAP_RATE_LIMIT_DELAY_SECONDS
        self._timeout: float = settings.SIRANAP_TIMEOUT_SECONDS
        self._cache_ttl: int = settings.SIRANAP_CACHE_TTL_SECONDS
        self._stale_threshold_hours: int = settings.SIRANAP_STALE_THRESHOLD_HOURS

        # Cache key: kode_rs -> (cached_at_monotonic, SiranapFacilitySnapshot)
        self._cache: Dict[str, Tuple[float, SiranapFacilitySnapshot]] = {}
        # Fallback simulation provider for graceful degradation during upstream outages
        self._fallback_sim = SiranapSimulationProvider()

    def get_circuit_breaker_status(self) -> str:
        self._check_circuit_state()
        return self._circuit_state

    def get_mode(self) -> str:
        return "official"

    def is_enabled(self) -> bool:
        return True

    def _check_circuit_state(self):
        """Transitions circuit breaker from OPEN to HALF_OPEN after cooldown."""
        if self._circuit_state == "OPEN":
            if time.monotonic() - self._last_failure_time > self._cooldown_seconds:
                logger.info("SIRANAP Circuit Breaker entering HALF_OPEN state (cooldown elapsed).")
                self._circuit_state = "HALF_OPEN"

    def _record_success(self):
        self._failure_count = 0
        self._circuit_state = "CLOSED"

    def _record_failure(self, err: Exception):
        self._failure_count += 1
        self._last_failure_time = time.monotonic()
        logger.warning(f"SIRANAP upstream request failed ({self._failure_count}/{self._failure_threshold}): {err}")
        if self._failure_count >= self._failure_threshold:
            self._circuit_state = "OPEN"
            logger.error("SIRANAP Circuit Breaker tripped to OPEN state. Upstream requests paused for 60s.")

    async def _rate_limited_fetch(self, url: str) -> str:
        """Enforces rate limiting delay and executes HTTP GET in background thread."""
        now = time.monotonic()
        elapsed = now - self._last_request_time
        if elapsed < self._rate_limit_delay:
            await asyncio.sleep(self._rate_limit_delay - elapsed)

        self._last_request_time = time.monotonic()

        def _do_get():
            headers = {
                "User-Agent": "PETA-JKN-Client/1.0 (+https://petajkn.com)",
                "Accept": "text/html,application/xhtml+xml"
            }
            resp = requests.get(url, headers=headers, timeout=self._timeout)
            resp.raise_for_status()
            return resp.text

        return await asyncio.to_thread(_do_get)

    async def get_hospital_beds(
        self,
        hospital_identifier: str,
        hospital_meta: Optional[Any] = None
    ) -> Optional[SiranapFacilitySnapshot]:
        # 1. Resolve kode_rs (7 digits)
        kode_rs = hospital_identifier
        hosp_code = hospital_identifier
        if hospital_identifier in KUDUS_HOSPITAL_MAPPINGS:
            kode_rs = KUDUS_HOSPITAL_MAPPINGS[hospital_identifier]["kode_rs"]
        elif hospital_identifier in KODE_RS_TO_HOSPITAL_CODE:
            hosp_code = KODE_RS_TO_HOSPITAL_CODE[hospital_identifier]

        # 2. Check Cache
        cached_entry = self._cache.get(kode_rs)
        if cached_entry:
            cached_time, snapshot = cached_entry
            if (time.monotonic() - cached_time) < self._cache_ttl:
                return snapshot

        # 3. Check Circuit Breaker
        self._check_circuit_state()
        if self._circuit_state == "OPEN":
            logger.warning(f"Circuit Breaker is OPEN. Serving fallback data for {hospital_identifier}.")
            fallback = await self._fallback_sim.get_hospital_beds(hosp_code, hospital_meta=hospital_meta)
            if fallback:
                fallback.data_mode = DataMode.STALE
                fallback.freshness_status = "CIRCUIT_BREAKER_OPEN"
                fallback.disclaimer = "Sistem SIRANAP upstream sedang tidak merespons (Circuit Breaker Aktif). Menampilkan data cadangan terakhir."
            return fallback

        # 4. Fetch upstream detail page
        detail_url = f"{settings.SIRANAP_BASE_URL}tempat_tidur?kode_rs={kode_rs}"
        try:
            html = await self._rate_limited_fetch(detail_url)
            parsed = parse_siranap_detail_html(html, kode_rs)
            self._record_success()

            # Determine freshness
            now_utc = datetime.now(timezone.utc)
            latest_upd = parsed.get("latest_update")
            is_stale = False
            if latest_upd:
                age_hours = (now_utc - latest_upd).total_seconds() / 3600.0
                if age_hours > self._stale_threshold_hours:
                    is_stale = True

            freshness = "STALE" if is_stale else "FRESH"
            data_mode = DataMode.STALE if is_stale else DataMode.LIVE

            # Known mapping info
            mapping = KUDUS_HOSPITAL_MAPPINGS.get(hosp_code, {})
            hosp_name = parsed["hospital_name"] or mapping.get("hospital_name", f"Rumah Sakit ({kode_rs})")
            phone = parsed["phone"] or mapping.get("phone")
            address = parsed["address"] or mapping.get("address")
            hosp_class = mapping.get("hospital_class", "B")

            snapshot = SiranapFacilitySnapshot(
                facility_id=f"KEMKES-{kode_rs}",
                hospital_code=hosp_code,
                kode_rs=kode_rs,
                hospital_name=hosp_name,
                hospital_class=hosp_class,
                address=address,
                phone=phone,
                data_mode=data_mode,
                source_system="KEMKES_SIRANAP_RESMI",
                is_simulation=False,
                fetched_at=now_utc,
                source_updated_at=latest_upd,
                freshness_status=freshness,
                total_beds=parsed["total_beds"],
                available_beds=parsed["available_beds"],
                occupied_beds=parsed["occupied_beds"],
                bor=parsed["bor"],
                beds=parsed["beds"],
                confirmation_advisory="Data terbaru yang dilaporkan SIRANAP Kemkes. Ketersediaan tempat tidur tetap wajib dikonfirmasi langsung ke rumah sakit sebelum pengiriman pasien rujukan.",
                external_url=detail_url,
                disclaimer="Data bersumber langsung dari SIRANAP Kemenkes RI. Bukan garansi reservasi kamar otomatis."
            )

            # Store in cache
            self._cache[kode_rs] = (time.monotonic(), snapshot)
            return snapshot

        except Exception as e:
            self._record_failure(e)
            # Return cached if exists even if expired
            if cached_entry:
                _, expired_snapshot = cached_entry
                expired_snapshot.freshness_status = "STALE_CACHE_FALLBACK"
                return expired_snapshot
            # Return simulation fallback
            fallback = await self._fallback_sim.get_hospital_beds(hosp_code)
            if fallback:
                fallback.data_mode = DataMode.UNAVAILABLE
                fallback.freshness_status = "UPSTREAM_UNAVAILABLE"
                fallback.disclaimer = f"Gagal menghubungi SIRANAP Kemenkes ({type(e).__name__}). Menampilkan estimasi darurat."
            return fallback

    async def list_hospitals(self, regency_code: Optional[str] = "3319") -> List[SiranapFacilitySnapshot]:
        """Lists all mapped hospitals in the target regency."""
        results: List[SiranapFacilitySnapshot] = []
        for hosp_code in KUDUS_HOSPITAL_MAPPINGS.keys():
            snap = await self.get_hospital_beds(hosp_code)
            if snap:
                results.append(snap)
        return results


# Global provider singleton
_siranap_provider_instance: Optional[ISiranapProvider] = None


def get_siranap_provider() -> ISiranapProvider:
    """
    Factory function returning the active ISiranapProvider based on application settings.
    - Default: SiranapSimulationProvider (safe for testing & prototypes)
    - Official: SiranapOfficialProvider (only when explicitly enabled via environment)
    """
    global _siranap_provider_instance
    if _siranap_provider_instance is None:
        if settings.SIRANAP_ENABLED and settings.SIRANAP_MODE.lower() == "official":
            logger.info("Instantiating SIRANAP Official Provider (Mode B)")
            _siranap_provider_instance = SiranapOfficialProvider()
        else:
            logger.info("Instantiating SIRANAP Simulation Provider (Mode A - Default)")
            _siranap_provider_instance = SiranapSimulationProvider()
    return _siranap_provider_instance


def set_siranap_provider(provider: Optional[ISiranapProvider]):
    """Explicitly override the active provider (used in automated unit tests)."""
    global _siranap_provider_instance
    _siranap_provider_instance = provider
