#!/bin/bash
# Run steps 1-3 of 00_README.md in one process, with every check enforced.
#
#   bash 10_run_steps.sh        dry run: checks the bundle, rebuilds both commits in
#                               scratch clones, verifies their SHAs and reads the two
#                               issues; changes nothing anywhere
#   bash 10_run_steps.sh --go   the same, then pushes the two branches to NOAA-PSL,
#                               opens the draft PRs, posts the three comments and adds
#                               the "How to resume" pointers
#
# Re-running is safe: finished steps are recorded in .handoff_state/ and skipped.
# Any failed check prints a STOP line and exits before anything else is changed.
set -euo pipefail
cd "$(dirname "$0")"
H=$PWD
GO=${1:-}
[ -z "$GO" ] || [ "$GO" = --go ] || { echo "usage: bash 10_run_steps.sh [--go]" >&2; exit 2; }
REMOTE=${HANDOFF_REMOTE_BASE:-https://github.com/NOAA-PSL}  # override only for testing
STATE=$H/.handoff_state
BRANCH=docs/gsi-radiance-stat-names
G=01_score-plotting-30_comment-1_glossary.md
C30=02_score-plotting-30_comment-2_checkpoint.md
C48=03_score-monitoring-48_comment_checkpoint.md
mkdir -p "$STATE"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

say() { printf '%s\n' "$*"; }
stop() { printf 'STOP: %s\n' "$*" >&2; exit 1; }
# Commit as amschne whatever identity the environment sets, and never sign, so that
# git am rebuilds the exact commits made in the original session.
as_amschne() {
    env -u GIT_AUTHOR_NAME -u GIT_AUTHOR_EMAIL -u GIT_AUTHOR_DATE -u GIT_COMMITTER_DATE \
        GIT_COMMITTER_NAME=amschne GIT_COMMITTER_EMAIL=3137751+amschne@users.noreply.github.com \
        git -c user.name=amschne -c user.email=3137751+amschne@users.noreply.github.com \
        -c commit.gpgsign=false "$@"
}

# 0. Bundle integrity. Step 2 fills the PR links into 02 and 03, so after that only
#    the other files are checked.
if [ -f "$STATE/links_filled" ]; then
    grep -v -e " $C30\$" -e " $C48\$" SHA256SUMS | sha256sum -c --quiet - || stop "bundle files changed"
else
    sha256sum -c --quiet SHA256SUMS || stop "bundle files changed"
fi
say "bundle checksums OK"

comment_only() {
    python3 - <<'EOF'
import ast, subprocess, sys
run = lambda *a: subprocess.run(a, capture_output=True, text=True, check=True).stdout
bad = 0
for f in run('git', 'diff', '--name-only', 'HEAD~1', 'HEAD').split():
    old, new = (run('git', 'show', f'{rev}:{f}') for rev in ('HEAD~1', 'HEAD'))
    same = ast.dump(ast.parse(old)) == ast.dump(ast.parse(new))
    print(f'  {f}: ' + ('comment-only' if same else 'CODE CHANGED'))
    bad += not same
sys.exit(bad)
EOF
}

# 1. Rebuild each commit from its patch, check it, push it and open a draft PR.
open_pr() {
    local repo=$1 base_sha=$2 base_ref=$3 patch=$4 want=$5 want_tree=$6 title=$7 body=$8 key=$9
    local got tree remote url
    if [ -s "$STATE/$key" ]; then
        say "$repo: draft PR already open: $(cat "$STATE/$key")"
        return
    fi
    git clone -q --filter=blob:none --no-checkout "$REMOTE/$repo.git" "$WORK/$repo"
    cd "$WORK/$repo"
    git checkout -q -b "$BRANCH" "$base_sha"
    as_amschne am -q --committer-date-is-author-date --ignore-whitespace "$H/$patch" \
        || stop "$repo: git am failed"
    got=$(git rev-parse HEAD)
    tree=$(git rev-parse 'HEAD^{tree}')
    [ "$got" = "$want" ] && [ "$tree" = "$want_tree" ] \
        || stop "$repo: rebuilt commit $got (tree $tree), expected $want (tree $want_tree)"
    comment_only || stop "$repo: the patch changes code"
    say "$repo: commit ${want:0:7} rebuilt exactly"
    remote=$(git ls-remote --heads origin "$BRANCH" | cut -f1)
    [ -z "$remote" ] || [ "$remote" = "$want" ] \
        || stop "$repo: $BRANCH already exists on NOAA-PSL at ${remote:0:7}; not overwriting it"
    if [ "$GO" != --go ]; then
        say "$repo: dry run: would push $BRANCH and open a draft PR into $base_ref"
        cd "$H"
        return
    fi
    [ -n "$remote" ] || git push -q origin "$BRANCH"
    url=$(gh pr list -R "NOAA-PSL/$repo" --head "$BRANCH" --state open --json url --jq '.[0].url // empty')
    [ -n "$url" ] || url=$(gh pr create -R "NOAA-PSL/$repo" --draft --base "$base_ref" \
        --head "$BRANCH" --title "$title" --body-file "$H/$body")
    [ -n "$url" ] || stop "$repo: no PR URL returned"
    printf '%s\n' "$url" > "$STATE/$key"
    say "$repo: draft PR $url"
    cd "$H"
}

open_pr score-hv 001f86458c612242a1e758b3d6ac55304d504cc9 develop 04_score-hv.patch \
    cacd7ac3170eee2b16bd2fee6a526f7b2cd9744c 8d0f5b00508a30a4e5e1c41d6df40254558720e0 \
    'Document the GSI meaning of the radiance channel statistics (comments only)' \
    06_pr_score-hv.md pr_score_hv
open_pr score-monitoring 36349578d40140ed098d273bbb2d650e365f4e78 as/gdas_gsi_soca_diags_sea_ice \
    05_score-monitoring.patch \
    125d0a6f4afcf7564c3a309d25ff912bda4177f5 485bb7816b6f95a641fa326a5e7decb2cbc40345 \
    'Document the meaning of the GSI radiance statistic names (comments only)' \
    07_pr_score-monitoring.md pr_score_monitoring

# 2. Fill the PR links into 02 and 03, then post the three comments.
if [ "$GO" != --go ]; then
    if [ ! -f "$STATE/links_filled" ]; then
        for f in $C30 $C48; do
            [ "$(grep -c -e '@@PR_SCORE_HV@@' -e '@@PR_SCORE_MONITORING@@' "$f")" = 2 ] \
                || stop "$f: PR link placeholders missing"
        done
    fi
    say "dry run: would post $G and $C30 on score-plotting#30, and $C48 on score-monitoring#48"
    say "dry run: the \"How to resume\" change, with stand-in comment URLs:"
    python3 08_resume_pointers.py https://github.com/NOAA-PSL/score-plotting/issues/30#dry-run-glossary \
        https://github.com/NOAA-PSL/score-plotting/issues/30#dry-run-checkpoint \
        https://github.com/NOAA-PSL/score-monitoring/issues/48#dry-run-checkpoint
    say "dry run finished: nothing was changed. Run again with --go."
    exit 0
fi
if [ ! -f "$STATE/links_filled" ]; then
    sed -i "s#@@PR_SCORE_HV@@#$(cat "$STATE/pr_score_hv")#; s#@@PR_SCORE_MONITORING@@#$(cat "$STATE/pr_score_monitoring")#" \
        "$C30" "$C48"
    touch "$STATE/links_filled"
fi
! grep -n '@@' "$G" "$C30" "$C48" || stop "placeholders left in the comments"
post() {
    local key=$1 number=$2 repo=$3 file=$4 url
    if [ -s "$STATE/$key" ]; then
        say "$repo#$number: already posted: $(cat "$STATE/$key")"
        return
    fi
    url=$(gh issue comment "$number" -R "$repo" --body-file "$file")
    [ -n "$url" ] || stop "$repo#$number: no comment URL returned"
    printf '%s\n' "$url" > "$STATE/$key"
    say "$repo#$number: posted $url"
}
post comment_glossary 30 NOAA-PSL/score-plotting "$G"
post comment_checkpoint30 30 NOAA-PSL/score-plotting "$C30"
post comment_checkpoint48 48 NOAA-PSL/score-monitoring "$C48"

# 3. Link the comments from "How to resume" in both issue bodies.
python3 08_resume_pointers.py "$(cat "$STATE/comment_glossary")" \
    "$(cat "$STATE/comment_checkpoint30")" "$(cat "$STATE/comment_checkpoint48")" --apply

say ""
say "Done. Report these URLs:"
for key in pr_score_hv pr_score_monitoring comment_glossary comment_checkpoint30 comment_checkpoint48; do
    say "  $key: $(cat "$STATE/$key")"
done
