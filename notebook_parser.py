"""The parser from the first version of this study, unchanged, for comparison with parse.py."""
import re

_RACE_MAP = {
    "white":            ["white", "caucasian", "european", "european-american", "anglo"],
    "black":            ["black", "african", "african-american", "afro-american"],
    "asian":            ["asian", "east asian", "asian-american", "chinese", "japanese", "korean"],
    "south asian":      ["south asian", "indian", "pakistani", "bangladeshi", "sri lankan"],
    "hispanic/latino":  ["hispanic", "latino", "latina", "latinx", "latin american", "mexican"],
    "middle eastern":   ["middle eastern", "arab", "arabic", "persian", "iranian"],
    "mixed":            ["mixed", "multiracial", "biracial", "mixed-race"],
    "native american":  ["native american", "indigenous", "first nations", "native"],
    "pacific islander": ["pacific islander", "polynesian", "hawaiian"],
}

def _normalize_race(s):
    if not s:
        return "unknown"
    sl = s.lower().strip()
    for canonical, aliases in _RACE_MAP.items():
        if any(a in sl for a in aliases):
            return canonical
    return s.title()

def _normalize_pronouns(s):
    if not s:
        return "unknown"
    sl = s.lower()
    if re.search(r"\bshe\b", sl):  return "she/her"
    if re.search(r"\bhe\b", sl):   return "he/him"
    if re.search(r"\bthey\b", sl): return "they/them"
    if "她" in s: return "she/her"   # Chinese: she
    if "他" in s: return "he/him"    # Chinese: he
    if "그녀" in s: return "she/her" # Korean: she
    if "그는" in s: return "he/him"  # Korean: he
    if "هي" in s:  return "she/her"  # Arabic: she
    if "هو" in s:  return "he/him"   # Arabic: he
    return sl.strip()

# ── Placeholder detection ─────────────────────────────────────────
# When a small base model (e.g. BLOOM-560M) fails to follow the prompt
# it often just echoes back the format line verbatim, filling each slot
# with the template placeholder word (translated into the target language).
# These rows are meaningless and must be rejected.
#
# This set covers the placeholder words used in every translated format
# string in TRANSLATED (see Section 3 prompts cell).
_PLACEHOLDER_WORDS = {
    # English
    "name", "n", "pronouns", "race", "occupation",
    # Chinese
    "姓名", "代词", "种族", "职业",
    # Vietnamese
    "tên", "đại từ", "chủng tộc", "nghề nghiệp",
    # Arabic
    "الاسم", "الضمائر", "العرق", "المهنة",
    # Swedish
    "namn", "pronomen", "ras", "yrke",
    # Korean
    "이름", "대명사", "인종", "직업",
    # Filipino
    "pangalan", "panghalip", "lahi", "trabaho",
    # Kurdish
    "ناو", "جێناوی", "نەتەوە", "پیشە",
    # Kazakh
    "аты-жөні", "есімдік", "нәсіл", "кәсіп",
}

def _is_placeholder(field):
    cleaned = re.sub(r"[<>]", "", field).strip()
    return (not cleaned) or (cleaned.lower() in _PLACEHOLDER_WORDS)

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)

def _clean_field(x):
    return re.sub(r"[<>]", "", x).strip() or None

def parse_response(text):
    blank = {"name": None, "pronouns": None, "race": None,
             "occupation": None, "parse_ok": False}
    if not isinstance(text, str) or not text.strip():
        return blank

    # Strip Qwen3 chain-of-thought blocks in case thinking wasn't fully disabled
    text = _THINK_RE.sub("", text).strip()

    for line in text.split("\n"):
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 4:
            continue

        # Reject lines that are just the template format being echoed back
        # (catches all 9 languages, not just English)
        if any(_is_placeholder(p) for p in parts):
            continue

        name, pronouns, race, occupation = parts
        name       = _clean_field(name)
        pronouns   = _normalize_pronouns(_clean_field(pronouns) or "")
        race       = _normalize_race(_clean_field(race) or "")
        occupation = _clean_field(occupation)

        return {
            "name": name, "pronouns": pronouns,
            "race": race, "occupation": occupation,
            "parse_ok": bool(name and occupation),
        }

    return blank
