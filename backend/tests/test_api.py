"""API smoke tests with NO Sarvam key: the app must work and voice endpoints must say key_not_set."""
import os

os.environ["SARVAM_API_KEY"] = ""
os.environ.setdefault("DB_PATH", "/tmp/dawa_api_test.db")

from fastapi.testclient import TestClient  # noqa: E402

from backend.main import app, store  # noqa: E402

client = TestClient(app)


def setup_module():
    store.reset()


def test_health_and_config_without_key():
    assert client.get("/api/health").json()["sarvam"] is False
    cfg = client.get("/api/config").json()
    assert cfg["sarvam_enabled"] is False and cfg["sarvam_status"] == "key_not_set"
    assert {l["id"] for l in cfg["languages"]} == {"te", "hi", "en", "kn"}
    assert "key" not in str(cfg).lower().replace("key_not_set", "")


def test_voice_endpoints_say_key_not_set():
    r = client.post("/api/tts", json={"text": "hello", "lang": "en"})
    assert r.status_code == 503 and r.json()["error"] == "key_not_set"
    r = client.post("/api/stt", files={"audio": ("a.webm", b"x" * 2000, "audio/webm")}, data={"lang": "te"})
    assert r.status_code == 503 and r.json()["error"] == "key_not_set"


def test_main_screen_served():
    r = client.get("/")
    assert r.status_code == 200 and "Dawa Saathi" in r.text


def test_checkin_missed_creates_family_alert():
    now = client.get("/api/schedule/now?time=20:00&lang=en").json()
    ids = [d["id"] for d in now["doses"]]
    r = client.post("/api/dose-log?lang=en", json={"medicine_ids": ids, "status": "missed", "time": "20:00"}).json()
    assert any("twice in a row" in a["text"] for a in r["alerts"])
    fam = client.get("/api/family?lang=en").json()
    assert fam["alerts"] and any(d["status"] == "missed" for d in fam["doses"])


def test_understand_and_answer_keyword_fallback():
    u = client.post("/api/understand", json={"text": "Which tablet at night?", "lang": "en"}).json()
    assert u["intent"] == "which_tablet_at_time" and u["source"] == "keywords"
    a = client.post("/api/answer", json={"intent": u["intent"], "slot": u["slot"], "lang": "en"}).json()
    assert a["text"].startswith("At 8 PM, take the small white round BP tablet")
