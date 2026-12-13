#!/bin/sh
# checked.sh DIR NUMBER HEAD -- what the judge passed, pushed to the branch checked/pr-NUMBER and
# nowhere else. DIR is the judge's output (tools/submitted.sh); HEAD is the pull request's head it
# judged. The branch holds NAME/ (look.env, palette.env, the stills), record.tsv and head: the
# reviewers look at these bytes, and the release run holds the merged file to record.tsv.
# Nothing in DIR runs. Prints the branch's commit. Reads GH_TOKEN and REPO.
set -eu
dir=$1 number=$2 head=$3
name=$(cat "$dir/name")
case $name in *[!a-z0-9-]*|'') echo "checked: not a theme's name"; exit 1 ;; esac
branch=$(mktemp -d)
mkdir "$branch/$name"
for part in "$dir/judged/$name"/*; do
    file=$(basename "$part")
    [ -f "$part" ] && [ ! -L "$part" ] || { echo "checked: $file is not a plain file"; exit 1; }
    case $file in *[!A-Za-z0-9._-]*) echo "checked: a file is not named plainly"; exit 1 ;; esac
    case $file in look.env|palette.env|*.png|*.jpg) cp "$part" "$branch/$name/$file" ;; *) echo "checked: $file is no part of a published theme"; exit 1 ;; esac
done
cp "$dir/record.tsv" "$branch/record.tsv"
echo "$head" > "$branch/head"
git init -q "$branch"
git -C "$branch" add -A
git -C "$branch" -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
    commit -q -m "checked: pull request $number at $head"
git -C "$branch" -c credential.helper='!gh auth git-credential' push -q -f "https://github.com/$REPO.git" "HEAD:refs/heads/checked/pr-$number"
git -C "$branch" rev-parse HEAD
