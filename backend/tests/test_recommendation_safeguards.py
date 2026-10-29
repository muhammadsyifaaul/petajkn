import pytest
from app.schemas.domain import (
    RecommendationRequest,
    FKTPBase,
    HospitalBase,
    PoliklinikService,
    GeoLocation,
    CoverageStatus,
    OriginType
)
from app.services.recommendation import generate_hospital_recommendations
from unittest.mock import patch, AsyncMock

@pytest.mark.anyio
async def test_balikpapan_origin_scenario_label_and_provenance():
    # Mock Balikpapan FKTP
    fktp = FKTPBase(
        code="FKTP-BPP-001",
        name="Puskesmas Klandasan Ilir",
        type="Puskesmas",
        address="Jl. Jenderal Sudirman No. 1, Balikpapan",
        city="Kota Balikpapan",
        province="Kalimantan Timur",
        regency_city="Kota Balikpapan",
        location=GeoLocation(coordinates=[116.8312, -1.2675]),
        coverage_status=CoverageStatus.RESERVATION_ENABLED,
        data_source="INTERNAL_FACILITY_REGISTRY",
        is_simulation=True,
        origin_type=OriginType.VERIFIED_FKTP
    )

    # Mock candidate hospital in Balikpapan
    hosp_bpp = HospitalBase(
        code="RS-BPP-001",
        name="RSUD Beriman Balikpapan",
        type="Kelas C",
        bpjs_contract_status="VERIFIED",
        address="Jl. Mayjend Sutoyo, Balikpapan",
        city="Kota Balikpapan",
        province="Kalimantan Timur",
        regency_city="Kota Balikpapan",
        location=GeoLocation(coordinates=[116.8500, -1.2500]),
        coverage_status=CoverageStatus.RESERVATION_ENABLED,
        data_source="RS_ONLINE_KEMENKES_PUBLIC_FEED",
        bor=65.0,
        services=[
            PoliklinikService(code="POLI_PENYAKIT_DALAM", name="Poli Penyakit Dalam", doctor_name="dr. Sp.PD", quota_total=30, quota_remaining=15)
        ]
    )

    # Mock candidate hospital across island (e.g. RSUP Dr Wahidin in Makassar)
    hosp_cross_island = HospitalBase(
        code="RS-MKS-001",
        name="RSUP Dr. Wahidin Sudirohusodo",
        type="Kelas A",
        bpjs_contract_status="VERIFIED",
        address="Jl. Perintis Kemerdekaan Km. 11, Makassar",
        city="Kota Makassar",
        province="Sulawesi Selatan",
        regency_city="Kota Makassar",
        location=GeoLocation(coordinates=[119.5000, -5.1333]),
        coverage_status=CoverageStatus.RESERVATION_ENABLED,
        data_source="RS_ONLINE_KEMENKES_PUBLIC_FEED",
        bor=73.5,
        services=[
            PoliklinikService(code="POLI_PENYAKIT_DALAM", name="Poli Penyakit Dalam", doctor_name="dr. Sp.PD Konsultan", quota_total=50, quota_remaining=20)
        ]
    )

    req = RecommendationRequest(
        fktp_code="FKTP-BPP-001",
        service_code="POLI_PENYAKIT_DALAM",
        referral_type="RAWAT_JALAN",
        province="Kalimantan Timur",
        regency_city="Kota Balikpapan"
    )

    mock_adapter = AsyncMock()
    mock_adapter.get_fktp_by_code.return_value = fktp
    mock_adapter.search_candidate_hospitals.return_value = [hosp_bpp, hosp_cross_island]

    mock_siranap = AsyncMock()
    mock_siranap.get_hospital_beds.return_value = None

    with patch("app.services.recommendation.get_directory_adapter", return_value=mock_adapter), \
         patch("app.services.recommendation.get_siranap_provider", return_value=mock_siranap):
        
        recs = await generate_hospital_recommendations(req)

        assert len(recs) == 2

        # 1. Check Balikpapan candidate
        rec_bpp = next(r for r in recs if r.hospital.code == "RS-BPP-001")
        assert "Kudus" not in rec_bpp.breakdown.scenario_scope_label
        assert "Balikpapan" in rec_bpp.breakdown.scenario_scope_label
        assert "RS Online Kemenkes" in rec_bpp.breakdown.profile_provenance
        assert "Simulasi PETA-JKN" in rec_bpp.breakdown.capacity_provenance
        assert "Balikpapan" in rec_bpp.breakdown.capacity_provenance

        # 2. Check Cross Island candidate (Makassar)
        rec_mks = next(r for r in recs if r.hospital.code == "RS-MKS-001")
        assert rec_mks.rank == 0
        assert rec_mks.breakdown.total_dws_score is None
        assert rec_mks.breakdown.is_locked_by_safeguard is True
        assert rec_mks.breakdown.safeguard_category == "RUTE_TIDAK_TERSEDIA"
        assert rec_mks.recommendation_label == "RUTE TIDAK TERSEDIA"
        # Even with BOR 73.5%, safeguard category MUST NOT be OVERCAPACITY_BOR
        assert rec_mks.breakdown.safeguard_category != "OVERCAPACITY_BOR"
        assert "lintas pulau" in rec_mks.breakdown.safeguard_reason.lower()


