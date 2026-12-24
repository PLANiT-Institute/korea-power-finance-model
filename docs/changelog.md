# Changelog

## 0.1.0 (2026-12-24)

First version in this repository. The research code was rewritten as one package without changing results, apart from the corrections below.

- One input file with unit, status, source and note for every value.
- Network data as documented CSV files; synthetic example included.
- Unit and identity tests, and a regression test for all reference tables.
- Corrected: unit error in the grid cost of fixed-grid control runs (KI-3).
- Corrected: social cost of the interest-rate shock runs now includes the shock for new plants as well as for the grid (KI-4).
- Kept on purpose: two errors in 2026 allowance revenue (KI-1, KI-2), with a switch.
