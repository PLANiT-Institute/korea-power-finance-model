"""KEPCO financial statements from DART (quarterly, half-year and annual reports; separate and consolidated).

Source: DART open API, fnlttSinglAcntAll. Needs a free key in the environment variable DART_API_KEY.
Output: data/raw/dart/kepco_{year}_{report}_{OFS|CFS}.json (responses), kepco_dart_long.csv, fetch_log.csv
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

from _common import folder, record

OUT = folder("dart")
CORP = "00159193"  # KEPCO
REPORTS = {"11013": "Q1", "11012": "Q2", "11014": "Q3", "11011": "Q4"}
YEARS = range(2015, dt.date.today().year + 1)


def key():
    k = os.environ.get("DART_API_KEY")
    if not k:
        sys.exit("set DART_API_KEY (free key: https://opendart.fss.or.kr)")
    return k


def fetch(k, year, rc, fs):
    out = OUT / f"kepco_{year}_{rc}_{fs}.json"
    if out.exists():
        return json.loads(out.read_text(encoding="utf-8"))
    q = urllib.parse.urlencode({"crtfc_key": k, "corp_code": CORP, "bsns_year": year, "reprt_code": rc, "fs_div": fs})
    with urllib.request.urlopen("https://opendart.fss.or.kr/api/fnlttSinglAcntAll.json?" + q, timeout=60) as r:
        d = json.loads(r.read().decode("utf-8"))
    if d.get("status") == "000":
        out.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    time.sleep(0.25)
    return d


def main():
    k = key()
    rows, log = [], []
    for y in YEARS:
        for rc, q in REPORTS.items():
            for fs in ("OFS", "CFS"):
                try:
                    d = fetch(k, y, rc, fs)
                except Exception as e:
                    log.append((y, q, fs, "ERR", type(e).__name__))
                    continue
                st = d.get("status")
                log.append((y, q, fs, st, len(d.get("list", []))))
                for it in d.get("list", []):
                    rows.append(
                        {
                            "year": y,
                            "q": q,
                            "period": f"{y}{q}",
                            "fs": fs,
                            "rcept_no": it.get("rcept_no"),
                            "sj_div": it.get("sj_div"),
                            "sj_nm": it.get("sj_nm"),
                            "account_id": it.get("account_id"),
                            "account_nm": (it.get("account_nm") or "").strip(),
                            "account_detail": it.get("account_detail"),
                            "thstrm_nm": it.get("thstrm_nm"),
                            "thstrm_amount": it.get("thstrm_amount"),
                            "thstrm_add_amount": it.get("thstrm_add_amount"),
                            "frmtrm_amount": it.get("frmtrm_amount"),
                            "ord": it.get("ord"),
                            "currency": it.get("currency"),
                        }
                    )
    with open(OUT / "kepco_dart_long.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(OUT / "fetch_log.csv", "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([("year", "q", "fs", "status", "n")] + log)
    ok = sum(1 for r in log if r[3] == "000")
    print(f"reports ok {ok}/{len(log)}, rows {len(rows)}")
    for r in log:
        if r[3] != "000":
            print("  missing", r)


if __name__ == "__main__":
    main()
    record(OUT, "https://opendart.fss.or.kr")
