"""Question understanding: keyword fallback (always available) + optional Sarvam chat.

The output is only ever an intent label + medicine id. Answers are built by
schedule.answer() from the prescription, never by the language model.

Word lists mix native script and romanised forms because patients code-switch
("BP tablet", "sugar maatre", "after food"). Non-English lists: native speaker to verify.
"""
import json
import re
import unicodedata

INTENTS = [
    "yes", "no", "repeat", "next", "stop",
    "which_tablet_at_time", "before_or_after_food", "what_is_this_for",
    "how_many_days", "missed_dose_question", "week_summary", "out_of_scope",
]
QUESTION_INTENTS = ["which_tablet_at_time", "before_or_after_food", "what_is_this_for",
                    "how_many_days", "missed_dose_question", "week_summary", "out_of_scope", "repeat"]
ALLOWED = {
    "yes_no": ["yes", "no", "repeat"],
    "navigation": ["next", "repeat", "stop", "yes"],
    "question": QUESTION_INTENTS,
    "choose_medicine": [],
}
MIN_CONFIDENCE = 0.6

# ---------------------------------------------------------------- word lists
# Keys are languages only for readability; matching uses all of them, because
# people mix languages in one sentence.

YES_STRONG = {
    "en": ["yes", "yeah", "yep", "yup", "done", "taken", "took", "i have", "already"],
    # native speaker to verify
    "te": ["అవును", "అవునండి", "avunu", "avnu", "aunu", "వేసుకున్నా", "vesukunna", "vesukunnanu",
           "తీసుకున్నా", "tesukunna", "అయిపోయింది", "ayipoyindi"],
    # native speaker to verify
    "hi": ["हाँ", "हां", "haan", "han", "ho gaya", "हो गया", "ले ली", "ले लिया", "le li", "le liya",
           "kha li", "खा ली", "ली है"],
    # native speaker to verify
    "kn": ["ಹೌದು", "haudu", "houdu", "hoon", "ಹೂಂ", "ತಗೊಂಡೆ", "ತೆಗೆದುಕೊಂಡೆ", "tagonde", "aaytu", "ಆಯ್ತು"],
}
# Weak "yes" words count only when no "no" word is present ("nahi ji" is a no).
YES_WEAK = ["ok", "okay", "ji", "जी", "haa", "हा", "sare", "సరే", "హా", "ಸರಿ", "sari", "theek", "ठीक"]

NO = {
    "en": ["no", "nope", "nah", "not yet", "didn't", "did not", "haven't", "have not", "not taken", "forgot"],
    # native speaker to verify
    "te": ["లేదు", "ledu", "ledhu", "కాదు", "kaadu", "kadu", "వద్దు", "vaddu", "ఇంకా లేదు", "వేసుకోలేదు",
           "మర్చిపోయా", "marchipoya"],
    # native speaker to verify
    "hi": ["नहीं", "नही", "nahi", "nahin", "nai", "na", "ना", "अभी नहीं", "भूल", "bhool"],
    # native speaker to verify
    "kn": ["ಇಲ್ಲ", "illa", "ಮರೆತೆ", "marete", "ಬೇಡ", "beda"],
}
REPEAT = ["repeat", "again", "once more", "say again", "what did you say", "మళ్ళీ", "మళ్లీ", "malli",
          "ఇంకోసారి", "inkosari", "फिर से", "phir se", "दोबारा", "dobara", "ಮತ್ತೆ", "matte",
          "ಇನ್ನೊಮ್ಮೆ", "innomme"]
NEXT = ["next", "go on", "continue", "తర్వాత", "తరువాత", "tarvata", "taruvata", "ముందుకు", "agla",
        "अगला", "अगली", "aage", "आगे", "ಮುಂದೆ", "ಮುಂದಿನ", "munde"]
STOP = ["stop", "enough", "that's all", "చాలు", "chalu", "ఆపు", "bas", "बस", "रुको", "ಸಾಕು", "saaku"]

