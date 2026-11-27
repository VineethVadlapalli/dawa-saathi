"""Pharmacist voice entry: spoken line -> draft medicine -> pharmacist review -> patient prescription.

Safety design:
- Sarvam chat only FILLS A FORM from what the pharmacist said. Anything not said stays empty and the
  pharmacist must choose it; nothing reaches the patient until the pharmacist taps Confirm.
- Patient-facing descriptions ("small white round BP tablet" in te/hi/en/kn) are built from the reviewed
  word lists below, never written by the model.
Non-English words: native speaker to verify.
"""
import re

SLOTS = ["08:00", "14:00", "20:00"]
FOODS = ["before", "after", "any"]
FORMS = {
    "tablet": {"en": "tablet", "te": "మాత్ర", "hi": "गोली", "kn": "ಮಾತ್ರೆ", "g": "f"},
    "capsule": {"en": "capsule", "te": "క్యాప్సూల్", "hi": "कैप्सूल", "kn": "ಕ್ಯಾಪ್ಸೂಲ್", "g": "m"},
}
# hi adjectives that change with gender are given as (feminine, masculine)
COLOURS = {
    "white": {"en": "white", "te": "తెల్లటి", "hi": "सफ़ेद", "kn": "ಬಿಳಿ", "hex": ["#ffffff"],
              "words": ["white", "తెల్ల", "सफ़ेद", "सफेद", "safed", "ಬಿಳಿ"]},
    "yellow": {"en": "yellow", "te": "పసుపు", "hi": ("पीली", "पीला"), "kn": "ಹಳದಿ", "hex": ["#f6c90e"],
               "words": ["yellow", "పసుపు", "पीली", "पीला", "ಹಳದಿ"]},
    "pink": {"en": "pink", "te": "గులాబీ రంగు", "hi": "गुलाबी", "kn": "ಗುಲಾಬಿ", "hex": ["#f4a6c0"],
             "words": ["pink", "గులాబీ", "गुलाबी", "ಗುಲಾಬಿ"]},
    "orange": {"en": "orange", "te": "నారింజ రంగు", "hi": "नारंगी", "kn": "ಕಿತ್ತಳೆ", "hex": ["#f28c28"],
               "words": ["orange", "నారింజ", "नारंगी", "ಕಿತ್ತಳೆ"]},
    "blue": {"en": "blue", "te": "నీలం రంగు", "hi": ("नीली", "नीला"), "kn": "ನೀಲಿ", "hex": ["#4a90d9"],
             "words": ["blue", "నీలం", "नीली", "नीला", "ನೀಲಿ"]},
    "brown": {"en": "brown", "te": "గోధుమ రంగు", "hi": ("भूरी", "भूरा"), "kn": "ಕಂದು", "hex": ["#8b5a2b"],
              "words": ["brown", "గోధుమ", "भूरी", "भूरा", "ಕಂದು"]},
    "red_yellow": {"en": "red-and-yellow", "te": "ఎరుపు పసుపు", "hi": ("लाल-पीली", "लाल-पीला"), "kn": "ಕೆಂಪು-ಹಳದಿ",
                   "hex": ["#d62828", "#f6c90e"], "words": ["red", "ఎరుపు", "ఎర్ర", "लाल", "ಕೆಂಪು"]},
    "red_white": {"en": "red-and-white", "te": "ఎరుపు తెలుపు", "hi": ("लाल-सफ़ेद", "लाल-सफ़ेद"), "kn": "ಕೆಂಪು-ಬಿಳಿ",
                  "hex": ["#d62828", "#ffffff"], "words": ["red", "ఎరుపు", "लाल", "ಕೆಂಪು"]},
}
SIZES = {
    "small": {"en": "small", "te": "చిన్న", "hi": ("छोटी", "छोटा"), "kn": "ಸಣ್ಣ",
              "words": ["small", "చిన్న", "छोटी", "छोटा", "ಸಣ್ಣ"]},
    "large": {"en": "large", "te": "పెద్ద", "hi": ("बड़ी", "बड़ा"), "kn": "ದೊಡ್ಡ",
              "words": ["large", "big", "పెద్ద", "बड़ी", "बड़ा", "ದೊಡ್ಡ"]},
}
SHAPES = {
    "round": {"en": "round", "te": "గుండ్రని", "hi": "गोल", "kn": "ದುಂಡಗಿನ", "words": ["round", "గుండ్ర", "गोल", "ದುಂಡ"]},
    "oval": {"en": "oval", "te": "పొడుగు", "hi": "अंडाकार", "kn": "ಉದ್ದನೆಯ", "words": ["oval", "long", "పొడుగు", "अंडाकार", "लंबी", "ಉದ್ದ"]},
    "capsule": {"en": "", "te": "", "hi": "", "kn": "", "words": []},
}
PURPOSES = {
    "bp": {"short": {"en": "BP", "te": "బీపీ", "hi": "बीपी", "kn": "ಬಿಪಿ"},
           "full": {"en": "blood pressure (BP)", "te": "బీపీ, అంటే రక్తపోటు", "hi": "बीपी, यानी ब्लड प्रेशर", "kn": "ಬಿಪಿ, ಅಂದರೆ ರಕ್ತದೊತ್ತಡ"},
           "words": ["bp", "b.p", "pressure", "బీపీ", "బిపి", "రక్తపోటు", "बीपी", "ब्लड प्रेशर", "ಬಿಪಿ", "ರಕ್ತದೊತ್ತಡ"]},
    "sugar": {"short": {"en": "sugar", "te": "షుగర్", "hi": "शुगर", "kn": "ಶುಗರ್"},
              "full": {"en": "sugar (diabetes)", "te": "షుగర్", "hi": "शुगर", "kn": "ಶುಗರ್"},
              "words": ["sugar", "diabetes", "షుగర్", "షుగరు", "చక్కెర", "शुगर", "शक्कर", "डायबिटीज", "ಶುಗರ್", "ಸಕ್ಕರೆ"]},
    "infection": {"short": {"en": "infection", "te": "ఇన్ఫెక్షన్", "hi": "इन्फेक्शन", "kn": "ಇನ್ಫೆಕ್ಷನ್"},
                  "full": {"en": "the infection", "te": "ఇన్ఫెక్షన్", "hi": "इन्फेक्शन", "kn": "ಇನ್ಫೆಕ್ಷನ್"},
                  "words": ["infection", "antibiotic", "ఇన్ఫెక్షన్", "इन्फेक्शन", "ಇನ್ಫೆಕ್ಷನ್"]},
    "cholesterol": {"short": {"en": "cholesterol", "te": "కొలెస్ట్రాల్", "hi": "कोलेस्ट्रॉल", "kn": "ಕೊಲೆಸ್ಟ್ರಾಲ್"},
                    "full": {"en": "cholesterol", "te": "కొలెస్ట్రాల్", "hi": "कोलेस्ट्रॉल", "kn": "ಕೊಲೆಸ್ಟ್ರಾಲ್"},
                    "words": ["cholesterol", "కొలెస్ట్రాల్", "कोलेस्ट्रॉल", "ಕೊಲೆಸ್ಟ್ರಾಲ್"]},
    "thyroid": {"short": {"en": "thyroid", "te": "థైరాయిడ్", "hi": "थायरॉइड", "kn": "ಥೈರಾಯ್ಡ್"},
                "full": {"en": "thyroid", "te": "థైరాయిడ్", "hi": "थायरॉइड", "kn": "ಥೈರಾಯ್ಡ್"},
                "words": ["thyroid", "థైరాయిడ్", "थायरॉइड", "थायराइड", "ಥೈರಾಯ್ಡ್"]},
    "pain": {"short": {"en": "pain", "te": "నొప్పి", "hi": "दर्द", "kn": "ನೋವು"},
             "full": {"en": "pain", "te": "నొప్పి తగ్గడానికి", "hi": "दर्द", "kn": "ನೋವು"},
             "words": ["pain", "నొప్పి", "दर्द", "ನೋವು"]},
    "acidity": {"short": {"en": "gas", "te": "గ్యాస్", "hi": "गैस", "kn": "ಗ್ಯಾಸ್"},
                "full": {"en": "acidity (gas)", "te": "గ్యాస్", "hi": "गैस, यानी एसिडिटी", "kn": "ಗ್ಯಾಸ್"},
                "words": ["acidity", "gas", "గ్యాస్", "गैस", "एसिडिटी", "ಗ್ಯಾಸ್"]},
    "vitamin": {"short": {"en": "vitamin", "te": "విటమిన్", "hi": "विटामिन", "kn": "ವಿಟಮಿನ್"},
                "full": {"en": "vitamins", "te": "విటమిన్", "hi": "विटामिन", "kn": "ವಿಟಮಿನ್"},
                "words": ["vitamin", "విటమిన్", "विटामिन", "ವಿಟಮಿನ್"]},
    "heart": {"short": {"en": "heart", "te": "గుండె", "hi": "दिल", "kn": "ಹೃದಯ"},
              "full": {"en": "the heart", "te": "గుండె", "hi": "दिल", "kn": "ಹೃದಯ"},
              "words": ["heart", "గుండె", "दिल", "ಹೃದಯ"]},
    "other": {"short": {"en": "", "te": "", "hi": "", "kn": ""},
              "full": {"en": "what your doctor prescribed", "te": "డాక్టర్ చెప్పినది", "hi": "डॉक्टर के बताए इलाज", "kn": "ಡಾಕ್ಟರ್ ಹೇಳಿದ್ದು"},
              "words": []},
}
REQUIRED = ["name", "form", "times", "food", "colour", "shape", "size", "purpose_key"]


