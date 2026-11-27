import pytest

from backend.intents import detect_language, keyword_understand as ku


@pytest.mark.parametrize("text,expected", [
    ("yes", "yes"), ("haan ji", "yes"), ("అవును", "yes"), ("avnu", "yes"), ("ಹೌದು", "yes"),
    ("ho gaya", "yes"), ("I have taken it", "yes"),
    ("no", "no"), ("not yet", "no"), ("ledu", "no"), ("నహీ", None), ("नहीं", "no"), ("illa", "no"),
    ("nahi ji", "no"), ("not taken", "no"),
    ("haan... nahi nahi, abhi nahi li", "no"),   # self-correction: last answer wins
    ("no wait, yes I took it", "yes"),
])
def test_yes_no(text, expected):
    r = ku(text, "yes_no")
    assert (r["intent"] if r["intent"] in ("yes", "no") else None) == expected


@pytest.mark.parametrize("text,intent,slot,med", [
    ("Which tablet at night?", "which_tablet_at_time", "20:00", None),
    ("Raat ko kaunsi goli?", "which_tablet_at_time", "20:00", None),
    ("Raatri yaava maatre?", "which_tablet_at_time", "20:00", None),
    ("రాత్రి ఏ మాత్ర?", "which_tablet_at_time", "20:00", None),
    ("Capsule before food?", "before_or_after_food", None, "amoxicillin"),
    ("क्या कैप्सूल खाने से पहले लेना है?", "before_or_after_food", None, "amoxicillin"),
    ("BP tablet enduku?", "what_is_this_for", None, "amlodipine"),
    ("sugar maatre eshtu dina?", "how_many_days", None, "metformin"),
    ("I forgot my morning tablet", "missed_dose_question", "08:00", None),
    ("How did I do this week?", "week_summary", None, None),
])
def test_questions(text, intent, slot, med):
    r = ku(text, "question")
    assert r["intent"] == intent
    if slot:
        assert r["slot"] == slot
    if med:
        assert r["medicine_id"] == med


@pytest.mark.parametrize("text", [
    "Can I stop the BP tablet?", "Does sugar tablet have side effects?", "can I take two tablets",
    "क्या मैं बीपी की गोली बंद कर सकती हूँ?", "షుగర్ మాత్ర ఆపేయొచ్చా?", "Can I take Dolo with this?",
])
def test_out_of_scope(text):
    assert ku(text, "question")["intent"] == "out_of_scope"


def test_white_tablet_is_ambiguous():
    r = ku("what is the white tablet for?", "question")
    assert r["intent"] == "what_is_this_for"
    assert r["medicine_id"] is None and set(r["candidates"]) == {"amlodipine", "metformin"}


def test_choose_medicine_by_shape_or_ordinal():
    cands = ["amlodipine", "metformin"]
    assert ku("the round one", "choose_medicine", cands)["medicine_id"] == "amlodipine"
    assert ku("పొడుగు ది", "choose_medicine", cands)["medicine_id"] == "metformin"
    assert ku("second", "choose_medicine", cands)["medicine_id"] == "metformin"


def test_navigation_and_empty():
    assert ku("next", "navigation")["intent"] == "next"
    assert ku("మళ్ళీ", "navigation")["intent"] == "repeat"
    assert ku("", "yes_no")["intent"] == "empty"
    assert ku("the weather is nice", "question")["intent"] == "unclear"


def test_language_detection():
    assert detect_language("Telugu") == "te"
    assert detect_language("हिंदी") == "hi"
    assert detect_language("ಕನ್ನಡ") == "kn"
