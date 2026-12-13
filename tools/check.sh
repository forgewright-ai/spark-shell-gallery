#!/bin/sh
# check.sh TREE SPARK_SHELL -- every theme and wallpaper of the catalog at TREE, judged by
# spark-shell's own checks (SPARK_SHELL, from tools/spark-shell.sh), and index.tsv held to the
# tree. TREE is data: main's copy of this script judges a pull request's tree, and nothing of
# TREE runs. One line for each finding, and exit 1 when there is one.
set -eu
tree=$1 spark_shell=$2
tools=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
found=0

finding() { echo "check: $1"; found=1; }

judged() {   # judged FILE -- a theme file through the judge; its reason is a finding
    said=$(sh "$tools/judge.sh" "$1" "$spark_shell" "$work/out.$(basename "$1" .spark-theme)") || finding "$(basename "$1"): ${said#decline }"
}

python3 -I -B "$tools/release.py" index "$tree" | cmp -s - "$tree/index.tsv" \
    || finding "index.tsv does not name the tree as it is -- python3 tools/release.py index . > index.tsv"
for file in "$tree"/published/*.spark-theme; do
    [ -f "$file" ] || continue
    judged "$file"
done
# themes/ and wallpapers/ are the Gallery's own, changed by the owner alone, and spark-shell ships
# themes by the same names, so "theme check" would refuse them as taken. Their pictures are held
# to a still picture's parts and size here; every install judges the rest before it keeps one.
for picture in "$tree"/themes/*/*.png "$tree"/themes/*/*.jpg "$tree"/wallpapers/*; do
    [ -e "$picture" ] || continue
    said=$(python3 -I "$spark_shell/lib/look.py" picture "$picture" 2>&1) || finding "${picture#"$tree"/}: $said"
    [ "$(wc -c < "$picture")" -le 4194304 ] || finding "${picture#"$tree"/} is over 4 MiB"
done
rm -rf "$work"
[ "$found" = 0 ] && echo "check: ok"
exit "$found"