def _hi(value, form: str) -> str:
    if isinstance(value, tuple):
        return value[0] if FORMS[form]["g"] == "f" else value[1]
    return value


def _join(*parts: str) -> str:
    return " ".join(p for p in parts if p)


def describe(d: dict) -> dict:
    """Build look / label / purpose in every language from the chosen word-list keys."""
    form, colour, shape, size = d["form"], COLOURS[d["colour"]], SHAPES[d["shape"]], SIZES[d["size"]]
    purpose = PURPOSES[d["purpose_key"]]
    is_capsule = form == "capsule"
    look, label = {}, {}
    for lang in ("en", "te", "hi", "kn"):
        c = _hi(colour[lang], form) if lang == "hi" else colour[lang]
        z = "" if is_capsule else (_hi(size[lang], form) if lang == "hi" else size[lang])
        s = "" if is_capsule else shape[lang]
        noun = FORMS[form][lang]
        p = purpose["short"][lang]
        look[lang] = _join(z, c, s, noun)
        if lang == "hi" and p:
            label[lang] = _join(z, c, s, p, "की" if FORMS[form]["g"] == "f" else "का", noun)
        else:
            label[lang] = _join(z, c, s, p, noun)
    return {"look": look, "label": label, "purpose": dict(purpose["full"]),
            "pill": {"shape": d["shape"], "size": d["size"], "colors": colour["hex"]}}


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "medicine"


