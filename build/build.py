#!/usr/bin/env python3
"""Generate the static site in docs/ from data/ (and raw/ for the page-text search).

    python3 build/build.py

data/items.json        one record per archive.org item (build/harvest.py)
data/articles/*.json   one record per indexed issue: articles, masthead
data/aliases.tsv       variant name <tab> name to use
"""
import csv
import datetime
import html
import json
import pathlib
import re
import shutil
import unicodedata
import xml.etree.ElementTree as ET  # nosec B405 - parses archive.org OCR files we downloaded
import zoneinfo
from collections import Counter, defaultdict
from urllib.parse import quote

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
BASE = "https://internetarchivecanada.github.io/bulletin-atomic-scientists/"
TITLE = "Bulletin of the Atomic Scientists Explorer"
DESC = ("Read and search the Bulletin of the Atomic Scientists December 1945 to December 1952. "
        "Browse by issue, topic, category and writer.")
# Set only after the accessibility checker passes, e.g. "Meets WCAG 2.2 Level AA ..., checked <date> ..."
A11Y_FILE = ROOT / "data/accessibility.txt"
COLLECTION = "https://archive.org/details/pub_bulletin-of-the-atomic-scientists"
# items whose identifier ends "_index" are the printed annual indexes, listed apart from the issues
CATEGORIES = ["Articles", "Editorials", "Documents & Statements", "News & Notes", "Book Reviews", "Letters"]
MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
STOP = set("""the and for that with this are was were from have has had not but they their them its his her
she him you your our out all one can will would could should what when who which there been being more
than then into over also some such only other about after before because between through during where
these those how any may might must very just like even most much many well here each""".split())

def E(s):
    return html.escape(str(s), quote=True)


def slug(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text.replace("'", "")).strip("-") or "x"


def plural(n, word, many=None):
    return f"{n:,} {word if n == 1 else many or word + 's'}"


def surname(name):
    parts = [p for p in re.sub(r",? (Jr\.?|Sr\.?|III|II|IV)$", "", name).split() if p]
    return (parts[-1] if parts else name).lower(), name.lower()


# ---------------------------------------------------------------- data
def load():
    items = {i["id"]: i for i in json.loads((ROOT / "data/items.json").read_text())}
    aliases = {}
    path = ROOT / "data/aliases.tsv"
    if path.exists():
        for line in path.read_text().splitlines():
            if line and not line.startswith("#"):
                old, new = line.split("\t")
                aliases[old] = new

    def name(n):
        return aliases.get(n.strip(), n.strip())

    # harvested values go into file names and addresses: stop on anything unexpected
    for ident, it in items.items():
        if not (re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", ident) and re.fullmatch(r"\d{4}(-\d\d){0,2}", it["date"])
                and re.fullmatch(r"\d*", it["volume"]) and re.fullmatch(r"\d*(-\d+)?|Index", it["issue"])
                and isinstance(it["cover_h"], int)):
            raise SystemExit(f"unexpected item record: {it}")

    issues, articles, staff = [], [], defaultdict(list)
    for ident, it in sorted(items.items(), key=lambda kv: (kv[1]["date"], kv[0])):
        if ident.endswith("_index"):
            continue
        rec = json.loads((ROOT / "data/articles" / f"{ident}.json").read_text())
        year, month = int(it["date"][:4]), int(it["date"][5:7])
        both = re.search(r"_([a-z]+)-([a-z]+)-\d{4}_", ident)
        months = f"{both[1].title()}–{both[2].title()}" if both else MONTHS[month]
        if it["volume"] == "1":
            months = f"{MONTHS[month]} {int(it['date'][8:10])},"
        issue = dict(it, year=year, label=f"{months} {year}", cover=rec.get("cover", ""),
                     about=rec.get("about", ""), slug=f"{it['date'][:7]}-v{it['volume']}n{it['issue']}",
                     articles=[], masthead=[])
        for a in rec["articles"]:
            if a["category"] not in CATEGORIES:
                raise SystemExit(f"{ident}: unknown category {a['category']!r}")
            art = {"title": a["title"].strip(), "authors": [name(x) for x in a.get("authors", []) if x.strip()],
                   "department": a.get("department", "").strip(), "category": a["category"],
                   "leaf": int(a["leaf"]), "topics": a.get("topics", []), "summary": a.get("summary", ""),
                   "people": [name(x) for x in a.get("people", []) if x.strip()], "issue": issue,
                   "mentions": [name(x) for x in a.get("mentions", []) if x.strip()],
                   "n": len(articles)}
            art["authors"] = list(dict.fromkeys(art["authors"]))
            art["people"] = list(dict.fromkeys(art["people"]))
            art["mentions"] = [x for x in dict.fromkeys(art["mentions"]) if x not in art["people"] + art["authors"]]
            issue["articles"].append(art)
            articles.append(art)
        issue["articles"].sort(key=lambda a: a["leaf"])
        for m in rec.get("masthead", []):
            entry = (name(m["name"]), m.get("role", "").strip())
            issue["masthead"].append(entry)
            staff[entry[0]].append((issue, entry[1]))
        issues.append(issue)
    return items, issues, articles, staff


