#!/usr/bin/env python3
"""exhibition_test.py SPARK_SHELL -- the exhibition's check held to its word. Python's standard library only.

Hangs The Sounding Gate, as the spark-shell checkout given ships it, in a branch's tree made here;
then spoils one thing at a time and wants the reason, and no tree id. One line a case; exit 1 when one is wrong.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = "the-sounding-gate"
REEL = "works/%s/%s-dialog-open.webp" % (WORK, WORK)
STILL = "works/%s/%s-portrait.jpg" % (WORK, WORK)
# a JPEG to its header, 32 by 16: a frame header and the end
POSTER = bytes.fromhex("ffd8" "ffc0001108" "0010" "0020" "03011100021100031100" "ffd9")


def run(*words):
    return subprocess.run(words, capture_output=True, text=True)


def git(root, *words):
    return run("git", "-C", root, "-c", "user.name=t", "-c", "user.email=t", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *words)


def write(path, data):
    with open(path, "wb") as fh:
        fh.write(data)


def read(path):
    with open(path, "rb") as fh:
        return fh.read()


def listed(root):
    write(os.path.join(root, "exhibitions.tsv"), run(sys.executable, "-I", "-B", HERE + "/exhibition.py", "list", root).stdout.encode())


def commit(root):
    git(root, "add", "-A", "-f")
    git(root, "commit", "-qm", "t", "--allow-empty")


def made(root, spark_shell, poster):
    """The good tree: one exhibition of one work."""
    git(os.path.dirname(root), "init", "-q", root)
    hung = run(sys.executable, "-I", "-B", HERE + "/exhibition.py", "hang", root, spark_shell, os.path.join(spark_shell, "gallery", "core", WORK), poster)
    if hung.returncode:
        raise SystemExit("exhibition_test: the work could not be hung: " + hung.stderr)
    show = {"id": "cinematic-worlds", "title": "Cinematic Worlds", "note": "Illustrated worlds.", "status": "open", "works": [WORK], "authors": "spark-shell"}
    write(os.path.join(root, "curation.json"), json.dumps({"format": 1, "exhibitions": [show]}, indent=2).encode())
    listed(root)
    commit(root)


def changed(path, change, again=True):
    """A case that rewrites PATH by CHANGE; AGAIN: the list is made again, so only the file's own check can find it."""
    def spoil(root):
        write(os.path.join(root, path), change(read(os.path.join(root, path))))
        if again:
            listed(root)
    return spoil


def words(**fields):
    def change(data):
        shows = json.loads(data)
        shows["exhibitions"][0].update(fields)
        return json.dumps(shows).encode()
    return changed("curation.json", change)


def added(path, data=b"x", mode=0o644):
    def spoil(root):
        write(os.path.join(root, path), data)
        os.chmod(os.path.join(root, path), mode)
        listed(root)
    return spoil


def linked(root):
    os.remove(os.path.join(root, STILL))
    os.symlink("/etc/hostname", os.path.join(root, STILL))


def flipped(data):   # one byte, in a picture's own data: the same size, still whole
    return data[:-9] + bytes((data[-9] ^ 1,)) + data[-8:]


def noted(data):   # a JPEG comment after its first mark
    return data[:2] + b"\xff\xfe\x00\x06home" + data[2:]