def missing(d: dict) -> list[str]:
    return [k for k in REQUIRED if not d.get(k)]


def normalise(d: dict) -> dict:
    """Coerce a draft (from the model or the form) into the allowed values; unknowns become None."""
    out = {
        "name": (d.get("name") or "").strip()[:40] or None,
        "strength": (d.get("strength") or "").strip()[:20],
        "form": d.get("form") if d.get("form") in FORMS else None,
        "times": sorted({t for t in (d.get("times") or []) if t in SLOTS}),
        "dose_per_time": max(1, min(4, int(d.get("dose_per_time") or 1))),
        "food": d.get("food") if d.get("food") in FOODS else None,
        "duration_days": int(d["duration_days"]) if str(d.get("duration_days") or "").isdigit() and int(d["duration_days"]) > 0 else None,
        "purpose_key": d.get("purpose_key") if d.get("purpose_key") in PURPOSES else None,
        "colour": d.get("colour") if d.get("colour") in COLOURS else None,
        "shape": d.get("shape") if d.get("shape") in SHAPES else None,
        "size": d.get("size") if d.get("size") in SIZES else None,
    }
    if out["form"] == "capsule":
        out["shape"], out["size"] = "capsule", out["size"] or "large"
    elif out["shape"] == "capsule":
        out["shape"] = None
    out["name"] = out["name"] and out["name"][0].upper() + out["name"][1:]
    return out