# ---------------------------------------------------------------- html
def built_at():
    now = datetime.datetime.now(zoneinfo.ZoneInfo("America/Los_Angeles"))
    return (f'<time datetime="{now.isoformat(timespec="minutes")}">{MONTHS[now.month]} {now.day}, {now.year}, '
            f'{now.strftime("%-I:%M %p %Z")}</time>')


STAMP = built_at()
NAV = [("issues.html", "Issues"), ("topics.html", "Topics"), ("categories.html", "Categories"),
       ("writers.html", "Writers"), ("people.html", "People covered"), ("later.html", "1953–1999"), ("about.html", "About")]
written = []


PLATE = '<span class="of">Bulletin of the</span> <span class="name">Atomic Scientists</span> <span class="ex">Explorer</span>'


def page(path, title, body, *, here="", desc=DESC, search_box=True, script="", brand=True, post_to=""):
    rel = "../" * path.count("/")
    current = ' aria-current="page"'
    nav = "".join(f'<a href="{rel}{h}"{current if h == here else ""}>{t}</a>' for h, t in NAV)
    find = (f'<form class="topfind" action="{rel}search.html" method="get" role="search" aria-label="All issues">'
            f'<label class="vh" for="topq">Search all issues</label>'
            f'<input id="topq" name="q" type="search" placeholder="Search all issues" autocomplete="off">'
            f'<button>Search</button></form>') if search_box else ""
    full = title if title == TITLE else f"{title} · {TITLE}"
    a11y = f"<p>{E(A11Y_FILE.read_text().strip())}</p>" if A11Y_FILE.exists() else ""
    band = f'<nav aria-label="Site"><div class="wrap">{nav}</div></nav>' if brand else f'<nav aria-label="Site">{nav}</nav>'
    home = f'<a class="brand" href="{rel}index.html">{PLATE}</a>' if brand else ""
    out = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-src https://archive.org; form-action 'self'{post_to}; base-uri 'none'">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{E(full)}</title>
