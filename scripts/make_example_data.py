"""Write the synthetic network data in data/example/network.

Everything here is invented: round numbers, simple curves and random weather with a fixed seed. Only the province
names and the rough idea of where plant types are located follow Korea. Results on this data have no meaning.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

OUT = Path(__file__).resolve().parents[1] / "data" / "example" / "network"
HOURS = 8760

# province: region, share of demand (%), pumped hydro (MW)
PROVINCES = {
    "Gangwon": ("YEONG", 3, 1000),
    "Gyeonggi": ("SEOUL", 24, 1000),
    "Gyeongnam": ("YEONG", 7, 1000),
    "Gyeongbuk": ("YEONG", 9, 1000),
    "Gwangju": ("HONAM", 2, 0),
    "Daegu": ("YEONG", 3, 0),
    "Daejeon": ("CHUNG", 2, 0),
    "Busan": ("YEONG", 4, 0),
    "Seoul": ("SEOUL", 9, 0),
    "Sejong": ("CHUNG", 1, 0),
    "Ulsan": ("YEONG", 6, 0),
    "Incheon": ("SEOUL", 5, 0),
    "Jeonnam": ("HONAM", 7, 500),
    "Jeonbuk": ("HONAM", 4, 500),
    "Jeju": ("HONAM", 1, 0),
    "Chungnam": ("CHUNG", 8, 0),
    "Chungbuk": ("CHUNG", 5, 500),
}
CAPACITY_MW = {
    "nuclear": {"Gyeongbuk": 15000, "Busan": 10000, "Jeonnam": 5000},
    "coal": {"Chungnam": 10000, "Gangwon": 5000, "Gyeongnam": 5000},
    "lng": {"Gyeonggi": 20000, "Incheon": 10000, "Chungnam": 10000, "Jeonnam": 5000, "Ulsan": 5000, "Gyeongnam": 5000},
    "other_re": {"Gangwon": 1000, "Gyeonggi": 1000, "Chungbuk": 1000, "Jeonnam": 1000, "Gyeongbuk": 1000},
    "solar": {"Jeonnam": 20000, "Jeonbuk": 15000, "Chungnam": 15000, "Gyeongbuk": 15000, "Gyeongnam": 10000}
    | {"Gangwon": 5000, "Gyeonggi": 5000, "Chungbuk": 5000, "Jeju": 5000},
    "wind": {"Jeonnam": 10000, "Gangwon": 10000, "Gyeongbuk": 10000, "Jeju": 5000, "Jeonbuk": 5000},
}
LINKS_MW = [
    ("Seoul", "Gyeonggi", 30000),
    ("Incheon", "Gyeonggi", 20000),
    ("Gyeonggi", "Gangwon", 15000),
    ("Gyeonggi", "Chungnam", 20000),
    ("Gyeonggi", "Chungbuk", 15000),
    ("Chungnam", "Sejong", 10000),
    ("Chungnam", "Daejeon", 10000),
    ("Sejong", "Chungbuk", 10000),
    ("Daejeon", "Chungbuk", 10000),
    ("Chungnam", "Jeonbuk", 15000),
    ("Chungbuk", "Gyeongbuk", 15000),
    ("Gangwon", "Gyeongbuk", 10000),
    ("Jeonbuk", "Gwangju", 10000),
    ("Jeonbuk", "Jeonnam", 15000),
    ("Gwangju", "Jeonnam", 15000),
    ("Jeonnam", "Gyeongnam", 10000),
    ("Jeonnam", "Jeju", 1000),
    ("Gyeongbuk", "Daegu", 20000),
    ("Gyeongbuk", "Ulsan", 15000),
    ("Daegu", "Gyeongnam", 15000),
    ("Ulsan", "Busan", 15000),
    ("Busan", "Gyeongnam", 15000),
]
WIND_FACTOR = {"Gangwon": 1.1, "Gyeongbuk": 1.0, "Jeonnam": 1.1, "Jeonbuk": 0.9, "Jeju": 1.2}
CONGESTION = {
    ("solar", "Jeonnam"): 0.6,
    ("solar", "Jeonbuk"): 0.8,
    ("solar", "Gyeongbuk"): 0.8,
    ("wind", "Jeonnam"): 0.9,
}


def main() -> None:
    rng = np.random.default_rng(2035)
    OUT.mkdir(parents=True, exist_ok=True)
    names = list(PROVINCES)
    hour, day = np.arange(HOURS) % 24, np.arange(HOURS) // 24
    weekday = day % 7

    # load: winter and summer peaks, evening shoulder, lower weekends
    season = 1 + 0.12 * np.cos(4 * np.pi * (day - 20) / 365)
    daily = 0.86 + 0.2 * np.clip(np.sin(np.pi * (hour - 6) / 15), 0, None)
    shape = season * daily * np.where(weekday >= 5, 0.92, 1.0) * (1 + 0.02 * rng.standard_normal(365)[day])
    load = pd.DataFrame({p: 70000 * share / 100 * shape for p, (_, share, _) in PROVINCES.items()})
    load.round(1).to_csv(OUT / "load_mw.csv", index=False)

    # solar: clear-sky half sine with a cloud factor per day; wind: slow random walk, stronger in winter
    sun = np.clip(np.sin(np.pi * (hour - 6) / 13), 0, None) * (0.55 + 0.1 * np.sin(2 * np.pi * (day - 80) / 365))
    clouds = rng.uniform(0.3, 1.0, 365)
    solar = {"national": sun * clouds[day]}
    for p in names:
        solar[p] = sun * np.clip(clouds + rng.normal(0, 0.1, 365), 0.1, 1.0)[day]
    pd.DataFrame(solar).round(4).to_csv(OUT / "profile_solar.csv", index=False)

    steps = rng.normal(0, 1, HOURS)
    walk = np.zeros(HOURS)
    for i in range(1, HOURS):
        walk[i] = 0.97 * walk[i - 1] + 0.24 * steps[i]
    base = np.clip(0.28 * (1 + 0.35 * np.cos(2 * np.pi * day / 365)) + 0.12 * walk, 0.0, 0.95)
    wind = {"national": base} | {p: np.clip(base * f, 0, 0.95) for p, f in WIND_FACTOR.items()}
    pd.DataFrame(wind).round(4).to_csv(OUT / "profile_wind.csv", index=False)

    pd.DataFrame([{"province": p, "region": r, "pumped_hydro_mw": ph} for p, (r, _, ph) in PROVINCES.items()]).to_csv(
        OUT / "provinces.csv", index=False
    )
    capacity = pd.DataFrame(CAPACITY_MW).T.reindex(columns=names).fillna(0).astype(int)
    capacity.index.name = "carrier"
    capacity.to_csv(OUT / "capacity_mw.csv")
    both_ways = [(a, b, mw) for a, b, mw in LINKS_MW] + [(b, a, mw) for a, b, mw in LINKS_MW]
    links = pd.DataFrame(both_ways, columns=["from", "to", "capacity_mw"]).assign(efficiency=0.95)
    links.to_csv(OUT / "links.csv", index=False)
    pd.DataFrame([{"carrier": c, "province": p, "factor": f} for (c, p), f in CONGESTION.items()]).to_csv(
        OUT / "vre_realisation.csv", index=False
    )
    meta = {
        "name": "synthetic example",
        "synthetic": True,
        "target_year": 2038,
        "licence": "CC0-1.0",
        "nuclear_max_capacity_factor": 0.85,
        "coal_max_capacity_factor": 0.5,
    }
    (OUT / "meta.yaml").write_text(yaml.safe_dump(meta, sort_keys=False), encoding="utf-8")


if __name__ == "__main__":
    main()
