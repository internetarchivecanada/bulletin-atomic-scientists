# Explorer validation report: Bulletin of the Atomic Scientists Explorer

- Live: https://internetarchivecanada.github.io/bulletin-atomic-scientists/
- Date: 2026-12-28, commit `27f8a60` (1945–1952, 82 issues, restyled after the magazine's covers). Details: `security-accessibility-checks.md`.
- Pages checked: 15 views (the 1953–1999 page, front page, search with and without a query, issues, two issues, topics, one topic, categories, one category, writers, one writer, people, about).

| Category | Must fix |
|---|---:|
| Accessibility | 0 |
| Security | 0 |
| Code validity | 0 |
| Best practices: missing element | not checked (the design checker was not run) |

**Found and fixed during the run:** in the redesign, a decorative layer behind the menu band stopped the contrast test from reading the links' background, so the band was rebuilt as a real element; sideways scrolling at 320 px; page-number links whose accessible name did not start with the visible number; 19 px link targets on People covered; identifiers not checked before being used as file names.

**Looked at, not failing:** one "SQL injection" note from bandit on the 1953–1999 page is a false positive (it builds HTML from fixed year numbers; there is no database); two "no integrity hash" notes are for the site's own files on 404.html.

**Not done:** testing with people who use assistive technology; the controls inside archive.org's page viewer.