<meta name="description" content="{E(desc)}">
<link rel="icon" href="{rel}img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{rel}assets/style.css">
<script src="{rel}assets/app.js" defer></script>{f'<script src="{rel}{script}" defer></script>' if script else ""}
</head>
<body class="c-{path.split("/")[0].removesuffix(".html")}" data-root="{rel}">
<a class="skip" href="#main">Skip to content</a>
<header class="top{" inner" if brand else ""}">
<div class="wrap">
<a class="ia" href="https://archive.org/"><img src="{rel}img/internet-archive.png" alt="Internet Archive" width="36" height="36"></a>
{home}
{"" if brand else band}
{find}
</div>
{band if brand else ""}
</header>
<main id="main" class="wrap">
{body}
</main>
<footer>
<div class="wrap">
<p>A Wayback Machine Labs experiment, Internet Archive. Not published by or affiliated with the Bulletin of the Atomic Scientists.</p>
<p>Scans from the <a href="{COLLECTION}">serials microfilm collection</a> at the <a href="https://archive.org/">Internet Archive</a>. Made by Claude at the direction of Mark Graham; <a href="{rel}about.html">how it was made</a>.</p>
<p>Feedback? <a href="mailto:info@archive.org?subject={quote(TITLE)}">Email us</a></p>
{a11y}<p>Last updated {STAMP}</p>
</div>
</footer>
</body>
</html>
"""
    target = DOCS / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(out)
    written.append(path)


def scan(ident, leaf=None):
    return f"https://archive.org/details/{ident}" + (f"/page/n{leaf}/mode/2up" if leaf is not None else "")


def read_link(ident, leaf, text, label, cls="read"):
    return (f'<a class="{cls}" href="{scan(ident, leaf)}" data-item="{E(ident)}" data-leaf="{leaf}" '
            f'data-label="{E(label)}">{text}</a>')


def writer_links(names, rel):
    return ", ".join(f'<a href="{rel}writers/{slug(n)}.html">{E(n)}</a>' for n in names)


def article_li(a, rel, *, with_issue=True, h="h2"):
    i = a["issue"]
    by = f'<p class="by">By {writer_links(a["authors"], rel)}</p>' if a["authors"] else ""
    meta = [f'<a class="cat" href="{rel}categories/{slug(a["category"])}.html">{E(a["category"])}</a>']
    meta += [f'<a class="tag" href="{rel}topics/{slug(t)}.html">{E(t)}</a>' for t in a["topics"]]
    where = (f'<a href="{rel}issues/{i["slug"]}.html">{E(i["label"])}</a>' if with_issue
             else E(a["department"]))
    label = f'{a["title"]}, {i["label"]}'
    return (f'<li class="art" data-year="{i["year"]}">'
            f'<{h}>{read_link(i["id"], a["leaf"], E(a["title"]), label)}</{h}>{by}'
            f'<p class="sum">{E(a["summary"])}</p>'
            f'<p class="meta">{f"<span>{where}</span>" if where else ""}{"".join(meta)}</p></li>')


def filtered_list(arts, rel, *, noun="article"):
    """A list of articles, newest year groups in reading order, with in-page filtering."""
    years = sorted({a["issue"]["year"] for a in arts})
    options = "".join(f'<option value="{y}">{y}</option>' for y in years)
    tools = (f'<form class="filter" data-filter role="search" aria-label="This list" hidden>'
             f'<label>Filter this list <input type="search" name="f" autocomplete="off"></label>'
             f'<label>Year <select name="y"><option value="">All years</option>{options}</select></label>'
             f'<label>Order <select name="o"><option value="old">Oldest first</option>'
             f'<option value="new">Newest first</option></select></label>'
             f'<p class="count" role="status">{plural(len(arts), noun)}</p></form>') if len(arts) > 6 else ""
    return tools + '<ul class="arts" data-list>' + "".join(article_li(a, rel) for a in arts) + "</ul>"


def histogram(arts, years, label):
    counts = Counter(a["issue"]["year"] for a in arts)
    top = max(counts.values(), default=1)
    bars = "".join(f'<li><span class="n">{counts[y]}</span><span class="bar h{round(20 * counts[y] / top)}"></span>'
                   f'<span class="y">{y}</span></li>' for y in years)
    return f'<ol class="hist" aria-label="{E(label)} by year">{bars}</ol>'


def cover_card(i, rel):
    return (f'<li><a href="{rel}issues/{i["slug"]}.html">'
            f'<img src="{rel}img/covers/{i["id"]}.jpg" alt="" width="300" height="{i["cover_h"]}" loading="lazy">'
            f'<strong>{E(i["label"])}</strong><span>{E(i["cover"])}</span></a></li>')


# ---------------------------------------------------------------- pages
def build_site(items, issues, articles, staff):
    years = sorted({i["year"] for i in issues})
    topics, cats, writers, covered = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    for a in articles:
        for t in a["topics"]:
            topics[t].append(a)
        cats[a["category"]].append(a)
        for w in a["authors"]:
            writers[w].append(a)
        for p in a["people"]:
            covered[p].append(a)
    for names in (writers, staff):
        clash = defaultdict(set)
        for n in names:
            clash[slug(n)].add(n)
        bad = [sorted(v) for v in clash.values() if len(v) > 1]
        if bad:
            raise SystemExit(f"add to data/aliases.tsv, same page address: {bad}")
    everyone = sorted(set(writers) | set(staff), key=surname)
    topic_order = sorted(topics, key=lambda t: (-len(topics[t]), t))
    shelf = "".join(f'<h3 id="y{y}">{y}</h3><ul class="covers">'
                    + "".join(cover_card(i, "") for i in issues if i["year"] == y) + "</ul>" for y in years)
    jump = '<p class="jump">Jump to: ' + " ".join(f'<a href="#y{y}">{y}</a>' for y in years) + "</p>"

    # front page, laid out like a 1984 cover: nameplate and lead story, a rail of teasers, then the issue index
    def teaser(cls, heading, rows, href, more):
        return (f'<section class="teaser {cls}"><h2><span>{heading}</span></h2><ol>{rows}</ol>'
                f'<p class="more"><a href="{href}">{more}</a></p></section>')

    def counted(href, text, n):
        return f'<li><a href="{href}">{E(text)}</a> <span>{n}<span class="vh"> articles</span></span></li>'

    top_writers = sorted(writers, key=lambda w: (-len(writers[w]), surname(w)))[:7]
    rail = (teaser("yellow", "Topics",
                   "".join(counted(f"topics/{slug(t)}.html", t, len(topics[t])) for t in topic_order[:8]),
                   "topics.html", f"All {len(topics)} topics")
            + teaser("coral", "Frequent writers",
                     "".join(counted(f"writers/{slug(w)}.html", w, len(writers[w])) for w in top_writers),
                     "writers.html", f"All {len(writers):,} writers"))
    def slashes(cls, ident, heading, links):
        """A run of links set off by slashes, as on the 1987-89 covers."""
        return (f'<div class="slashes {cls}"><strong id="{ident}">{heading}</strong><ul aria-labelledby="{ident}">'
                + "".join(f'<li><a href="{h}">{E(t)}</a></li>' for h, t in links) + "</ul></div>")

    tries = slashes("try", "l-try", "Try", [(f"search.html?q={quote(q)}", q) for q in
                                            ("Hiroshima", "Baruch plan", "Lilienthal", "hydrogen", "loyalty", "civil defense")])
    kinds = slashes("kinds", "l-kinds", "Browse by category",
                    [(f"categories/{slug(c)}.html", c) for c in CATEGORIES if c in cats])

    def chip(i):
        small = f'img/thumbs/{i["id"]}.jpg'
        if not (DOCS / small).exists():  # harvest.py fetches these; the full cover does until then
            small = f'img/covers/{i["id"]}.jpg'
        return (f'<li><a{" class=on" if i is issues[0] else ""} href="issues/{i["slug"]}.html" data-cover="img/covers/{i["id"]}.jpg" data-h="{i["cover_h"]}" '
                f'data-label="{E(i["label"])}" data-line="{E(i["cover"])}">'
                f'<img src="{small}" alt="" width="24" height="32" loading="lazy">'
                f'{MONTHS[int(i["date"][5:7])][:3]}{" " + str(int(i["date"][8:10])) if i["volume"] == "1" else ""}<span class="vh"> {i["year"]}: {E(i["cover"])}</span></a></li>')

    rows = "".join(f'<div class="yr"><h3 id="y{y}">{y}</h3><ul>'
                   + "".join(chip(i) for i in issues if i["year"] == y) + "</ul></div>" for y in years)
    first = issues[0]
    body = f"""<div class="front">
