import os

os.environ["SARVAM_API_KEY"] = ""
os.environ.setdefault("DB_PATH", "/tmp/dawa_pharmacy_test.db")

from fastapi.testclient import TestClient  # noqa: E402

from backend import intents, pharmacy  # noqa: E402
from backend.main import app, store  # noqa: E402

client = TestClient(app)
THYRONORM = {"name": "thyronorm", "strength": "50 mcg", "form": "tablet", "times": ["08:00"], "food": "before",
             "duration_days": None, "purpose_key": "thyroid", "colour": "pink", "shape": "round", "size": "small"}


def setup_function():
    store.reset()


def test_descriptions_come_from_word_lists_in_every_language():
    d = pharmacy.describe(pharmacy.normalise(THYRONORM))
    assert d["look"]["en"] == "small pink round tablet"
    assert d["label"]["en"] == "small pink round thyroid tablet"
    assert d["label"]["hi"] == "छोटी गुलाबी गोल थायरॉइड की गोली"
    assert d["look"]["te"] == "చిన్న గులాబీ రంగు గుండ్రని మాత్ర"
    cap = pharmacy.describe(pharmacy.normalise({**THYRONORM, "form": "capsule", "colour": "red_yellow"}))
    assert cap["look"]["en"] == "red-and-yellow capsule" and cap["label"]["hi"] == "लाल-पीला थायरॉइड का कैप्सूल"


def test_unsaid_fields_stay_empty_and_block_confirm():
    draft = pharmacy.normalise({"name": "Amlodipine", "strength": "5 mg", "times": ["20:00", "bogus"], "food": "maybe"})
    assert draft["times"] == ["20:00"] and draft["food"] is None
    assert set(pharmacy.missing(draft)) == {"form", "food", "colour", "shape", "size", "purpose_key"}
    r = client.post("/api/pharmacist/confirm", json={"draft": draft})
    assert r.status_code == 422 and "food" in r.json()["missing"]


def test_parse_without_key_says_key_not_set():
    r = client.post("/api/pharmacist/parse", json={"text": "Amlodipine 5 mg one at night after food"})
    assert r.status_code == 503 and r.json()["error"] == "key_not_set"


def test_confirm_updates_patient_side_and_reset_restores_sample():
    prev = client.post("/api/pharmacist/preview", json={"draft": THYRONORM, "lang": "te"}).json()
    assert "గులాబీ" in prev["look"] and "థైరాయిడ్" in prev["intro"]
    assert client.post("/api/pharmacist/confirm", json={"draft": THYRONORM}).json()["count"] == 4
    meds = client.get("/api/prescription?lang=en").json()["medicines"]
    assert "thyronorm" in [m["id"] for m in meds]
    morning = client.get("/api/schedule/now?time=08:00&lang=en").json()
    assert "small pink round thyroid tablet" in morning["text"]
    # voice questions now know the new medicine (by purpose and by name)
    assert intents.keyword_understand("thyroid tablet before food?", "question")["medicine_id"] == "thyronorm"
    assert intents.keyword_understand("Thyronorm enduku?", "question")["medicine_id"] == "thyronorm"
    a = client.post("/api/answer", json={"intent": "before_or_after_food", "medicine_id": "thyronorm", "lang": "en"}).json()
    assert a["text"] == "Take the small pink round thyroid tablet before food."
    # remove, then reset brings back the sample
    assert client.delete("/api/pharmacist/medicine/amoxicillin").json()["count"] == 3
    client.post("/api/demo/reset")
    ids = [m["id"] for m in client.get("/api/prescription?lang=en").json()["medicines"]]
    assert ids == ["amlodipine", "metformin", "amoxicillin"]
