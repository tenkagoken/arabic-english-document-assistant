"""Read PDFs page by page and save clean text with page numbers.

Arabic needs extra care. The PDFs draw "لا" as one joined shape, and PDF
libraries unpack it backwards ("ال"). They also move numbers to the wrong
place in a line, and drop an alef when two stand side by side ("الا").
All of this is fixed here using each character's position on the page.

Diacritics are removed because they often come out doubled or misplaced.
"""
import csv
import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
ALEFS = "اأإآ"
ARABIC_LETTER = re.compile(r"[\u0621-\u064A]")
# Things that read left to right inside an Arabic line: 2016, 3.5%, GDP, COVID-19.
# Ranges such as 2019-2024 are left out: in Arabic the first year is on the right.
NUMBER = r"[0-9%$€£+]+(?:[.,:/][0-9%$€£+]+)*"
ENGLISH = r"(?:[0-9]+-)?[A-Za-z0-9]*[A-Za-z][A-Za-z0-9]*(?:[ .&'’/\-–][A-Za-z0-9]*[A-Za-z][A-Za-z0-9]*)*"  # matches reversed text, so "91-DIVOC"
LEFT_TO_RIGHT = re.compile(f"{ENGLISH}|{NUMBER}")
DIACRITICS = re.compile(r"[\u064B-\u0652\u0670]")
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\ufffd]")
MINUS_AFTER = re.compile(r"(?<![\d-])(\d+(?:[.,]\d+)*%?)-(?=\s|$)")
PERCENT_FIRST = re.compile(r"%(\d+(?:[.,]\d+)*)")
SAME_LINE = 3  # characters whose baselines are this close (in points) share a line
WORD_GAP = 2  # an empty space wider than this (in points) separates two words


def group_characters(chars, traced_alefs=()):
    """Join each "لا" back together, and restore the alef in "الا" if it was dropped.

    Each character is (text, left, right, baseline). A joined "لا" arrives as an
    alef, then a lam with the same right edge, then sometimes the alef again.
    In normal text two letters never share a right edge.
    traced_alefs holds the (left, right, baseline) of every alef drawn on the page.
    """
    groups = []
    i = 0
    while i < len(chars):
        text, left, right, baseline = chars[i]
        following = chars[i + 1] if i + 1 < len(chars) else None

        if text in ALEFS and following and following[0] == "ل" and abs(following[2] - right) < 0.1:
            _, lam_left, lam_right, _ = following
            if text == "ا":
                for alef_left, alef_right, alef_baseline in traced_alefs:
                    if abs(alef_left - left) < 0.6 and abs(alef_baseline - baseline) < 1:
                        if groups and groups[-1][0] == " ":
                            groups[-1][1:3] = [alef_right, alef_right]  # the space sat on top of the alef
                        groups.append(["ا", alef_left, alef_right, baseline])
                        break
            groups.append(["ل" + text, lam_left, lam_right, baseline])
            i += 2
            if i < len(chars) and chars[i][0] == text and lam_left <= chars[i][1] and chars[i][2] <= lam_right:
                i += 1  # skip the repeated alef
            continue

        if right - left > 0.05:
            groups.append([text, left, right, baseline])
        i += 1
    return groups


def join_groups(groups):
    """Join characters that are already in order, adding a space at wide gaps."""
    line = ""
    previous = None
    for group in groups:
        if previous and max(previous[1] - group[2], group[1] - previous[2]) > WORD_GAP:
            line += " "
        line += group[0]
        previous = group
    return line


def order_line(groups):
    """Put one visual line in reading order."""
    letters = "".join(group[0] for group in groups)
    if re.search("[A-Za-z]", letters) and not ARABIC_LETTER.search(letters):
        return join_groups(sorted(groups, key=lambda g: g[1]))  # an English line

    # Arabic reads from the right, so start with the character furthest right.
    # Lines with only numbers do too: they are table rows whose label is elsewhere.
    line = join_groups(sorted(groups, key=lambda g: g[1] + g[2], reverse=True))
    # Numbers and English words are now backwards, so flip them again.
    line = LEFT_TO_RIGHT.sub(lambda match: match.group()[::-1], line)
    line = PERCENT_FIRST.sub(r"\1%", line)
    return MINUS_AFTER.sub(r"-\1", line)


def read_arabic_page(page):
    traced_alefs = [
        (box[0], box[2], origin[1])
        for span in page.get_texttrace()
        for code, _, origin, box in span["chars"]
        if code == ord("ا") and box[2] - box[0] > 0.05
    ]
    blocks = []
    for block in page.get_text("rawdict")["blocks"]:
        lines = []  # each item: [baseline, groups]
        for line in block.get("lines", []):
            chars = [
                (c["c"], c["bbox"][0], c["bbox"][2], c["origin"][1])
                for span in line["spans"]
                for c in span["chars"]
                if not CONTROL.match(c["c"]) and not DIACRITICS.match(c["c"])
            ]
            for group in group_characters(chars, traced_alefs):
                for existing in lines:
                    if abs(existing[0] - group[3]) < SAME_LINE:
                        existing[1].append(group)
                        break
                else:
                    lines.append([group[3], [group]])
        text = "\n".join(order_line(groups) for _, groups in sorted(lines, key=lambda l: l[0]))
        if text.strip():
            blocks.append(text)
    return "\n\n".join(blocks)


def tidy(text):
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def read_pages(path, language):
    with pymupdf.open(path) as doc:
        for number, page in enumerate(doc, start=1):
            text = read_arabic_page(page) if language == "ar" else page.get_text()
            yield number, tidy(text)


def main():
    out_dir = ROOT / "data" / "pages"
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "data" / "sources.csv", encoding="utf-8", newline="") as f:
        for source in csv.DictReader(f):
            pages = [
                {"doc_id": source["doc_id"], "language": source["language"], "page": number, "text": text}
                for number, text in read_pages(ROOT / "data" / "pdfs" / f"{source['doc_id']}.pdf", source["language"])
            ]
            with open(out_dir / f"{source['doc_id']}.jsonl", "w", encoding="utf-8") as out:
                for page in pages:
                    out.write(json.dumps(page, ensure_ascii=False) + "\n")
            empty = sum(1 for page in pages if len(page["text"]) < 20)
            print(f"{source['doc_id']}: {len(pages)} pages, {empty} nearly empty")


if __name__ == "__main__":
    main()
