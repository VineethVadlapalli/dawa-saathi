"""Prescription logic: which doses are due, localised descriptions, and template answers.

Everything the patient hears about their medicines is assembled here from
prescription.json + i18n templates. No free-text generation.
"""
import json
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from . import i18n

DATA_FILE = Path(__file__).parent / "data" / "prescription.json"
SLOT_WINDOW_MIN = 120  # a time within 2h of a dose slot counts as that slot


_current: dict | None = None  # pharmacist-confirmed prescription (None = sample data)


@lru_cache(maxsize=1)
def sample() -> dict:
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def load() -> dict:
    return _current or sample()


def set_medicines(meds: list[dict] | None) -> None:
    """Replace the active medicine list (pharmacist confirm), or None to go back to the sample."""
    global _current
    _current = None if meds is None else {**sample(), "medicines": meds,
                                          "confirmed_by": "Pharmacist (confirmed in app)"}


def medicines() -> list[dict]:
    return load()["medicines"]


def med_by_id(mid: str | None) -> dict | None:
    return next((m for m in medicines() if m["id"] == mid), None)


def patient_name(lang: str) -> str:
    names = load()["patient"]["name"]
    return names.get(i18n.norm_lang(lang), names["en"])


# ---------- courses & slots ----------

def course_window(med: dict, first_run: date) -> tuple[date, date] | None:
    days = med.get("duration_days")
    if not days:
        return None
    start = first_run + timedelta(days=med.get("course_start_offset_days", 0))
    return start, start + timedelta(days=days - 1)


def is_active(med: dict, day: date, first_run: date) -> bool:
    window = course_window(med, first_run)
    return window is None or window[0] <= day <= window[1]


def days_left(med: dict, day: date, first_run: date) -> int | None:
    window = course_window(med, first_run)
    if window is None:
        return None
    return max(0, (window[1] - day).days + 1)


def all_slots() -> list[str]:
    return sorted({t for m in medicines() for t in m["times"]})


def _minutes(hhmm: str) -> int:
    h, m = hhmm.strip().split(":")[:2]
    return int(h) * 60 + int(m)


def slot_for(time_str: str | None) -> str | None:
    """Map a clock time to the nearest dose slot (within 2 hours), else None."""
    if not time_str:
        return None
    try:
        now = _minutes(time_str)
    except (ValueError, IndexError):
        return None
    best = min(all_slots(), key=lambda s: abs(_minutes(s) - now))
    return best if abs(_minutes(best) - now) <= SLOT_WINDOW_MIN else None


def doses_at(slot: str, day: date, first_run: date) -> list[dict]:
    return [m for m in medicines() if slot in m["times"] and is_active(m, day, first_run)]


def expected_doses(day: date, first_run: date) -> list[tuple[str, str]]:
    """(slot, medicine_id) pairs scheduled on a day."""
    return [(s, m["id"]) for m in medicines() if is_active(m, day, first_run) for s in m["times"]]


def group_food(meds: list[dict]) -> str | None:
    """One food instruction for a group of meds, or None if they conflict."""
    rels = {m["food"] for m in meds}
    if rels == {"any"}:
        return "any"
    for rel in ("after", "before"):
        if rels <= {rel, "any"}:
            return rel
    return None


# ---------- localised views ----------

def _labels(meds: list[dict], lang: str, field: str = "label", conj: str = "and") -> str:
    return i18n.join([m[field][lang] for m in meds], lang, conj)


def _with_food(meds: list[dict], lang: str) -> str:
    """For mixed food rules: 'the X after food and the Y before food'."""
    return i18n.join([f"{m['label'][lang]} {i18n.food(m['food'], lang)}" for m in meds], lang)


def med_intro(med: dict, lang: str, day: date, first_run: date) -> str:
    lang = i18n.norm_lang(lang)
    times = i18n.join([i18n.time_phrase(t, lang) for t in med["times"]], lang, article=False)
    left = days_left(med, day, first_run)
    duration = (i18n.t("duration_ongoing", lang) if left is None
                else i18n.t("duration_course", lang, days=med["duration_days"], left=left))
    return i18n.t("med_intro", lang, look=med["look"][lang], name=med["name"], strength=med["strength"],
                  purpose=med["purpose"][lang], times=times, food=i18n.food(med["food"], lang),
                  duration=duration)


