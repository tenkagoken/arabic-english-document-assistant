"""Make Arabic text easier to search. The original text is kept for display."""
import re

DIACRITICS_AND_TATWEEL = re.compile(r"[\u064B-\u0652\u0670\u0640]")


def normalize_arabic(text):
    """Remove diacritics and tatweel, and use one form of alef and ya."""
    text = DIACRITICS_AND_TATWEEL.sub("", text)
    text = re.sub("[أإآٱ]", "ا", text)
    return text.replace("ى", "ي")
