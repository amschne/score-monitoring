## Session checkpoint 2026-12-15 (resumed after a lost session; read-only, nothing deployed)

This comment answers the user's follow-up questions and triages the GPT-6.2 Sol acceptance review, with new checklist items. Statistic names are explained in the glossary comment on score-plotting#30. All branch SHAs in this issue were re-checked with `git ls-remote` and match; none moved.

### 1. Which GSI and build_gsinfo-fix the earlier reviews used
- **build_gsinfo-fix: yes.** NOAA-PSL/global-workflow `psl-develop` @ fb6e023 pins `parm/gsinfo` = build_gsinfo-fix @ **9a16eaf**, which is also the `psl-develop` tip. The archive records name 9a16eaf for the v2 and overlap experiments and 888fb45 for sfsv3; `888fb45` → `9a16eaf` only adds the ssu_n11/hirs3_n15 iuse=−2 fix.
- **GSI and global-workflow: no.** The 2026-12-15 reviews used NOAA-EMC/GSI develop @ 5cedbce and EMC global-workflow develop @ 6183990. psl-develop pins:
  - `sorc/gsi_enkf.fd` = DingLiuNOAA/GSI @ **c9e1d87** (`fix-bias-formatoverflow`, the branch tip);
  - `sorc/gdas.cd` = NOAA-PSL/GDASApp @ **da45036**.