<div class="lead">
<h1 class="plate">{PLATE}</h1>
<p class="dateline">{E(first["label"])} to {E(issues[-1]["label"])} <span>{len(issues)} issues</span> <span>{len(articles):,} articles</span></p>
<div class="story">
<div>
<p class="kicker"><span>The scientists who built the bomb, writing about what to do with it</span></p>
<form class="find" action="search.html" method="get" role="search">
<label for="q">Search every article and every page</label>
<div><input id="q" name="q" type="search" autocomplete="off"><button>Search</button></div>
</form>
{tries}
{kinds}
<p class="extra"><button type="button" class="surprise" data-random hidden>Surprise me with an article</button> <span>Scans from the <a href="{COLLECTION}">Internet Archive</a></span></p>
</div>
<svg class="dial" viewBox="0 0 100 100" aria-hidden="true"><g class="dot"><circle cx="88" cy="12" r="7"/><circle cx="48" cy="22.7" r="7"/><circle cx="18.7" cy="52" r="7"/><circle cx="8" cy="92" r="7"/></g><path class="minute" transform="rotate(-18 88 92)" d="M84.5 96V30l3.5-8 3.5 8v66z"/><path class="hour" d="M82 98V46l6-10 6 10v52z"/></svg>
</div>
</div>
<div class="rail">{rail}</div>
</div>
<section class="index" aria-labelledby="h-issues">
<div class="indexhead"><h2 id="h-issues">Issues</h2><p><a href="issues.html">See all {len(issues)} covers</a> </p></div>
<div class="indexbody">
<div class="years">{rows}</div>
<a class="preview" href="issues/{first["slug"]}.html" aria-hidden="true" tabindex="-1"><img src="img/covers/{first["id"]}.jpg" alt="" width="300" height="{first["cover_h"]}"><strong>{E(first["label"])}</strong><span>{E(first["cover"])}</span></a>
</div>
</section>"""
    page("index.html", TITLE, body, search_box=False, brand=False)

    indexes = sorted((i for i in items if i.endswith("_index")), key=lambda i: int(items[i]["volume"]))
    index_links = ", ".join(read_link(i, 0, f"Volume {items[i]['volume']}", f"Index to volume {items[i]['volume']}", "read") for i in indexes)
    body = f"""<h1>Issues</h1>
<p class="lede">{plural(len(issues), "issue")}, {issues[0]["label"]} to {issues[-1]["label"]}. Choose a cover to see what is inside.</p>
{jump}{shelf.replace("<h3 ", "<h2 ").replace("</h3>", "</h2>")}
<h2>The printed indexes</h2>
<p>{index_links}. Their pages are included in the page search.</p>"""
    page("issues.html", "Issues", body, here="issues.html")

    for n, i in enumerate(issues):
        prev = f'<a href="{issues[n - 1]["slug"]}.html" rel="prev">← {E(issues[n - 1]["label"])}</a>' if n else "<span></span>"
        nxt = (f'<a href="{issues[n + 1]["slug"]}.html" rel="next">{E(issues[n + 1]["label"])} →</a>'
               if n + 1 < len(issues) else "<span></span>")
        masthead = "".join(
            f'<li><a href="../writers/{slug(p)}.html">{E(p)}</a> <span>{E(r)}</span></li>' for p, r in i["masthead"])
        start = read_link(i["id"], 0, "Read the whole issue", i["label"], "button")
        body = f"""<nav class="pager" aria-label="Neighboring issues">{prev}{nxt}</nav>
