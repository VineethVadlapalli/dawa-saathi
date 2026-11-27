"""Pre-record every fixed sentence the app speaks, in all languages, into backend/tts_prebuilt/.

Render's free tier has no persistent disk, so without this every restart would re-spend credits.
Run (needs SARVAM_API_KEY):
  docker compose run --rm -v "$PWD/backend/tts_prebuilt:/out" -e TTS_CACHE_DIR=/out -e DB_PATH=/tmp/p.db \
      app python -m backend.prebuild_tts [--dry-run]
"""
import sys
import time

from . import i18n, intents, schedule, sarvam_client as sarvam
from .store import Store, today


def texts_for(lang: str, store: Store) -> list[str]:
    day, first = today(), store.first_run
    out: list[str] = []
    strings = i18n.strings(lang)
    for key, tpl in strings["phrases"].items():
        if key == "welcome":
            out.append(tpl.format(patient=schedule.patient_name(lang)))
        elif "{" not in tpl:
            out.append(tpl)
    meds = [m for m in schedule.medicines() if schedule.is_active(m, day, first)]
    out += [schedule.med_intro(m, lang, day, first) for m in meds]
    out += [i18n.t("listen_intro", lang, n=len(meds)), i18n.t("listen_done", lang)]
    hint = i18n.t("phone_keys_yesno", lang)
    for slot in schedule.all_slots():
        r = schedule.reminder(slot, lang, day, first)
        out.append(r["text"])
        rel = r["food"] or "after"
        out.append(i18n.t("logged_missed", lang, food=i18n.food(rel, lang)))
        out.append(schedule.answer_at_slot(slot, lang, day, first))
        if slot == "20:00":  # basic-phone call prompts
            out += [f"{r['text']} {hint}", f"{i18n.t('confirm_taken', lang)} {hint}", f"{i18n.t('confirm_missed', lang)} {hint}"]
    for m in meds:
        for intent in ("before_or_after_food", "what_is_this_for", "how_many_days"):
            out.append(schedule.answer(intent, lang, day, first, medicine_id=m["id"])["text"])
    for cands in (["amlodipine", "metformin"], None):
        out.append(schedule.answer("what_is_this_for", lang, day, first, candidates=cands)["text"])
    for ex in i18n.EXAMPLES[lang]:  # the tappable example questions
        u = intents.keyword_understand(ex, "question")
        out.append(schedule.answer(u["intent"], lang, day, first, u["medicine_id"], u["candidates"], u["slot"])["text"])
    if lang == "en":
        out.append("Sorry, please say it again, or tap. · మళ్ళీ చెప్పండి. · फिर से बोलिए.")
    seen, uniq = set(), []
    for t in out:
        if t and t not in seen:
            seen.add(t)
            uniq.append(t)
    return uniq


def main(dry: bool) -> None:
    store = Store()  # fresh DB -> same seeded state as a fresh deploy
    jobs = [(lang, t) for lang in i18n.LANGS for t in texts_for(lang, store)]
    chars = sum(len(t) for _, t in jobs)
    print(f"{len(jobs)} phrases, {chars} characters (~Rs {chars * 2 / 1000:.0f} at Rs 2 per 1,000 chars)")
    if dry:
        return
    new = 0
    for i, (lang, text) in enumerate(jobs, 1):
        if sarvam.is_cached(text, lang):
            continue
        sarvam.tts(text, lang)
        new += 1
        print(f"[{i}/{len(jobs)}] {lang} {text[:50]}")
        time.sleep(1.1)  # stay under Sarvam's 60 requests/min
    print(f"done: {new} new recordings")


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