# Safety first: anything about changing, stopping, side effects or other drugs.
OUT_OF_SCOPE = [
    "side effect", "side-effect", "dizzy", "dizziness", "vomit", "rash", "allergy", "alcohol", "drink",
    "stop taking", "can i stop", "stop the", "skip", "double", "increase", "decrease", "reduce", "extra",
    "two tablets", "change", "paracetamol", "dolo", "crocin", "pregnan", "instead", "other medicine",
    "ఆపేయ", "ఆపొచ్చ", "ఆపవచ్చ", "మానేయ", "తగ్గించ", "పెంచ", "సైడ్ ఎఫెక్ట్", "కళ్ళు తిరుగ", "వాంతి", "రెండు మాత్రలు",
    "बंद कर", "छोड़", "छोड", "कम कर", "ज़्यादा", "ज्यादा", "साइड इफेक्ट", "चक्कर", "उल्टी", "शराब",
    "दो गोली", "band kar", "chhod",
    "ನಿಲ್ಲಿಸ", "ಕಡಿಮೆ ಮಾಡ", "ಜಾಸ್ತಿ", "ಸೈಡ್ ಎಫೆಕ್ಟ್", "ತಲೆ ಸುತ್ತು", "ವಾಂತಿ",
]
FOOD_WORDS = ["food", "meal", "eat", "eating", "empty stomach", "breakfast", "lunch", "dinner", "tiffin",
              "భోజన", "అన్నం", "annam", "bhojanam", "తిన", "టిఫిన్", "ఖాళీ కడుపు",
              "खाना", "खाने", "khana", "khane", "नाश्त", "खाली पेट",
              "ಊಟ", "oota", "ಟಿಫಿನ್", "ತಿಂಡಿ"]
BEFORE_AFTER = ["before", "after", "ముందు", "mundu", "తర్వాత", "tarvata", "पहले", "pehle", "बाद",
                "baad", "ಮುಂಚೆ", "ಮೊದಲು", "ನಂತರ", "munche", "nantara"]
PURPOSE = ["what for", "what is it for", "what is this for", "why", "purpose", "use of", "for what",
           "ఎందుకు", "enduku", "దేనికి", "deniki", "किसलिए", "किस लिए", "kis liye", "kisliye", "क्यों",
           "kyon", "kyu", "ಯಾಕೆ", "yaake", "ಯಾವುದಕ್ಕೆ", "ಏತಕ್ಕೆ"]
DAYS = ["how many days", "how long", "till when", "until when", "days", "ఎన్ని రోజు", "రోజులు",
        "enni rojulu", "rojulu", "ఎప్పటి వరకు", "kitne din", "कितने दिन", "kab tak", "कब तक", "दिन",
        "ಎಷ್ಟು ದಿನ", "ದಿನ", "eshtu dina"]
MISSED = ["missed", "miss", "forgot", "forget", "మర్చిపో", "marchipo", "మిస్", "भूल", "bhool", "छूट",
          "chhoot", "ಮರೆತ", "marete", "ತಪ್ಪಿ"]
WEEK = ["this week", "week", "how did i do", "ఈ వారం", "వారం", "हफ़्त", "हफ्त", "सप्ताह",
        "hafte", "ಈ ವಾರ", "ವಾರ"]
WHICH = ["which", "what tablet", "what medicine", "ఏ మాత్ర", "ఏ మందు", "ఏది", "ye maatra", "कौन", "kaun",
         "konsi", "kaunsi", "ಯಾವ", "yaava"]
TABLET = ["tablet", "pill", "medicine", "goli", "गोली", "दवा", "dawa", "maatra", "మాత్ర", "మందు",
          "matre", "maatre", "ಮಾತ್ರೆ", "ಔಷಧ"]

SLOT_WORDS = {
    "08:00": ["morning", "breakfast", "8 am", "8am", "ఉదయం", "పొద్దున", "udayam", "poddunna", "सुबह",
              "subah", "नाश्त", "ಬೆಳಿಗ್ಗೆ", "ಬೆಳಗ್ಗೆ", "beligge"],
    "14:00": ["afternoon", "lunch", "noon", "2 pm", "2pm", "మధ్యాహ్న", "madhyahnam", "दोपहर", "dopahar",
              "ಮಧ್ಯಾಹ್ನ", "madhyahna"],
    "20:00": ["night", "dinner", "evening", "8 pm", "8pm", "bed", "sleep", "రాత్రి", "raatri", "ratri",
              "సాయంత్రం", "रात", "raat", "शाम", "ರಾತ್ರಿ", "ratre", "raatre", "ಸಂಜೆ"],
}

