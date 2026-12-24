"""Monthly fuel costs (EPSIS), KRW/USD exchange rate (Bank of Korea ECOS) and allowance prices (KRX).

Source: epsis.kpx.or.kr; ecos.bok.or.kr table 731Y004; ets.krx.co.kr. ECOS uses the public sample key unless
ECOS_API_KEY is set. The sample key returns ten rows per request.
Output: data/raw/epsis/fuel_cost_monthly.csv, data/raw/fuel/fx_monthly.csv, data/raw/kau/kau_daily.csv, kau_auction.csv
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import time
import urllib.parse
import urllib.request

from _common import RAW, folder, record

UA = {"User-Agent": "Mozilla/5.0"}
FUEL_COLS = [
    "연료단가 원자력 (원/kWh)",
    "연료단가 유연탄 (원/ton)",
    "연료단가 무연탄 (원/ton)",
    "연료단가 유류 (원/kl)",
    "연료단가 LNG (원/ton)",
    "열량단가 원자력 (원/Gcal)",
    "열량단가 유연탄 (원/Gcal)",
    "열량단가 무연탄 (원/Gcal)",
    "열량단가 유류 (원/Gcal)",
    "열량단가 LNG (원/Gcal)",
    "연료비단가 원자력 (원/kWh)",
    "연료비단가 유연탄 (원/kWh)",
    "연료비단가 무연탄 (원/kWh)",
    "연료비단가 유류 (원/kWh)",
    "연료비단가 LNG (원/kWh)",
]


def req(u, data=None, h=None, to=90):
    r = urllib.request.Request(u, data=data, headers={**UA, **(h or {})})
    for a in range(4):
        try:
            with urllib.request.urlopen(r, timeout=to) as x:
                return x.read().decode("utf-8", "replace")
        except Exception:
            if a == 3:
                raise
            time.sleep(2 + 2 * a)


def fuel():
    t = req(
        "https://epsis.kpx.or.kr/epsisnew/selectEkmaFucUpf.ajax",
        urllib.parse.urlencode(
            {"beginDate": "200101", "endDate": dt.date.today().strftime("%Y%m"), "selYear": "N"}
        ).encode(),
        {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8", "X-Requested-With": "XMLHttpRequest"},
    )
    (RAW / "epsis" / "fuel_cost_month.txt").write_text(t, encoding="utf-8")
    rows = []
    for blk in t.split("gridData.push(")[:-1]:
        seg = blk[blk.rfind("c1 = textFormmat") :]
        v = dict(re.findall(r'(c\d+) = textFormmat\("([^"]*)",count\);', seg))
        rows.append(v)
    per = re.findall(r'gridData\.push\(\{"Period":"(\d{4})/(\d{2})"', t)
    out = sorted(zip([a + b for a, b in per], rows, strict=True))
    with open(RAW / "epsis" / "fuel_cost_monthly.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ym", *FUEL_COLS])
        for ym, v in out:
            w.writerow([ym, *[v.get(f"c{i}", "") for i in range(1, 16)]])
    print("fuel months", len(out), out[0][0], out[-1][0])


def fx():
    rows = {}
    end = dt.date.today().strftime("%Y%m")
    key = os.environ.get("ECOS_API_KEY", "sample")
    start = 1
    while True:
        u = f"https://ecos.bok.or.kr/api/StatisticSearch/{key}/json/kr/{start}/{start + 9}/731Y004/M/201001/{end}/0000001/0000100"
        d = json.loads(req(u)).get("StatisticSearch", {})
        for r in d.get("row", []):
            rows[r["TIME"]] = r["DATA_VALUE"]
        if start + 9 >= int(d.get("list_total_count", 0)):
            break
        start += 10
        time.sleep(0.3)
    with open(RAW / "fuel" / "fx_monthly.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ym", "krw_per_usd_avg"])
        w.writerows(sorted(rows.items()))
    print("fx months", len(rows), min(rows), max(rows))


def kau():
    ref = {"Referer": "https://ets.krx.co.kr/contents/ETS/03/03010000/ETS03010000.jsp"}

    def krx(bld, **p):
        code = req("https://ets.krx.co.kr/contents/COM/GenerateOTP.jspx?bld=" + bld + "&name=form", h=ref)
        body = urllib.parse.urlencode(
            {**p, "code": code, "pagePath": "/contents/ETS/03/03010000/ETS03010000.jsp"}
        ).encode()
        return json.loads(
            req(
                "https://ets.krx.co.kr/contents/ETS/99/ETS99000001.jspx",
                body,
                {
                    **ref,
                    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                    "X-Requested-With": "XMLHttpRequest",
                },
            )
        )

    items = [
        (i["isu_abbrv"].split(" ")[0], i["isu_cd"])
        for i in krx("COM/ets_itemSearch2")["result"]
        if i["isu_abbrv"].startswith("KAU")
    ]
    (RAW / "kau" / "items.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    daily, auc = [], []
    today = dt.date.today()
    for name, cd in sorted(items):
        yy = 2000 + int(name[3:5])
        for y in range(yy - 1, yy + 2):  # a vintage trades until the middle of the next year
            if y < 2015 or y > today.year:
                continue
            d = krx("ETS/03/03010000/ets03010000_05", isu_cd=cd, fromdate=f"{y}0101", todate=f"{y}1231")
            for r in d.get("DS1", []):
                daily.append(
                    [
                        r["trd_dd"],
                        name,
                        *[
                            r.get(k, "").replace(",", "")
                            for k in (
                                "tdd_clsprc",
                                "tdd_opnprc",
                                "tdd_hgprc",
                                "tdd_lwprc",
                                "acc_trdvol",
                                "acc_trdval",
                                "wt_avg_prc",
                            )
                        ],
                    ]
                )
            a = krx("ETS/03/03010000/ets03010000_06", isu_cd=cd, fromdate=f"{y}0101", todate=f"{y}1231")
            for r in a.get("output", []):
                auc.append(
                    [
                        r["trd_dd"],
                        name,
                        *[
                            r.get(k, "").replace(",", "")
                            for k in (
                                "onewayauct_appl_qty",
                                "auct_trd_qty",
                                "auct_trd_rto",
                                "auct_trd_partc_cnt",
                                "acc_trdcnt",
                                "hgst_ord_prc",
                                "lwst_ord_prc",
                                "acc_trdvol",
                                "clsprc",
                            )
                        ],
                    ]
                )
            time.sleep(0.25)
        print(name, len(daily), len(auc), flush=True)
    with open(RAW / "kau" / "kau_daily.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["date", "vintage", "close", "open", "high", "low", "volume_t", "value_krw", "wavg_price"])
        w.writerows(sorted(daily))
    with open(RAW / "kau" / "kau_auction.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "date",
                "vintage",
                "offered_t",
                "bid_t",
                "bid_ratio_pct",
                "bidders",
                "winners",
                "highest_bid",
                "lowest_bid",
                "awarded_t",
                "award_price",
            ]
        )
        w.writerows(sorted(auc))


if __name__ == "__main__":
    for name in ("epsis", "fuel", "kau"):
        folder(name)
    fuel()
    fx()
    kau()
    record(RAW / "epsis", "https://epsis.kpx.or.kr")
    record(RAW / "fuel", "https://ecos.bok.or.kr")
    record(RAW / "kau", "https://ets.krx.co.kr")