def med_view(med: dict, lang: str, day: date, first_run: date) -> dict:
    lang = i18n.norm_lang(lang)
    return {
        "id": med["id"],
        "name": med["name"],
        "strength": med["strength"],
        "form": med["form"],
        "pill": med["pill"],
        "look": med["look"][lang],
        "label": med["label"][lang],
        "purpose": med["purpose"][lang],
        "times": med["times"],
        "time_labels": [i18n.time_phrase(t, lang, "is") for t in med["times"]],
        "food": med["food"],
        "food_text": i18n.food(med["food"], lang),
        "duration_days": med.get("duration_days"),
        "days_left": days_left(med, day, first_run),
        "active": is_active(med, day, first_run),
        "intro": med_intro(med, lang, day, first_run),
    }


def reminder(slot: str, lang: str, day: date, first_run: date) -> dict:
    lang = i18n.norm_lang(lang)
    meds = doses_at(slot, day, first_run)
    time_is = i18n.time_phrase(slot, lang, "is")
    if not meds:
        return {"slot": slot, "doses": [], "food": None,
                "text": i18n.t("ans_none_at_time", lang, time=i18n.time_phrase(slot, lang))}
    rel = group_food(meds)
    if rel is None:
        text = i18n.t("reminder_mixed", lang, time=time_is, meds=_with_food(meds, lang))
    else:
        key = "reminder_one" if len(meds) == 1 else "reminder_many"
        text = i18n.t(key, lang, time=time_is, meds=_labels(meds, lang), food=i18n.food(rel, lang))
    return {"slot": slot, "doses": [med_view(m, lang, day, first_run) for m in meds],
            "food": rel, "text": text}


# ---------- answers to questions ----------

def clarify(candidates: list[dict], lang: str) -> dict:
    options = _labels(candidates, lang, field="look", conj="or")
    return {"text": i18n.t("clarify", lang, options=options), "clarify": [m["id"] for m in candidates]}


def answer_at_slot(slot: str, lang: str, day: date, first_run: date) -> str:
    meds = doses_at(slot, day, first_run)
    when = i18n.time_phrase(slot, lang)
    if not meds:
        return i18n.t("ans_none_at_time", lang, time=when)
    rel = group_food(meds)
    if rel is None:
        return i18n.t("ans_which_at_time_mixed", lang, time=when, meds=_with_food(meds, lang))
    return i18n.t("ans_which_at_time", lang, time=when, meds=_labels(meds, lang), food=i18n.food(rel, lang))


def food_answer(meds: list[dict], rel: str, lang: str) -> str:
    if rel == "any":
        return i18n.t("ans_food_any", lang, meds=_labels(meds, lang))
    return i18n.t("ans_food", lang, meds=_labels(meds, lang), food=i18n.food(rel, lang))


def answer(intent: str, lang: str, day: date, first_run: date, medicine_id: str | None = None,
           candidates: list[str] | None = None, slot: str | None = None) -> dict:
    """Template answer for an intent. Returns {text, clarify?: [ids]}."""
    lang = i18n.norm_lang(lang)
    med = med_by_id(medicine_id)
    active = [m for m in medicines() if is_active(m, day, first_run)]
    cands = [m for m in (med_by_id(c) for c in (candidates or [])) if m] or active

    if intent == "out_of_scope":
        return {"text": i18n.t("out_of_scope", lang)}
    if intent == "missed_dose_question":
        return {"text": i18n.t("ans_missed_dose", lang)}

    if intent == "which_tablet_at_time":
        if slot:
            return {"text": answer_at_slot(slot, lang, day, first_run)}
        return {"text": " ".join(answer_at_slot(s, lang, day, first_run) for s in all_slots())}

    if intent == "before_or_after_food":
        if med:
            return {"text": food_answer([med], med["food"], lang)}
        if slot:
            meds = doses_at(slot, day, first_run)
            rel = group_food(meds) if meds else None
            if rel:
                return {"text": food_answer(meds, rel, lang)}
            if meds:
                return {"text": i18n.t("ans_which_at_time_mixed", lang, time=i18n.time_phrase(slot, lang),
                                       meds=_with_food(meds, lang))}
        return clarify(cands, lang)

    if intent == "what_is_this_for":
        if not med:
            return clarify(cands, lang)
        return {"text": i18n.t("ans_purpose", lang, med=med["look"][lang], purpose=med["purpose"][lang])}

    if intent == "how_many_days":
        if not med:
            return clarify(cands, lang)
        left = days_left(med, day, first_run)
        if left is None:
            return {"text": i18n.t("ans_days_ongoing", lang, med=med["label"][lang])}
        key = "ans_days_course" if left > 0 else "ans_days_done"
        return {"text": i18n.t(key, lang, med=med["label"][lang], days=med["duration_days"], left=left)}

    return {"text": i18n.t("unclear", lang)}
