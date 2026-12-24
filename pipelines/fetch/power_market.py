"""Monthly wholesale prices and settlement prices by fuel (EPSIS), and REC trades (renewable one-stop portal).

Source: epsis.kpx.or.kr and onerec.kmos.kr. No key needed.
Output: data/raw/epsis/smp_monthly.csv, settlement_price_monthly.csv; data/raw/rec/rec_monthly.csv; raw responses
"""

from __future__ import annotations

import csv
import datetime as dt
import re
import time
import urllib.parse
import urllib.request

from _common import folder, record

UA = {
    "User-Agent": "Mozilla/5.0",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "X-Requested-With": "XMLHttpRequest",
}
FUELS = [
    "원자력",
    "유연탄",
    "무연탄",
    "유류",
    "LNG",
    "양수",
    "신재생",
    "기타",
]  # legend order on the page = Value, Value2..Value8


def post(url, body):
    req = urllib.request.Request(url, data=body.encode(), headers=UA)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 + 2 * attempt)


def epsis():
    out = folder("epsis")
    for nm in ("selectEkmaSmpSmpChart", "selectEkmaUpsBftChart"):
        t = post(f"https://epsis.kpx.or.kr/epsisnew/{nm}.ajax", "export_type=xlsx")
        (out / f"{nm}.txt").write_text(t, encoding="utf-8")
    # SMP: monthly rows look like "Date":"2002/01"
    t = (out / "selectEkmaSmpSmpChart.txt").read_text(encoding="utf-8")
    rows = re.findall(r'"Date":"(\d{4})/(\d{2})",\s*"Value":"([^"]*)",\s*"Value2":"([^"]*)",\s*"Value3":"([^"]*)"', t)
    with open(out / "smp_monthly.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ym", "smp_v1", "smp_v2", "smp_v3"])
        for y, m, a, b, c in rows:
            w.writerow([f"{y}{m}", a, b, c])
    print("smp months", len(rows), rows[0][:2], rows[-1])
    t = (out / "selectEkmaUpsBftChart.txt").read_text(encoding="utf-8")
    blocks = re.findall(r'"Date":"(\d{4})/(\d{2})/01",(.*?)\}\);', t, flags=re.S)
    with open(out / "settlement_price_monthly.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ym", *FUELS])
        for y, m, body in blocks:
            v = dict(re.findall(r'"(Value\d*)":Number\("([^"]*)"\)', body))
            w.writerow([f"{y}{m}", *[v.get("Value" + ("" if i == 0 else str(i + 1)), "") for i in range(8)]])
    print("settlement months", len(blocks), blocks[0][:2], blocks[-1][:2])


def rec():
    out = folder("rec")
    url = "https://onerec.kmos.kr/portal/rec/selectRecReport_tradePerformanceList.do?key=1971"
    rows = []
    for y in range(2017, dt.date.today().year + 1):
        t = post(
            url,
            urllib.parse.urlencode(
                {"key": "1971", "year_from1": y, "month_from1": "01", "year_to1": y, "month_to1": "12"}
            ),
        )
        (out / f"trade_{y}.html").write_text(t, encoding="utf-8")
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t, flags=re.S):
            c = [
                re.sub(r"<[^>]+>|\s+", " ", x).strip() for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S)
            ]
            if len(c) == 5 and re.fullmatch(r"\d{4}\.\d{2}", c[0]):
                rows.append([c[0].replace(".", ""), *[x.replace(",", "") for x in c[1:]]])
        time.sleep(0.4)
    with open(out / "rec_monthly.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ym", "spot_avg_price_krw_rec", "spot_volume_rec", "contract_volume_rec", "total_volume_rec"])
        w.writerows(rows)
    print("rec months", len(rows), rows[0], rows[-1])


if __name__ == "__main__":
    epsis()
    rec()
    record(folder("epsis"), "https://epsis.kpx.or.kr")
    record(folder("rec"), "https://onerec.kmos.kr")
