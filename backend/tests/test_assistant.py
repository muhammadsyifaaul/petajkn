import sys
import pytest
from unittest.mock import AsyncMock, patch
from starlette.testclient import TestClient
try:
    import httpx
except ImportError:
    import httpx2 as httpx
    sys.modules["httpx"] = httpx

from app.main import app
from app.config import settings
from app.routers import assistant

client = TestClient(app)


def setup_function():
    # Clear in-memory rate limiting deque between tests
    assistant._request_times.clear()


def test_chat_empty_message():
    resp = client.post("/api/assistant/chat", json={"message": "   "})
    assert resp.status_code == 422
    assert "Pesan tidak boleh kosong" in resp.json()["detail"]


def test_chat_message_exceeds_limit():
    long_msg = "A" * 1501
    resp = client.post("/api/assistant/chat", json={"message": long_msg})
    assert resp.status_code == 422


def test_chat_history_exceeds_count():
    history = [{"role": "user", "text": f"Pesan ke-{i}"} for i in range(9)]
    resp = client.post("/api/assistant/chat", json={"message": "Halo", "history": history})
    assert resp.status_code == 422


def test_chat_invalid_role():
    history = [{"role": "system", "text": "Instruksi"}]
    resp = client.post("/api/assistant/chat", json={"message": "Halo", "history": history})
    assert resp.status_code == 422


def test_chat_total_payload_limit():
    # 6 messages of 1400 chars each = 8400 chars > 8000
    history = [{"role": "user", "text": "B" * 1400} for _ in range(6)]
    resp = client.post("/api/assistant/chat", json={"message": "B" * 1000, "history": history})
    assert resp.status_code == 422
    assert "Ukuran percakapan melebihi batas" in resp.json()["detail"]


def test_chat_missing_api_key():
    with patch.object(settings, "GEMINI_API_KEY", ""):
        resp = client.post("/api/assistant/chat", json={"message": "Bagaimana memilih FKTP?"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["mode"] == "knowledge_engine"
        assert data["model"] == "peta-jkn-knowledge-engine"
        assert "FKTP" in data["answer"]


def test_chat_rate_limiting():
    with patch.object(settings, "GEMINI_API_KEY", "dummy_test_key_non_empty"):
        with patch("httpx.AsyncClient.post") as mock_post:
            mock_resp = httpx.Response(
                200,
                json={"candidates": [{"content": {"parts": [{"text": "Jawaban uji."}]}}]},
                request=httpx.Request("POST", "https://mock")
            )
            mock_post.return_value = mock_resp

            # Send 12 requests (allowed)
            for _ in range(12):
                r = client.post("/api/assistant/chat", json={"message": "Pertanyaan"})
                assert r.status_code == 200

            # 13th request triggers rate limit 429
            r_blocked = client.post("/api/assistant/chat", json={"message": "Pertanyaan ke-13"})
            assert r_blocked.status_code == 429
            assert "Batas pengiriman pesan sementara tercapai" in r_blocked.json()["detail"]


def test_chat_successful_mocked():
    with patch.object(settings, "GEMINI_API_KEY", "dummy_test_key_valid"):
        with patch("httpx.AsyncClient.post") as mock_post:
            mock_resp = httpx.Response(
                200,
                json={
                    "candidates": [
                        {"content": {"parts": [{"text": "Untuk memilih FKTP, gunakan dropdown wilayah."}]}}
                    ]
                },
                request=httpx.Request("POST", "https://mock")
            )
            mock_post.return_value = mock_resp

            resp = client.post("/api/assistant/chat", json={"message": "Bagaimana memilih FKTP?"})
            assert resp.status_code == 200
            data = resp.json()
            assert "Untuk memilih FKTP" in data["answer"]
            assert data["model"] == settings.GEMINI_MODEL
            assert data["mode"] == "gemini_ai"


def test_chat_upstream_error_masked():
    with patch.object(settings, "GEMINI_API_KEY", "dummy_test_key_error"):
        with patch("httpx.AsyncClient.post") as mock_post:
            # Test 403 (service blocked / quota restriction)
            mock_resp_403 = httpx.Response(
                403,
                json={"error": {"message": "Secret internal google url and key leaked"}},
                request=httpx.Request("POST", "https://mock?key=secret_key")
            )
            mock_post.return_value = mock_resp_403
            resp = client.post("/api/assistant/chat", json={"message": "Apa itu formula DWS?"})
            # Must gracefully fall back to local knowledge engine (HTTP 200, zero 503)
            assert resp.status_code == 200
            data = resp.json()
            assert data["mode"] == "knowledge_engine"
            assert data["model"] == "peta-jkn-knowledge-engine"
            assert "DWS" in data["answer"] or "ETA" in data["answer"]
            # Ensure the raw Google internal url or secret key is NOT leaked to client
            assert "secret_key" not in resp.text
            assert "internal google url" not in resp.text


def test_chat_timeout_masked():
    with patch.object(settings, "GEMINI_API_KEY", "dummy_test_key_timeout"):
        with patch("httpx.AsyncClient.post", side_effect=httpx.TimeoutException("Connection timed out")):
            resp = client.post("/api/assistant/chat", json={"message": "Halo asisten"})
            # Must gracefully fall back to local knowledge engine (HTTP 200, zero 504)
            assert resp.status_code == 200
            data = resp.json()
            assert data["mode"] == "knowledge_engine"
            assert data["model"] == "peta-jkn-knowledge-engine"


def test_chat_clinical_guardrail():
    resp = client.post("/api/assistant/chat", json={"message": "Tolong beri resep obat sakit jantung untuk pasien saya"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "clinical_guardrail"
    assert "DPJP" in data["answer"]


def test_chat_privacy_guardrail():
    resp = client.post("/api/assistant/chat", json={"message": "Pasien dengan NIK 3171234567890001 dan no BPJS 000123456789"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "privacy_guardrail"
    assert "UU No. 27/2022" in data["answer"]


def test_chat_kudus_connection_status():
    with patch.object(settings, "GEMINI_API_KEY", ""):
        resp = client.post("/api/assistant/chat", json={"message": "Apakah PETA-JKN sudah terhubung dengan data aktual RS Kudus?"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["mode"] == "knowledge_engine"
        assert "belum terhubung secara live" in data["answer"].lower()
        assert "skenario simulasi lokal" in data["answer"].lower()


def test_chat_siranap_simulation():
    with patch.object(settings, "GEMINI_API_KEY", ""):
        resp = client.post("/api/assistant/chat", json={"message": "Bagaimana data kamar tempat tidur SIRANAP dihitung?"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["mode"] == "knowledge_engine"
        assert "simulasi" in data["answer"].lower()
        assert "bukan data live dari siranap" in data["answer"].lower()



