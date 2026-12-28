"""Province-level network data: read, check and turn into representative days.

The folder format is described in docs/network-data.md. The repository ships a synthetic example only.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

FILES = (
    "meta.yaml",
    "provinces.csv",
    "capacity_mw.csv",
    "links.csv",
    "load_mw.csv",
    "profile_solar.csv",
    "profile_wind.csv",
    "vre_realisation.csv",
)
CARRIERS = ("nuclear", "coal", "lng", "solar", "wind", "other_re")
NATIONAL = "national"
MONTH_DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)


@dataclass
class NetworkData:
    meta: dict
    provinces: list[str]
    region: dict[str, str]
    pumped_hydro_mw: pd.Series
    capacity_mw: pd.DataFrame  # carrier x province, target year
    links: pd.DataFrame  # from, to, capacity_mw, efficiency
    load_mw: pd.DataFrame  # 8760 x province
    profiles: dict[str, pd.DataFrame]  # carrier -> 8760 x province (+ national)
    vre_realisation: dict[str, dict[str, float]]
    fingerprint: str
    _time: dict = field(default_factory=dict, repr=False)

    @property
    def synthetic(self) -> bool:
        return bool(self.meta.get("synthetic"))

    def capacity_shares(self) -> dict[str, dict[str, float]]:
        """Share of each carrier's capacity by province. New energy follows demand."""
        out = {}
        for c in CARRIERS:
            row = self.capacity_mw.loc[c]
            out[c] = (row / row.sum()).to_dict()
        out["pumped_hydro"] = (self.pumped_hydro_mw / self.pumped_hydro_mw.sum()).to_dict()
        total = self.load_mw.sum()
        out["new_energy"] = (total / total.sum()).to_dict()
        return out

    def time_slices(self, a: dict, days: int = 13) -> dict:
        """Snapshots, weights, load shape and hourly availability for the representative days."""
        cf, cap = a["supply"]["capacity_factor"], a["supply"]["max_wind_output"]
        key = (days, cf["solar"], cf["wind"], cf["offshore"], cap)
        if key not in self._time:
            self._time[key] = self._build_time_slices(cf, cap, days)
        return self._time[key]

    def _build_time_slices(self, cf: dict, max_wind: float, days: int) -> dict:
        starts, day_weights = representative_days(self.load_mw, days)
        hours = np.concatenate([np.arange(s, s + 24) for s in starts])
        w = np.repeat(np.array(day_weights), 24)
        index = [f"d{i:02d}h{h:02d}" for i in range(len(starts)) for h in range(24)]
        load = self.load_mw.iloc[hours].reset_index(drop=True)
        load.index = index
        shape = load.div((load.sum(axis=1) * w).sum())  # weighted sum = 1, so shape x annual MWh = MW

        def fit(values: np.ndarray) -> np.ndarray:
            """Scale so that the weighted mean over the selected days equals the annual mean."""
            x = values[hours]
            mean = (x * w).sum() / w.sum()
            return np.clip(x * (values.mean() / mean if mean > 0 else 0), 0, 1)

        def rescale(values: np.ndarray, target: float, limit: float) -> np.ndarray:
            """Scale so that the weighted mean equals `target` after hourly output is capped at `limit`."""
            if limit * w[values > 0].sum() / w.sum() <= target:
                raise ValueError(f"capacity factor {target} cannot be reached with the hourly profile")

            def mean_at(factor: float) -> float:
                return float((np.minimum(values * factor, limit) * w).sum() / w.sum())

            low, high = 0.0, 1.0
            while mean_at(high) < target:
                low, high = high, 2 * high
            for _ in range(60):
                mid = (low + high) / 2
                low, high = (mid, high) if mean_at(mid) < target else (low, mid)
            return np.minimum(values * high, limit)

        profiles = {}
        for c in ("solar", "wind"):
            for p in self.provinces:
                col = p if p in self.profiles[c].columns else NATIONAL
                profiles[(c, p)] = fit(self.profiles[c][col].to_numpy())
        for p in self.provinces:  # new plants keep the hourly pattern and get their own capacity factor
            profiles[("solar_new", p)] = rescale(profiles[("solar", p)], cf["solar"], 1.0)
            profiles[("wind_new", p)] = rescale(profiles[("wind", p)], cf["wind"], max_wind)
            profiles[("offshore_new", p)] = rescale(profiles[("wind", p)], cf["offshore"], max_wind)
        peak = np.zeros(len(index), dtype=bool)
        peak[-24:] = True
        return {"index": index, "weights": w, "shape": shape, "profiles": profiles, "peak": peak}


