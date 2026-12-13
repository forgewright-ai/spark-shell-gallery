#!/usr/bin/env python3
"""release.py -- the tree a Gallery release is made of. Python's standard library only.

  release.py index ROOT                      index.tsv as ROOT's themes and wallpapers make it, printed
  release.py build ROOT SPARK_SHELL RECORDS  ROOT turned into a release's tree, in place

build unpacks every published/NAME.spark-theme into published/NAME/ with spark-shell's own reader
(SPARK_SHELL is a checkout at a signed tag), removes the theme file, and writes index.tsv and
published.tsv. RECORDS names what main's job checked, one line a theme: NAME, AUTHOR, SHA256 of its
theme file, tab-separated. A theme file with no record, or whose sha256 is not its record's, stops
the build: nothing is released that was not checked and reviewed as it is.

The tag is signed off GitHub, and only when `git write-tree` of this output gives the id the
release run on main printed.
"""
import hashlib
import os
import re
import subprocess
import sys

INDEX_FIRST = "# spark-shell gallery 1"
PUBLISHED_FIRST = "# spark-shell published 1"
NAME = re.compile(r"[a-z][a-z0-9-]{0,39}")   # every pattern is used with fullmatch
AUTHOR = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?(?:\[bot\])?")
SHA256 = re.compile(r"[0-9a-f]{64}")
PUBLISHED_PARTS = re.compile(r"look\.env|palette\.env|[A-Za-z0-9][A-Za-z0-9_-]*\.(png|jpg)")


class Stopped(Exception):
    """One line saying why no release is built."""


def sha256_of(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def index(root):
    """-> index.tsv's text: KIND, NAME, PATH, BYTES, SHA256 of every file of a theme and of every wallpaper."""
    rows = []
    themes = os.path.join(root, "themes")
    for name in sorted(os.listdir(themes)) if os.path.isdir(themes) else []:
        for part in sorted(os.listdir(os.path.join(themes, name))):
            rows.append(("theme", name, "themes/%s/%s" % (name, part)))
    walls = os.path.join(root, "wallpapers")
    for part in sorted(os.listdir(walls)) if os.path.isdir(walls) else []:
        rows.append(("wallpaper", part.rsplit(".", 1)[0], "wallpapers/%s" % part))
    lines = [INDEX_FIRST]
    for kind, name, path in rows:
        full = os.path.join(root, path)
        lines.append("%s\t%s\t%s\t%d\t%s" % (kind, name, path, os.path.getsize(full), sha256_of(full)))
    return "\n".join(lines) + "\n"


def records(path):
    """-> {SHA256: (NAME, AUTHOR)} of the theme files main's job checked."""
    checked = {}
    with open(path, encoding="ascii") as fh:
        for line in fh.read().splitlines():
            fields = line.split("\t")
            if len(fields) != 3 or not (NAME.fullmatch(fields[0]) and AUTHOR.fullmatch(fields[1]) and SHA256.fullmatch(fields[2])):
                raise Stopped("a record is not NAME, AUTHOR and SHA256")
            checked[fields[2]] = (fields[0], fields[1])
    return checked


def unpack(root, spark_shell, name):
    """published/NAME.spark-theme becomes published/NAME/, by spark-shell's reader, and the file goes."""
    file = os.path.join(root, "published", name + ".spark-theme")
    reader = [sys.executable, "-I", os.path.join(spark_shell, "lib", "look.py"), "unpack", file, os.path.join(root, "published")]
    done = subprocess.run(reader, capture_output=True, text=True)
    if done.returncode != 0 or done.stdout.strip() != name:
        raise Stopped("published/%s.spark-theme could not be unpacked as %s" % (name, name))
    os.remove(file)


def published(root, spark_shell, checked):
    """-> published.tsv's text: NAME, AUTHOR, PATH, SHA256, BYTES of every file of every published theme."""
    folder = os.path.join(root, "published")
    lines = [PUBLISHED_FIRST]
    for file in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        name = file[:-len(".spark-theme")]
        if not file.endswith(".spark-theme") or not NAME.fullmatch(name):
            raise Stopped("published/%s is not a theme file" % file)
        checked_name, author = checked.get(sha256_of(os.path.join(folder, file)), ("", ""))
        if checked_name != name:
            raise Stopped("published/%s is not the file that was checked: no record of it, or its sha256 differs" % file)
        unpack(root, spark_shell, name)
        for part in sorted(os.listdir(os.path.join(folder, name))):
            if not PUBLISHED_PARTS.fullmatch(part):
                raise Stopped("published/%s/%s is no part of a published theme" % (name, part))
            full = os.path.join(folder, name, part)
            lines.append("%s\t%s\tpublished/%s/%s\t%s\t%d" % (name, author, name, part, sha256_of(full), os.path.getsize(full)))
    return "\n".join(lines) + "\n"


def write(path, text):
    with open(path, "w", encoding="ascii", newline="\n") as fh:
        fh.write(text)


def build(root, spark_shell, records_path):
    write(os.path.join(root, "published.tsv"), published(root, spark_shell, records(records_path)))
    write(os.path.join(root, "index.tsv"), index(root))


def main(argv):
    try:
        if argv[1:2] == ["index"] and len(argv) == 3:
            sys.stdout.write(index(argv[2]))
        elif argv[1:2] == ["build"] and len(argv) == 5:
            build(argv[2], argv[3], argv[4])
        else:
            sys.stderr.write(__doc__)
            return 2
    except Stopped as e:
        print("release: %s" % e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