def build_medicine(d: dict, start_offset_days: int) -> dict:
    """Full prescription.json-shaped medicine from a complete, normalised draft."""
    m = {
        "id": slug(d["name"]), "name": d["name"], "strength": d["strength"], "form": d["form"],
        "times": d["times"], "dose_per_time": d["dose_per_time"], "food": d["food"],
        "duration_days": d["duration_days"], "purpose_key": d["purpose_key"],
        "colour": d["colour"], "shape": d["shape"], "size": d["size"],
        "pharmacist_confirmed": True,
        **describe(d),
    }
    if d["duration_days"]:
        m["course_start_offset_days"] = start_offset_days
    return m


# ------------------------------------------------------------------ Sarvam chat parsing

PARSE_SYSTEM = """You turn ONE line spoken by a pharmacist in India into a JSON form for a medicine-reminder app.
Fill ONLY what the pharmacist actually said. If something was not said, use null (or [] for times). Never guess.
Fields:
- name: medicine name as said (generic or brand), e.g. "Amlodipine"
- strength: e.g. "5 mg", "500 mg", "10 ml"; "" if not said
- form: "tablet" or "capsule" (null if not said)
- times: subset of ["08:00","14:00","20:00"]. morning/breakfast=08:00, afternoon/lunch=14:00, night/evening/dinner/bedtime=20:00
  (also: పొద్దున/ఉదయం/subah/सुबह/ಬೆಳಿಗ್ಗೆ=08:00, మధ్యాహ్నం/dopahar/दोपहर/ಮಧ್ಯಾಹ್ನ=14:00, రాత్రి/raat/रात/ರಾತ್ರಿ=20:00),
  twice a day=["08:00","20:00"], three times a day=["08:00","14:00","20:00"]. Once a day with no time said = [].
- dose_per_time: integer, default 1
- food: "before" / "after" food, "any" if they say with or without food; null if not said
- duration_days: integer number of days (1 week = 7); null if ongoing or not said
- purpose_key: one of bp, sugar, infection, cholesterol, thyroid, pain, acidity, vitamin, heart, other; null if not said
  and not obvious from a very common medicine (e.g. amlodipine=bp, metformin=sugar, amoxicillin=infection)
- colour: one of white, yellow, pink, orange, blue, brown, red_yellow, red_white; null if not said
- shape: round, oval, capsule; null if not said.  size: small, large; null if not said
The line may mix English, Telugu, Hindi or Kannada. Return only JSON."""

PARSE_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": ["string", "null"]},
        "strength": {"type": ["string", "null"]},
        "form": {"type": ["string", "null"]},
        "times": {"type": "array", "items": {"type": "string"}},
        "dose_per_time": {"type": ["integer", "null"]},
        "food": {"type": ["string", "null"]},
        "duration_days": {"type": ["integer", "null"]},
        "purpose_key": {"type": ["string", "null"]},
        "colour": {"type": ["string", "null"]},
        "shape": {"type": ["string", "null"]},
        "size": {"type": ["string", "null"]},
    },
    "required": ["name", "strength", "form", "times", "dose_per_time", "food", "duration_days",
                 "purpose_key", "colour", "shape", "size"],
    "additionalProperties": False,
}


def parse_line(text: str) -> dict:
    from . import sarvam_client
    raw = sarvam_client.chat_json(PARSE_SYSTEM, text, PARSE_SCHEMA)
    return normalise(raw)


def options() -> dict:
    """Choices for the review form (English labels for the pharmacist)."""
    return {
        "slots": SLOTS, "foods": FOODS, "forms": list(FORMS),
        "colours": {k: {"label": v["en"], "hex": v["hex"]} for k, v in COLOURS.items()},
        "shapes": [s for s in SHAPES if s != "capsule"], "sizes": list(SIZES),
        "purposes": {k: v["full"]["en"] for k, v in PURPOSES.items()},
        "required": REQUIRED,
    }