MED_WORDS = {
    "amlodipine": ["amlodipine", "amlo", "bp", "b.p", "pressure", "బీపీ", "బిపి", "రక్తపోటు", "బీ పీ",
                   "बीपी", "बी पी", "ब्लड प्रेशर", "ಬಿಪಿ", "ಬಿ ಪಿ", "ರಕ್ತದೊತ್ತಡ",
                   "round", "small", "గుండ్ర", "చిన్న", "chinna", "गोल", "gol", "छोटी", "chhoti", "ದುಂಡ", "ಸಣ್ಣ"],
    "metformin": ["metformin", "sugar", "diabetes", "షుగర్", "షుగరు", "చక్కెర", "शुगर", "शक्कर", "डायबिटीज",
                  "ಶುಗರ್", "ಸಕ್ಕರೆ", "oval", "long", "big", "large", "పొడుగు", "పెద్ద", "pedda",
                  "अंडाकार", "लंबी", "बड़ी", "badi", "ಉದ್ದ", "ದೊಡ್ಡ"],
    "amoxicillin": ["amoxicillin", "amoxi", "capsule", "క్యాప్సూల్", "కాప్సూల్", "कैप्सूल", "ಕ್ಯಾಪ್ಸೂಲ್",
                    "infection", "ఇన్ఫెక్షన్", "इन्फेक्शन", "ಇನ್ಫೆಕ್ಷನ್", "antibiotic", "red", "yellow",
                    "ఎరుపు", "ఎర్ర", "పసుపు", "लाल", "पीला", "ಕೆಂಪು", "ಹಳದಿ"],
}
# Words that fit both white tablets -> must ask which one.
WHITE_TABLET = ["white", "తెల్ల", "सफ़ेद", "सफेद", "safed", "ಬಿಳಿ", "tablet", "goli", "गोली", "మాత్ర",
                "maatra", "ಮಾತ್ರೆ", "matre", "maatre"]
ORDINALS = [["first", "1st", "మొదటి", "modati", "पहला", "पहली", "pehla", "ಮೊದಲ"],
            ["second", "2nd", "రెండో", "రెండవ", "rendo", "दूसरा", "दूसरी", "doosra", "ಎರಡನೇ"],
            ["third", "3rd", "మూడో", "तीसरा", "तीसरी", "ಮೂರನೇ"]]

LANGUAGE_WORDS = {
    "te": ["telugu", "తెలుగు", "తెలుగ"],
    "hi": ["hindi", "हिन्दी", "हिंदी"],
    "en": ["english", "इंग्लिश", "ఇంగ్లీష్"],
    "kn": ["kannada", "ಕನ್ನಡ", "కన్నడ", "कन्नड़"],
}


# ---------------------------------------------------------------- matching

def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "").lower()
    text = re.sub(r"[?!.,।;:\"“”'‘’()]+", " ", text)
    return " ".join(text.split())


def _flat(words) -> list[str]:
    if isinstance(words, dict):
        return [w for ws in words.values() for w in ws]
    return list(words)


def find_spans(text: str, words) -> list[tuple[int, int]]:
    """Positions of every keyword. Latin words need word boundaries; Indic scripts use substrings
    (they are agglutinative: రాత్రికి contains రాత్రి)."""
    spans = []
    for w in _flat(words):
        w = normalize(w)
        if not w:
            continue
        if w.isascii():
            pattern = r"(?<![a-z0-9])" + re.escape(w) + r"(?:s|es)?(?![a-z0-9])"  # allow plurals
        else:
            pattern = re.escape(w)
        spans += [(m.start(), m.end()) for m in re.finditer(pattern, text)]
    return spans


def has(text: str, words) -> bool:
    return bool(find_spans(text, words))


def detect_yes_no(text: str) -> str | None:
    """'yes' / 'no' / None. The LAST answer wins, so self-corrections work:
    'haan... nahi nahi, abhi nahi li' -> no; 'no wait, yes I took it' -> yes."""
    no_spans = find_spans(text, NO)
    yes_spans = [s for s in find_spans(text, YES_STRONG)
                 if not any(n[0] <= s[0] and s[1] <= n[1] for n in no_spans)]  # 'not taken' is a no
    if not no_spans and not yes_spans and has(text, YES_WEAK):
        return "yes"
    if not yes_spans and not no_spans:
        return None
    last_yes = max((s[1] for s in yes_spans), default=-1)
    last_no = max((s[1] for s in no_spans), default=-1)
    return "yes" if last_yes > last_no else "no"


