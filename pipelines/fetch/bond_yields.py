"""Daily final quotation yields since 2015: government bonds, KEPCO bonds, corporate bonds.

Source: bond information service of the Korea Financial Investment Association (kofiabond.or.kr). No key needed.
Output: data/raw/kofiabond/trm_{batch}_{yyyymm}.xml (responses), yields_daily.csv
"""

from __future__ import annotations

import csv
import datetime as dt
import re
import time
import urllib.request

from _common import folder, record

OUT = folder("kofiabond")
BATCH = {
    "a": [
        ("3000", "ktb3", "국고채 3년"),
        ("3002", "kepco3", "한전채 3년"),
        ("3009", "corpAA3", "회사채 AA- 3년"),
        ("3010", "corpBBB3", "회사채 BBB- 3년"),
        ("3013", "ktb10", "국고채 10년"),
        ("3006", "ktb1", "국고채 1년"),
    ],
    "b": [
        ("3007", "ktb5", "국고채 5년"),
        ("3004", "kdb1", "산금채 1년"),
        ("3015", "msb91", "통안증권 91일"),
        ("3003", "msb2", "통안증권 2년"),
        ("3014", "ktb20", "국고채 20년"),
        ("3017", "ktb30", "국고채 30년"),
    ],
}
URL = "https://www.kofiabond.or.kr/proframeWeb/XMLSERVICES/"


def fetch(batch, start, end):
    out = OUT / f"trm_{batch}_{start[:6]}.xml"
    if out.exists() and dt.date.fromtimestamp(out.stat().st_mtime).strftime("%Y%m%d") > end:  # the month was complete
        return out.read_text(encoding="utf-8")
    codes = "".join(f"<val{5 + i}>{c[0]}</val{5 + i}>" for i, c in enumerate(BATCH[batch]))
    xml = (
        '<?xml version="1.0" encoding="utf-8"?><message><proframeHeader><pfmAppName>BIS-KOFIABOND</pfmAppName>'
        "<pfmSvcName>BISLastAskPrcROPSrchSO</pfmSvcName><pfmFnName>listTrm</pfmFnName></proframeHeader><systemHeader></systemHeader>"
        f"<BISComDspDatDTO><val1>DD</val1><val2>{start}</val2><val3>{end}</val3><val4>1530</val4>{codes}</BISComDspDatDTO></message>"
    )
    req = urllib.request.Request(
        URL,
        data=xml.encode("utf-8"),
        headers={
            "Content-Type": "application/xml; charset=UTF-8",
            "User-Agent": "Mozilla/5.0",
            "Referer": "https://www.kofiabond.or.kr/websquare/websquare.html",
        },
    )
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                t = r.read().decode("utf-8")
            break
        except Exception:  # responses often break off
            if attempt == 4:
                raise
            time.sleep(2 + attempt * 2)
    out.write_text(t, encoding="utf-8")
    time.sleep(0.4)
    return t


def parse(t, batch):
    rows = {}
    for blk in re.findall(r"<BISComDspDatDTO>(.*?)</BISComDspDatDTO>", t, flags=re.S):
        v = dict(re.findall(r"<(val\d+)>([^<]*)</\1>", blk))
        d = v.get("val1", "").replace("-", "").replace(".", "").strip()
        if not re.fullmatch(r"\d{8}", d):
            continue  # summary rows: highest, lowest, average
        rows[d] = {
            c[1]: (float(v[f"val{2 + i}"]) if v.get(f"val{2 + i}") not in (None, "", "0.000") else None)
            for i, c in enumerate(BATCH[batch])
        }
    return rows


def main():
    today = dt.date.today()
    allrows = {}
    for b in BATCH:
        for y in range(2015, today.year + 1):
            n = 0
            for mth in range(1, 13):  # responses are cut at about 32 KB, so ask month by month
                if (y, mth) > (today.year, today.month):
                    break
                last = (dt.date(y + (mth == 12), mth % 12 + 1, 1) - dt.timedelta(days=1)).day
                r = parse(fetch(b, f"{y}{mth:02d}01", f"{y}{mth:02d}{last:02d}"), b)
                n += len(r)
                for d, vals in r.items():
                    allrows.setdefault(d, {}).update(vals)
            print(b, y, n)
    names = [c[1] for b in BATCH.values() for c in b]
    with open(OUT / "yields_daily.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["date", *names])
        for d in sorted(allrows):
            w.writerow([d, *[allrows[d].get(n, "") if allrows[d].get(n) is not None else "" for n in names]])
    print("days", len(allrows), min(allrows), max(allrows))


if __name__ == "__main__":
    main()
    record(OUT, "https://www.kofiabond.or.kr")
