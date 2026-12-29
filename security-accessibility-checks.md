# Security and accessibility checks

**Status: passing.** All three checks passed on 2026-12-28 at commit `27f8a601ce`. Nothing is open. Advisory items below are optional.

| | |
|---|---|
| Explorer | https://github.com/internetarchivecanada/bulletin-atomic-scientists |
| Commit | `27f8a601ce` on `explorer-checks` |
| Date | 2026-12-28 |
| Pages checked | `docs/index.html`, `docs/search.html`, `docs/search.html?q=bomb`, `docs/later.html`, `docs/issues.html`, `docs/issues/1947-06-v3n6.html`, `docs/issues/1952-10-v8n7.html`, `docs/topics.html`, `docs/topics/soviet-union.html`, `docs/categories.html`, `docs/categories/editorials.html`, `docs/writers.html`, `docs/writers/eugene-rabinowitch.html`, `docs/people.html`, `docs/about.html` |
| Served from | repository root, served locally |
| Standard | WCAG 2.2 Level AA |
| Security references | OWASP Top 10:2025 and ASVS 5.0.0 |
| Tools | axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium |
| Reviewed by | Claude (claude-sonnet-5-6) via the explorer-checks skill |
| Skill version | 2026.11.30.1 |

## Summary

| Check | Result | Must fix | Needs review | Advisory |
|---|---|---:|---:|---:|
| Code validity | Pass | 0 | 0 | 0 |
| Code security | Pass | 0 | 0 | 2 |
| Accessibility (WCAG 2.2 AA) | Pass | 0 | 0 | 0 |

## Standards met

Checked December 28, 2026 at commit `27f8a601ce`, on the pages listed above:

- **WCAG 2.2 Level AA**: every Level A and AA success criterion, by automated tests and a manual review of each criterion (checklists under each check below).
- **WCAG 2.1 Level AA** and **WCAG 2.0 Level AA**, which WCAG 2.2 includes. 4.1.1 Parsing, dropped from 2.2 but still in 2.0 and 2.1, is covered by the code validity check (no HTML parse errors, no duplicate ids).
- These are the web content requirements of **Section 508** (US federal; WCAG 2.0 AA) and **EN 301 549** clause 9 (WCAG 2.1 AA).
- Security was checked against the OWASP Top 10:2025 risks and ASVS 5.0.0 chapters that apply to an explorer; each finding and checklist item names its category. That is not an ASVS verification at any level.

## What a pass means

Each check combines automated tools with a review of the code and pages against a written checklist. A pass means neither found anything open on the date and commit above. The standards are met as far as those checks can establish: it is a self-assessment, not third-party certification. Automated testing finds a minority of accessibility barriers. Testing with people who use assistive technology is still worth doing, and a change to the explorer needs a re-run.

## Code validity

No open items.

## Code security

No open items.