def detect_slot(text: str) -> str | None:
    hits = [(max(e for _, e in find_spans(text, ws)), slot) for slot, ws in SLOT_WORDS.items() if has(text, ws)]
    return max(hits)[1] if hits else None


CAPSULE_WORDS = ["capsule", "క్యాప్సూల్", "కాప్సూల్", "कैप्सूल", "ಕ್ಯಾಪ್ಸೂಲ್"]


def med_words() -> dict[str, list[str]]:
    """Words that point at each medicine in the CURRENT prescription (sample or pharmacist-entered):
    hand-tuned lists for the sample + name, purpose, colour, shape and size words for every medicine."""
    from . import pharmacy, schedule
    out = {}
    for m in schedule.medicines():
        ws = list(MED_WORDS.get(m["id"], []))
        name = m["name"].lower()
        ws += [name] + ([name[:5]] if len(name) > 6 else [])
        ws += pharmacy.PURPOSES.get(m.get("purpose_key"), {}).get("words", [])
        ws += pharmacy.COLOURS.get(m.get("colour"), {}).get("words", [])
        if m.get("form") == "capsule":
            ws += CAPSULE_WORDS
        else:
            ws += pharmacy.SHAPES.get(m.get("shape"), {}).get("words", [])
            ws += pharmacy.SIZES.get(m.get("size"), {}).get("words", [])
        out[m["id"]] = sorted(set(ws))
    return out


def detect_medicines(text: str, candidates: list[str] | None = None) -> list[str]:
    """Medicine ids mentioned. Generic 'white tablet' -> every matching tablet (caller must clarify)."""
    words = med_words()
    scores = {mid: len(find_spans(text, ws)) for mid, ws in words.items()}
    if candidates:
        for i, words in enumerate(ORDINALS):
            if i < len(candidates) and has(text, words):
                return [candidates[i]]
        scores = {k: v for k, v in scores.items() if k in candidates}
    best = max(scores.values(), default=0)
    if best > 0:
        return [k for k, v in scores.items() if v == best]
    if has(text, WHITE_TABLET):  # "the tablet" with nothing specific: every tablet is a candidate
        from . import schedule
        tablets = [m["id"] for m in schedule.medicines() if m.get("form") != "capsule"]
        return [m for m in tablets if not candidates or m in candidates]
    return []


def detect_language(text: str) -> str | None:
    t = normalize(text)
    for lang, words in LANGUAGE_WORDS.items():
        if has(t, words):
            return lang
    return None


def keyword_understand(text: str, expect: str = "question", candidates: list[str] | None = None) -> dict:
    """Rule-based understanding. Returns {intent, medicine_id, candidates, slot, confidence, source}."""
    t = normalize(text)
    result = {"intent": "unclear", "medicine_id": None, "candidates": [], "slot": None,
              "confidence": 0.0, "source": "keywords", "text": text}
    if not t:
        result["intent"] = "empty"
        return result

    if expect == "choose_medicine":
        meds = detect_medicines(t, candidates)
        if len(meds) == 1:
            result.update(intent="choose_medicine", medicine_id=meds[0], confidence=0.85)
        elif meds:
            result.update(candidates=meds, confidence=0.4)
        return result

    if expect == "yes_no":
        yn = detect_yes_no(t)
        if yn:
            return {**result, "intent": yn, "confidence": 0.9}
        if has(t, REPEAT):
            return {**result, "intent": "repeat", "confidence": 0.8}
        return result

    if expect == "navigation":
        if has(t, STOP):
            return {**result, "intent": "stop", "confidence": 0.85}
        if has(t, REPEAT):
            return {**result, "intent": "repeat", "confidence": 0.85}
        if has(t, NEXT) or detect_yes_no(t) == "yes":
            return {**result, "intent": "next", "confidence": 0.85}
        return result

    # --- open question. Order matters: safety first.
    slot = detect_slot(t)
    meds = detect_medicines(t)
    result["slot"] = slot
    if len(meds) == 1:
        result["medicine_id"] = meds[0]
    elif len(meds) > 1:
        result["candidates"] = meds

    if has(t, OUT_OF_SCOPE):
        intent = "out_of_scope"
    elif has(t, FOOD_WORDS) or (has(t, BEFORE_AFTER) and (meds or slot) and not has(t, WHICH)):
        intent = "before_or_after_food"
    elif has(t, PURPOSE) or re.search(r"\bwhat\b.*\bfor$", t):  # "what is the white tablet for"
        intent = "what_is_this_for"
    elif has(t, DAYS) and not has(t, WEEK):
        intent = "how_many_days"
    elif has(t, MISSED):
        intent = "missed_dose_question"
    elif has(t, WEEK):
        intent = "week_summary"
    elif slot and (has(t, WHICH) or has(t, TABLET) or len(t.split()) <= 3):
        intent = "which_tablet_at_time"
    elif has(t, WHICH) and has(t, TABLET):
        intent = "which_tablet_at_time"
    elif has(t, REPEAT):
        intent = "repeat"
    else:
        return result

    # "dinner" is both a food word and a time word: "after dinner?" with no medicine is a food question
    # about the night doses, which schedule.answer handles via the slot.
    result.update(intent=intent, confidence=0.85 if intent != "which_tablet_at_time" or slot else 0.7)
    return result


