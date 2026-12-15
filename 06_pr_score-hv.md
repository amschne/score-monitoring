Comment-only change to `src/score_hv/harvesters/gsi_satellite_radiance_channel.py`. It documents what the radiance channel statistics actually are. No code, longname or harvested output changes: the module's AST is identical before and after.

## Why
Two statistic names are misnomers. They stay as they are, because they are score-db metric names (`{sensor}_{stat}_GSIstage_{N}`) and renaming them would mean migrating database metadata. Without a note, readers and coding agents take them literally:
- `variance` is the satinfo observation-error **standard deviation** σₒ (K), not a variance. GSI makes it negative when the channel's runtime use flag is below 1 (passive).
- `sqrt_bias` is the **RMS** of the bias-corrected departure, not the square root of a bias.

The comments also note that `nobs_used` counts QC-passed obs including passive channels, and that the stage counter equals GSI's `o-g 0N`.

## How it was checked
Traced from the gsistat per-channel table to the GSI that NOAA-PSL/global-workflow `psl-develop` @ fb6e023 pins, DingLiuNOAA/GSI @ c9e1d87:
- `statsrad.f90:117-140`: the table, including the sign at `:121-122`;
- `setuprad.f90:577`, `:1359`, `:1376` and `:1923-1934`;
- `radinfo.f90:1153-1157`.

These GSI files are identical to NOAA-EMC/GSI develop @ 5cedbce. The full trace is in the radiance statistic glossary comment on NOAA-PSL/score-plotting#30.

## Testing
Comments only: `python -m py_compile` passes and the AST is unchanged, so no test is affected.

Companion PR: NOAA-PSL/score-monitoring, branch `docs/gsi-radiance-stat-names`.
