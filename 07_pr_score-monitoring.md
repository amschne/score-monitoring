Comment-only change. It adds a note:
- after the radiance statistics lists in `scripts/db_gsi_obsfit.py` and `scripts/db_cfsr_gdas_gsi_obsfit.py`;
- at the metric-type registration in `scripts/db_test1.py`.

No code changes: each file's AST is identical before and after.

## Why
The names are score-db metric names, so they stay as they are, but two are misnomers:
- `variance` is the satinfo observation-error **standard deviation** (K). It is negative for passive channels.
- `sqrt_bias` is the **RMS** of the bias-corrected departure.

The note also says that `nobs_used` includes passive channels, and that every radiance metric type is registered in K, including the counts, penalty and use.

## How it was checked
Against DingLiuNOAA/GSI @ c9e1d87, the GSI pinned by NOAA-PSL/global-workflow `psl-develop` @ fb6e023. The CFSR-era GSI was not checked, and the `db_cfsr_gdas_gsi_obsfit.py` note says so. The full trace is in the radiance statistic glossary comment on NOAA-PSL/score-plotting#30.

## Base branch
`as/gdas_gsi_soca_diags_sea_ice` @ 3634957, as requested. The commit also merges cleanly into `rc/production-2026-12-11` (#43) if wanted later.

## Testing
Comments only: the ASTs are unchanged, so no test is affected.

Companion PR: NOAA-PSL/score-hv, branch `docs/gsi-radiance-stat-names`.
