"""Generation, sales, tariffs, market volumes, peak demand and fuel use (EPSIS).

Source: epsis.kpx.or.kr. No key needed. Units as shown on the site: generation and sales in MWh, market volumes in
GWh, sales revenue in thousand KRW, tariffs in KRW/kWh, power in MW.
Output: data/raw/epsis/sd/*.csv and compressed responses
"""

from __future__ import annotations

import csv
import datetime as dt
import gzip
import re
import time
import urllib.parse
import urllib.request

from _common import folder, record

OUT = folder("epsis", "sd")
BASE = "https://epsis.kpx.or.kr/epsisnew/"
UA = {"User-Agent": "Mozilla/5.0"}
PAGES = {  # name: (page, menu id, row keys)
    "gen_annual": ("selectEkgeGepTotChart", "060101", ("year",)),
    "fuel_use_annual": ("selectEkgeFfuChart", "060200", ("year",)),
    "thermal_eff": ("selectEkgeTepChart", "060300", ("year",)),
    "sales_contract": ("selectEksaAscAscChart", "060401", ("year",)),
    "sales_amount": ("selectEksaSccChart", "060500", ("year",)),
    "sales_price": ("selectEksaScfChart", "060600", ("year",)),
    "sales_province_use": ("selectEksaAscAsaChart", "060405", ("year", "gubun")),
    "sales_monthly": ("selectEksaAscMasChart", "060406", ("year",)),
    "sales_mfg_monthly": ("selectEksaAscSmnChart", "060407", ("year", "month")),
    "loss": ("selectEksaPlrChart", "060700", ("year",)),
    "key_indicators": ("selectEkesKepChart", "010100", ("dtYear",)),
    "gen_province": ("selectEkgeGepGbaChart", "060104", ("year",)),
    "peak_monthly_avg": ("selectEkgeEpsAepChart", "030200", ("year",)),
}


def get(url, data=None, to=180):
    h = dict(UA)
    if data is not None:
        h.update(
            {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"}
        )
    r = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data is not None else None, headers=h)
    for a in range(4):
        try:
            with urllib.request.urlopen(r, timeout=to) as x:
                return x.read().decode("utf-8", "replace")
        except Exception:
            if a == 3:
                raise
            time.sleep(3 + 3 * a)


def layout(t):
    """Column headers by field name, group header first. The first of two equal field names wins."""
    m = re.search(r"<groupedColumns>(.*?)</groupedColumns>|<columns>(.*?)</columns>", t, flags=re.S)
    cols, grp = [], []
    for tag in re.finditer(
        r'<DataGridColumnGroup headerText="([^"]*)"|</DataGridColumnGroup>|<DataGridColumn [^>]*?dataField="([^"]*)"[^>]*?headerText="([^"]*)"',
        m.group(0) if m else "",
    ):
        s = tag.group(0)
        if s.startswith("<DataGridColumnGroup"):
            grp.append(tag.group(1))
        elif s.startswith("</"):
            grp and grp.pop()  # noqa: B018
        elif tag.group(2) not in [c for c, _ in cols]:
            h = " ".join([*grp, tag.group(3)])
            cols.append((tag.group(2), re.sub(r"\\?&lt\\?;br\\?&gt\\?;", " ", h)))
    return cols


def blocks(t):
    """One gridData.push is one row: the cN = textFormmat("value") lines before it plus the literals in the object."""
    parts = t.split("gridData.push(")
    for k in range(1, len(parts)):
        seg = parts[k - 1]
        seg = seg[seg.rfind("});") + 1 if "});" in seg else 0 :]
        vals = dict(re.findall(r'(c\d+)\s*=\s*textFormmat\("([^"]*)"', seg))
        vals.update(dict(re.findall(r'(c\d+)\s*=\s*\("([^"]*)" == (?:0|"")\)', seg)))
        lit = dict(re.findall(r'"(\w+)"\s*:\s*"([^"]*)"', parts[k][: parts[k].find("})")]))
        vals.update(
            {k: v for k, v in re.findall(r'(c\d+)\s*=\s*"([^"]*)";', seg) if k not in vals}
        )  # key indicators page: plain values
        mo = re.findall(r'if\("(\d{2})" == "13"\)', seg)  # manufacturing page: month is in a condition (13 = total)
        if mo and "month" not in lit:
            lit["month"] = mo[-1]
        y = re.findall(r'if\("(\d{4})" == endDate\)', seg)  # province page: year is in a condition
        if y and "year" not in lit:
            lit["year"] = y[-1]
        yield seg, vals, lit


