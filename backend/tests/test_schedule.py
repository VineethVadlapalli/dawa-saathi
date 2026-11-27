from datetime import date, timedelta

from backend import schedule
from backend.store import Store

FIRST = date(2026, 11, 27)


def test_slot_mapping():
    assert schedule.slot_for("20:00") == "20:00"
    assert schedule.slot_for("19:10") == "20:00"
    assert schedule.slot_for("8:30") == "08:00"
    assert schedule.slot_for("11:30") is None  # nothing near 11:30
    assert schedule.slot_for("garbage") is None


def test_doses_at_8pm_and_course_window():
    ids = [m["id"] for m in schedule.doses_at("20:00", FIRST, FIRST)]
    assert ids == ["amlodipine", "metformin", "amoxicillin"]
    # amoxicillin course: started 3 days before first run, 5 days long -> over 2 days after first run
    later = FIRST + timedelta(days=2)
    assert "amoxicillin" not in [m["id"] for m in schedule.doses_at("20:00", later, FIRST)]
    assert [m["id"] for m in schedule.doses_at("14:00", FIRST, FIRST)] == ["amoxicillin"]


def test_reminder_sentence_english():
    r = schedule.reminder("20:00", "en", FIRST, FIRST)
    assert r["text"].startswith("It's 8 PM. Time for the small white round BP tablet, the white oval sugar tablet and the red")
    assert "white oval sugar tablet" in r["text"] and "after food" in r["text"]
    assert r["text"].endswith("Have you taken them?")


def test_reminder_telugu_uses_night():
    r = schedule.reminder("20:00", "te", FIRST, FIRST)
    assert "రాత్రి 8 గంటలు" in r["text"] and "బీపీ" in r["text"]


def test_answers_come_from_prescription():
    a = schedule.answer("before_or_after_food", "en", FIRST, FIRST, medicine_id="amoxicillin")
    assert a["text"] == "You can take the red-and-yellow infection capsule before or after food, either is fine."
    a = schedule.answer("how_many_days", "en", FIRST, FIRST, medicine_id="amoxicillin")
    assert "5 days" in a["text"] and "2 days left" in a["text"]
    a = schedule.answer("how_many_days", "hi", FIRST, FIRST, medicine_id="metformin")
    assert "रोज़" in a["text"]


def test_ambiguous_medicine_asks_instead_of_guessing():
    a = schedule.answer("what_is_this_for", "en", FIRST, FIRST, candidates=["amlodipine", "metformin"])
    assert a["clarify"] == ["amlodipine", "metformin"]
    assert "small white round tablet or the large white oval tablet" in a["text"]


def test_out_of_scope_gets_pharmacist_line():
    a = schedule.answer("out_of_scope", "te", FIRST, FIRST)
    assert "ఫార్మసిస్ట్" in a["text"]


def test_alert_after_two_misses_in_a_row(tmp_path):
    s = Store(tmp_path / "t.db")  # seeds: yesterday 8 PM amlodipine missed
    alerts = s.log_doses(s.first_run, "20:00", ["amlodipine", "metformin", "amoxicillin"], "missed")
    kinds = {(a["kind"], a.get("medicine_id")) for a in alerts}
    assert ("repeat_miss", "amlodipine") in kinds
    assert ("repeat_miss", "metformin") not in kinds
    assert any(k == "many_missed" for k, _ in kinds)
    # logging the same thing again does not duplicate alerts
    assert s.log_doses(s.first_run, "20:00", ["amlodipine"], "missed") == []


def test_week_has_seven_days(tmp_path):
    s = Store(tmp_path / "w.db")
    week = s.week()
    assert len(week) == 7 and week[-1]["is_today"]
    assert sum(d["status"] == "missed" for d in week) == 2
