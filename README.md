# scienceon-items

The seeder half of a two-stage ArchiveTeam-style project for
[scienceon.kisti.re.kr](https://scienceon.kisti.re.kr/) (ScienceON).
[`scienceon-grab`](https://github.com/snavorious/scienceon-grab)'s
`pipeline.py` is stage two: it consumes `article:<cn>` items a tracker
hands it. This is stage one.

## Why this, why now

See `scienceon-grab`'s own README for the full story: ArchiveBot's normal
recursive crawl of ScienceON can never reach the site's real PDFs (the
final download url only ever exists as a JavaScript string one page
removed from anything resembling a link), confirmed by directly
reproducing the real three-hop request chain by hand. `scienceon-grab`
replicates that chain directly; this seeder supplies the article ids it
needs.

## Discovery vector

Unlike this warrior family's `kci-items`/`rpgmakerweb-items` siblings,
ScienceON publishes **no public sitemap at all** (confirmed live:
`/sitemap.xml` 404s, `robots.txt` names none), and its real, official
Open API (https://scienceon.kisti.re.kr/por/oapi/openApi.do) requires an
institutional-user account and an issued API key/Client ID -- not
something an anonymous community warrior script can obtain or share.

So, the same situation this warrior family's `ogauploader-items` sibling
faced for a brand-new site with no listing at all: this tool bootstraps
from whatever the Internet Archive's own Wayback Machine CDX index
already knows about -- confirmed live, **roughly 90,000 distinct article
ids** (real crawl history for the article *pages*; the exact same CDX
check filtered to `mimetype:application/pdf` confirms zero real PDF
captures, which is the actual gap `scienceon-grab` exists to close).

```
python3 scienceon_items.py --survey
python3 scienceon_items.py --out items.txt --state state.json
python3 scienceon_items.py --out items.txt --state state.json \
    --extra-ids known_ids.txt
```

`--state` tracks which article ids have already been seeded, so a re-run
against an unchanged CDX result emits nothing new. `--extra-ids` accepts
a text file of manually-collected ids (one per line) -- for example, ids
harvested from a `koreascience.kr` ArchiveBot job's own crawled urls:
that site's `JAKO`-prefixed article ids are the exact same KISTI-issued
identifier ScienceON itself uses, confirmed live (the identical `cn`
works on both sites).

**What this is not: a complete inventory of ScienceON.** `--survey`'s own
output states the real, current count plainly rather than implying a
completeness this method cannot have -- the real site very likely indexes
millions of articles, patents, reports, and theses; this seeder only ever
surfaces what has already, separately, been crawled by something else (or
been manually collected), not a true enumeration.

## Tests

```
python3 tests/test_items.py
```

Fully offline -- mocks every HTTP call.

## License

MIT.
