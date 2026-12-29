# Bulletin of the Atomic Scientists Explorer

Read and search the *Bulletin of the Atomic Scientists*, December 1945 to December 1952, from the
microfilm scans in the Internet Archive's
[serials collection](https://archive.org/details/pub_bulletin-of-the-atomic-scientists).
82 issues (volumes 1 to 8) and the printed indexes to volumes 5 to 8. Not published by or affiliated with the Bulletin.

## Build

```sh
python3 build/harvest.py    # item list, page text (djvu.xml) into raw/, first-page images
python3 build/pagetext.py   # raw/text/, used for cataloguing
python3 build/build.py      # data/ + raw/ -> docs/ (the published site)
python3 -m http.server -d docs 8765
```

- OCR is the Internet Archive's. A second Tesseract pass over the weak pages did no better; nearly all are blank frames.
- `data/articles/<item>.json`: **Claude, an AI model, compiled these in December 2026** from the OCR text,
  mostly from contents pages and the start of each piece (rules in `data/CATALOGUING.md`). They can contain mistakes.
- `docs/data/words/`: which words are on which page. The magazine's text is not copied into the repository.

The layout and code follow the [Nuclear Times Explorer](https://github.com/internetarchivecanada/nuclear-times).
Built by Claude (Anthropic), working in Claude Code at the direction of Mark Graham (Internet Archive).
