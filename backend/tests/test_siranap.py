import pytest
from starlette.testclient import TestClient
from app.main import app
from app.adapters.siranap import (
    SiranapSimulationProvider, SiranapOfficialProvider,
    parse_siranap_detail_html, get_siranap_provider,
    set_siranap_provider, KUDUS_HOSPITAL_MAPPINGS
)
from app.schemas.domain import RecommendationRequest, DataMode
from app.services.recommendation import generate_hospital_recommendations

SAMPLE_SIRANAP_HTML = """
<!DOCTYPE html>
<html>
<body>
<div class="row">
    <div class="col-11 col-md-11 ">
        <p class="mb-0" style="font-size: 22px;font-weight: bold;">
            RS Umum Mardi Rahayu
            <br/>
            <small>Jl. AKBP R. Agil Kusumadya 110 Kudus</small>
        </p>
        <p class="mb-0" style="font-size: 15px; color:#a2a2a2">
            <i class="fa fa-phone" style="font-size: 18px;color:#000000">&nbsp; 0291-438234</i>
        </p>
    </div>
</div>
<div class="card">
    <p class="mb-0">
        Kelas I
        <br>
        <small>Update 10-10-2026 19:48:48</small>
    </p>
    <div><b>Tempat Tidur</b></div>
    <div style="font-size:20px">50</div>
    <div><b>Kosong</b></div>
    <div style="font-size:20px">12</div>
</div>
<div class="card">
    <p class="mb-0">
        ICU
        <br>
        <small>Update 10-10-2026 19:45:00</small>
    </p>
    <div><b>Tempat Tidur</b></div>
    <div style="font-size:20px">15</div>
    <div><b>Kosong</b></div>
    <div style="font-size:20px">2</div>
</div>
</body>
</html>
"""


@pytest.fixture(autouse=True)
def reset_provider():
    # Ensure provider is reset to default simulation provider before/after each test
    set_siranap_provider(SiranapSimulationProvider())
    yield
    set_siranap_provider(None)


@pytest.mark.anyio
async def test_siranap_simulation_provider():
    provider = SiranapSimulationProvider()
    assert provider.get_mode() == "simulation"
    assert provider.is_enabled() is False

    # List hospitals
    hospitals = await provider.list_hospitals()
    assert len(hospitals) == 4
    codes = [h.hospital_code for h in hospitals]
    assert "RS-KDS-01" in codes
    assert "RS-KDS-02" in codes

    # Detail by PETA-JKN code
    rsud = await provider.get_hospital_beds("RS-KDS-01")
    assert rsud is not None
    assert rsud.hospital_name.startswith("RSUD dr. Loekmono")
    assert rsud.kode_rs == "3319011"
    assert rsud.total_beds == 350
    assert rsud.available_beds == 35
    assert rsud.bor == 90.0
    assert rsud.data_mode == DataMode.SIMULATION
    assert rsud.is_simulation is True
    assert len(rsud.beds) >= 5

    # Detail by official 7-digit kode_rs
    aisyiyah = await provider.get_hospital_beds("3319022")
    assert aisyiyah is not None
    assert aisyiyah.hospital_code == "RS-KDS-02"
    assert aisyiyah.bor == 45.0
    assert aisyiyah.available_beds == 88

    # Unmapped code
    unknown = await provider.get_hospital_beds("RS-UNKNOWN-99")
    assert unknown is None


def test_parse_siranap_detail_html():
    parsed = parse_siranap_detail_html(SAMPLE_SIRANAP_HTML, "3319032")
    assert parsed["kode_rs"] == "3319032"
    assert parsed["hospital_name"] == "RS Umum Mardi Rahayu"
    assert "Agil Kusumadya" in parsed["address"]
    assert "438234" in parsed["phone"]
    assert parsed["total_beds"] == 65
    assert parsed["available_beds"] == 14
    assert parsed["occupied_beds"] == 51
    assert parsed["bor"] == round((51 / 65.0) * 100.0, 1)
    assert len(parsed["beds"]) == 2
    assert parsed["beds"][0].category_name == "Kelas I"
    assert parsed["beds"][0].available_beds == 12
    assert parsed["beds"][1].category_name == "ICU"
    assert parsed["beds"][1].available_beds == 2


