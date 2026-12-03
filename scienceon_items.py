#!/usr/bin/env python3
"""scienceon_items.py - the seeder half of a two-stage ArchiveTeam project.

`scienceon-grab`'s `pipeline.py` is stage two: it consumes `article:<cn>`
items a tracker hands it. This is stage one.

Discovery vector: unlike this warrior family's kci-grab/rpgmakerweb-grab
siblings, scienceon.kisti.re.kr publishes no public sitemap at all
(confirmed live: `/sitemap.xml` 404s, `robots.txt` names none) and its
real, official Open API (https://scienceon.kisti.re.kr/por/oapi/
openApi.do) requires an institutional-user account and an issued API
key/Client ID -- not something an anonymous community warrior script can
obtain or share. So, the same situation this warrior family's
ogauploader-items sibling faced for a brand-new site with no listing at
all: this tool bootstraps from whatever the Internet Archive's own
Wayback Machine CDX index already knows about (confirmed live: roughly
90,000 distinct article `cn` ids -- real IA crawl history for the
article PAGES, confirmed by the exact same CDX check to carry ZERO real
PDF captures, which is the actual gap this project exists to close), and
accepts a manually-collected `--extra-ids` file for anything else an
operator finds (e.g. `cn` ids are shared with this warrior family's
koreascience.kr sibling for the same underlying "JAKO"-prefixed journal
articles -- see that site's own `/article/<cn>.page` links, which an
ArchiveBot crawl of koreascience.kr will surface on its own).

WHAT THIS IS NOT: a complete inventory of ScienceON. `--survey`'s own
output states the real, current count plainly rather than implying a
completeness this method cannot have.

Item names are emitted in the format `grab/pipeline.py`'s `ResolveItem`
accepts, so the two halves are guaranteed to agree (tested by
tests/test_items.py):

    article:<cn>

Examples:
  # survey only: report how many distinct cn ids Wayback CDX currently
  # knows about, write nothing
  python3 scienceon_items.py --survey

  # produce an item list (resumable via --state)
  python3 scienceon_items.py --out items.txt --state state.json

  # fold in manually-collected ids too (e.g. harvested from a
  # koreascience.kr ArchiveBot job's own crawled urls)
  python3 scienceon_items.py --out items.txt --state state.json \\
      --extra-ids known_ids.txt
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
     "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
CDX_URL = "https://web.archive.org/cdx/search/cdx"
CN_RE = re.compile(r"[?;&]cn=([A-Za-z0-9]+)", re.IGNORECASE)
VALID_CN_RE = re.compile(r"^[A-Za-z0-9]+$")


def fetch(url, retries=4, timeout=60, backoff=3.0, log=print):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", "replace")
        except Exception as exc:
            last = exc
            log("retrying %s after %s" % (url, exc))
            if attempt + 1 < retries:
                time.sleep(backoff * (attempt + 1))
    raise RuntimeError("fetch failed for %s: %s" % (url, last))


def fetch_cdx_ids(log=print):
    """Every distinct `cn=<id>` the Wayback Machine's CDX index has ever
    captured for scienceon.kisti.re.kr's own article pages, oldest-
    timestamp-first within each id so a later uniqueness pass keeps the
    first-seen capture."""
    url = ("%s?url=scienceon.kisti.re.kr/srch/selectPORSrchArticle.do*"
          "&output=json&collapse=urlkey&fl=original,timestamp"
          "&limit=100000" % CDX_URL)
    text = fetch(url, log=log)
    try:
        rows = json.loads(text)
    except ValueError:
        log("CDX response was not valid JSON; treating as zero results")
        return []
    if not rows or len(rows) < 2:
        return []
    ids = {}
    for row in rows[1:]:
        original, timestamp = row[0], row[1]
        m = CN_RE.search(original)
        if not m:
            continue
        cn = m.group(1).upper()
        if cn not in ids or timestamp < ids[cn]:
            ids[cn] = timestamp
    return [c for c, _ts in sorted(ids.items(), key=lambda kv: kv[1])]


def load_extra_ids(path):
    if not path:
        return []
    with open(path, encoding="utf-8") as fh:
        ids = [ln.strip().upper() for ln in fh
              if ln.strip() and not ln.startswith("#")]
    bad = [i for i in ids if not VALID_CN_RE.match(i)]
    if bad:
        raise ValueError("invalid id(s) in %s: %r" % (path, bad[:5]))
    return ids


def load_state(path):
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return {"seeded_ids": []}


def save_state(path, state):
    if not path:
        return
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh)
    os.replace(tmp, path)


def item_name(cn):
    return "article:%s" % cn


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="append article:<cn> lines here")
    ap.add_argument("--state", help="JSON file tracking ids already "
                    "seeded, so a re-run only emits what's new")
    ap.add_argument("--extra-ids", help="a text file of manually-"
                    "collected cn ids, one per line, folded in alongside "
                    "the Wayback CDX results")
    ap.add_argument("--limit", type=int, default=0,
                    help="stop after this many NEW ids (0 = no limit)")
    ap.add_argument("--survey", action="store_true",
                    help="report the current count found, write nothing")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    log = (lambda *a: None) if args.quiet else (lambda m: print(m, file=sys.stderr))

    cdx_ids = fetch_cdx_ids(log=log)
    extra_ids = load_extra_ids(args.extra_ids)
    all_ids = []
    seen = set()
    for i in cdx_ids + extra_ids:
        if i not in seen:
            seen.add(i)
            all_ids.append(i)

    if args.survey:
        print("scienceon: %d distinct article id(s) found (%d via Wayback "
              "CDX, %d extra) -- ScienceON has no public sitemap and no "
              "anonymously-usable API, so this is a tiny, known lower "
              "bound, nowhere near a complete inventory" % (
                  len(all_ids), len(cdx_ids), len(extra_ids)))
        return 0

    state = load_state(args.state)
    already = set(state.get("seeded_ids") or [])
    new_ids = [i for i in all_ids if i not in already]
    if args.limit:
        new_ids = new_ids[:args.limit]

    if not new_ids:
        log("nothing new to seed")
        save_state(args.state, state)
        return 0

    if args.out:
        with open(args.out, "a", encoding="utf-8") as fh:
            for i in new_ids:
                fh.write(item_name(i) + "\n")
    else:
        for i in new_ids:
            print(item_name(i))

    state["seeded_ids"] = sorted(already | set(new_ids))
    save_state(args.state, state)
    log("seeded %d new article id(s)" % len(new_ids))
    return 0


if __name__ == "__main__":
    sys.exit(main())
