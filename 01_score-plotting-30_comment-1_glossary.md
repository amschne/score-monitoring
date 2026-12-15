## Glossary: GSI radiance fit statistics as named in score-hv and score-db (2026-12-15)

**Read this before interpreting or relabelling any `gsi_satellite_radiance_channel` statistic.** Two names don't mean what they say:
- `sqrt_bias` is the **RMS** of the bias-corrected departure.
- `variance` is the satinfo obs-error **standard deviation** σₒ (K). Its sign marks the channel's runtime use flag.

The names are kept on purpose: they are part of the score-db metric names (`{sensor}_{stat}_GSIstage_{N}`) and metric types, and renaming them would mean migrating the database metadata. **Don't rename them.** Correct the meaning in labels, captions and docs instead.

**How it was checked.** Every row was traced from the harvest list to the GSI source:
- score-monitoring `scripts/db_gsi_obsfit.py:36-54` (also `db_cfsr_gdas_gsi_obsfit.py:37-55` and the metric-type registration in `db_test1.py:432-466`), on `as/gdas_gsi_soca_diags_sea_ice` @ 3634957. `db_gsi_obsfit.py` is identical on beta-test, rc and review/gsi-obsfit-scripts.
- score-hv `src/score_hv/harvesters/gsi_satellite_radiance_channel.py`, develop @ 001f864. It is the same blob on `update/soca_diags_depths_review_fixes` (#93).
- The GSI used by NOAA-PSL/global-workflow `psl-develop` @ fb6e023: `sorc/gsi_enkf.fd` = DingLiuNOAA/GSI @ c9e1d87 (`fix-bias-formatoverflow`). Its `statsrad.f90` and `setuprad.f90` are identical to NOAA-EMC/GSI develop @ 5cedbce.

### Where the numbers come from
- **gsistat** is `cat fort.2*` (GW `dev/scripts/exglobal_atmos_anal.sh:911`). The radiance section is fort.207.
- **Per-channel table:** `statsrad.f90:117-140`, format 1102 (`:164`). For each channel with at least one QC-passed ob it writes `i, nuchan, nusis, iasim, icerr, svar, stats(6), stats(3), stats(5), stats(4), stdev`.
- **score-hv:**
  - finds the table after the `rad total penalty_all=` line (statsrad `:112`; score-hv `:456`);
  - reads each 11-field row by column (`get_channel_stats`, `:268-293`);
  - stops at the `it satellite instrument` header (statsrad `:165-167`; score-hv `:464`).
- **The sums** are built in `setuprad.f90:1923-1934`, for every channel with `varinv > tiny` and `luse`. There is **no** `iuse_rad` test there.

### Statistics (`statistics = [...]`)

| score-hv / score-db name | column | GSI quantity | actual meaning | units |
|---|---|---|---|---|
| `nobs_used` | 4 | `iasim = nint(stats(1))` | Obs that **passed QC** for the channel. This includes passive (not assimilated) channels, which PSL's `passive_bc=.true.` QCs and counts (`setuprad.f90:577-580`). It is not "obs assimilated". | count |
| `nobs_tossed` | 5 | `icerr = nint(stats(2))` | Obs rejected by the **gross check only** (`setuprad.f90:1729-1737`; `stats(2)` at `:1736`); other QC rejections aren't counted. | count |
| `variance` ⚠ | 6 | `svar = varch`, negated if `iuse_rad < 1` (`statsrad.f90:121-122`) | **Not a variance.** It is the satinfo "error" column, i.e. the nominal obs-error **standard deviation** σₒ, before QC inflation or surface- and cloud-dependent errors (`radinfo.f90:751`; `setuprad.f90:577` `tnoise=varch`, `:1359` `error0=tnoise`, `:1376` `varinv=varinv/error0**2`). **Sign = runtime use flag:** > 0 the channel is assimilated (iuse ≥ 1); < 0 it is passive (iuse 0 = QC only, −1 = monitor). | K (signed) |
| `bias_pre_corr` | 7 | `stats(6)/n` | Mean departure **before** bias correction, `tb_obs − tsim` (`setuprad.f90:1226`). | K |
| `bias_post_corr` | 8 | `stats(3)/n` | Mean departure **after** bias correction (`tbc`, `setuprad.f90:1227-1233`). | K |
| `penalty` | 9 | `stats(5)/n` | Mean penalty per ob, Σ tbc²·varinv / n, with the QC-adjusted varinv. It is computed for passive channels too, but only iuse ≥ 1 channels enter J. | none |
| `sqrt_bias` ⚠ | 10 | `stats(4) = sqrt(Σ tbc²/n)` (`statsrad.f90:131`) | **Not the square root of a bias.** It is the **RMS of the bias-corrected departure** (O−B or O−A). Call it "RMS", not "RMSE": it is measured against the background or analysis, not the truth. | K |
| `std` | 11 | `stdev = sqrt(rms² − mean²)` (`statsrad.f90:133`) | Standard deviation of the bias-corrected departure; 0 when n = 1. | K |

### Variable (`variables = ['use']`) and stage suffix

| name | GSI source | actual meaning |
|---|---|---|
| `use` (`{sensor}_use_GSIstage_None`) | `RADINFO_READ` echo, `use=` (`radinfo.f90:780-813`, format 110/111) | The run's satinfo use flag **as read**. GSI can then turn a channel passive: with `adp_anglebc`, a new channel without bias coefficients gets `iuse_rad=-1` (`radinfo.f90:1153-1157`). After the echo, only the **sign of `variance`** shows the flag in effect at each stage. |
| `GSIstage_N` | score-hv counts radiance blocks (`:432-438`; the stage is a block counter, not read from `o-g NN`) | The N-th radiance block, which equals `o-g 0N`. Stage 1 = O−B (before outer loop 1); stage 2 = O−A after outer loop 1; stage 3 = final O−A after outer loop 2. The psl-develop template sets `miter=2` and `write_diag(3)=.true.` (`exglobal_atmos_anal.sh:752,755`), so stage 2 is **not** the final analysis fit unless the run overrides `SETUP` (score-plotting#30, F1). |

### Caveats
- **Missing rows.** A channel row is printed only if `nobs_used > 0` (`statsrad.f90:120`). A missing row means no QC-passed obs, not zero-valued statistics.
- **All-sky channels.** `stats(3)`, `(4)` and `(6)` are weighted by `cld_rbc_idx`, which is 0 where the observed and background cloud disagree (`radiance_mod.f90:1175-1342`). The divisor `n` (`stats(1)`, `setuprad.f90:1930`) counts every QC-passed ob. So for all-sky microwave channels the mean, RMS and std are diluted by the fraction with `cld_rbc_idx=0`. This doesn't apply to the 1996–97 overlap stream, which has no AMSU-A yet.
- **Units in score-db.** `db_test1.py:466` registers every radiance stat with `measurement_units='K'`, including the counts, penalty and use, which are dimensionless.
- **score-hv longnames** (`:268-293`) repeat the mislabels: "variance for satellite channel", "square root of (o-g with bias correction)\*\*2", and "used in the GSI analysis" for nobs_used. Fixing those strings changes harvested metadata, so it is left for a coordinated score-hv/score-db change.
- **Where it matters downstream:**
  - score-plotting F3 (`sqrt()` applied to `variance` for the y-limits) and F7–F9 (labels "obs error variance" and "RMSE", and "used" counts);
  - the obs-usage dashboard, which counts a channel as assimilated only when `variance > 0` (score-monitoring `scripts/obs_usage_gsistat.py:163-172`).