CASES = (   # what is spoiled, how, and the words the check must say
    ("a still whose bytes changed and the list did not", changed(STILL, flipped, again=False), "exhibitions.tsv does not name the files as they are"),
    ("a look whose bytes changed and the list did not", changed("works/%s/look.env" % WORK, lambda d: d + b"\n", again=False), "exhibitions.tsv does not name the files as they are"),
    ("a file the list does not name", changed("exhibitions.tsv", lambda d: d.rsplit(b"\n", 2)[0] + b"\n", again=False), "exhibitions.tsv does not name the files as they are"),
    ("a size the list says wrong", changed("exhibitions.tsv", lambda d: d.replace(b"\t%d\n" % len(POSTER), b"\t9\n"), again=False), "exhibitions.tsv does not name the files as they are"),
    ("a moving picture spark-shell knows as ours, with another byte", changed(REEL, flipped), "is not as spark-shell's ours.tsv names it"),
    ("a picture that carries a comment", changed(STILL, noted), "which a still picture has not"),
    ("a link in a picture's place", linked, "is a link or a device"),
    ("a file that can be run", added("works/%s/look.env" % WORK, b"FORMAT=2\n", 0o755), "can be run"),
    ("a file no work holds", added("works/%s/run.sh" % WORK), "is no part of a work"),
    ("a file beside the works", added("notes.txt"), "is no part of an exhibition"),
    ("a poster of no work", added("posters/other.jpg", POSTER), "is of no work"),
    ("a poster too large to look at", changed("posters/%s.jpg" % WORK, lambda d: d[:-2] + b"\0" * 98304 + d[-2:]), "is over 98304 bytes"),
    ("a work the curation does not name", words(works=[]), "hangs in no exhibition"),
    ("a work that is not here", words(works=[WORK, "gone"]), "is named in curation.json and is not here"),
    ("a title with a control character", words(title="Cinematic\u001b[2J"), "plain letters at most"),
    ("a status of no kind", words(status="soon"), "curation.json: an exhibition is not"),
)


def main(argv):
    spark_shell, wrong = os.path.abspath(argv[1]), 0
    with tempfile.TemporaryDirectory() as folder:
        poster, good = os.path.join(folder, "poster.jpg"), os.path.join(folder, "good")
        write(poster, POSTER)
        os.mkdir(good)
        made(good, spark_shell, poster)
        said = run("sh", HERE + "/exhibition.sh", good, spark_shell).stdout
        tree = git(good, "rev-parse", "HEAD^{tree}").stdout.strip()
        wrong += told("the good tree, and its id", said.startswith("exhibition: ok\ntree %s\n" % tree), said)
        new = os.path.join(folder, "new")
        shutil.copytree(good, new)
        shutil.copy(os.path.join(new, REEL), os.path.join(new, REEL.replace("open", "close")))
        known = os.path.join(folder, "known")   # a spark-shell that does not know the second reel: the list here adds it
        shutil.copytree(spark_shell, known, ignore=shutil.ignore_patterns(".git", "*.mp4", "*.webp"))
        kept = [line for line in read(os.path.join(known, "gallery/core/ours.tsv")).splitlines(True) if b"-dialog-close" not in line]
        write(os.path.join(known, "gallery/core/ours.tsv"), b"".join(kept))
        listed(new)
        commit(new)
        said = run("sh", HERE + "/exhibition.sh", new, known).stdout
        wrong += told("a moving picture spark-shell does not know yet", said.startswith("exhibition: ok\ntree "), said)
        for what, spoil, reason in CASES:
            root = os.path.join(folder, "case")
            shutil.copytree(good, root)
            spoil(root)
            commit(root)
            done = run("sh", HERE + "/exhibition.sh", root, spark_shell)
            wrong += told(what, done.returncode == 1 and reason in done.stdout and "tree " not in done.stdout, done.stdout + done.stderr)
            shutil.rmtree(root)
        with open(os.path.join(good, "curation.json"), "ab") as fh:
            fh.write(b"\n")
        done = run("sh", HERE + "/exhibition.sh", good, spark_shell)
        wrong += told("a checkout that is not as its commit", done.returncode == 1 and "is not as its commit" in done.stdout and "tree " not in done.stdout, done.stdout)
    return 1 if wrong else 0


def told(what, fine, said):
    print("%s %s%s" % ("ok  " if fine else "FAIL", what, "" if fine else ": " + said.strip()[:400]))
    return not fine


if __name__ == "__main__":
    sys.exit(main(sys.argv))