<details><summary>Manual checklist (11 pass, 0 fail, 10 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| No secrets | pass | Scanner found none; new repository. |
| Untrusted data is escaped | pass | build.py escapes data with E() or slug(); app.js and search.js use textContent and DOM nodes only. A markup string typed into search created no element. |
| URLs from data are safe | pass | Built from fixed archive.org prefixes and identifiers checked against a pattern. |
| Harvested data is validated | pass | load() checks identifiers, dates, numbers and categories; harvest.py now checks identifiers before writing files. |
| Third-party code is pinned | pass | No third-party code. |
| No mixed content | pass | No http: resources. |
| Dependencies are pinned and maintained | pass | Python standard library only. |
| Dependencies have no known vulnerabilities | pass | No dependencies. |
| Third parties a visitor's browser contacts | pass | archive.org when a scan is opened; google.com and books.google.com only when the visitor submits the 1953-1999 search or follows a link. |
| What Pages publishes | pass | Public repository; docs/ holds the site and its indexes only. |
| Server input is validated | n/a | Static site: no server, contributions or uploads. |
| Response headers reflect no CR or LF | n/a | Static site: no server, contributions or uploads. |
| Configuration is safe to serve | n/a | Static site: no server, contributions or uploads. |
| Errors are handled and do not leak | n/a | Static site: no server, contributions or uploads. |
| Commands built from data | n/a | Static site: no server, contributions or uploads. |
| Who can write | n/a | Static site: no server, contributions or uploads. |
| Fetches of submitted URLs | n/a | Static site: no server, contributions or uploads. |
| Scope of writes | n/a | Static site: no server, contributions or uploads. |
| Limits | n/a | Static site: no server, contributions or uploads. |
| Model output is untrusted | pass | Claude-compiled records are escaped like other data. |
| Models are pinned | n/a | No model weights; no model runs in the site or build. |

</details>

<details><summary>Cleared on review (1)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `S-b61ceb` | Possible SQL injection vector through string-based query construction. | `build/build.py:508` | Not SQL: an f-string of HTML built from fixed year numbers. No database and no outside input. |

</details>

## Accessibility (WCAG 2.2 AA)

No open items.

<details><summary>Manual checklist (42 pass, 0 fail, 9 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| 1.1.1 Non-text content | pass | Covers in lists have alt="" beside a text label; the issue page image is described; the clock drawing is aria-hidden; each year chart shows its numbers as text. |
| 1.3.1 Info and relationships | pass | Real headings, lists, fieldset and labels on the search filters. |
| 1.3.2 Meaningful sequence | pass | DOM order follows reading order. |
| 1.4.1 Use of color | pass | Links are underlined or set in navigation; the current page is a black block in the menu band and has aria-current. Section colors repeat what the menu and heading already say. |
| 1.4.11 Non-text contrast | pass | Inputs have ink borders; the focus ring is black on every cover color (lowest 6:1, on the blue) and white on the dark page; chart bars are ink. The clock dots are decoration. |
| 1.4.4 Resize text / 1.4.12 Text spacing | pass | At 640x400 (200% zoom) and with WCAG text spacing: nothing clipped, no sideways scroll on 12 pages. |
| 1.4.10 Reflow | pass | No sideways scroll at 320 px after the nameplate fix. |
| 1.4.3 Contrast (minimum) | pass | axe-core light and dark contrast rules pass on all seven cover colors; text on a color is black in both modes. |
| 2.4.4 Link purpose | pass | Link text names its destination; page numbers carry the issue in their accessible name. |
| 2.4.6 Headings and labels | pass | Headings and labels describe their content. |
| 3.1.1 Language of page | pass | lang="en" on every page. |
| 2.1.1 Keyboard | pass | Links, buttons, form controls and details work from the keyboard; dialog opened and closed by keyboard. |
| 2.1.2 No keyboard trap | pass | Tab leaves the page viewer; Escape and Close work and focus returns. |
| 2.4.1 Bypass blocks | pass | Skip link and main landmark. |
| 2.4.3 Focus order | pass | Tab order follows the page; focus returns after the viewer closes; filtering keeps focus. |
| 2.4.7 Focus visible | pass | Outline seen on every tab stop (up to 70 per page). |
| 2.4.11 Focus not obscured | pass | No focused element was covered. |
| 2.5.8 Target size | pass | Targets measured; People covered links raised to 24 px. |
| 1.4.13 Content on hover or focus | pass | No hover or focus popups. |
| 2.2.2 Pause, stop, hide | pass | Nothing moves or updates on its own. |
| 3.2.2 On input | pass | Filters update results in place without moving focus. |
| 3.3.2 Labels or instructions | pass | Search box and filters have visible labels; the nameplate search box has a hidden label and a Search button. |
| 4.1.2 Name, role, value | pass | Native controls only; dialog and iframe are named. |
| 4.1.3 Status messages | pass | Result and filter counts use role="status". |
| 1.2.2 Captions | n/a | No audio or video. |
| 1.2.3 / 1.2.5 Audio description | n/a | No audio or video. |
| 1.4.2 Audio control | n/a | No sound. |
| 1.3.3 Sensory characteristics | pass | No instructions depend on shape, colour or position. |
| 1.3.4 Orientation | pass | No orientation lock. |
| 1.3.5 Identify input purpose | n/a | No fields about the visitor. |
| 1.4.5 Images of text | pass | Text is text; images are scans of archived pages. |
| 2.1.4 Character key shortcuts | pass | No single-key shortcuts. |
| 2.2.1 Timing adjustable | pass | No time limits. |
| 2.3.1 Three flashes or below threshold | pass | Nothing flashes. |
| 2.4.2 Page titled | pass | Each page has its own title. |
| 2.4.5 Multiple ways | pass | Navigation, lists and search. |
| 2.5.1 Pointer gestures | pass | No path gestures. |
| 2.5.2 Pointer cancellation | pass | Actions happen on click release. |
| 2.5.3 Label in name | pass | Accessible names begin with the visible text, after the page-number fix. |
| 2.5.4 Motion actuation | pass | No motion input. |
| 2.5.7 Dragging movements | pass | Nothing needs dragging. |
| 3.1.2 Language of parts | pass | No passages in other languages seen on the pages checked. |
| 3.2.1 On focus | pass | Focus changes nothing but the front page cover preview, which is decorative (aria-hidden). |
| 3.2.3 Consistent navigation | pass | Same navigation order on all pages. |
| 3.2.4 Consistent identification | pass | Same names for the same things. |
| 3.2.6 Consistent help | pass | Feedback link in the footer and About in the navigation. |
| 3.3.1 Error identification | n/a | No input can be in error; an empty result is stated. |
| 3.3.3 Error suggestion | n/a | No input errors. |
| 3.3.4 Error prevention (legal, financial, data) | n/a | Read only. |
| 3.3.7 Redundant entry | n/a | No multi-step process. |
| 3.3.8 Accessible authentication (minimum) | n/a | No sign-in. |

</details>

## Advisory (2)

Optional. These items never block a pass.

| Id | Check | Item | Where | Reference | Suggestion |
|---|---|---|---|---|---|
| `S-ed10ac` | security | Third-party link without integrity hash: internetarchivecanada.github.io/bulletin-atomic-scientists/assets/style.css | `docs/404.html:11` | A08:2025 · ASVS V3 | Pin an exact version and add integrity="sha384-..." crossorigin="anonymous", or vendor the file into the repository. |
| `S-bb588b` | security | Third-party script without integrity hash: internetarchivecanada.github.io/bulletin-atomic-scientists/assets/app.js | `docs/404.html:12` | A08:2025 · ASVS V3 | Pin an exact version and add integrity="sha384-..." crossorigin="anonymous", or vendor the file into the repository. |

<!-- explorer-checks:state {"passing": true, "date": "2026-12-28", "commit": "27f8a601cee5d59db60a54a9894cd9279040a17e", "open": [], "titles": {}} -->