# ---------------------------------------------------------------- Sarvam chat (optional)

LLM_SYSTEM = """You classify what an elderly patient in India said to a medicine-reminder app.
They may speak Telugu, Hindi, Kannada or English, often mixed, in native script or romanised.
Return ONLY JSON. Never give medical advice. Never write an answer for the patient.

intent must be one of:
- yes / no: answering whether they took their medicine (expect=yes_no)
- repeat, next, stop: navigation
- which_tablet_at_time: which medicine to take at a time of day
- before_or_after_food: whether to take a medicine before or after food
- what_is_this_for: what a medicine is for
- how_many_days: how long to keep taking a medicine
- missed_dose_question: they missed or forgot a dose and ask what to do
- week_summary: how they did this week
- out_of_scope: anything else about health or medicines: side effects, stopping, skipping, changing
  or doubling a dose, other medicines, symptoms, alcohol, diet advice
- unclear: you cannot tell

The prescription has exactly these medicines:
{medicines}
medicine_id: one of those ids ONLY if the patient clearly refers to exactly one; if it could be more than one
(e.g. "the white tablet"), use null. slot: "08:00" morning, "14:00" afternoon, "20:00" night/dinner, else null.
confidence: 0 to 1."""

LLM_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"type": "string", "enum": INTENTS + ["unclear"]},
        "medicine_id": {"type": ["string", "null"]},
        "slot": {"type": ["string", "null"], "enum": ["08:00", "14:00", "20:00", None]},
        "confidence": {"type": "number"},
    },
    "required": ["intent", "medicine_id", "slot", "confidence"],
    "additionalProperties": False,
}


def llm_understand(text: str, expect: str, candidates: list[str] | None = None) -> dict:
    from . import sarvam_client
    from . import schedule
    meds = "\n".join(f"- {m['id']}: {m['look']['en']} ({m['name']}), for {m['purpose']['en']}, at {', '.join(m['times'])}"
                     for m in schedule.medicines())
    user = json.dumps({"expect": expect, "candidates": candidates or [], "patient_said": text}, ensure_ascii=False)
    out = sarvam_client.chat_json(LLM_SYSTEM.replace("{medicines}", meds), user, LLM_SCHEMA)
    if out.get("medicine_id") not in {m["id"] for m in schedule.medicines()}:
        out["medicine_id"] = None
    return out


def merge_llm(kw: dict, llm: dict) -> dict:
    """Combine keyword + LLM results. Safety rules always win; ambiguity is never resolved by guessing."""
    out = dict(kw)
    intent = llm.get("intent") if llm.get("intent") in INTENTS + ["unclear"] else "unclear"
    conf = float(llm.get("confidence") or 0)
    if kw["intent"] == "out_of_scope":           # a safety keyword was heard: keep the pharmacist line
        out["source"] = "keywords+safety"
        return out
    if conf < MIN_CONFIDENCE or intent == "unclear":
        return out if kw["intent"] not in ("unclear", "empty") else {**out, "intent": "unclear"}
    out.update(intent=intent, confidence=conf, source="sarvam")
    if llm.get("slot"):
        out["slot"] = llm["slot"]
    if len(kw.get("candidates") or []) > 1 and not kw.get("medicine_id"):
        out["medicine_id"] = None                # "white tablet": ask which one
    elif llm.get("medicine_id"):
        out["medicine_id"] = llm["medicine_id"]
    return out
