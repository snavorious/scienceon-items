#!/usr/bin/env python3
"""Unit tests for scienceon_items.py (no network needed)."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir))
import scienceon_items as SI


def _fake_cdx_json(rows):
    # rows: list of (original_url, timestamp)
    return json.dumps([["original", "timestamp"]] + [list(r) for r in rows])


def test_fetch_cdx_ids_dedupes_and_sorts_by_first_seen():
    real = SI.fetch
    SI.fetch = lambda url, **kw: _fake_cdx_json([
        ("https://scienceon.kisti.re.kr/srch/selectPORSrchArticle.do?cn=JAKO2", "20250101"),
        ("https://scienceon.kisti.re.kr/srch/selectPORSrchArticle.do;cn=jako1", "20240101"),
        ("https://scienceon.kisti.re.kr/srch/selectPORSrchArticle.do?cn=JAKO2", "20260101"),
    ])
    try:
        ids = SI.fetch_cdx_ids(log=lambda *_: None)
    finally:
        SI.fetch = real
    assert ids == ["JAKO1", "JAKO2"]
    print("test_items: fetch_cdx_ids extracts cn from both ?cn= and ;cn= "
          "url forms, uppercases, dedupes, and orders by first-seen "
          "timestamp")


def test_fetch_cdx_ids_survives_bad_json():
    real = SI.fetch
    SI.fetch = lambda url, **kw: "not json at all"
    try:
        ids = SI.fetch_cdx_ids(log=lambda *_: None)
    finally:
        SI.fetch = real
    assert ids == []
    print("test_items: fetch_cdx_ids treats an unparseable CDX response "
          "as zero results instead of crashing")


def test_load_extra_ids_rejects_invalid_ids():
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, "extra.txt")
    with open(path, "w") as fh:
        fh.write("JAKO123\n# a comment\n\nbad id with spaces\n")
    try:
        SI.load_extra_ids(path)
        raise AssertionError("invalid id was accepted")
    except ValueError as exc:
        assert "BAD ID WITH SPACES" in str(exc)
    print("test_items: load_extra_ids rejects a malformed id instead of "
          "silently seeding garbage")


def test_main_emits_only_new_ids_across_runs():
    real = SI.fetch
    SI.fetch = lambda url, **kw: _fake_cdx_json([
        ("https://scienceon.kisti.re.kr/srch/selectPORSrchArticle.do?cn=JAKO1", "20250101"),
        ("https://scienceon.kisti.re.kr/srch/selectPORSrchArticle.do?cn=JAKO2", "20250102"),
    ])
    tmp = tempfile.mkdtemp()
    out_path = os.path.join(tmp, "items.txt")
    state_path = os.path.join(tmp, "state.json")
    try:
        rc = SI.main(["--out", out_path, "--state", state_path, "--quiet"])
        assert rc == 0
        with open(out_path) as fh:
            first_run = fh.read()
        assert first_run == "article:JAKO1\narticle:JAKO2\n"

        # A second run against an unchanged CDX result emits nothing new.
        rc = SI.main(["--out", out_path, "--state", state_path, "--quiet"])
        assert rc == 0
        with open(out_path) as fh:
            second_run = fh.read()
        assert second_run == first_run

        # --extra-ids folds in manually-collected ids not already seeded.
        extra_path = os.path.join(tmp, "extra.txt")
        with open(extra_path, "w") as fh:
            fh.write("JAKO3\n")
        rc = SI.main(["--out", out_path, "--state", state_path,
                     "--extra-ids", extra_path, "--quiet"])
        assert rc == 0
        with open(out_path) as fh:
            third_run = fh.read()
        assert third_run == "article:JAKO1\narticle:JAKO2\narticle:JAKO3\n"
    finally:
        SI.fetch = real
    print("test_items: a re-run against an unchanged CDX result emits "
          "nothing new; --extra-ids folds in manually-collected ids not "
          "already seeded")


def main():
    test_fetch_cdx_ids_dedupes_and_sorts_by_first_seen()
    test_fetch_cdx_ids_survives_bad_json()
    test_load_extra_ids_rejects_invalid_ids()
    test_main_emits_only_new_ids_across_runs()
    print("test_items: all assertions passed")


if __name__ == "__main__":
    main()