@pytest.mark.anyio
async def test_siranap_official_provider_circuit_breaker():
    provider = SiranapOfficialProvider()
    assert provider.get_mode() == "official"
    assert provider.is_enabled() is True
    assert provider.get_circuit_breaker_status() == "CLOSED"

    # Seed cache to test cache hit
    mock_html = SAMPLE_SIRANAP_HTML
    parsed = parse_siranap_detail_html(mock_html, "3319032")
    
    # Simulate repeated failure to test circuit breaker trip
    provider._record_failure(Exception("Connection timeout"))
    assert provider._failure_count == 1
    assert provider.get_circuit_breaker_status() == "CLOSED"

    provider._record_failure(Exception("Connection timeout 2"))
    assert provider._failure_count == 2
    assert provider.get_circuit_breaker_status() == "CLOSED"

    provider._record_failure(Exception("Connection timeout 3"))
    assert provider._failure_count == 3
    assert provider.get_circuit_breaker_status() == "OPEN"

    # In OPEN state, get_hospital_beds should safely return fallback data without throwing
    fallback = await provider.get_hospital_beds("RS-KDS-03")
    assert fallback is not None
    assert fallback.hospital_code == "RS-KDS-03"
    assert fallback.freshness_status == "CIRCUIT_BREAKER_OPEN"


def test_siranap_api_endpoints():
    with TestClient(app) as client:
        # 1. GET /api/siranap/status
        res = client.get("/api/siranap/status")
        assert res.status_code == 200
        status_data = res.json()
        assert status_data["mode"] == "simulation"
        assert status_data["enabled"] is False
        assert status_data["total_hospitals_mapped"] == 4
        assert "Kemenkes" in status_data["disclaimer"]

        # 2. GET /api/siranap/hospitals
        res = client.get("/api/siranap/hospitals")
        assert res.status_code == 200
        hospitals = res.json()
        assert len(hospitals) == 4
        assert any(h["hospital_code"] == "RS-KDS-01" for h in hospitals)

        # 3. GET /api/siranap/hospitals/{hospital_identifier}
        res = client.get("/api/siranap/hospitals/RS-KDS-01")
        assert res.status_code == 200
        rsud = res.json()
        assert rsud["kode_rs"] == "3319011"
        assert rsud["bor"] == 90.0
        assert len(rsud["beds"]) >= 5

        # Lookup by 7-digit code
        res = client.get("/api/siranap/hospitals/3319022")
        assert res.status_code == 200
        aisyiyah = res.json()
        assert aisyiyah["hospital_code"] == "RS-KDS-02"

        # 4. Unknown hospital returns 404
        res = client.get("/api/siranap/hospitals/RS-UNKNOWN-X")
        assert res.status_code == 404


def test_siranap_recommendation_enrichment():
    with TestClient(app) as client:
        # When generating recommendations for RAWAT_INAP, verify siranap_summary is populated
        payload = {
            "fktp_code": "FKTP-KDS-01",
            "service_code": "POLI_JANTUNG",
            "referral_type": "RAWAT_INAP",
            "urgency_level": "REGULER"
        }
        res = client.post("/api/faskes/recommendations", json=payload)
        assert res.status_code == 200
        recs = res.json()
        assert len(recs) > 0

        # RSUD or Aisyiyah should have siranap_summary attached
        kds_rec = next((r for r in recs if r["hospital"]["code"] in ["RS-KDS-01", "RS-KDS-02", "RS-KDS-03", "RS-KDS-04"]), None)
        assert kds_rec is not None
        assert kds_rec.get("siranap_summary") is not None
        assert "available_beds" in kds_rec["siranap_summary"]
        assert "beds" in kds_rec["siranap_summary"]
        assert kds_rec["hospital"].get("kode_rs") is not None

        # Check eligibility_notes contains SIRANAP note
        siranap_notes = [n for n in kds_rec["breakdown"]["eligibility_notes"] if "SIRANAP" in n]
        assert len(siranap_notes) > 0


