"""Compare how well three PDF libraries read our documents, mainly the Arabic ones.

Arabic PDF text usually breaks in one of these ways:
  - words come out reversed           ("من" becomes "نم")
  - letters are split by spaces       ("البنك" becomes "ا ل ب ن ك")
  - letters use special print shapes  (U+FB50 to U+FEFF instead of normal letters)
Each check below counts one of these.
"""
import re
import sys
import time
from pathlib import Path

import pymupdf
import pypdf
import pypdfium2

ROOT = Path(__file__).resolve().parent.parent
ARABIC_WORD = re.compile(r"[\u0621-\u064A\u064B-\u0652\uFB50-\uFDFF\uFE70-\uFEFF]+")
PRINT_SHAPES = re.compile(r"[\uFB50-\uFDFF\uFE70-\uFEFF]")
COMMON_WORDS = ["من", "في", "على", "إلى", "التي", "هذا", "عن"]


def read_pypdf(path):
    return [page.extract_text() or "" for page in pypdf.PdfReader(path).pages]


def read_pymupdf(path):
    with pymupdf.open(path) as doc:
        return [page.get_text() for page in doc]


def read_pdfium(path):
    doc = pypdfium2.PdfDocument(path)
    return [page.get_textpage().get_text_bounded() for page in doc]


READERS = {"pypdf": read_pypdf, "pymupdf": read_pymupdf, "pdfium": read_pdfium}


def measure(pages):
    text = "\n".join(pages)
    words = ARABIC_WORD.findall(text)
    total = max(len(words), 1)
    return {
        "pages": len(pages),
        "empty": sum(1 for page in pages if len(page.strip()) < 20),
        "chars": len(text),
        "arabic_words": len(words),
        "common_%": 100 * sum(w in COMMON_WORDS for w in words) / total,
        "reversed_%": 100 * sum(w[::-1] in COMMON_WORDS and w not in COMMON_WORDS for w in words) / total,
        "single_letter_%": 100 * sum(len(w) == 1 for w in words) / total,
        "print_shapes": len(PRINT_SHAPES.findall(text)),
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for path in sorted((ROOT / "data" / "pdfs").glob("*.pdf")):
        print(f"\n{path.name}")
        for name, read in READERS.items():
            start = time.perf_counter()
            result = measure(read(path))
            seconds = time.perf_counter() - start
            values = "  ".join(f"{k}={v:.1f}" if isinstance(v, float) else f"{k}={v}" for k, v in result.items())
            print(f"  {name:8} {seconds:5.1f}s  {values}")


if __name__ == "__main__":
    main()
