"""Arabic normalization and phrase boundaries for keyword ranking."""

import re
import unicodedata

STOPWORDS = set(
    "في من إلى الى على عن أن ان إن ما هو هي هذا هذه ذلك تلك التي الذي و أو او ثم مع قد كان كانت تم بين عند حيث".split()
)
DIACRITICS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed]")
HEADING = re.compile(r"^\s*الملخص(?![\u0621-\u064a])[\s:\-–—]*")
ARABIC = re.compile(r"[\u0621-\u063a\u0641-\u064a]+")


def normalize(text):
    text = unicodedata.normalize("NFKC", str(text))
    text = DIACRITICS.sub("", text).replace("ـ", "")
    return text.translate(
        str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي"})
    )


def strip_heading(text):
    """Remove the leftover "الملخص" heading from the start of a raw summary."""
    return HEADING.sub("", str(text))


def tokens(text):
    return ARABIC.findall(normalize(text))


STOPWORDS = {normalize(word) for word in STOPWORDS}


def candidates(text):
    # Build phrases before stopword filtering so removed words never create
    # artificial bigrams. Punctuation and digits are phrase boundaries.
    result = []
    for chunk in re.split(r"[^\u0621-\u063a\u0641-\u064a\s]+", normalize(text)):
        words = chunk.split()
        result.extend(w for w in words if len(w) > 1 and w not in STOPWORDS)
        result.extend(
            a + " " + b
            for a, b in zip(words, words[1:])
            if len(a) > 1 and len(b) > 1 and a not in STOPWORDS and b not in STOPWORDS
        )
    return result


def references(text):
    # The source uses spaced hyphens to separate subject/keyphrase entries.
    parts = re.split(r"\s+[-–—]\s+|[؛;\n]", str(text))
    phrases = {" ".join(tokens(part)) for part in parts}
    return sorted(phrases - {""})