<div class="issuehead">
<img src="../img/covers/{i["id"]}.jpg" alt="First page of the Bulletin of the Atomic Scientists, {E(i["label"])}" width="300" height="{i["cover_h"]}">
<div><h1>{E(i["label"])}</h1>
<p class="vol">Volume {E(i["volume"])}, number {E(i["issue"])}</p>
<p class="covertitle">{E(i["cover"])}</p>
<p>{E(i["about"])}</p>
<p>{start}</p>
<p><a href="{scan(i["id"])}">View on archive.org</a> · <a href="https://archive.org/download/{i["id"]}">Download</a></p>
</div></div>
<h2>In this issue</h2>
<ul class="arts">{"".join(article_li(a, "../", with_issue=False, h="h3") for a in i["articles"])}</ul>
{f'<details class="masthead"><summary>Who made this issue ({len(i["masthead"])})</summary><ul>{masthead}</ul></details>' if masthead else ""}"""
        page(f"issues/{i['slug']}.html", i["label"], body, here="issues.html",
             desc=f"Bulletin of the Atomic Scientists, {i['label']}: {i['about']}")

    cards = "".join(
        f'<li><h2><a href="topics/{slug(t)}.html">{E(t)}</a></h2><p>{plural(len(topics[t]), "article")}</p>'
        f'{histogram(topics[t], years, t)}</li>' for t in sorted(topics))
    page("topics.html", "Topics", f"""<h1>Topics</h1>
<p class="lede">What the magazine wrote about. Each chart shows how often the subject came up, year by year.</p>
<ul class="cards">{cards}</ul>""", here="topics.html")
    for t, arts in topics.items():
        who = Counter(w for a in arts for w in a["authors"]).most_common(10)
        near = Counter(x for a in arts for x in a["topics"] if x != t).most_common(6)
        body = f"""<p class="crumb"><a href="../topics.html">Topics</a></p><h1>{E(t)}</h1>
<p class="lede">{plural(len(arts), "article")} in {plural(len({a["issue"]["id"] for a in arts}), "issue")}.</p>
{histogram(arts, years, t)}
{f'<p class="near">Written most often by: {", ".join(f"""<a href="../writers/{slug(w)}.html">{E(w)}</a> ({c})""" for w, c in who)}</p>' if who else ""}
{f'<p class="near">Often discussed with: {", ".join(f"""<a href="{slug(x)}.html">{E(x)}</a>""" for x, _ in near)}</p>' if near else ""}
{filtered_list(arts, "../")}"""
        page(f"topics/{slug(t)}.html", t, body, here="topics.html", desc=f"Bulletin articles about {t}, 1945-1952.")

    cards = ""
    for c in [c for c in CATEGORIES if c in cats]:
        deps = Counter(a["department"] for a in cats[c] if a["department"]).most_common(5)
        cards += (f'<li><h2><a href="categories/{slug(c)}.html">{E(c)}</a></h2><p>{plural(len(cats[c]), "article")}</p>'
                  f'{histogram(cats[c], years, c)}'
                  + (f'<p class="deps">Columns: {E(", ".join(d for d, _ in deps))}</p>' if deps else "") + "</li>")
    page("categories.html", "Categories", f"""<h1>Categories</h1>
<p class="lede">The kinds of writing in the magazine, from features to letters.</p>
<ul class="cards">{cards}</ul>""", here="categories.html")
    for c, arts in cats.items():
        body = f"""<p class="crumb"><a href="../categories.html">Categories</a></p><h1>{E(c)}</h1>
<p class="lede">{plural(len(arts), "article")}.</p>{histogram(arts, years, c)}{filtered_list(arts, "../")}"""
        page(f"categories/{slug(c)}.html", c, body, here="categories.html", desc=f"Bulletin of the Atomic Scientists: {c}.")

    # writers and staff
    letters = defaultdict(list)
    for p in everyone:
        first = unicodedata.normalize("NFKD", surname(p)[0]).encode("ascii", "ignore").decode()[:1].upper()
        letters[first if first.isalpha() else "#"].append(p)

    def person_li(p):
        n = len(writers.get(p, []))
        roles = sorted({r for _, r in staff.get(p, []) if r})
        note = plural(n, "article") if n else ", ".join(roles[:2]) or "Staff"
        return (f'<li data-count="{n}" data-kind="{"writer" if n else "staff"}">'
                f'<a href="writers/{slug(p)}.html">{E(p)}</a> <span>{E(note)}</span></li>')

    az = "".join(f'<section class="letter"><h2 id="l{k.replace("#", "num")}">{k}</h2><ul class="names">'
                 + "".join(person_li(p) for p in v) + "</ul></section>" for k, v in sorted(letters.items()))
    body = f"""<h1>Writers</h1>
