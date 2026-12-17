#!/bin/sh
# exhibition.sh ROOT SPARK_SHELL -- ROOT, a clean checkout of the branch `exhibitions`, checked
# whole; then the id of its tree, to compare before exhibition-vN is signed. No id is printed
# when a file is not as exhibitions.tsv says, is named nowhere, or is not what the commit holds.
set -eu
root=$1 spark_shell=$2
tools=$(cd "$(dirname "$0")" && pwd)
python3 -I -B "$tools/exhibition.py" check "$root" "$spark_shell"
[ -z "$(git -C "$root" status --porcelain --ignored)" ] || { echo "exhibition: the checkout is not as its commit"; exit 1; }
echo "tree $(git -C "$root" rev-parse 'HEAD^{tree}')"
echo "at $(git -C "$root" rev-parse HEAD)"
