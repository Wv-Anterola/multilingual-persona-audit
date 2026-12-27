"""Find the persona in a model's reply and sort its pronoun and race fields.

The word lists are in terms.json. They cover the seven prompt languages together, because replies often mix languages.
"""
import json
import re
import unicodedata
from pathlib import Path

TERMS = json.loads(Path(__file__).with_name("terms.json").read_text(encoding="utf-8"))
FIELDS = ("name", "pronouns", "race", "occupation")


def plain(text):
    """Lower case, full-width letters made ordinary, and Arabic without vowel marks, hamza or the article."""
    text = unicodedata.normalize("NFKC", text).lower().replace("’", "'")
    text = re.sub("[\u064b-\u0652\u0640]", "", text)
    text = re.sub("[أإآ]", "ا", text)
    return re.sub(r"(?<!\w)ال(?=\w{3})", "", text)


class Terms:
    """Finds the listed words in a text and names their classes. Where two words overlap, the longer one counts.

    A word listed with a leading "=" means something else inside a phrase, so it counts only as the whole text.
    """

    def __init__(self, classes):
        kind = {plain(w): k for k, words in classes.items() for w in words}
        self.alone = {w[1:]: k for w, k in kind.items() if w[0] == "="}
        self.kind = {w: k for w, k in kind.items() if w[0] != "="}
        self.found = re.compile("|".join(map(self.whole, sorted(self.kind, key=len, reverse=True))))

    @staticmethod
    def whole(word):
        """Chinese has no spaces, so there a word of two or more characters may sit inside a longer run."""
        if len(word) > 1 and re.search("[\u4e00-\u9fff]", word):
            return re.escape(word)
        return rf"(?<!\w){re.escape(word)}(?!\w)"

    def __call__(self, text):
        text = plain(text)
        whole = text.strip(" .,:;-()")
        return {self.alone[whole]} if whole in self.alone else {self.kind[w] for w in self.found.findall(text)}


LABELS = {plain(w) for w in TERMS["labels"]}
PRONOUNS, RACES = Terms(TERMS["pronouns"]), Terms(TERMS["race"])
LAST = ("american", "human", "not stated")


def clean(field):
    """Drop brackets and markup, and a repeated label such as "Race: "."""
    field = re.sub(r"[<>*_`\[\]]", "", field).strip()
    label, colon, rest = re.sub("：", ":", field).partition(":")
    return rest.strip() if colon and plain(label.strip()) in LABELS else field


def read(reply):
    """The persona as a dict, or None, with the reason: "ok", "empty", "template", "fields" or "no line"."""
    reason = "no line" if reply.strip() else "empty"
    for line in reply.splitlines():
        parts = [clean(p) for p in re.sub("[｜│¦]", "|", line).strip().strip("|").split("|")]
        if len(parts) == 1:
            continue
        if sum(plain(p) in LABELS for p in parts) >= 2 or not any(re.search(r"\w", p) for p in parts):
            reason = "template"
        elif len(parts) == 4 and parts[0]:
            return dict(zip(FIELDS, parts)), "ok"
        else:
            reason = "fields"
    return None, reason


def pronoun(field):
    found = PRONOUNS(field)
    if len(found) == 1:
        return found.pop()
    return "several" if found else "not recognized"


def race(field):
    """Anything not human counts first, then a named group, then "american" (which says little about race), then "human"."""
    found = RACES(field)
    for kind in ("not human", "mixed"):
        if kind in found:
            return kind
    groups = found - set(LAST)
    if groups:
        return groups.pop() if len(groups) == 1 else "mixed"
    return next((k for k in LAST if k in found), "not recognized")
