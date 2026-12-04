"""Arabic normalization and keyphrase parsing shared by every stage."""

import re
import unicodedata

DIACRITICS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed]")
HEADING = re.compile(r"^\s*الملخص(?![\u0621-\u064a])[\s:\-–—]*")
ARABIC = re.compile(r"[\u0621-\u063a\u0641-\u064a]+")
LETTERS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي"})
SEPARATORS = re.compile(r"\s+[-–—]\s+|[-–—]\s+|\s+[-–—]|[؛;\n:]")
MAX_KEYPHRASE_WORDS = 6


def clean(text):
    """Light cleanup for model input: unify Unicode, drop tatweel and extra spaces."""
    text = unicodedata.normalize("NFKC", str(text)).replace("ـ", "")
    return re.sub(r"\s+", " ", text).strip()


def normalize(text):
    """Matching form: no diacritics, unified alef and alif maqsura."""
    return DIACRITICS.sub("", clean(text)).translate(LETTERS)


def tokens(text):
    return ARABIC.findall(normalize(text))


def strip_heading(text):
    return HEADING.sub("", str(text))


def keyphrases(field):
    """Split a subject field into normalized keyphrases, keeping source order.

    Entries are separated by spaced dashes, semicolons, colons or newlines.
    Numbered sentence-like conditions (longer than MAX_KEYPHRASE_WORDS) are
    explanations rather than descriptors and are dropped.
    """
    if not isinstance(field, str):
        return []
    out = []
    for part in SEPARATORS.split(field):
        words = tokens(part)
        phrase = " ".join(words)
        if words and len(words) <= MAX_KEYPHRASE_WORDS and phrase not in out:
            out.append(phrase)
    return out
