from kpfm import assumptions, register


def test_every_input_is_documented():
    known = set(register.sources())
    keys = set()
    for e in assumptions.entries():
        assert set(e) == {"key", "value", "unit", "status", "source", "note"}, e["key"]
        assert e["status"] in assumptions.STATUSES, e["key"]
        assert e["unit"], e["key"]
        assert e["note"], e["key"]
        assert set(e["source"]) <= known, e["key"]
        assert e["source"] or e["status"] == "assumed", f"{e['key']}: only assumptions may lack a source"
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
    assert used == set(register.sources())


def test_generated_files_are_current():
    hint = "run: kpfm register build-docs"
    assert register.CSV_FILE.read_text(encoding="utf-8") == register.csv_text(), hint
    assert register.DOC_FILE.read_text(encoding="utf-8") == register.doc_text(), hint
    assert register.SCENARIO_FILE.read_text(encoding="utf-8") == register.scenario_text(), hint
