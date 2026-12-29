#!/usr/bin/env python3
"""Fetch the 1945-1952 Bulletin of the Atomic Scientists from archive.org's microfilm scans.

Writes raw/ (not committed), data/items.json, docs/img/covers/ and docs/img/thumbs/.
Standard library only. Run:  python3 build/harvest.py
"""
import concurrent.futures as cf
import json
import pathlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
UA = {"User-Agent": "bulletin-explorer-build"}


def get(url, tries=5):
    if not url.startswith("https://"):
        raise ValueError("refusing non-https URL")
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:  # nosec B310
                return r.read()
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(5 * (attempt + 1))


def jpeg_height(data):
    at = 2
    while at + 9 < len(data) and data[at] == 0xFF:
        marker = data[at + 1]
        if 0xC0 <= marker <= 0xC3:
            return int.from_bytes(data[at + 5:at + 7], "big")
        at += 2 + int.from_bytes(data[at + 2:at + 4], "big")
    raise ValueError("not a JPEG we understand")


def item(doc):
    ident = doc["identifier"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", ident):  # it becomes a file name
        raise SystemExit(f"unexpected identifier: {ident!r}")
    meta = json.loads(get(f"https://archive.org/metadata/{ident}"))
    name = next(f["name"] for f in meta["files"] if f["name"].endswith("_djvu.xml"))
    path = RAW / f"{ident}.xml"
    if not path.exists():
        path.write_bytes(get(f"https://archive.org/download/{ident}/{urllib.parse.quote(name)}"))
    for folder, width in (("covers", 300), ("thumbs", 72)):
        image = ROOT / "docs/img" / folder / f"{ident}.jpg"
        if not image.exists():
            image.write_bytes(get(f"https://archive.org/download/{ident}/page/n0_w{width}.jpg"))
    md = meta["metadata"]
    return {"id": ident, "title": md["title"], "date": doc["date"][:10], "volume": md.get("volume", ""),
            "issue": md.get("issue", ""), "pages": int(md.get("imagecount", 0)),
            "cover_h": jpeg_height((ROOT / "docs/img/covers" / f"{ident}.jpg").read_bytes())}


def attempt(doc):
    try:
        return item(doc)
    except urllib.error.HTTPError as e:  # an item with a file missing is reported, not guessed at
        print(f"skipped {doc['identifier']}: {e.code} {e.url}")
        return None


def main():
    RAW.mkdir(exist_ok=True)
    for folder in ("covers", "thumbs"):
        (ROOT / "docs/img" / folder).mkdir(parents=True, exist_ok=True)
    query = urllib.parse.urlencode([("q", "collection:pub_bulletin-of-the-atomic-scientists AND date:[1940-01-01 TO 1952-12-31] AND -access-restricted-item:true"),
                                    ("fl[]", "identifier"), ("fl[]", "date"), ("sort[]", "date asc"), ("rows", "200"),
                                    ("output", "json")])
    docs = json.loads(get(f"https://archive.org/advancedsearch.php?{query}"))["response"]["docs"]
    with cf.ThreadPoolExecutor(4) as pool:
        items = list(pool.map(attempt, docs))
    items = [i for i in items if i]
    items.sort(key=lambda i: (i["date"], i["id"]))
    (ROOT / "data/items.json").write_text(json.dumps(items, indent=1) + "\n")
    print(f"{len(items)} items, {sum(i['pages'] for i in items)} pages")


if __name__ == "__main__":
    main()
