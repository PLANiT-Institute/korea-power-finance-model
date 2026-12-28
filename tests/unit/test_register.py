import csv
import re
import sys

import pytest

from kpfm import assumptions, paths

sys.path.insert(0, str(paths.ROOT / "scripts"))
import build_docs  # noqa: E402


def test_every_input_is_documented():
    known, keys = set(build_docs.sources()), set()
    for e in assumptions.entries():
        assert set(e) == {"key", "value", "unit", "status", "source", "note"}, e["key"]
        assert e["status"] in assumptions.STATUSES, e["key"]
        assert e["unit"], e["key"]
        assert e["note"], e["key"]
        assert set(e["source"]) <= known, e["key"]
        assert e["source"] or e["status"] in ("assumed", "design"), f"{e['key']}: needs a source"
        assert e["key"] not in keys
        keys.add(e["key"])


def test_no_undocumented_values():
    """Every branch of the input file ends in a documented entry."""

    def walk(node, key):
        if isinstance(node, dict) and "value" in node:
            return
        assert isinstance(node, dict), f"{key} has no unit, status and source"
        for k, v in node.items():
            walk(v, f"{key}.{k}")

    walk(assumptions._raw(assumptions.paths.assumptions_file()), "")


def test_every_source_is_used():
    used = {s for e in assumptions.entries() for s in e["source"]}
    assert used == set(build_docs.sources())


@pytest.mark.parametrize("file", list(build_docs.pages()), ids=lambda f: f.name)
def test_generated_pages_are_current(file):
    assert file.read_text(encoding="utf-8") == build_docs.pages()[file], "run: python scripts/build_docs.py"


def test_internal_links():
    for page in [*paths.ROOT.glob("*.md"), *paths.ROOT.glob("docs/*.md"), *paths.ROOT.glob("results/*.md")]:
        for link in re.findall(r"\]\(([^)#\s]+)[^)]*\)", page.read_text(encoding="utf-8")):
            assert link.startswith("http") or (page.parent / link).exists(), f"{page.name}: {link}"


def test_result_tables_name_known_runs():
    from kpfm import scenarios

    with (paths.ROOT / "results" / "comparison.csv").open(encoding="utf-8") as f:
        assert {r["run"] for r in csv.DictReader(f)} == set(scenarios.all_scenarios())


def test_readme_counts_inputs():
    entries = assumptions.entries()
    assumed = sum(e["status"] == "assumed" for e in entries)
    assert f"[{assumed} of the {len(entries)} inputs]" in (paths.ROOT / "README.md").read_text(encoding="utf-8")
