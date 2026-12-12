#!/bin/sh
# answer.sh -- the check's answer on a pull request: the label checked or declined, and a comment
# in the Gallery's own words. Nothing is said when the pull request has moved past the head that
# was judged: the check runs again on the new one.
# Reads GH_TOKEN, REPO, NUMBER, HEAD, VERDICT, REASON, NAME, CONTRAST ("TEXT ACCENT") and COMMIT
# (the checked branch's).
set -eu
tools=$(cd "$(dirname "$0")" && pwd)
[ "$(gh api "repos/$REPO/pulls/$NUMBER" --jq .head.sha)" = "$HEAD" ] || { echo "the pull request moved on"; exit 0; }
if [ "$VERDICT" = pass ]; then
    label=checked
    pictures=$(gh api "repos/$REPO/git/trees/$COMMIT?recursive=1" \
        --jq '.tree[] | select(.path | test("^[a-z0-9-]+/[A-Za-z0-9._-]+\\.(png|jpg)$")) | .path' \
        | sed "s|^|https://raw.githubusercontent.com/$REPO/$COMMIT/|")
    # shellcheck disable=SC2086  # CONTRAST is two numbers, the pictures are addresses made here
    python3 -I -B "$tools/comment.py" checked "$NAME" "$HEAD" $CONTRAST $pictures > comment
else
    label=declined
    python3 -I -B "$tools/comment.py" declined "$REASON" > comment
fi
gh api -X POST "repos/$REPO/issues/$NUMBER/labels" -f "labels[]=$label" > /dev/null
gh api -X POST "repos/$REPO/issues/$NUMBER/comments" -F body=@comment > /dev/null
