import os
import tempfile
import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(tempfile.gettempdir(), 'archive09_test.db').replace(chr(92), '/')}"

from app.adapters.registry import list_capabilities, resolve_adapter
from app.database import init_db
from app.engine.ml_classifier import ml_classifier
from app.main import app
from app.security import SecurityValidationError, validate_external_url


@pytest.fixture(autouse=True)
def setup_db():
    init_db()
    ml_classifier.ensure_persisted()


def test_ssrf_blocks_private_and_loopback_urls():
    for bad in [
        "http://127.0.0.1/admin",
        "http://localhost:8000/secret",
        "http://169.254.169.254/latest/meta-data",
        "http://10.0.0.5/internal",
        "file:///etc/passwd",
    ]:
        with pytest.raises(SecurityValidationError):
            validate_external_url(bad)

    assert validate_external_url("https://www.reddit.com/user/spez").startswith("https://")


def test_all_eight_platform_adapters_registered():
    caps = list_capabilities()
    platforms = {c.platform for c in caps}
    assert platforms == {"instagram", "facebook", "x", "tiktok", "linkedin", "youtube", "reddit", "telegram"}

    assert resolve_adapter("https://www.reddit.com/user/spez").platform == "reddit"
    assert resolve_adapter("https://x.com/jack").platform == "x"
    assert resolve_adapter("https://www.instagram.com/nasa").platform == "instagram"
    assert resolve_adapter("https://www.youtube.com/@NASA").platform == "youtube"
    assert resolve_adapter("https://t.me/telegram").platform == "telegram"


def test_benchmark_genuine_and_suspicious_and_three_outcomes():
    client = TestClient(app)
    r_g = client.post("/api/analyze/benchmark", json={"scenario": "genuine"})
    assert r_g.status_code == 200
    id_g = r_g.json()["analysis_id"]
    res_g = client.get(f"/api/results/{id_g}").json()
    assert res_g["classification"] in ("GENUINE INDICATORS", "INCONCLUSIVE")
    assert 0.0 <= res_g["fraud_probability"] <= 1.0
    assert 0.0 <= res_g["model_confidence"] <= 1.0

    r_s = client.post("/api/analyze/benchmark", json={"scenario": "suspicious"})
    assert r_s.status_code == 200
    id_s = r_s.json()["analysis_id"]
    res_s = client.get(f"/api/results/{id_s}").json()
    assert res_s["classification"] == "SUSPICIOUS"
    assert res_s["fraud_probability"] > 0.5


def test_unconfigured_platform_reports_inconclusive_without_fabricating_data():
    client = TestClient(app)
    r = client.post("/api/analyze", json={"target": "https://www.instagram.com/example_user"})
    assert r.status_code == 200
    aid = r.json()["analysis_id"]
    job = client.get(f"/api/jobs/{aid}").json()
    assert job["platform"] == "instagram"

    res = client.get(f"/api/results/{aid}").json()
    assert res["classification"] == "INCONCLUSIVE"
    assert len(res["unavailable_fields"]) > 0


def test_dashboard_model_platforms_settings_audit_and_purge():
    client = TestClient(app)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/dashboard").status_code == 200
    assert len(client.get("/api/platforms").json()) == 8
    perf = client.get("/api/model/performance").json()
    assert perf["active_model"]["accuracy"] > 0.8
    assert client.get("/api/audit-logs").status_code == 200
    assert client.put("/api/settings", json={"retention_days": 60}).json()["retention_days"] == "60"
    assert client.delete("/api/history/purge").status_code == 200
