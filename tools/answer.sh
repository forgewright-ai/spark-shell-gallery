#!/bin/sh
# answer.sh -- the check's answer on a pull request: the label checked or declined, and a comment
# in the Gallery's own words. Nothing is said when the pull request has moved past the head that
# was judged: the check runs again on the new one.
# Reads GH_TOKEN, REPO, NUMBER, HEAD, VERDICT, REASON, NAME and CONTRAST ("TEXT ACCENT").
set -eu
tools=$(cd "$(dirname "$0")" && pwd)
[ "$(gh api "repos/$REPO/pulls/$NUMBER" --jq .head.sha)" = "$HEAD" ] || { echo "the pull request moved on"; exit 0; }
if [ "$VERDICT" = pass ]; then
    label=checked
    # shellcheck disable=SC2086  # CONTRAST is two numbers
    python3 -I -B "$tools/comment.py" checked "$NAME" "$HEAD" $CONTRAST "checked/pr-$NUMBER" > comment
else
    label=declined
    python3 -I -B "$tools/comment.py" declined "$REASON" > comment
fi
had=$(gh api "repos/$REPO/issues/$NUMBER/labels" --jq '.[].name' | grep -Ex 'checked|declined|(review|reason):[a-z-]+' || :)
# checked before and checked again (the pull request's text was edited, its file was not): said
# once already, and its review stands. A decline is said each time: its reason may be another
if [ "$label" = checked ] && printf '%s\n' "$had" | grep -qx checked; then echo "the answer stands: checked"; exit 0; fi
for old in $had; do   # another answer than before: what the earlier one and its review said comes off
    gh api -X DELETE "repos/$REPO/issues/$NUMBER/labels/$old" > /dev/null
done
gh api -X POST "repos/$REPO/issues/$NUMBER/labels" -f "labels[]=$label" > /dev/null
gh api -X POST "repos/$REPO/issues/$NUMBER/comments" -F body=@comment > /dev/null
