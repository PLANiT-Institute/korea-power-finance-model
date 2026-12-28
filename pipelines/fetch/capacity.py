"""Generation capacity by province and fuel, and solar and wind utilisation by province (EPSIS).

Source: epsis.kpx.or.kr. No key needed. Capacity excludes district and self-use plants. Utilisation covers plants
trading on the power market.
Output: data/raw/epsis/capacity_province.csv, utilization.csv; raw responses
"""

from __future__ import annotations

import csv
import datetime as dt
import re
import time
import urllib.parse
import urllib.request

from _common import folder, record

OUT = folder("epsis")
UA = {
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "X-Requested-With": "XMLHttpRequest",
    "User-Agent": "Mozilla/5.0",
}
COLS = {
    "c1": "원자력",
    "c2": "유연탄",
    "c3": "무연탄",
    "c4": "유류",
    "c5": "LNG",
    "c6": "양수",
    "c91": "연료전지",
    "c92": "석탄가스화",
    "c93": "태양",
    "c94": "풍력",
    "c95": "수력",
    "c96": "해양",
    "c97": "바이오",
    "c98": "폐기물",
    "c7": "기타",
    "c8": "합계",
}  # field name on the page: column header


def post(path, d):
    req = urllib.request.Request(
        "https://epsis.kpx.or.kr/epsisnew/" + path, data=urllib.parse.urlencode(d).encode(), headers=UA
    )
    for a in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if a == 3:
                raise
            time.sleep(3 + 3 * a)


def capacity():
    rows = []
    for freq, sy in (("year", "Y"), ("month", "N")):
        t = post(
            "selectEkpoBft.ajax",
            {"selYear": sy, "selRegion": "0", "selMemgubun": "", "selTelgramform": "", "selBusiType": ""},
        )
        (OUT / f"capacity_province_{freq}.txt").write_text(t, encoding="utf-8")
        for blk in t.split("gridData.push(")[:-1]:
            seg = blk[blk.rfind("c1 = textFormmat") :]
            vals = dict(re.findall(r'(c\d+) = textFormmat\("([^"]*)",count\);', seg))
            area = re.search(r'nmArea="([^"]*)"', seg)
            per = re.search(r'year = "([^"]*)";\s*\}else\{\s*year = "([^"]*)";', seg)
            if not (vals and area and per):
                continue
            rows.append(
                [
                    freq,
                    per.group(1) if freq == "year" else per.group(2),
                    area.group(1),
                    *[vals.get(c, "") for c in COLS],
                ]
            )
        time.sleep(0.5)
    with open(OUT / "capacity_province.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["freq", "period", "region", *COLS.values()])
        w.writerows(rows)
    print("capacity rows", len(rows))


def utilization():
    rows = []
    for g, nm in (("1", "solar"), ("2", "wind")):
        for sel in ("year", "month"):
            t = post(
                "selectKnreUtilRtoGridAjax.ajax",
                {
                    "selDate": sel,
                    "beginDate": "2018",
                    "endDate": str(dt.date.today().year),
                    "beginMonth": "01",
                    "endMonth": "12",
                    "mapCd": "0",
                    "dataType": "U",
                    "genType": g,
                },
            )
            (OUT / f"util_{sel}_{nm}.txt").write_text(t, encoding="utf-8")
            for v, reg, y1, y2 in re.findall(
                r'textFormmat\("([^"]*)",1\);\s*localnm="([^"]*)";.*?year = "([^"]*)";\s*\}else\{\s*year = "([^"]*)";',
                t,
                flags=re.S,
            ):
                rows.append([sel, nm, y1 if sel == "year" else y2, reg, v])
            time.sleep(0.5)
    with open(OUT / "utilization.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["freq", "source", "period", "region", "utilization_pct"])
        w.writerows(rows)
    print("utilization rows", len(rows))


if __name__ == "__main__":
    capacity()
    utilization()
    record(OUT, "https://epsis.kpx.or.kr")
