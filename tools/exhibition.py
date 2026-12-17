#!/usr/bin/env python3
"""exhibition.py -- an exhibition's works, on the branch `exhibitions`. Python's standard library only.

  exhibition.py hang ROOT SPARK_SHELL FOLDER POSTER  FOLDER, a work of ours, put in ROOT with its poster
  exhibition.py list ROOT                            exhibitions.tsv as ROOT's files make it, printed
  exhibition.py check ROOT SPARK_SHELL               every finding, one line each; exit 1 when there is one

ROOT is a checkout of that branch, and data alone:

  curation.json      the exhibitions: id, title, note, status, works and authors
  exhibitions.tsv    EXHIBITION, WORK, PATH, SHA256, BYTES of every file
  works/NAME/        a work's look, colors, family and pictures, with no metadata
  posters/NAME.jpg   its small picture

A look at the Gallery fetches the files under SMALL bytes and leaves the rest, which are fetched
when a person keeps a work. SPARK_SHELL is a checkout at a signed tag: its lib/look.py reads and
cleans every picture, and a file its gallery/core/ours.tsv names is here as it is there: this list may
add a moving picture of ours, never change one. The release's tree is this branch's own, so its tag, exhibition-vN, is signed
only when the tree's id is the one the check on main printed.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

LIST_FIRST = "# spark-shell exhibitions 1"
CURATION_FORMAT = 1
NAME = re.compile(r"[a-z][a-z0-9-]{0,39}")   # every pattern is used with fullmatch
WORDS = re.compile(r"[ -~]+")
TOP = {"curation.json", "exhibitions.tsv", "works", "posters"}
FIELDS = {"title": 40, "note": 160, "authors": 80}   # an exhibition's words and their most letters
MIB = 1024 * 1024
SMALL = 100 * 1024   # what a look fetches: --filter=blob:limit=100k
SMALL_IN_ALL = MIB   # half of what a look may write
POSTER_BYTES, POSTER_SIZE = 96 * 1024, (960, 540)
TEXTS = {"look.env", "palette.env", "family.json"}
TEXT_BYTES = 8192
KINDS = (   # a file's name after its work's, how look.py reads it, its most bytes
    (re.compile(r"-(landscape-[1-9]|portrait)\.(jpg|png)"), "picture", 16 * MIB),
    (re.compile(r"-(landscape-[1-9]|portrait)\.mp4"), "loop", 64 * MIB),
    (re.compile(r"-dialog-(open|close)\.webp"), "reel", 16 * MIB),
)


def read(path):
    with open(path, "rb") as fh:
        return fh.read()


def look(spark_shell, *words):
    """-> (0 or not, what look.py said) for one of its verbs."""
    done = subprocess.run([sys.executable, "-I", os.path.join(spark_shell, "lib", "look.py")] + list(words), capture_output=True, text=True)
    return done.returncode, (done.stdout or done.stderr).strip()


def ours(spark_shell):
    """-> {(WORK, FILE): (SHA256, BYTES)} of the moving pictures spark-shell itself knows as ours."""
    with open(os.path.join(spark_shell, "gallery", "core", "ours.tsv"), encoding="ascii") as fh:
        rows = [line.split("\t") for line in fh.read().splitlines() if not line.startswith("#")]
    return {(work, file): (sha256, int(size)) for sha256, size, work, file in rows}


def curation(root):
    with open(os.path.join(root, "curation.json"), encoding="ascii") as fh:
        return json.load(fh)


def exhibition_of(root):
    """-> {WORK: its exhibition's id}."""
    return {work: show["id"] for show in curation(root)["exhibitions"] for work in show["works"]}


def files(root):
    """-> [(WORK, PATH)] of every file of every work, its poster last."""
    found = []
    for work in sorted(os.listdir(os.path.join(root, "works"))):
        found += [(work, "works/%s/%s" % (work, part)) for part in sorted(os.listdir(os.path.join(root, "works", work)))]
        found.append((work, "posters/%s.jpg" % work))
    return found


def listed(root):
    shows = exhibition_of(root)
    lines = [LIST_FIRST]
    for work, path in files(root):
        data = read(os.path.join(root, path))
        lines.append("%s\t%s\t%s\t%s\t%d" % (shows.get(work, "-"), work, path, hashlib.sha256(data).hexdigest(), len(data)))
    return "\n".join(lines) + "\n"


def hang(root, spark_shell, folder, poster):
    """A work of ours in ROOT, every picture cleaned as spark-shell's own export cleans it."""
    work = os.path.basename(os.path.abspath(folder))
    into = os.path.join(root, "works", work)
    os.makedirs(into)
    os.makedirs(os.path.join(root, "posters"), exist_ok=True)
    for part in sorted(os.listdir(folder)):
        source, target = os.path.join(folder, part), os.path.join(into, part)
        if part in TEXTS:
            with open(target, "xb") as fh:
                fh.write(read(source))
        else:
            cleaned(spark_shell, source, target)
    cleaned(spark_shell, poster, os.path.join(root, "posters", work + ".jpg"))


def cleaned(spark_shell, source, target):
    failed, said = look(spark_shell, "bare", source, target)
    if failed:
        raise SystemExit("exhibition: %s is %s" % (os.path.basename(source), said))


def kind_of(work, part):
    """-> (how look.py reads PART of WORK, its most bytes), or None for a file no work holds."""
    if part in TEXTS:
        return "text", TEXT_BYTES
    for pattern, kind, most in KINDS:
        if part.startswith(work) and pattern.fullmatch(part[len(work):]):
            return kind, most
    return None


def stray(root):
    """What is no plain file in its place. Nothing else is read when there is one."""
    for name in sorted(set(os.listdir(root)) - TOP - {".git"}):
        yield "%s is no part of an exhibition" % name
    for folder, folders, names in os.walk(root):
        if folder == root:
            folders[:] = [f for f in folders if f in ("works", "posters")]
        for name in folders + names:
            path = os.path.join(folder, name)
            said = os.path.relpath(path, root)
            if os.path.islink(path) or not (os.path.isfile(path) or os.path.isdir(path)):
                yield "%s is a link or a device" % said
            elif os.path.isfile(path) and os.access(path, os.X_OK):
                yield "%s can be run" % said
    for name in sorted(TOP):
        if not os.path.exists(os.path.join(root, name)):
            yield "there is no %s" % name


def curation_findings(root):
    """What is wrong with the exhibitions' own words and lists."""
    try:
        data = curation(root)
        shows = data["exhibitions"]
        if data["format"] != CURATION_FORMAT or set(data) != {"format", "exhibitions"}:
            yield "curation.json is not of format %d" % CURATION_FORMAT
        works = [work for show in shows for work in show["works"]]
        for show in shows:
            if set(show) != {"id", "status", "works"} | set(FIELDS) or not NAME.fullmatch(show["id"]) or show["status"] not in ("open", "closed"):
                yield "curation.json: an exhibition is not an id, a title, a note, a status, its works and its authors"
                continue
            for field, most in FIELDS.items():
                if not WORDS.fullmatch(show[field]) or len(show[field]) > most:
                    yield "curation.json: the %s of %s is not %d plain letters at most" % (field, show["id"], most)
    except (ValueError, KeyError, TypeError):
        yield "curation.json cannot be read"
        return
    if len(works) != len(set(works)) or len({show["id"] for show in shows}) != len(shows):
        yield "curation.json names a work or an exhibition twice"
    there = set(os.listdir(os.path.join(root, "works")))
    for work in sorted(there ^ set(works)):
        yield "%s %s" % (work, "hangs in no exhibition" if work in there else "is named in curation.json and is not here")


def file_findings(root, spark_shell, work, path):
    """What is wrong with one file of a work, or with its poster."""
    full, part = os.path.join(root, path), os.path.basename(path)
    poster = path.startswith("posters/")
    kind = ("picture", POSTER_BYTES) if poster else kind_of(work, part)
    if kind is None:
        yield "%s is no part of a work" % path
        return
    if not os.path.isfile(full):
        yield "there is no %s" % path
        return
    how, most = kind
    if os.path.getsize(full) > most:
        yield "%s is over %d bytes" % (path, most)
        return
    if how == "text":
        if not read(full).isascii():
            yield "%s is not plain text" % path
        return
    failed, said = look(spark_shell, how, full)
    if failed:
        yield "%s: %s" % (path, said)
        return
    data = read(full)
    this = (hashlib.sha256(data).hexdigest(), len(data))
    if ours(spark_shell).get((work, part), this) != this:
        yield "%s is not as spark-shell's ours.tsv names it" % path
        return
    if poster and (said.split()[0] != "jpeg" or any(int(side) > limit for side, limit in zip(said.split()[1:], POSTER_SIZE))):
        yield "%s is not a JPEG of %dx%d at most" % ((path,) + POSTER_SIZE)
    with tempfile.TemporaryDirectory() as folder:
        again = os.path.join(folder, part)
        failed, said = look(spark_shell, "bare", full, again)
        if failed or read(again) != data:
            yield "%s carries metadata: hang it again" % path


def findings(root, spark_shell):
    first = list(stray(root)) or list(curation_findings(root))
    if first:
        return first
    found = []
    for work in sorted(os.listdir(os.path.join(root, "works"))):
        if not NAME.fullmatch(work):
            return ["works/%s is not a name" % work]
        found += ["there is no works/%s/%s" % (work, part) for part in ("look.env", "palette.env")
                  if not os.path.isfile(os.path.join(root, "works", work, part))]
    for work, path in files(root):
        found += file_findings(root, spark_shell, work, path)
    for name in sorted(set(os.listdir(os.path.join(root, "posters"))) - {work + ".jpg" for work in exhibition_of(root)}):
        found.append("posters/%s is of no work" % name)
    if found:
        return found
    if read(os.path.join(root, "exhibitions.tsv")).decode("ascii", "replace") != listed(root):
        found.append("exhibitions.tsv does not name the files as they are -- python3 tools/exhibition.py list ROOT")
    sizes = [os.path.getsize(os.path.join(root, path)) for path in ["curation.json", "exhibitions.tsv"] + [p for _, p in files(root)]]
    if sum(size for size in sizes if size <= SMALL) > SMALL_IN_ALL:
        found.append("the small files are over %d bytes in all, which every look fetches" % SMALL_IN_ALL)
    if any(size > SMALL for size in sizes[:2]):
        found.append("curation.json or exhibitions.tsv is over %d bytes, past what a look fetches" % SMALL)
    return found


def main(argv):
    if argv[1:2] == ["hang"] and len(argv) == 6:
        hang(*argv[2:])
    elif argv[1:2] == ["list"] and len(argv) == 3:
        sys.stdout.write(listed(argv[2]))
    elif argv[1:2] == ["check"] and len(argv) == 4:
        found = findings(argv[2], argv[3])
        print("\n".join("exhibition: " + finding for finding in found) or "exhibition: ok")
        return 1 if found else 0
    else:
        sys.stderr.write(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