def pages():
    for name, (page, menu, keys) in PAGES.items():
        t = get(f"{BASE}{page}.do?menuId={menu}&locale=ko")
        with gzip.open(OUT / f"{page}.html.gz", "wt", encoding="utf-8") as f:
            f.write(t)
        cols = [(c, h) for c, h in layout(t) if c not in keys]
        seen, rows = set(), []
        for _, vals, lit in blocks(t):
            k = tuple(lit.get(x, "") for x in keys)
            if not k[0] or k in seen or not any(vals.get(c, "") != "" for c, _ in cols):
                continue
            seen.add(k)
            rows.append([*k, *[vals.get(c, "") for c, _ in cols]])
        rows.sort()
        with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow([*keys, *[h for _, h in cols]])
            w.writerows(rows)
        print(f"{name:20s} rows {len(rows):5d} cols {len(cols):3d}  {rows[0][0]}~{rows[-1][0]}")
        time.sleep(0.5)


def province_split():
    """Sales by province and use. The industry classification changed in 2020, so two tables are written."""
    with gzip.open(OUT / "selectEksaAscAsaChart.html.gz", "rt", encoding="utf-8") as f:
        t = f.read()
    m = re.search(r"<groupedColumns>(.*?)</groupedColumns>", t, flags=re.S)
    pairs = [(a, b) for a, b in re.findall(r'dataField="(\w+)" headerText="([^"]*)"', m.group(1)) if a.startswith("c")]
    cut = [i for i, (a, _) in enumerate(pairs) if a == "c8"][1]
    new, old = pairs[:cut], [*pairs[:6], *pairs[cut:]]
    rows = {"new": {}, "old": {}}
    for _, vals, lit in blocks(t):
        y, g = lit.get("year", ""), lit.get("gubun", "")
        if not y or g in ("", "개성") or not any(vals.values()):
            continue
        which, lay = ("new", new) if int(y) >= 2020 else ("old", old)
        rows[which][(y, g)] = [vals.get(c, "") for c, _ in lay]
    for which, lay, nm in (("new", new, "sales_province_use.csv"), ("old", old, "sales_province_use_old.csv")):
        with open(OUT / nm, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["year", "gubun", *[h for _, h in lay]])
            for k in sorted(rows[which]):
                w.writerow([*k, *rows[which][k]])
        ks = sorted(rows[which])
        print(nm, "rows", len(ks), ks[0][0], ks[-1][0], "cols", len(lay))


TV = [
    ("c1", "원자력"),
    ("c2", "유연탄"),
    ("c3", "무연탄"),
    ("c4", "유류"),
    ("c5", "LNG"),
    ("c6", "양수"),
    ("c91", "연료전지"),
    ("c92", "석탄가스화"),
    ("c93", "태양"),
    ("c94", "풍력"),
    ("c95", "수력"),
    ("c96", "해양"),
    ("c97", "바이오"),
    ("c98", "폐기물"),
    ("c912", "신재생 계"),
    ("c7", "기타"),
    ("c8", "전력시장 계"),
]


def trade_volume():
    t = get(BASE + "selectEkmaPtdBft.ajax", {"selYear": "N", "selRegion": "0"}, to=300)
    with gzip.open(OUT / "selectEkmaPtdBft_month.txt.gz", "wt", encoding="utf-8") as f:
        f.write(t)
    rows = []
    for seg, vals, _ in blocks(t):
        reg = re.search(r'localnm="([^"]*)"', seg)
        per = re.search(r'year = "[^"]*";\s*\}else\{\s*year = "(\d{4})/(\d{2})"', seg)
        if reg and per and vals:
            rows.append([per.group(1) + per.group(2), reg.group(1), *[vals.get(c, "") for c, _ in TV]])
    rows.sort()
    with open(OUT / "trade_volume_monthly.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ym", "region", *[h for _, h in TV]])
        w.writerows(rows)
    print("trade_volume_monthly rows", len(rows), rows[0][0], rows[-1][0], "regions", len({r[1] for r in rows}))


def peaks():
    now = dt.date.today()
    for name, d in (
        ("peak_monthly", {"beginDate": "200001", "endDate": now.strftime("%Y%m"), "selYear": "N", "selMonth": "Y"}),
        ("peak_annual", {"beginDate": "1990", "endDate": str(now.year), "selYear": "Y", "selMonth": "N"}),
    ):
        t = get(BASE + "selectEkgeEpsMep.ajax", d)
        with gzip.open(OUT / f"selectEkgeEpsMep_{name}.txt.gz", "wt", encoding="utf-8") as f:
            f.write(t)
        rows = sorted(
            [
                lit.get("year", ""),
                lit.get("month", ""),
                lit.get("day", ""),
                *[vals.get(c, "") for c in ("c1", "c3", "c4", "c5", "c6", "c7")],
            ]
            for _, vals, lit in blocks(t)
            if vals
        )
        with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(
                [
                    "year",
                    "month",
                    "day",
                    "설비용량 (MW)",
                    "공급능력 (MW)",
                    "최대전력 (MW)",
                    "공급예비력 (MW)",
                    "공급예비율 (%)",
                    "최대전력 일시",
                ]
            )
            w.writerows(rows)
        print(name, "rows", len(rows), rows[0][:2], rows[-1][:2])


if __name__ == "__main__":
    pages()
    province_split()
    trade_volume()
    peaks()
    record(OUT, "https://epsis.kpx.or.kr")
