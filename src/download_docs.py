"""Download the source PDFs listed in data/sources.csv into data/pdfs."""
import csv
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "data" / "pdfs"


def main():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "data" / "sources.csv", encoding="utf-8", newline="") as f:
        sources = list(csv.DictReader(f))

    for source in sources:
        path = PDF_DIR / f"{source['doc_id']}.pdf"
        if path.exists():
            print(f"{path.name}: already here")
            continue
        request = urllib.request.Request(source["file_url"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=60) as response:
            content = response.read()
        if not content.startswith(b"%PDF"):
            raise ValueError(f"{source['doc_id']}: the server did not send a PDF")
        path.write_bytes(content)
        print(f"{path.name}: {len(content) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