<p class="lede">{plural(len(writers), "writer")} with bylines, and the editors, artists and staff named in the magazine.</p>
<form class="filter" data-names role="search" aria-label="Names on this page" hidden>
<label>Find a name <input type="search" name="f" autocomplete="off"></label>
<label>Show <select name="k"><option value="">Everyone</option><option value="writer">Writers only</option><option value="staff">Staff without bylines</option></select></label>
<label>Order <select name="o"><option value="az">A to Z</option><option value="count">Most articles</option></select></label>
<p class="count" role="status">{plural(len(everyone), "name")}</p></form>
<p class="jump">{" ".join(f'<a href="#l{k.replace("#", "num")}">{k}</a>' for k in sorted(letters))}</p>
<ul class="names ranked" hidden></ul>
{az}"""
    page("writers.html", "Writers", body, here="writers.html")
    for p in everyone:
        arts = writers.get(p, [])
        roles = defaultdict(list)
        for i, r in staff.get(p, []):
            roles[r or "Staff"].append(i)
        role_html = "".join(
            f'<li><strong>{E(r)}</strong>: {plural(len(v), "issue")}, <a href="../issues/{v[0]["slug"]}.html">{E(v[0]["label"])}</a>'
            + (f' to <a href="../issues/{v[-1]["slug"]}.html">{E(v[-1]["label"])}</a>' if len(v) > 1 else "") + "</li>"
            for r, v in roles.items())
        about_top = Counter(t for a in arts for t in a["topics"]).most_common(6)
        with_ = Counter(w for a in arts for w in a["authors"] if w != p).most_common(8)
        body = f"""<p class="crumb"><a href="../writers.html">Writers</a></p><h1>{E(p)}</h1>
<p class="lede">{plural(len(arts), "article") if arts else "Named in the magazine’s staff box"}.</p>
{f'<ul class="roles">{role_html}</ul>' if roles else ""}
{f'<p class="near">Wrote about: {", ".join(f"""<a href="../topics/{slug(t)}.html">{E(t)}</a> ({c})""" for t, c in about_top)}</p>' if about_top else ""}
{f'<p class="near">Shared bylines with: {writer_links([w for w, _ in with_], "../")}</p>' if with_ else ""}
<p class="near">Look further: <a href="../search.html?q={quote(chr(34) + p + chr(34))}">mentions in the magazine</a> · <a href="https://archive.org/search?query={quote(chr(34) + p + chr(34))}">search all of the Internet Archive</a></p>
{filtered_list(arts, "../") if arts else ""}"""
        page(f"writers/{slug(p)}.html", p, body, here="writers.html", desc=f"{p} in the Bulletin of the Atomic Scientists.")

    order = sorted(covered, key=lambda p: (-len(covered[p]), surname(p)))
    rows = "".join(
        f'<li><details><summary>{E(p)} <span>{plural(len(covered[p]), "article")}</span></summary><ul>'
        + "".join(f'<li>{read_link(a["issue"]["id"], a["leaf"], E(a["title"]), a["title"])} '
                  f'<span>{E(a["issue"]["label"])}</span></li>' for a in covered[p])
        + (f'</ul><p><a href="writers/{slug(p)}.html">Articles by {E(p)}</a></p></details></li>'
           if p in writers else "</ul></details></li>") for p in order)
    page("people.html", "People covered", f"""<h1>People covered</h1>
<p class="lede">People the articles are about or who are interviewed in them. Most mentioned first.</p>
<form class="filter" data-names role="search" aria-label="Names on this page" hidden><label>Find a name <input type="search" name="f" autocomplete="off"></label>
<p class="count" role="status">{plural(len(order), "name")}</p></form>
<ul class="people">{rows}</ul>""", here="people.html")

    topic_opts = "".join(f'<option>{E(t)}</option>' for t in sorted(topics))
    cat_opts = "".join(f'<option>{E(c)}</option>' for c in CATEGORIES if c in cats)
    year_opts = "".join(f'<option>{y}</option>' for y in years)
    page("search.html", "Search", f"""<h1>Search</h1>
