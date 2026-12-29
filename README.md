# Arabic/English Document Assistant

Upload PDFs in Arabic or English, ask a question in either language, and get an answer that shows the page it came from.

**Status:** in progress. Reading the documents works; search and answers come next.

- [x] Read Arabic and English PDFs page by page
- [ ] Write a bilingual test set of questions
- [ ] Search by keyword and by meaning, and compare them
- [ ] Answer questions with page-level sources
- [ ] Score the answers in both languages
- [ ] Publish a live app

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python src/download_docs.py       # get the PDFs listed in data/sources.csv
python src/extract.py             # save clean text per page in data/pages
python -m pytest
```

`python src/compare_extractors.py` compares three PDF libraries on the same files.

## Documents

Two World Bank reports on the Middle East and North Africa (October 2024 and April 2025), each in English and Arabic, 80 pages per file. They are published under CC BY 3.0 IGO. Links are in `data/sources.csv`.

## What made Arabic hard

pypdf, PyMuPDF and pdfium all broke Arabic words in these files. The text looked fine at a glance, but searches would have missed many words.

| On the page | What the library gave | Fix |
|---|---|---|
| الأوسط | األأوسط | "لا" is drawn as one shape and unpacked backwards. The alef and lam share a right edge, so it can be detected and swapped back. |
| الاستفادة | الستفادة | One of two neighbouring alefs was dropped as a duplicate. It is restored from the page's drawing trace. |
| في عام 2016 | the number moved to another place in the line | Each line is rebuilt from character positions, from right to left. |
| الشكل 1-3 | 3-1 | Arabic ranges and figure numbers read from the right. |

## Known limits

- Some chart titles and labels in the October 2024 Arabic report lose letters, because the chart font doesn't map them to text ("الش ق" for "الشرق"). A search for typical broken words found more than 3 on 27 of its 80 pages.
- Charts become loose numbers without their shape.
- Footnote numbers sometimes land on their own line.
- Diacritics are removed.
- Scanned PDFs are not supported yet.