@pytest.mark.anyio
async def test_kudus_origin_scenario_label():
    fktp_kds = FKTPBase(
        code="FKTP-KDS-001",
        name="Puskesmas Bae",
        type="Puskesmas",
        address="Jl. Bae - Gebog, Kudus",
        city="Kabupaten Kudus",
        province="Jawa Tengah",
        regency_city="Kabupaten Kudus",
        location=GeoLocation(coordinates=[110.8500, -6.7800]),
        coverage_status=CoverageStatus.RESERVATION_ENABLED,
        data_source="INTERNAL_FACILITY_REGISTRY",
        is_simulation=True,
        origin_type=OriginType.VERIFIED_FKTP
    )

    hosp_kds = HospitalBase(
        code="RS-KDS-001",
        name="RSUD dr. Loekmono Hadi",
        type="Kelas B",
        bpjs_contract_status="VERIFIED",
        address="Jl. dr. Lukmonohadi No. 19, Kudus",
        city="Kabupaten Kudus",
        province="Jawa Tengah",
        regency_city="Kabupaten Kudus",
        location=GeoLocation(coordinates=[110.8400, -6.8100]),
        coverage_status=CoverageStatus.RESERVATION_ENABLED,
        data_source="RS_ONLINE_KEMENKES_PUBLIC_FEED",
        bor=90.0,
        services=[
            PoliklinikService(code="POLI_PENYAKIT_DALAM", name="Poli Penyakit Dalam", doctor_name="dr. Sp.PD", quota_total=30, quota_remaining=10)
        ]
    )

    req = RecommendationRequest(
        fktp_code="FKTP-KDS-001",
        service_code="POLI_PENYAKIT_DALAM",
        referral_type="RAWAT_JALAN",
        province="Jawa Tengah",
        regency_city="Kabupaten Kudus"
    )

    mock_adapter_kds = AsyncMock()
    mock_adapter_kds.get_fktp_by_code.return_value = fktp_kds
    mock_adapter_kds.search_candidate_hospitals.return_value = [hosp_kds]

    mock_siranap = AsyncMock()
    mock_siranap.get_hospital_beds.return_value = None

    with patch("app.services.recommendation.get_directory_adapter", return_value=mock_adapter_kds), \
         patch("app.services.recommendation.get_siranap_provider", return_value=mock_siranap):
        
        recs = await generate_hospital_recommendations(req)

        assert len(recs) == 1
        assert recs[0].breakdown.scenario_scope_label == "Konteks Simulasi: FKTP Kudus (Asal Rute)"
        assert "Sintetis prototipe Kudus" in recs[0].breakdown.capacity_provenance
        # Since BOR is 90%, it should trigger OVERCAPACITY_BOR
        assert recs[0].breakdown.is_locked_by_safeguard is True
        assert recs[0].breakdown.safeguard_category == "OVERCAPACITY_BOR"
        assert recs[0].recommendation_label == "TERKUNCI / BOR TINGGI"
