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
