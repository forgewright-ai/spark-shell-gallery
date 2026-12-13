#!/bin/sh
# review.sh fetch|ask|say WORK -- the AI review of the themes the check passed, in three steps
# that never hold the GitHub token and the API key together.
#   fetch  (GH_TOKEN, REPO)       up to five open pull requests labeled checked by main's job and
#                                 not reviewed yet: WORK/N/files is the branch checked/pr-N
#   ask    (ANTHROPIC_API_KEY)    each one's checked files to the reviewer: WORK/N/answer
#   say    (GH_TOKEN, REPO)       each answer as labels and a comment in the Gallery's own words
# A branch that is not of the pull request's head, or any failure, is a hold.
set -eu
mode=$1 work=$2
tools=$(cd "$(dirname "$0")" && pwd)

labeled_by_main() {   # labeled_by_main N -> 0 when main's job, and no one else, set checked last
    actor=$(gh api "repos/$REPO/issues/$1/events?per_page=100" \
        --jq '[.[] | select(.event == "labeled" and .label.name == "checked")] | last | .actor.login')
    [ "$actor" = 'github-actions[bot]' ]
}

shown() {   # shown DIR -> the checked pictures of DIR's theme as a comment's lines: only a review's pass shows them
    shown_in=$1
    commit=$(git -C "$shown_in/git" rev-parse FETCH_HEAD)
    set --
    for picture in "$shown_in"/files/*/*.png "$shown_in"/files/*/*.jpg; do
        [ -e "$picture" ] || continue
        set -- "$@" "https://raw.githubusercontent.com/$REPO/$commit/${picture#"$shown_in"/files/}"
    done
    echo
    python3 -I -B "$tools/comment.py" pictures "$@"
}

fetch() {
    mkdir -p "$work"
    gh api "repos/$REPO/issues?state=open&labels=checked&per_page=100" \
        --jq '.[] | select(.pull_request) | select([.labels[].name | startswith("review:")] | any | not) | .number' | head -5 > "$work/numbers"
    while read -r n; do
        labeled_by_main "$n" || continue
        mkdir -p "$work/$n/files"
        git init -q "$work/$n/git"
        git -C "$work/$n/git" fetch -q --depth 1 "https://github.com/$REPO.git" "refs/heads/checked/pr-$n" || continue
        git -C "$work/$n/git" archive FETCH_HEAD | tar -x -C "$work/$n/files"
        [ "$(cat "$work/$n/files/head")" = "$(gh api "repos/$REPO/pulls/$n" --jq .head.sha)" ] || rm -rf "$work/$n/files"
    done < "$work/numbers"
}

ask() {
    for dir in "$work"/[0-9]*/; do
        [ -d "$dir" ] || continue
        echo hold > "$dir/answer"
        [ -f "$dir/files/record.tsv" ] || continue
        name=$(cut -f1 "$dir/files/record.tsv")
        python3 -I -B "$tools/review.py" "$dir/files/$name" "$name" > "$dir/answer" || echo hold > "$dir/answer"
    done
}

say() {
    for dir in "$work"/[0-9]*/; do
        [ -f "$dir/answer" ] || continue
        n=$(basename "$dir")
        if [ -f "$dir/files/head" ] && [ "$(cat "$dir/files/head")" != "$(gh api "repos/$REPO/pulls/$n" --jq .head.sha)" ]; then
            continue   # pushed to since: the check runs again and this answer is of old files
        fi
        read -r verdict reasons < "$dir/answer"
        # shellcheck disable=SC2086  # the reasons are words from review.py's fixed list
        python3 -I -B "$tools/comment.py" review "$verdict" $reasons > "$dir/comment" || continue
        [ "$verdict" != pass ] || shown "$dir" >> "$dir/comment"
        set -- -f "labels[]=review:$verdict"
        for reason in $reasons; do set -- "$@" -f "labels[]=reason:$reason"; done
        gh api -X POST "repos/$REPO/issues/$n/labels" "$@" > /dev/null
        gh api -X POST "repos/$REPO/issues/$n/comments" -F "body=@$dir/comment" > /dev/null
    done
}

case $mode in fetch|ask|say) "$mode" ;; *) echo "review.sh fetch|ask|say WORK"; exit 2 ;; esac