def representative_days(load_mw: pd.DataFrame, days: int = 13) -> tuple[list[int], list[float]]:
    """Start hours and weights (days) of the representative days.

    `days` = 12 k + 1: each month is split into k blocks, the day closest to the block's mean daily demand
    represents the block, and the day with the annual peak is added with weight 1.
    """
    blocks, rest = divmod(days - 1, 12)
    if rest or blocks < 1:
        raise ValueError("the number of representative days must be 12k + 1 (13, 25, 37, ...)")
    total = load_mw.sum(axis=1).to_numpy()
    n_days = len(total) // 24
    hourly = total[: n_days * 24].reshape(n_days, 24)
    daily = hourly.sum(axis=1)
    peak_day = int(np.argmax(hourly.max(axis=1)))
    starts, weights, first = [], [], 0
    for length in MONTH_DAYS:
        for block in np.array_split(np.arange(first, min(first + length, n_days)), blocks):
            best = block[np.argmin(np.abs(daily[block] - daily[block].mean()))]
            starts.append(int(best) * 24)
            weights.append(float(len(block) - (1 if block[0] <= peak_day <= block[-1] else 0)))
        first += length
    return [*starts, peak_day * 24], [*weights, 1.0]


def load(folder: Path) -> NetworkData:
    folder = Path(folder)
    missing = [f for f in FILES if not (folder / f).exists()]
    if missing:
        raise FileNotFoundError(f"network data folder {folder} lacks {', '.join(missing)} (see docs/network-data.md)")

    def read(name: str, **kw) -> pd.DataFrame:
        return pd.read_csv(folder / name, **kw)

    prov = read("provinces.csv", index_col="province")
    provinces = list(prov.index)
    realisation = read("vre_realisation.csv")
    data = NetworkData(
        meta=yaml.safe_load((folder / "meta.yaml").read_text(encoding="utf-8")),
        provinces=provinces,
        region=prov["region"].to_dict(),
        pumped_hydro_mw=prov["pumped_hydro_mw"].astype(float),
        capacity_mw=read("capacity_mw.csv", index_col="carrier").reindex(columns=provinces).astype(float),
        links=read("links.csv"),
        load_mw=read("load_mw.csv")[provinces],
        profiles={c: read(f"profile_{c}.csv") for c in ("solar", "wind")},
        vre_realisation={
            c: dict(zip(g["province"], g["factor"], strict=True)) for c, g in realisation.groupby("carrier")
        },
        fingerprint=hashlib.sha256(b"".join((folder / f).read_bytes() for f in FILES)).hexdigest()[:16],
    )
    check(data)
    return data


def check(d: NetworkData) -> None:
    """Stop early on incomplete or inconsistent data."""
    problems = []
    if len(d.load_mw) != 8760 or any(len(p) != 8760 for p in d.profiles.values()):
        problems.append("load and profiles need 8,760 hours")
    if set(CARRIERS) - set(d.capacity_mw.index):
        problems.append(f"capacity_mw.csv needs the carriers {', '.join(CARRIERS)}")
    if d.capacity_mw.isna().any().any() or d.load_mw.isna().any().any():
        problems.append("missing values in capacity or load")
    for c, p in d.profiles.items():
        if NATIONAL not in p.columns:
            problems.append(f"profile_{c}.csv needs a '{NATIONAL}' column")
        if p.min().min() < 0 or p.max().max() > 1:
            problems.append(f"profile_{c}.csv must lie between 0 and 1")
    if d.links.isna().any().any():
        problems.append("missing values in links.csv")
    unknown = (set(d.links["from"]) | set(d.links["to"])) - set(d.provinces)
    if unknown:
        problems.append(f"links.csv names unknown provinces: {', '.join(sorted(unknown))}")
    for key in ("target_year", "nuclear_max_capacity_factor", "coal_max_capacity_factor"):
        if key not in d.meta:
            problems.append(f"meta.yaml needs {key}")
    if problems:
        raise ValueError("network data: " + "; ".join(problems))
