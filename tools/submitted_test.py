#!/usr/bin/env python3
"""submitted_test.py SPARK_SHELL -- main's judgment of a pull request, held to its word. Standard library only.

Runs tools/submitted.sh on made pull requests: GitHub's API is a stand-in that answers from files, and the
judge is the real one (the container). One line a case; exit 1 when a verdict or its reason is not the
one expected. The accept path is proven here, since no pull request of the owner's can reach it.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)   # run with -I, which leaves this folder off the path
import judge_test  # noqa: E402

STATEMENT = "- [x] This theme is my own work, I give it to the public domain under CC0 1.0, and it shows no one else's marks or faces."
GH = """#!/bin/sh
# gh, stood in for: the answers of GitHub's API to tools/submitted.sh, from the files beside it
here=$(dirname "$0")
case "$*" in
    *"/files?"*) cat "$here/files.json" ;;
    *"--jq .body") cat "$here/body.txt" ;;
    *"pulls?state=open"*) cat "$here/pulls.json" ;;
    *"--jq .size") wc -c < "$here/theme" | tr -d " " ;;
    *"vnd.github.raw"*) cat "$here/theme" ;;
    *) echo "gh: not stood in for: $*" >&2; exit 1 ;;
esac
"""


def blob_id(path):
    return subprocess.run(["git", "hash-object", path], capture_output=True, text=True, check=True).stdout.strip()


def pull_request(folder, name="dusk", files=None, body=STATEMENT, waiting=1, author="someone", theme=None):
    """A made pull request in FOLDER: the stand-in gh and the files it answers from."""
    os.makedirs(folder)
    parts = theme or judge_test.themed(name)
    packed = judge_test.theme_file(folder, name, parts)
    os.replace(packed, os.path.join(folder, "theme"))
    listed = files or [{"filename": "published/%s.spark-theme" % name, "status": "added", "sha": blob_id(os.path.join(folder, "theme"))}]
    for file, text in (("files.json", json.dumps(listed)), ("body.txt", body), ("pulls.json", json.dumps([{"user": {"login": author}}] * waiting))):
        with open(os.path.join(folder, file), "w", encoding="utf-8") as fh:
            fh.write(text)
    with open(os.path.join(folder, "gh"), "w", encoding="utf-8") as fh:
        fh.write(GH)
    os.chmod(os.path.join(folder, "gh"), 0o755)


def cases():
    """-> (case, what the pull request is, author, from a fork, the verdict, words its reason must hold)."""
    added = {"filename": "published/dusk.spark-theme", "status": "added", "sha": "0" * 40}
    workflow = {"filename": ".github/workflows/check.yml", "status": "modified", "sha": "0" * 40}
    yield "accepted", {}, "someone", "true", "pass", ""
    yield "the-owner", {}, "wellingtongranja", "false", "decline", "the owner's own themes go in themes/"
    yield "unticked", {"body": STATEMENT.replace("[x]", "[ ]")}, "someone", "true", "decline", "not ticked"
    yield "a-workflow", {"files": [added, workflow]}, "someone", "true", "decline", "one theme file"
    yield "own-change", {"files": [workflow]}, "wellingtongranja", "false", "skip", ""
    yield "taken", {"name": "harbor"}, "someone", "true", "decline", "has a harbor already"
    yield "fourth", {"waiting": 4}, "someone", "true", "decline", "wait at most"
    yield "swapped", {"files": [added]}, "someone", "true", "decline", "changed while it was checked"
    yield "hostile", {"name": "runs", "theme": judge_test.themed("runs", {"run.sh": b"#!/bin/sh\n"})}, "someone", "true", "decline", "run.sh"


def judged(folder, author, fork, spark_shell):
    out = os.path.join(folder, "out")
    env = dict(os.environ, PATH=folder + os.pathsep + os.environ["PATH"], REPO="gallery/test", GH_TOKEN="none")
    subprocess.run(["sh", os.path.join(HERE, "submitted.sh"), "7", author, fork, spark_shell, out], env=env, capture_output=True)
    read = {}
    for part in ("verdict", "reason", "record.tsv"):
        path = os.path.join(out, part)
        read[part] = open(path, encoding="utf-8").read().strip() if os.path.exists(path) else ""
    return read


def main(argv):
    if len(argv) != 2:
        sys.stderr.write(__doc__)
        return 2
    failed = 0
    with tempfile.TemporaryDirectory() as work:
        for case, made, author, fork, want, words in cases():
            folder = os.path.join(work, case)
            pull_request(folder, author=author, **made)
            got = judged(folder, author, fork, argv[1])
            good = got["verdict"] == want and words in got["reason"]
            if want == "pass":
                good = good and got["record.tsv"].startswith("dusk\t%s\t" % author)
            failed += not good
            print("%s  %-11s %s %s" % ("ok " if good else "BAD", case, got["verdict"], got["reason"]))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