- **Re-check against c9e1d87:** none of the GSI findings change.
  - The fork differs from EMC develop (merge base 86226fb) only in two files:
    - `radinfo.f90`: satbias_out coefficients are clipped instead of zeroed, and the default is now `reset_bad_radbc=.true.`;
    - `read_prepbufr.F90`: aircraft obs with a missing SID skip the T-bias table and stay assimilable without bias correction.
  - EMC develop has changes the fork lacks: the CRTM microwave "measles" fix (#1039), intjo/stpjo, getsiga, build and EnKF.
  - Every cited writer and setup routine is byte-identical: statsrad, statsoz, statsconv, dtast, setuprad, setupoz, setupw/t/q/ps, glbsoi, setuprhsall, pcgsoi, convinfo, ozinfo, obsmod, gsimod, read_obs, read_atms, qcmod, genstats_gps and jfunc.
  - Line numbers cited in `read_prepbufr.F90` shift by +1 after line 373 and by +7 after line ~1625. The cited `radinfo.f90` lines don't move.
- **global-workflow differences that matter** (psl-develop vs. EMC develop):
  - **`OBS_INPUT` defaults to `obs_input_reanl_nasa_ozone.txt`** (`dev/parm/config/gfs/config.anal:159`; the NCEP-ozone line is commented out at `:160`). Review items B2 and C12 assumed the NCEP-ozone file. Both reanalysis templates have the `atmsbufr atms n20 atms_n21` typo (line 144) and the duplicate Metop-C amsua/mhs/iasi lines. The two templates differ only in ozone sensors that start in late 2004 or later (Aura OMI and MLS, OMPS), so the overlap pilot (Dec 1996–May 1997) is unaffected by any of this.
  - **The generated info files are copied next to gsistat** as `global_satinfo.txt`, `global_convinfo.txt` and `global_ozinfo.txt` (`exglobal_atmos_anal.sh:912-918`, added in e13a8bb5 on 2026-05-14). Wherever these reach S3, they are the run's **effective** intent, including `USE_2M_OBS` (A1). See R1 below.
  - Unchanged:
    - gsiparm `miter=2`, `write_diag(1..3)=T,F,T`, `passive_bc`, `adp_anglebc`, `aircraft_t_bc` (`:752-810`), and `cat fort.2*` (`:911`);
    - `ush/create_gsi_info.sh`, byte-identical, including the `USE_2M_OBS` sed at `:103-108`.
  - PSL additions: SSU 1b input (`ssubufr`) and the NASA netCDF ozone files.
- **Runtime is not verified.** These are repository pins. The executable, the experiment's `config.anal` and `SETUP`, `OBS_INPUT` and `USE_2M_OBS` for the scout runs still need runtime evidence: probe v2 in score-plotting#30, plus the scout operator's `HOMEgfs` submodule status.

### 2. The sign of the radiance "variance" (GSI c9e1d87)
- **Meaning:** `statsrad.f90:121-122` sets `svar = varch(i)` and, if `iuse_rad(i) < 1`, `svar = -svar`.
  - The magnitude is the satinfo obs-error **standard deviation** (K), not a variance.
  - The sign is the channel's **runtime use flag**: + = assimilated (iuse ≥ 1), − = passive (0 = QC only, −1 = monitor).
- **When a row exists:** only when at least one ob passed QC (`:120`). PSL's `passive_bc=.true.` keeps passive channels in QC and in the counts (`setuprad.f90:577-580`).
- **Why it beats the echo:** the sign shows the flag **in effect**, after GSI turns new channels without bias coefficients passive (`radinfo.f90:1153-1157`). The `RADINFO_READ` echo `use=` is printed before that.
- **Ozone:** the same rule at `statsoz.f90:102-103` (negative if `iuse_oz /= 1`).
- **Used today:**
  - **Dashboard: yes.** A channel's `nobs` counts as assimilated only if `variance > 0` (`scripts/obs_usage_gsistat.py:163-172`; README 97-102; test `:154`). Negative rows are collapsed to 0.
  - **score-plotting: no, for the solid or dotted line style.** That comes from the echo `use` (`{sensor}_use_GSIstage_None`, pre-reset). The signed value is used only in `sqrt()` for the y-limits (F3: NaN → 0 for passive channels).
- **Should it be used more? Yes:**
  - V1 (new item below);
  - B4 (already listed);
  - in score-plotting, draw dotted where `variance_GSIstage_N < 0` per cycle and stage, and use `abs()` for the limits (F3).

### 3. `/media/darr/src/score-monitoring/cylc_scout_v2`: not known before today
- **Nothing on GitHub names it.**
  - `.gitignore` ignores `cylc_*`, `*/*.env` and `*/bin/*.py` on beta-test and rc, so the directory and its installed scripts are untracked.
  - The teammate's branch `beta-test/gdas_gsi_soca_diags_sea_ice` (924077a) has **no `obs_usage_*.py`** and no scout workflow directory. rc's tracked `cylc_scout_gdas_gsi_soca_diags/` (8f2516b) was written to "match the workflow running in production", but it has never been compared with `cylc_scout_v2`.
- **What actually runs is the copies.** `install_scripts.sh <dir> --force` copies `scripts/*.py` into `<dir>/bin/`, and `cylc install` copies those into the run directory. The code that runs is therefore those copies.
- **Provenance gap:** archive records store `score_monitoring.commit` from cylc's `log/version/vcs.json`. That is the checkout's HEAD at install time, and it says nothing about the ignored `bin/` copies or the env file. See P1 below.
- **Needed from the cluster** (commands in score-plotting#30, checkpoint step 3):
  - the checkout's branch and HEAD;
  - the `cylc_scout_v2` listing and its `flow.cylc` diff against rc;
  - which branch each `bin/*.py` matches;
  - the running schedulers;
  - and the probe's P line: which workflow and commit wrote each experiment's records.
- **Questions for the teammate:**
  1. Which workflow IDs are running, and from which checkout and branch?
  2. Was `cylc_scout_v2` derived from rc's `cylc_scout_gdas_gsi_soca_diags` or written separately?
  3. Does it write `/media/darr/results/obs_usage_archive`, and with which `OBS_USAGE_*` settings?
  4. Is it OK to track it in git (with secrets and `MAIL_ADDRESS` as placeholders)?
  5. #43's "After merging" steps assume `install_scripts.sh <workflow> --force` plus `cylc vr` on that directory. Confirm that this is how `cylc_scout_v2` is updated.

### 4. GPT-6.2 Sol acceptance review: triage

| claim | status |
|---|---|
| psl-develop → GSI c9e1d87, GDASApp da45036, gsinfo 9a16eaf; `GSIEXEC` can be overridden (`:75`); the 2 m sed | **Confirmed** |
| Both reanalysis templates carry the ATMS and Metop-C defects | **Confirmed.** No effect on the overlap pilot. |
| A passive channel can have a positive count; ozone row absent when every ob is rejected | **Confirmed** (this is A2) |
| Truncated log accepted as valid, then "no obs read" | **Confirmed by code reading:** `valid` needs only the headers (`obs_usage_gsistat.py`). This is Copilot comment 5 on #29. |
| Missing log and "none read" share one fill in the 1b proposal | **Correct.** M1 below needs a design decision. |
| False green: a monitor-only channel assimilated; a subtype missing at a later stage | **Confirmed** (B4; #29 comment 7). The second needs a whole subtype to vanish between stages, which is unlikely with real GSI because each outer loop re-counts the same obs, but it is cheap to guard. |
| Monitored subtypes make an expected type red | **Confirmed** (B6) |
| `--changed-only` leaves a deleted PNG missing | **Confirmed.** The skip needs only a signature match and `summary.json` (`obs_usage_dashboard.py:516-523`). **It is worse than reported:** the signature (args plus archive size and mtime, `:197-201,252-255`) excludes the dashboard code. Once a month's records are complete, its archive file stops changing, so a deployed classifier or renderer change (#45/#46/1b) would **never re-render** that month. See S1. |
| The archive stores classified outcomes, so changing the renderer can't fix old records | **Confirmed** (`obs_usage_archive.py:84-103`). Re-record with catch-up mode; see RR. |
| 728 expected six-hourly cycles in the overlap; a staged O−B figure isn't the dashboard; the dashboard isn't pulled on-prem; check_deployment failed | **Confirmed** (182 days × 4; score-plotting#30 E, F, 5b) |
| Palette ΔE 25.0, contrast ≥ 4.5:1 | Consistent with 1b |
| Mixed-month green; cycle-interval and date-range guards; strip labels across gaps | Already listed (#29 comments 1, 3, 4 and 8) |

### 5. New checklist items (each one needs the user's OK; small commits with tests on `style/obs-usage-dashboard`, as in 1b)
- [ ] **R1 run info files.** When `global_{sat,conv,oz}info.txt` exist next to gsistat, use them as the run's effective intent, keep build_gsinfo-fix as the reference, and record both in each record. A difference between them becomes ◆, which then also works for conventional data. This settles A1. Probe v2's I line shows whether S3 has them for the overlap stream.
- [ ] **V1 run-passive evidence.** Keep negative-variance channels with `nobs > 0` as "run passive" evidence. Then reasons can say "run passive at iteration N (negative variance)" instead of the generic "n/m intended channels not assimilated". This was reproduced on a synthetic 3-stage log.
- [ ] **S1 stale renders.** Add the dashboard code version (a script hash or the score-monitoring commit) to the `--changed-only` signature, and skip only if **every** expected output exists. Until then, **delete `<output>/.obs_usage_dashboard_state.json` whenever a new dashboard version is deployed** (step 4 "Try the restyled dashboard" and the landing in 5).
- [ ] **M1 unknown evidence.** Give missing, invalid and incomplete logs a marker of their own (for example hatching or "?") and a status in the CSV, never folded into "none read". The user decides.
- [ ] **P1 provenance.** Record a hash of the installed `bin/obs_usage_*.py` (or `git describe` of the source) in each record. The cylc commit alone doesn't identify ignored copies.
- [ ] **RR re-record the pilot.** After classifier changes, re-record the overlap cycles from the original gsistat logs with catch-up mode into an **isolated** `OBS_USAGE_ARCHIVE_DIR`, render into a fresh folder, and reconcile a few agreed cycles: log → record → CSV → figure.

### 6. Evidence handoff for the acceptance review (answers to GPT-6.2's three requests)

1. **Commits.**
   - Deployed per score-plotting#30, not re-verified on the cluster today:
     - plotting: `rc/beta-2026-12-15` @ bf821e3 in `score-plot-beta`;
     - dashboard renderer: score-monitoring `rc/production-2026-12-11` @ 39565bc in `score-monitor-beta`.
   - Proposed: #45 9df3b16 and #46 cb167fa. The 1b categories are **not implemented** (the prototype was not kept), and no dashboard code is unpushed. The only unpushed work is the two comment-only doc commits below.
   - **Archive writer: not verified** (§3; probe P line).
   - Workflow, GSI, gsinfo and GDASApp: repository pins in §1. **Runtime not verified:**
     - executable identity: needs `git -C $HOMEgfs submodule status` from the scout operator;
     - effective `OBS_INPUT`, `USE_2M_OBS` and `SETUP`: needs the experiment's `config.anal`;
     - stages: probe Q1.
2. **Reconciliation table: not verified.** S3 isn't reachable from this session, and the archive and CSVs are on the cluster. The smallest check is probe v2 on three agreed overlap cycles; it prints the GSI evidence, the archive outcome and whether the log's sha256 matches the record. Add `grep <cycle>` of the cycle page's `*_status.csv`.
   - **Recommended design choices** (the user decides):
     - unknown evidence gets its own marker and status (M1);
     - a month is green only if every expected cycle is present and assimilated, and mixed intents are shown (#29 comment 8);
     - old outcomes are re-recorded into an isolated archive, never edited (RR).
3. **Slurm job 60839: not verified.** It was last seen `PENDING` on medmem around 20:10 UTC. The installed identities come from 5a (60832: `PASS installed`, `PASS obs usage dashboard runs … 39565bc`). **A dashboard-specific non-live pull and rollback has not been demonstrated.** `figures/obs_usage_dashboard_overlap` isn't in the on-prem pull. The smallest check: after E4, a one-off `rsync -n` of that folder into `$S/dashboard_stage`, then checksums, then a restore of the previous bundle.

### Documentation of the radiance statistic mislabels (2026-12-15)
- Two comment-only draft PRs document the names at the source. Neither changes code (AST-identical), longnames or DB names:
  - score-hv: @@PR_SCORE_HV@@ (`docs/gsi-radiance-stat-names` → `develop`; `src/score_hv/harvesters/gsi_satellite_radiance_channel.py`);
  - score-monitoring: @@PR_SCORE_MONITORING@@ (`docs/gsi-radiance-stat-names` → `as/gdas_gsi_soca_diags_sea_ice`; the statistics lists in `scripts/db_gsi_obsfit.py` and `scripts/db_cfsr_gdas_gsi_obsfit.py`, and the metric-type registration in `scripts/db_test1.py`).
- [ ] The user reviews and merges both (merge commits, no squash).
- [ ] Optional, later: merge the score-monitoring branch `--no-ff` into `rc/production-2026-12-11` (#43) to carry the comments into production. The merge is clean. Don't merge it into the review branches (#35/#36): it would bring all of `as/`'s history with it.
