#!/bin/sh
# submitted.sh NUMBER AUTHOR FORK SPARK_SHELL OUT -- main's judgment of pull request NUMBER, by
# AUTHOR (the login GitHub's API gives, never a word of the pull request's files), from a fork
# (true) or not. It reads the pull request through the API as data and never
# checks it out. OUT receives verdict (pass, decline or skip), reason, name, record.tsv (NAME,
# AUTHOR and the theme file's sha256) and judged/ (what the judge left). A pull request of the
# repository's own that offers no theme is skipped; anyone else's is declined.
# Reads GH_TOKEN and REPO (owner/name).
set -eu
number=$1 author=$2 fork=$3 spark_shell=$4 out=$5
tools=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
mkdir -p "$out"

verdict() {   # verdict WORD [WHY] -- the answer, and the judgment is done
    echo "$1" > "$out/verdict"
    printf '%s\n' "${2:-}" > "$out/reason"
    rm -rf "$work"
    exit 0
}

gh api "repos/$REPO/pulls/$number/files?per_page=2" > "$work/files.json"
if ! claim=$(python3 -I -B "$tools/submission.py" claim "$work/files.json"); then
    [ "$fork" = true ] || verdict skip
    verdict decline "$claim"
fi
name=${claim% *}
blob=${claim#* }
echo "$name" > "$out/name"

said=$(python3 -I -B "$tools/submission.py" outside "$author" "$tools/..") || verdict decline "$said"
gh api "repos/$REPO/pulls/$number" --jq .body > "$work/body.txt"
said=$(python3 -I -B "$tools/submission.py" stated "$work/body.txt") || verdict decline "$said"
said=$(python3 -I -B "$tools/submission.py" free "$name" "$tools/..") || verdict decline "$said"
gh api "repos/$REPO/pulls?state=open&per_page=100" > "$work/pulls.json"
said=$(python3 -I -B "$tools/submission.py" waiting "$work/pulls.json" "$author") || verdict decline "$said"

at="repos/$REPO/contents/published/$name.spark-theme?ref=refs/pull/$number/head"
size=$(gh api "$at" --jq .size)
[ "$size" -le 16777216 ] || verdict decline "the theme file is over 16 MiB"
gh api -H 'Accept: application/vnd.github.raw' "$at" > "$work/$name.spark-theme"
[ "$(git hash-object "$work/$name.spark-theme")" = "$blob" ] || verdict decline "the pull request changed while it was checked"

said=$(sh "$tools/judge.sh" "$work/$name.spark-theme" "$spark_shell" "$out/judged") || verdict decline "${said#decline }"
printf '%s\t%s\t%s\n' "$name" "$author" "$(sha256sum "$work/$name.spark-theme" | cut -d' ' -f1)" > "$out/record.tsv"
verdict pass
