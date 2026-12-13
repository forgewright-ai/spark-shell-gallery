#!/bin/sh
# release.sh SPARK_SHELL -- this checkout of main turned into the next release's tree, and what
# to compare before a tag is signed: the tree's id and the published themes with their authors.
# The records come from the checked branches main's job wrote (checked/pr-N: record.tsv). Run it
# in a clean checkout: it rewrites published/, index.tsv and published.tsv in place.
set -eu
spark_shell=$1
tools=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$tools/.." && pwd)
records=$(mktemp)
git -C "$root" fetch -q origin '+refs/heads/checked/*:refs/checked/*'
git -C "$root" for-each-ref --format='%(refname)' refs/checked/ | while read -r ref; do
    git -C "$root" show "$ref:record.tsv"
done > "$records"
python3 -I -B "$tools/release.py" build "$root" "$spark_shell" "$records"
rm -f "$records"
git -C "$root" add -A
echo "tree $(git -C "$root" write-tree)"
echo "at $(git -C "$root" rev-parse HEAD)"
sed 1d "$root/published.tsv" | cut -f1,2 | sort -u