def test_siranap_simulation_catalog():
    with TestClient(app) as client:
        res = client.get("/api/siranap/simulation-catalog?page=1&page_size=10")
        assert res.status_code == 200
        data = res.json()
        assert "items" in data
        assert "total" in data
        assert "available_provinces" in data
        assert len(data["items"]) <= 10
        for item in data["items"]:
            assert item["total_beds"] == item["occupied_beds"] + item["available_beds"]
            cat_sum = sum(b["total_beds"] for b in item["beds"])
            assert cat_sum == item["total_beds"]

        # Search with q
        res_q = client.get("/api/siranap/simulation-catalog?q=Kudus")
        assert res_q.status_code == 200
        data_q = res_q.json()
        assert len(data_q["items"]) > 0
        for item in data_q["items"]:
            haystack = (
                item["hospital_name"].lower() + " " +
                item["hospital_code"].lower() + " " +
                (item.get("regency_city") or "").lower()
            )
            assert "kudus" in haystack


def test_referral_reason_persistence():
    with TestClient(app) as client:
        payload = {
            "fktp_code": "FKTP-KDS-01",
            "patient_pseudonym": "Pasien-Simulasi-Reason-01",
            "hospital_code": "RS-KDS-02",
            "service_code": "POLI_JANTUNG",
            "clinical_notes": "Diagnosis klinis angina pektoris",
            "referral_reason": "Memerlukan pemeriksaan ekokardiografi dan evaluasi spesialis jantung lebih lanjut.",
            "is_safeguard_override": False
        }
        res = client.post("/api/referrals", json=payload)
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert data["referral_reason"] == payload["referral_reason"]

        ref_code = data["referral_code"]
        get_res = client.get(f"/api/referrals/{ref_code}")
        assert get_res.status_code == 200
        get_data = get_res.json()
        assert get_data.get("referral_reason") == payload["referral_reason"]


@pytest.mark.anyio
async def test_siranap_deterministic_generation_non_kudus():
    provider = SiranapSimulationProvider()
    meta = {
        "facility_id": "RSUD-MARGONO-01",
        "code": "3302015",
        "name": "RSUD Prof. Dr. Margono Soekarjo",
        "hospital_class": "B",
        "province": "Jawa Tengah",
        "regency_city": "Kabupaten Banyumas",
        "phone": "0281-632708"
    }

    snap1 = await provider.get_hospital_beds("3302015", hospital_meta=meta)
    assert snap1 is not None
    assert snap1.hospital_name == "RSUD Prof. Dr. Margono Soekarjo"
    assert snap1.province == "Jawa Tengah"
    assert snap1.data_mode == DataMode.SIMULATION
    assert snap1.source_system == "PETAJKN_SIRANAP_SIMULATION"
    assert snap1.source_updated_at is None
    assert snap1.is_simulation is True
    assert snap1.total_beds == snap1.occupied_beds + snap1.available_beds
    assert sum(b.total_beds for b in snap1.beds) == snap1.total_beds
    assert sum(b.occupied_beds for b in snap1.beds) == snap1.occupied_beds
    assert snap1.bor == round(snap1.occupied_beds / snap1.total_beds * 100, 1)

    # Second call without meta must return the cached deterministic snapshot
    snap2 = await provider.get_hospital_beds("3302015")
    assert snap2 is not None
    assert snap2.total_beds == snap1.total_beds
    assert snap2.available_beds == snap1.available_beds
    assert snap2.occupied_beds == snap1.occupied_beds
    assert snap2.bor == snap1.bor


def test_siranap_recommendation_enrichment_non_kudus():
    with TestClient(app) as client:
        payload = {
            "fktp_code": "SIM-ORIGIN-6471-01",
            "service_code": "POLI_PENYAKIT_DALAM",
            "referral_type": "RAWAT_INAP",
            "urgency_level": "REGULER"
        }
        res = client.post("/api/faskes/recommendations", json=payload)
        assert res.status_code == 200
        recs = res.json()
        assert len(recs) > 0

        for rec in recs:
            s_sum = rec.get("siranap_summary")
            assert s_sum is not None, f"Hospital {rec['hospital']['name']} missing siranap_summary"
            assert s_sum["source_system"] == "PETAJKN_SIRANAP_SIMULATION"
            assert s_sum["is_simulation"] is True
            assert s_sum["source_updated_at"] is None
            assert s_sum["total_beds"] == s_sum["occupied_beds"] + s_sum["available_beds"]
            assert s_sum["total_beds"] > 0
            assert s_sum["bor"] >= 0.0


