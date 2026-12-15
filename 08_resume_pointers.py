"""Point step 1 of "How to resume" in NOAA-PSL/score-plotting#30 and
NOAA-PSL/score-monitoring#48 at the three 2026-12-15 comments.

usage: python3 08_resume_pointers.py GLOSSARY_URL CHECKPOINT30_URL CHECKPOINT48_URL [--apply]

Without --apply it only prints the change. An issue whose step 1 already points
at 2026-12-15 comments is skipped, so running it twice is safe.
"""
import difflib
import json
import subprocess
import sys

if len(sys.argv) < 4 or not all(a.startswith('https://github.com/') for a in sys.argv[1:4]):
    sys.exit(__doc__)
glossary, checkpoint30, checkpoint48 = sys.argv[1:4]
apply = '--apply' in sys.argv[4:]
POINTERS = {
    ('NOAA-PSL/score-plotting', '30'):
        f' Then read the three 2026-12-15 comments: the [radiance statistic glossary]({glossary})'
        f' and the [session checkpoint]({checkpoint30}) on this issue, and the'
        f' [session checkpoint]({checkpoint48}) on the companion issue.',
    ('NOAA-PSL/score-monitoring', '48'):
        f' Then read the 2026-12-15 [session checkpoint]({checkpoint48}) on this issue and,'
        f' on the companion issue, the [session checkpoint]({checkpoint30}) and the'
        f' [radiance statistic glossary]({glossary}).',
}


def gh(*args, stdin=None):
    return subprocess.run(['gh', *args], input=stdin, capture_output=True, text=True,
                          check=True).stdout


for (repo, number), pointer in POINTERS.items():
    body = json.loads(gh('issue', 'view', number, '-R', repo, '--json', 'body'))['body']
    lines = body.split('\n')
    hits = [i for i, line in enumerate(lines) if line.startswith('1. Read this issue')]
    if len(hits) != 1:
        sys.exit(f'{repo}#{number}: expected one line starting "1. Read this issue", '
                 f'found {len(hits)}; add the pointer by hand')
    i = hits[0]
    if '2026-12-15' in lines[i]:
        print(f'{repo}#{number}: step 1 already points at the 2026-12-15 comments; skipped')
        continue
    end = '\r' if lines[i].endswith('\r') else ''
    lines[i] = lines[i][:len(lines[i]) - len(end)] + pointer + end
    new = '\n'.join(lines)
    sys.stdout.writelines(difflib.unified_diff(body.splitlines(True), new.splitlines(True),
                                               f'{repo}#{number} (now)', 'new', n=0))
    if apply:
        gh('issue', 'edit', number, '-R', repo, '--body-file', '-', stdin=new)
        print(f'{repo}#{number}: updated')
if not apply:
    print('dry run: nothing changed; add --apply to write')
