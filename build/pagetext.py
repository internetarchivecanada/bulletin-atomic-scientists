#!/usr/bin/env python3
"""Write each issue's OCR text, page by page, to raw/text/ for reading. Leaf numbers count from 0."""
import json
import pathlib
import xml.etree.ElementTree as ET  # nosec B405 - parses archive.org OCR files we downloaded

ROOT = pathlib.Path(__file__).resolve().parent.parent
for it in json.loads((ROOT / "data/items.json").read_text()):
    out = []
    for leaf, obj in enumerate(ET.parse(ROOT / "raw" / f"{it['id']}.xml").getroot().iter("OBJECT")):  # nosec B314
        out.append(f"===== LEAF {leaf} =====")
        for para in obj.iter("PARAGRAPH"):
            out.append(" ".join(w.text or "" for w in para.iter("WORD")))
    (ROOT / "raw/text" / f"{it['id']}.txt").write_text("\n".join(out) + "\n")
