# SCORE handoff bundle, 2026-12-15

This bundle moves the work of amschne's 2026-12-15 Copilot session, which could not write to NOAA-PSL, to a session that can. It supersedes the copies printed in that session's chat; see **Corrections** at the end. None of it has been posted to NOAA-PSL, pushed there or merged.

## Prompt for the NOAA-PSL-scoped session

> In the folder holding this bundle, run `bash 10_run_steps.sh`, which is a dry run, and check that it ends with "dry run finished". Then run `bash 10_run_steps.sh --go`. Report the five URLs it prints and any `STOP` line. Don't merge anything, and don't work around a failed check. Details are in `00_README.md`.

## Files

| file | content | goes to |
|---|---|---|
| `01_score-plotting-30_comment-1_glossary.md` | radiance statistic glossary | comment on NOAA-PSL/score-plotting#30 (post it first) |
| `02_score-plotting-30_comment-2_checkpoint.md` | session checkpoint, probe v2, steps for a new cluster login | comment on NOAA-PSL/score-plotting#30 |
| `03_score-monitoring-48_comment_checkpoint.md` | session checkpoint: PSL pins, variance sign, `cylc_scout_v2`, GPT-6.2 review triage, new items R1/V1/S1/M1/P1/RR | comment on NOAA-PSL/score-monitoring#48 |
| `04_score-hv.patch` | comment-only commit for score-hv | draft PR → `develop` |
| `05_score-monitoring.patch` | comment-only commit for score-monitoring | draft PR → `as/gdas_gsi_soca_diags_sea_ice` |
| `06_pr_score-hv.md`, `07_pr_score-monitoring.md` | PR descriptions (neither repo has a PR template) | `gh pr create --body-file` |
| `08_resume_pointers.py` | links the new comments from step 1 of "How to resume" in both issue bodies | run by `10` (step 3) |
| `09_gsistat_probe2.py` | the probe embedded in `02`, as a file | the user, on the cluster |
| `10_run_steps.sh` | steps 1–3 below in one process, with every check enforced; a dry run unless given `--go` | run it |

## Steps

Everything runs through `10_run_steps.sh`, in one process, so no step depends on shell variables surviving between commands.

1. **Dry run:** `bash 10_run_steps.sh`. It must end with `dry run finished: nothing was changed.` On the way it:
   - checks every file against `SHA256SUMS`;
   - rebuilds both commits from the patches in scratch clones and requires the exact SHAs:
     - score-hv `cacd7ac3170eee2b16bd2fee6a526f7b2cd9744c` (tree `8d0f5b0`), on `develop` @ `001f864`;
     - score-monitoring `125d0a6f4afcf7564c3a309d25ff912bda4177f5` (tree `485bb78`), on `as/gdas_gsi_soca_diags_sea_ice` @ `3634957`.

     An identical SHA means the same tree, message, author and dates as the commit made and reviewed in the original session.
   - confirms that every changed Python file is comment-only (identical AST);
   - stops if a branch `docs/gsi-radiance-stat-names` already exists on NOAA-PSL with other content;
   - prints the one-line "How to resume" change for each issue, using stand-in URLs.
2. **For real:** `bash 10_run_steps.sh --go`. It repeats the checks, then:
   1. pushes `docs/gsi-radiance-stat-names` to NOAA-PSL/score-hv and NOAA-PSL/score-monitoring, and opens a **draft** PR into each base, with `06` and `07` as the descriptions;
   2. fills the two PR links into `02` and `03`, and checks that no placeholder is left;
   3. posts `01` and `02` on score-plotting#30, then `03` on score-monitoring#48;
   4. adds a pointer to the three comments in step 1 of "How to resume" in both issue bodies (`08`).

   It ends by printing the five URLs.
3. **Report back:** the five URLs, and any `STOP` line. If the script stops, report the check instead of working around it. Re-running is safe: finished steps are recorded in `.handoff_state/` and skipped.

Nothing is merged: the user merges, with merge commits.

## For the user (cluster)

The steps for a new login are in `02`, section "Steps for the new login session":
1. shell setup;
2. snapshot;
3. Step 5b diagnosis (job 60839);
4. inventory of `cylc_scout_v2` (read-only);
5. probe v2.

Paste the output into a session for review. `09_gsistat_probe2.py` is the probe as a file; `02` also embeds it in a heredoc.

## Working rules (from the handoff issues)

- **Merging is the user's job.** Never merge or squash.
- **Commits:** as amschne (noreply address), with the Copilot `Co-authored-by` trailer, which is already in both patches. `10` rebuilds them under that identity even if the environment sets another one.
- **No personal data on GitHub.**
- **Cluster:** no score-db queries or plotting on the login node; heavy work goes through Slurm. Email doesn't work there.
- **The teammate's production workflow** (`darr_score_sqlalchemy1_env`) isn't touched.

## Corrections relative to the chat copy

These were found on re-checking the GSI source at c9e1d87.

**Glossary (`01`):**
- The `nobs_tossed` source is `setuprad.f90:1729-1737` (`stats(2)` at `:1736`), not `:1913-1921`.
- The radiance sums are at `:1923-1934`, not `:1922-1934`, and the divisor is `stats(1)` at `:1930`.

**Patches (`04`, `05`):**
- `04` has the same `1923-1934` fix.
- `05` now says stage 3 exists only when `miter=2` and `write_diag(3)` is true.
- Both commits were amended, so their SHAs changed from `4ee172b`/`6afe13b` to `cacd7ac`/`125d0a6`.
- Both patches now use 2 lines of context, so they still apply if a copy loses trailing whitespace (tested).

**#30 checkpoint (`02`):** `radinfo.f90` differs in the PSL fork; the cited line 157 doesn't move. The chat copy called every cited routine byte-identical.

**#48 checkpoint (`03`):**
- The archive records name 9a16eaf (v2, overlap) and 888fb45 (sfsv3).
- The ozone-template difference starts in late 2004.
- "The overlap period is closed" was an assumption; it is reworded.
- R1 keeps build_gsinfo-fix as the reference.
- The unpushed-work note is corrected.

**Both checkpoints:** they now link the two draft PRs (filled in at step 2).
