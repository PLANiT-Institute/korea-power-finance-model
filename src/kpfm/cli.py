"""Command line: kpfm list | run | analyze | calibrate | register."""

from __future__ import annotations

import argparse
import sys
import warnings

warnings.filterwarnings("ignore", message="Coordinates across variables not equal")


def _list(_args) -> None:
    from . import scenarios

    runs = scenarios.all_scenarios()
    for name, about in scenarios.sets().items():
        print(f"{name}: {about}\n    {' '.join(r for r, s in runs.items() if s['set'] == name)}")


def _run(args) -> None:
    from . import network_data, paths, runner, scenarios

    runs = scenarios.all_scenarios()
    ids = [x for part in args.ids or [] for x in part.split(",") if x]
    names = [x for part in args.set or [] for x in part.split(",") if x]
    if args.all:
        names = list(scenarios.sets())
    unknown = [x for x in ids if x not in runs] + [x for x in names if x not in scenarios.sets()]
    if unknown or not (ids or names):
        raise SystemExit(f"unknown or missing scenario: {', '.join(unknown) or 'use --set or --ids'} (see: kpfm list)")
    ids += [r for r, s in runs.items() if s["set"] in names]
    data = network_data.load(paths.network_data())
    print(f"network data: {data.meta['name']}" + (" (SYNTHETIC: results have no meaning)" if data.synthetic else ""))
    runner.solve_many(ids, workers=args.workers, force=args.force, report=lambda m: print(m, flush=True))


def _analyze(_args) -> None:
    from . import analyze

    for f in analyze.write_all():
        print(f)


def _calibrate(_args) -> None:
    from . import assumptions, ledger, runner

    a = assumptions.load()
    for key, value in ledger.calibrate_kepco(a, runner.read("REF")["years"]).items():
        used = f"   (in use: {a['kepco'][key]:,.1f})" if key in a["kepco"] else ""
        print(f"{key}: {value:,.1f}{used}")


def _register(_args) -> None:
    from . import register

    for f in register.build():
        print(f)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="kpfm", description="Korea power-finance model")
    sub = parser.add_subparsers(required=True)
    sub.add_parser("list", help="show scenario sets and runs").set_defaults(go=_list)
    run = sub.add_parser("run", help="solve scenarios (dependencies are added)")
    run.add_argument("--set", action="append", help="scenario set, may be repeated or comma separated")
    run.add_argument("--ids", action="append", help="single runs, comma separated")
    run.add_argument("--all", action="store_true", help="every scenario")
    run.add_argument("--workers", type=int, default=1, help="runs solved at the same time (default 1)")
    run.add_argument("--force", action="store_true", help="solve again even if a stored result is current")
    run.set_defaults(go=_run)
    sub.add_parser("analyze", help="write result tables from stored runs").set_defaults(go=_analyze)
    sub.add_parser("calibrate", help="repeat the KEPCO calibration on the stored REF run").set_defaults(go=_calibrate)
    reg = sub.add_parser("register", help="assumption register")
    reg.add_argument("action", choices=["build-docs"])
    reg.set_defaults(go=_register)
    args = parser.parse_args(argv)
    try:
        args.go(args)
    except (FileNotFoundError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
