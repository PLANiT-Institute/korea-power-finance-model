"""Solve scenarios, store results as JSON and reuse them while inputs, data and code version stay the same."""

from __future__ import annotations

import json
import time
from collections.abc import Iterable
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from importlib.metadata import version
from multiprocessing import get_context
from pathlib import Path

from . import assumptions, network_data, optimise, paths, scenarios

MODEL_REVISION = 2  # raise when the optimisation problem changes, so that stored runs are solved again
LEDGER_ONLY = {  # inputs that the optimisation does not read
    "settlement": None,
    "kepco": None,
    "tariff": None,
    "policy_bank": None,
    "discounting": None,
    "emissions": ("auction_share", "auction_share_reform"),
    "grid": ("new_load_projects",),
}
_DATA: dict = {}


def _data() -> network_data.NetworkData:
    folder = paths.network_data()
    if folder not in _DATA:
        _DATA[folder] = network_data.load(folder)
    return _DATA[folder]


def file_of(rid: str) -> Path:
    return paths.output() / "runs" / f"{rid}.json"


def read(rid: str) -> dict:
    """Stored run. Year keys are integers again."""
    s = scenarios.all_scenarios().get(rid, {})
    f = file_of(s.get("dispatch_from") or rid)
    if not f.exists():
        raise FileNotFoundError(f"run {rid} has not been solved yet: kpfm run --ids {rid}")
    obj = json.loads(f.read_text(encoding="utf-8"))
    obj["years"] = {int(y): r for y, r in obj["years"].items()}
    if obj["carbon_path"]:
        obj["carbon_path"] = {int(y): p for y, p in obj["carbon_path"].items()}
    return obj


def _physical_inputs(a: dict) -> dict:
    out = {}
    for section, values in a.items():
        skip = LEDGER_ONLY.get(section, ())
        if skip is not None:
            out[section] = {k: v for k, v in values.items() if k not in skip} if skip else values
    return out


def _inputs(rid: str) -> tuple[dict, dict, dict | None, dict]:
    """Scenario, assumptions, common carbon price and the key that identifies them."""
    s = scenarios.all_scenarios()[rid]
    a = scenarios.apply(s, assumptions.load())
    path = None
    if s["carbon_path"]:
        path = scenarios.carbon_path(s, a, read(s["carbon_path"]["from"])["years"])
    physical = {k: v for k, v in s.items() if k not in ("set", "group", "compare_to", "carbon_path")}
    key = {
        "scenario": assumptions.fingerprint(physical | {"path": path}),
        "assumptions": assumptions.fingerprint(_physical_inputs(a)),
        "network_data": _data().fingerprint,
        "model_revision": MODEL_REVISION,
    }
    return s, a, path, key


def is_current(rid: str) -> bool:
    """Whether the stored run was solved with the present inputs, network data and model."""
    rid = scenarios.all_scenarios()[rid]["dispatch_from"] or rid
    return all(is_current(need) for need in scenarios.dependencies(rid)) and read(rid)["key"] == _inputs(rid)[3]


def solve(rid: str, force: bool = False) -> dict:
    """Solve one run (its dependencies must be stored) and write it to disk."""
    s, a, path, key = _inputs(rid)
    data = _data()
    f = file_of(rid)
    if f.exists() and not force and json.loads(f.read_text(encoding="utf-8"))["key"] == key:
        return {"id": rid, "seconds": 0.0, "stored": True}
    start = time.time()
    years = optimise.run(
        a,
        data,
        bundle=a["bundles"][s["bundle"]] if s["bundle"] else None,
        new_load=s["new_load"],
        capped=s["capped"],
        carbon_path=path,
        grid_mode=s["grid_mode"],
        demand_case=s["demand_case"],
        days=s["days"],
    )
    seconds = round(time.time() - start, 1)
    obj = {
        "id": rid,
        "key": key,
        "synthetic_data": data.synthetic,
        "versions": {p: version(p) for p in ("pypsa", "linopy", "highspy", "pandas", "numpy")},
        "seconds": seconds,
        "carbon_path": path,
        "years": years,
    }
    f.parent.mkdir(parents=True, exist_ok=True)
    part = f.with_suffix(".part")
    part.write_text(json.dumps(obj), encoding="utf-8")
    part.replace(f)  # an interrupted write leaves no broken result
    return {"id": rid, "seconds": seconds, "stored": False}


def solve_many(ids: Iterable[str], workers: int = 1, force: bool = False, report=print) -> None:
    """Solve runs in dependency order, several at a time."""
    every = scenarios.all_scenarios()
    todo = [r for r in scenarios.with_dependencies(list(ids)) if not every[r]["dispatch_from"]]
    done: set[str] = set()
    with ProcessPoolExecutor(max_workers=workers, mp_context=get_context("spawn")) as pool:
        active: dict = {}
        while todo or active:
            for rid in [r for r in todo if set(scenarios.dependencies(r)) <= done]:
                active[pool.submit(solve, rid, force)] = rid
                todo.remove(rid)
            finished, _ = wait(active, return_when=FIRST_COMPLETED)
            for future in finished:
                rid = active.pop(future)
                r = future.result()
                done.add(rid)
                report(f"{rid}: {'stored result is current' if r['stored'] else str(r['seconds']) + ' s'}")