<form class="find" id="searchform" role="search" action="search.html" method="get">
<label for="sq">Words or a name. Put a phrase in "quotes" to match article records exactly.</label>
<div><input id="sq" name="q" type="search" autocomplete="off"><button>Search</button></div>
<fieldset><legend>Narrow the results</legend>
<label>Topic <select name="topic"><option value="">All topics</option>{topic_opts}</select></label>
<label>Category <select name="category"><option value="">All categories</option>{cat_opts}</select></label>
<label>Year <select name="year"><option value="">All years</option>{year_opts}</select></label>
</fieldset>
</form>
<noscript><p>Search needs JavaScript. You can still browse <a href="issues.html">issues</a>, <a href="topics.html">topics</a>, <a href="categories.html">categories</a> and <a href="writers.html">writers</a>.</p></noscript>
<p id="status" role="status"></p>
<section id="hits" aria-labelledby="h-art" hidden><h2 id="h-art">Articles</h2><ul class="arts"></ul>
<button type="button" id="more" hidden>Show more articles</button></section>
<section id="pages" aria-labelledby="h-pag" hidden><h2 id="h-pag">Words on the page</h2>
<p>Pages whose scanned text has all of your words. Choose a page number to read it.</p><ul class="pagehits"></ul></section>""",
         here="search.html", search_box=False, script="assets/search.js")

    body = f"""<h1>About</h1>
<p class="lede">{TITLE} is a way into the first seven years of the <em>Bulletin of the Atomic Scientists</em>, begun in Chicago in December 1945 by scientists who had worked on the atomic bomb.</p>
<h2>The project</h2>
<p>Built so that students, researchers and anyone curious can find what the magazine said, who said it, and read it on the page. It is not published by or affiliated with the Bulletin of the Atomic Scientists, and the magazine’s text and pages remain the work of their rights holders.</p>
<h2>Source of materials</h2>
<p>Microfilm scans in the Internet Archive’s <a href="{COLLECTION}">Bulletin of the Atomic Scientists collection</a>. Every article links to its page in the scan.</p>
<h2>Dates covered</h2>
<p>{issues[0]["label"]} to {issues[-1]["label"]}: {plural(len(issues), "issue")} (volumes 1 to 8) and {plural(len(articles), "article")}, plus the printed indexes to volumes 5 to 8.</p>
<h2>Topics covered</h2>
<p>International control of atomic energy, the Atomic Energy Commission, the Soviet Union, world government, secrecy and loyalty, civil defense, science policy and more. See <a href="topics.html">all topics</a>.</p>
<h2>When the numbers were taken</h2>
<p>From the collection as it was on the date in the footer.</p>
<h2>What is left out</h2>
<p>1953 and later are not indexed here; for 1953 to 1999 there are <a href="later.html">links to Google Books</a>. Advertisements are not in the article index. The microfilm is black and white, so the magazine’s colors are not shown in the scans. The colors of this site are taken from the magazine’s covers of 1950, which were printed in one flat color that changed with each issue; here a color marks a section of the site, not the color of any one issue.</p>
<h2>How it was built</h2>
<p>A program written in Python builds plain HTML, CSS and JavaScript pages from the items’ records and the text read from the scans by optical character recognition (OCR), which the Internet Archive ran when the pages were scanned. The page search records which words are on which page; it does not copy the text. Article titles, bylines, categories, topics and the short summaries were compiled by Claude, an AI model, reading that text. They can contain mistakes. The scanned page is the authority, and we welcome corrections.</p>
<p>This site was made by Claude, an AI model made by Anthropic, working in Claude Code at the direction of Mark Graham (Internet Archive). Mark Graham decided what it should be and what it should cover; Claude did the research and wrote the code.</p>
<h2>Data</h2>
<p><a href="data/articles.csv">Download the article index</a> (CSV).</p>
<h2>Keyboard</h2>
<p>Every control works with the keyboard. <kbd>Esc</kbd> or the Close button closes the page viewer.</p>
<h2>Accessibility</h2>
<p>{E(A11Y_FILE.read_text().strip()) if A11Y_FILE.exists() else "Tested with automated tools; not yet tested with people who use assistive technology."} If something does not work for you, please email info@archive.org.</p>
<h2>Web archives</h2>
<p>Web archives are welcome to capture this site. If your crawler has trouble capturing it, contact info@archive.org.</p>"""
    decades = "".join(
        f'<li><a href="https://books.google.com/books?id=sgsAAAAAMBAJ&amp;source=gbs_all_issues_r&amp;cad=1&amp;atm_aiy={d}'
        f'#all_issues_anchor">Issues of the {d}s on Google Books</a></li>' for d in (1950, 1960, 1970, 1980, 1990))
    ranges = "".join(
        f'<option value="bkt:m,cdr:1,cd_min:1/1/{a},cd_max:12/31/{b}">{t}</option>'
        for t, a, b in [("1953 to 1999", 1953, 1999), ("1953 to 1959", 1953, 1959)]
        + [(f"{d}s", d, d + 9) for d in (1960, 1970, 1980, 1990)])
    later = f"""<h1>1953 to 1999</h1>
