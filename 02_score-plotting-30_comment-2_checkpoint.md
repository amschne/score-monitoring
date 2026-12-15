## Session checkpoint 2026-12-15 (resumed after a lost session; read-only, nothing deployed)

Companion: the checkpoint comment on NOAA-PSL/score-monitoring#48 (PSL pins, the variance sign, `cylc_scout_v2`, the GPT-6.2 review triage) and the **radiance statistic glossary** comment on this issue. All branch SHAs in "Where things are" match `git ls-remote`.

### Section J: which GSI was reviewed
- **Pins.** The review used NOAA-EMC/GSI develop @ 5cedbce and EMC global-workflow @ 6183990. NOAA-PSL/global-workflow `psl-develop` @ fb6e023 pins GSI = DingLiuNOAA/GSI @ **c9e1d87**; build_gsinfo-fix @ 9a16eaf is the same as reviewed.
- **Effect: none.** All GSI code cited in F1–F16 is unchanged at c9e1d87. The fork differs from EMC develop only in `radinfo.f90` (bias-coefficient output and the `reset_bad_radbc` default; the cited line 157 doesn't move) and `read_prepbufr.F90` (aircraft T-bias tail lookup).
- **F1.** The psl-develop gsiparm template has `miter=2` and `write_diag(3)=.true.` (`dev/scripts/exglobal_atmos_anal.sh:752,755`), so stage 3 is the final O−A unless the experiment overrides `SETUP`.
  - The "1979 scout log" is not in score-hv's repo; `tests/data` is absent, so only the test assertions exist.
  - Probe v2's Q1 line decides F1.
- **F3/F7/F8 and the dashboard.** See the glossary comment: `variance` is σₒ (K), sign = use flag; `sqrt_bias` is the RMS after bias correction.

### Probe v2 (supersedes the Q1–Q6 probe in J; read-only)
It adds:
- **P** — each experiment's newest record: which workflow and score-monitoring commit wrote it, and its outcomes and failing rows;
- a check that the log's **sha256** matches the record;
- **V** — the variance sign per stage, including channels that the echo calls assimilated but that run passive;
- **I** — the run's `global_*info.txt` next to gsistat, with t/q 181/187 and spd 283 iuse (settles A1).

If the recorded path was a deleted cylc work file, it uses the scout S3 layout. It was tested against records written by score-monitoring 39565bc on a synthetic 3-stage log, with a stubbed S3 client.

```
mkdir -p $RB/tmp && cat > $RB/tmp/gsistat_probe2.py <<'PROBE'
"""Read-only evidence probe: python gsistat_probe2.py ARCHIVE [EXPERIMENT [YYYYMMDDHH]]

For the newest valid record of each experiment (or the given experiment/cycle):
P provenance and outcomes stored in the record; Q1-Q6 as in score-plotting#30 J;
V per-channel radiance "variance" sign per outer iteration (negative = run passive);
I generated info files next to gsistat and the run's t/q 181/187 and spd 283 iuse.
Nothing is written; S3 objects are streamed.
"""
import collections, datetime, gzip, hashlib, json, os, re, sys
from pathlib import Path

STAGE = re.compile(r'^\s*o-g\s+(\d\d)\s+(\S+)')
SUBTYPE = re.compile(r'^\s*o-g\s+01\s+(ps|t|q|uv)\s+asm\s+(\d{3})\s+(\d{4})\s')
WIND = re.compile(r'current vfit of (lidar wind|radar wind|radar reflectivity|flash extent)')
ECHO = re.compile(r'^\s*(\d+)\s+(\S+)\s+chan=\s*(\d+)\b.*?\buse=\s*(-?\d+)')
TEMPLATE = os.getenv('PROBE_GSISTAT_TEMPLATE', 's3://noaa-reanalyses-pds/analyses/scout_runs/'
                     '{exp}/%Y/%m/%Y%m%d%H/gdas.%Y%m%d/%H/analysis/atmos/gdas.t%Hz.gsistat.txt')
CONV_KEYS = [('t', '181'), ('t', '187'), ('q', '181'), ('q', '187'), ('spd', '283')]


def s3():
    import boto3
    from botocore import UNSIGNED
    from botocore.client import Config
    kid = os.getenv('AWS_ACCESS_KEY_ID')
    return boto3.client('s3', aws_access_key_id=kid or None,
                        aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY') or None,
                        config=Config(signature_version='s3v4' if kid else UNSIGNED))


def fetch(origin):
    if origin.startswith('s3://'):
        bucket, key = origin[5:].split('/', 1)
        data = s3().get_object(Bucket=bucket, Key=key)['Body'].read()
    else:
        data = Path(origin).read_bytes()
    return data.decode('latin-1').splitlines(), hashlib.sha256(data).hexdigest()


def resolve(origin, exp, cycle):
    if origin.startswith('s3://') or Path(origin).is_file():
        return origin, ''
    when = datetime.datetime.strptime(cycle, '%Y%m%d%H')
    return when.strftime(TEMPLATE.replace('{exp}', exp)), ' (recorded path gone: S3 layout used)'


def siblings(origin):
    if origin.startswith('s3://'):
        bucket, key = origin[5:].split('/', 1)
        prefix = key.rsplit('/', 1)[0] + '/'
        found = s3().list_objects_v2(Bucket=bucket, Prefix=prefix).get('Contents', [])
        return {o['Key'][len(prefix):]: f"s3://{bucket}/{o['Key']}" for o in found}
    folder = Path(origin).parent
    return {p.name: str(p) for p in folder.iterdir()} if folder.is_dir() else {}


def pick(exp, cycle=None):
    files = sorted(exp.glob('*/*.jsonl.gz'), reverse=True)
    if cycle:
        files = [f for f in files if f.name.startswith(cycle[:6])]
    for path in files:
        with gzip.open(path, 'rt') as handle:
            records = [json.loads(line) for line in handle]
        for r in reversed(records):
            if (not cycle or r['cycle'] == cycle) and r.get('valid', True) \
                    and (r.get('gsistat') or {}).get('origin'):
                return r


def provenance(r):
    sm, bg, gs = r.get('score_monitoring') or {}, r.get('build_gsinfo') or {}, r['gsistat']
    print(f"  P workflow {r.get('workflow_id')} (install{r.get('install')}/run{r.get('run')}"
          f" submit {r.get('submit')}), recorded {r.get('created')}, iterations {r.get('iterations')}")
    print(f"    score-monitoring {str(sm.get('commit') or '?')[:7]}{' DIRTY' if sm.get('dirty') else ''};"
          f" {bg.get('name', 'build_gsinfo')} {bg.get('ref', '?')} @ {str(bg.get('commit') or '?')[:7]}"
          f" ({bg.get('convinfo')}); gsistat sha256 {str(gs.get('sha256'))[:12]} ({gs.get('bytes')} B)")
    print(f"    outcomes: {dict(sorted(collections.Counter(row[3] for row in r['rows']).items()))}")
    for group, name, intent, outcome, reason, mismatch in r['rows']:
        if reason or mismatch:
            print(f"    {group} {name}: {intent} -> {outcome} {reason[:90]}"
                  f"{' [run flags differ]' if mismatch else ''}")


def probe(origin, recorded_sha):
    text, sha = fetch(origin)
    print(f'  log sha256 matches the record: {sha == recorded_sha}')
    stages, loops, subs = collections.Counter(), set(), collections.defaultdict(set)
    wind, spd, over, gps, after = [], 0, 0, False, False
    echo, pending = {}, []
    sign, reset = collections.defaultdict(collections.Counter), set()
    for line in text:
        m = ECHO.match(line)
        if m:
            echo[int(m.group(1))] = (m.group(2).lower(), int(m.group(3)), int(m.group(4)))
            continue
        fields = line.split()
        if len(fields) == 11 and fields[0].isdigit() and fields[1].isdigit():
            e = echo.get(int(fields[0]))
            if e and e[:2] == (fields[2].lower(), int(fields[1])):
                try:
                    pending.append((e, int(fields[3]), float(fields[5])))
                except ValueError:
                    pass
        m = STAGE.match(line)
        if m:
            stages[(m.group(1), 'rad/oz' if m.group(2) in ('rad', 'oz') else 'conv')] += 1
            spd += m.group(1) == '01' and m.group(2) == 'spd' and ' asm ' in line
            if m.group(2) == 'rad' and pending:
                for (sensor, chan, use), nobs, svar in pending:
                    if nobs > 0:
                        sign[m.group(1)]['+' if svar > 0 else '-'] += 1
                    if nobs > 0 and use >= 1 and svar < 0:
                        reset.add(f'{sensor}:{chan}@{m.group(1)}')
                pending = []
        if 'cost,grad,step,b,step? =' in line:
            loops.add(line.split()[2])
        m = SUBTYPE.match(line)
        if m:
            subs[(m.group(1), m.group(2))].add(m.group(3))
        gps = gps or 'current fit of gps' in line
        m = WIND.search(line)
        if m:
            wind.append(m.group(1)); after = after or gps
        over += '*******' in line
    multi = {f'{v} {t}': len(s) for (v, t), s in sorted(subs.items()) if len(s) > 1}
    print(f'  Q1 stages: {dict(sorted(stages.items()))}; outer loops run: {sorted(loops)}')
    print(f'  Q2 types with >1 subtype: {multi or "none"}')
    print(f'  Q3 extra wind/radar blocks: {sorted(set(wind)) or "none"}; after gps header: {after}')
    print(f'  Q4 overflow lines: {over}; Q6 o-g 01 spd asm lines: {spd}')
    print(f'  V channels with obs by variance sign: { {k: dict(v) for k, v in sorted(sign.items())} }')
    print(f'    echo use>=1 but negative variance (run passive): {len(reset)} {sorted(reset)[:8]}')
    found = siblings(origin)
    info = sorted(n for n in found if re.fullmatch(r'global_(sat|conv|oz)info\.txt', n))
    print(f"  I run info files next to gsistat: {info or 'none'}")
    if 'global_convinfo.txt' in found:
        flags = {}
        for line in fetch(found['global_convinfo.txt'])[0]:
            f = line.split()
            if len(f) > 3 and (f[0], f[1]) in CONV_KEYS:
                flags.setdefault(f'{f[0]} {f[1]}', []).append(f'{f[2]}:{f[3]}')
        print(f'    run convinfo subtype:iuse {flags}')


archive = Path(sys.argv[1])
names = sys.argv[2:3] or sorted(p.name for p in archive.iterdir() if p.is_dir())
for name in names:
    try:
        r = pick(archive / name, sys.argv[3] if len(sys.argv) > 3 else None)
        if not r:
            print(f'== {name}: no valid record')
            continue
        origin, note = resolve(r['gsistat']['origin'], name, r['cycle'])
        print(f"== {name} {r['cycle']} ({origin.split('/')[-1]}){note}")
        provenance(r)
        probe(origin, r['gsistat'].get('sha256'))
    except Exception as error:
        print(f'== {name}: {type(error).__name__}: {error}')
PROBE
cd $RB/logs/batch && J=$(sbatch --parsable -p batch -n 1 -c 1 -t 0:30:00 -J gsistat_probe2 --mail-type=NONE -o gsistat_probe2_%j.log --wrap "python $RB/tmp/gsistat_probe2.py /media/darr/results/obs_usage_archive"); echo "probe job: $J"; cd $B
```
- Read Q1 with the table in J.
- To probe one cycle, add `EXPERIMENT YYYYMMDDHH` after the archive path.
- If the job log shows an S3 connection error (compute nodes may have no route to S3), re-run the same `python …` line on the login node. It only streams one log per experiment, with no DB and no plotting.

### Steps for the new login session (user runs each step and pastes the output)

**0. Shell setup** (every new login):
```
micromamba activate darr_score_sqlalchemy1_dev_env
B=/media/darr/src/score-plot-beta; RB=/media/darr/results_beta
export SCORE_PLOTTING_RESULTS=$RB SCORE_PLOTTING_SBATCH_OPTIONS=--mail-type=NONE \
       SCORE_MONITORING_DIR=/media/darr/src/score-monitor-beta \
       OBS_USAGE_ARCHIVE_DIR=/media/darr/results/obs_usage_archive
cd $B
```

**1. Snapshot:**
```
squeue -u $USER -o '%i %j %P %T %M %R'
sacct -X -S now-24hours -o JobID,JobName%40,Partition,State,Elapsed
tail -n 5 $RB/logs/batch/submit.log
git -C $B log --oneline -1; git -C /media/darr/src/score-monitor-beta log --oneline -1
```
Expected: the HEADs are `bf821e3` and `39565bc`, and job 60839 appears with its state.

**2. Step 5b-diag.**
- If 60839 finished (COMPLETED or FAILED):
  ```
  grep -v DLALSD $RB/logs/batch/pytest_rf60839.log | grep -E '^(FAILED|ERROR)| passed| failed' | cut -c1-250
  ```
- If it is still PENDING, resubmit on `batch`, which boots in about 5 min:
  ```
  scancel 60839
  J=$(sbatch --parsable --partition=batch --ntasks=1 --cpus-per-task=2 --time=0:30:00 --job-name=score_plotting_pytest --mail-type=NONE --output=$RB/logs/batch/pytest_rf%j.log --wrap "cd $B && python -m pytest -q -p no:cacheprovider -W ignore -rf --tb=short tests < /dev/null"); echo "pytest job: $J"
  ```
  About 10 minutes later, run `sacct -X -j $J -o State,Elapsed`, then the grep above with `$J` in place of `60839`.

Paste the `FAILED` line. A fix, or proof that the failure is flaky, then goes through 5a/5b as in A.

**3. Inventory of the teammate's workflow** (read-only: git, ls, diff and ps only; fine on the login node):
```
M=/media/darr/src/score-monitoring; V=$M/cylc_scout_v2; R=/media/darr/src/score-monitor-beta
git -c safe.directory=$M -C $M status --short --branch | head -5; git -c safe.directory=$M -C $M log --oneline -1
ls -la $V; ls $V/bin
grep -nE 'INITIAL_CYCLE_POINT|FINAL_CYCLE_POINT|ENV_PATH|stats =|MODE|obs_usage|platform' $V/flow.cylc
grep -hE '^(EXPERIMENT_NAME|OBS_USAGE_[A-Z_]+|STORAGE_LOCATION_KEY|GSI_FIT_FILE_KEY) ' $V/*.env
git -C $R fetch -q; diff <(git -C $R show origin/rc/production-2026-12-11:cylc_scout_gdas_gsi_soca_diags/flow.cylc) $V/flow.cylc | grep -iv mail | head -40
for f in $V/bin/*.py; do n=${f##*/}; h=$(git hash-object $f); m=; for b in rc/production-2026-12-11 style/rc-production-2026-12-11 beta-test/gdas_gsi_soca_diags_sea_ice; do [ "$(git -C $R rev-parse -q --verify origin/$b:scripts/$n)" = "$h" ] && m="$m $b"; done; echo "$n:${m:- no branch match}"; done
ps -eo user:12,lstart,args | grep -E '[c]ylc[^ ]* (play|vip)' | cut -c1-160
```
The `grep -iv mail` keeps addresses out of the paste. Don't post the output on GitHub: it contains user names.

**4. Probe v2:** the block above. Paste `sacct -X -j $J -o State,Elapsed` and the job log.

**5. After a clean 5b:**
- E0a, then E0b and E0c;
- E1–E4 on-prem, outside 06:50–07:40 MST;
- tomorrow after 07:40 MST, E5 together with B.

**Hold for now:**
- Don't switch `score-monitor-beta` to the style branch: a new dashboard version needs `<output>/.obs_usage_dashboard_state.json` deleted (#48 S1).
- Don't touch the teammate's workflow.

### Documentation of the radiance statistic mislabels (2026-12-15)
- Two comment-only draft PRs document the names at the source. Neither changes code (AST-identical), longnames or DB names:
  - score-hv: @@PR_SCORE_HV@@ (`docs/gsi-radiance-stat-names` → `develop`; `src/score_hv/harvesters/gsi_satellite_radiance_channel.py`);
  - score-monitoring: @@PR_SCORE_MONITORING@@ (`docs/gsi-radiance-stat-names` → `as/gdas_gsi_soca_diags_sea_ice`; the statistics lists in `scripts/db_gsi_obsfit.py` and `scripts/db_cfsr_gdas_gsi_obsfit.py`, and the metric-type registration in `scripts/db_test1.py`).
- [ ] The user reviews and merges both (merge commits, no squash).
- [ ] Optional, later: merge the score-monitoring branch `--no-ff` into `rc/production-2026-12-11` (#43) to carry the comments into production. The merge is clean. Don't merge it into the review branches (#35/#36): it would bring all of `as/`'s history with it.