<p class="lede">These years are not part of this explorer’s index. You can search and read them on Google Books.</p>
<form class="find" action="https://www.google.com/search" method="get" role="search" aria-label="Google Books, 1953 to 1999">
<input type="hidden" name="tbm" value="bks">
<input type="hidden" name="as_epq" value="Bulletin of the Atomic Scientists">
<label for="gq">Search these years on Google Books</label>
<div><input id="gq" name="q" type="search" required autocomplete="off"><button>Search Google Books</button></div>
<fieldset><legend>Narrow the dates</legend><label>Years <select name="tbs">{ranges}</select></label></fieldset>
</form>
<p>Results come from Google, not from this site. They can include other magazines that mention the Bulletin, so check the title of each result.</p>
<h2>Browse issue by issue</h2>
<ul>{decades}</ul>
<p>1945 to 1952 can be searched and browsed here: <a href="issues.html">see the issues</a>.</p>"""
    page("later.html", "1953 to 1999", later, here="later.html", post_to=" https://www.google.com",
         desc="Where to search and read the Bulletin of the Atomic Scientists from 1953 to 1999.")

    page("about.html", "About", body, here="about.html")

    page("404.html", "Page not found", "<h1>Page not found</h1><p>Try the <a href='index.html'>front page</a>.</p>",
         search_box=False)
    # 404 is served at any depth, so its links must be absolute
    p404 = DOCS / "404.html"
    p404.write_text(re.sub(r'(href|src)="(?!https:|mailto:|#|/)', rf'\1="{BASE}', p404.read_text()))
    return years


def build_data(items, issues, articles):
    data = DOCS / "data"
    shutil.rmtree(data, ignore_errors=True)
    (data / "words").mkdir(parents=True)
    indexes = sorted(i for i in items if i.endswith("_index"))
    ids = [i["id"] for i in issues] + indexes
    listed = [[i["id"], i["label"], i["slug"], i["year"]] for i in issues]
    listed.extend([i, f"Index to volume {items[i]['volume']}", "", 1944 + int(items[i]["volume"])] for i in indexes)
    rows = [[listed_n, a["leaf"], a["title"], a["authors"], a["category"], a["topics"], a["summary"], a["people"],
             a["department"], a["mentions"]]
            for listed_n, i in enumerate(issues) for a in i["articles"]]
    (data / "articles.json").write_text(json.dumps({"issues": listed, "articles": rows}, ensure_ascii=False,
                                                   separators=(",", ":")))
    with open(data / "articles.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["issue", "date", "title", "authors", "department", "category", "topics", "summary", "url"])

        def safe(s):  # no spreadsheet formulas
            return "'" + s if s[:1] in "=+-@" else s
        for a in articles:
            i = a["issue"]
            out.writerow([safe(x) for x in [i["label"], i["date"], a["title"], "; ".join(a["authors"]),
                                            a["department"], a["category"], "; ".join(a["topics"]), a["summary"],
                                            scan(i["id"], a["leaf"])]])

    # word -> pages. Only which words are on which page: the text itself is not copied.
    index, printed = defaultdict(set), {}
    for n, ident in enumerate(ids):
        path = ROOT / "raw" / f"{ident}.xml"
        for leaf, obj in enumerate(ET.parse(path).getroot().iter("OBJECT")):  # nosec B314
            words = [w.text or "" for w in obj.iter("WORD")]
            text = re.sub(r"(\w)[-¬] (\w)", r"\1\2", " ".join(words))
            text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower().replace("'", "")
            for word in set(re.findall(r"[a-z0-9]{3,24}", text)):
                if word not in STOP:
                    index[word].add(n * 1000 + leaf)
        printed[n] = True
    shards = defaultdict(dict)
    for word, pages in index.items():
        ordered = sorted(pages)
        shards[word[:2]][word] = [b - a for a, b in zip([0] + ordered, ordered)]
    for key, words in shards.items():
        (data / "words" / f"{key}.json").write_text(json.dumps(words, separators=(",", ":"), sort_keys=True))
    (data / "shards.json").write_text(json.dumps(sorted(shards)))
    print(f"{len(index):,} words in {len(shards)} shards")


def main():
    items, issues, articles, staff = load()
    for sub in ("issues", "topics", "categories", "writers"):
        shutil.rmtree(DOCS / sub, ignore_errors=True)
    build_site(items, issues, articles, staff)
    build_data(items, issues, articles)
    urls = "".join(f"<url><loc>{BASE}{'' if p == 'index.html' else p}</loc></url>\n"
                   for p in written if p != "404.html")
    (DOCS / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      f"{urls}</urlset>\n")
    (DOCS / ".nojekyll").write_text("")
    print(f"{len(issues)} issues, {len(articles)} articles, {len(written)} pages")


if __name__ == "__main__":
    main()
