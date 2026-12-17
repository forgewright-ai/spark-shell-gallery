#!/usr/bin/env python3
"""judge_test.py SPARK_SHELL -- the judge held to its word. Python's standard library only.

Builds theme files, good and hostile, and runs each through tools/judge.sh (the container) with the
spark-shell checkout given. One line a case; exit 1 when the judge passes what it must decline,
declines what it must pass, or declines for another reason than the one expected.
"""
import io
import os
import random
import struct
import subprocess
import sys
import tarfile
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
LOOK = "FORMAT=2\nPALETTE=picture\nWALLPAPER=picture\nPICTURE=%s\nFACE=argon\n"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def png(width, height, rows=None, extra=b"", packed=None):
    """-> a PNG of WIDTH by HEIGHT in one color; ROWS, EXTRA chunks or PACKED pixel data in place of its own."""
    if rows is None:
        rows = (b"\0" + bytes((40, 60, 90)) * width) * height
    data = zlib.compress(rows) if packed is None else packed
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return PNG_SIGNATURE + chunk(b"IHDR", header) + extra + chunk(b"IDAT", data) + chunk(b"IEND", b"")


def palette():
    with open(os.path.join(HERE, "..", "themes", "harbor", "palette.env"), "rb") as fh:
        return fh.read()


def theme_file(folder, name, parts):
    """-> the path of NAME.spark-theme in FOLDER holding PARTS, a plain tar as spark-shell writes one."""
    path = os.path.join(folder, name + ".spark-theme")
    with tarfile.open(path, "w", format=tarfile.USTAR_FORMAT) as tar:
        for part in sorted(parts):
            info = tarfile.TarInfo("%s/%s" % (name, part))
            info.size, info.mode, info.mtime = len(parts[part]), 0o644, 0
            tar.addfile(info, io.BytesIO(parts[part]))
    return path


def themed(name, more=None):
    """-> the parts of a theme NAME with a small picture of its own, and MORE ({file name: bytes}) over them."""
    parts = {"look.env": (LOOK % (name + ".png")).encode(), "palette.env": palette(), name + ".png": png(64, 36)}
    parts.update(more or {})
    return parts


def shipped_jpeg(spark_shell):
    """-> the smallest JPEG spark-shell ships, and the same with the middle of its picture data torn out:
    its markers still read, and no decoder draws it whole."""
    found = [os.path.join(top, f) for top, _, files in os.walk(os.path.join(spark_shell, "gallery")) for f in files if f.endswith(".jpg")]
    with open(min(found, key=os.path.getsize), "rb") as fh:
        whole = fh.read()
    scan = whole.rindex(b"\xff\xda") + 64
    return whole, whole[:scan] + bytes(len(whole) - scan - 2) + whole[-2:]


def cases(spark_shell):
    """-> (theme's name, its parts, pass or decline, words its reason must hold)."""
    still = png(64, 36)
    photo, torn = shipped_jpeg(spark_shell)
    look_jpg = "FORMAT=2\nPALETTE=picture\nWALLPAPER=picture\nPICTURE=%s.jpg\nFACE=argon\n"
    noise = random.Random(1).randbytes(1200 * (1 + 3 * 1200))
    aimed = (LOOK % "aimed.png").encode() + b"POINTER=Adwaita 32\n"
    yield "dusk", themed("dusk", {"dusk-landscape-1.png": still, "dusk-portrait.png": still}), "pass", ""
    yield "fourth", themed("fourth", {"fourth-landscape-1.png": still, "fourth-portrait.png": still, "fourth-landscape-2.png": still}), "decline", "still pictures alone"
    yield "hidden", themed("hidden", {"hidden.png": png(64, 36, extra=chunk(b"tEXt", b"Comment\0taken at home"))}), "decline", "tEXt"
    yield "bomb", themed("bomb", {"bomb.png": png(7000, 4000, rows=(b"\0" + bytes(12)) * 4)}), "decline", "not the ones its header says"
    yield "cut", themed("cut", {"cut.png": png(64, 36, packed=zlib.compress(b"\0" * 6948)[:20])}), "decline", "not the ones its header says"
    yield "stowed", themed("stowed", {"stowed.png": png(64, 36, packed=zlib.compress((b"\0" + bytes(3 * 64)) * 36) + b"a note")}), "decline", "after its pixels"
    yield "photo", {"look.env": (look_jpg % "photo").encode(), "palette.env": palette(), "photo.jpg": photo}, "pass", ""
    yield "torn", {"look.env": (look_jpg % "torn").encode(), "palette.env": palette(), "torn.jpg": torn}, "decline", "drawn whole"
    yield "heavy", themed("heavy", {"heavy.png": png(1200, 1200, rows=noise)}), "decline", "over 4 MiB"
    yield "runs", themed("runs", {"run.sh": b"#!/bin/sh\n"}), "decline", "run.sh"
    yield "nord", themed("nord"), "decline", "nord is a theme of spark-shell"
    yield "aimed", themed("aimed", {"look.env": aimed}), "decline", "POINTER"
    yield "moving", themed("moving", {"moving-landscape-1.png": still, "moving-landscape-1.mp4": b"no video at all"}), "decline", "a shared theme holds still ones"


def judged(file, spark_shell, out):
    done = subprocess.run(["sh", os.path.join(HERE, "judge.sh"), file, spark_shell, out], capture_output=True, text=True)
    return done.stdout.strip()


def main(argv):
    if len(argv) != 2:
        sys.stderr.write(__doc__)
        return 2
    failed = 0
    with tempfile.TemporaryDirectory() as work:
        for name, parts, want, words in cases(argv[1]):
            said = judged(theme_file(work, name, parts), argv[1], os.path.join(work, "out." + name))
            good = said.split(" ")[0] == want and words in said
            failed += not good
            print("%s  %-8s %s" % ("ok " if good else "BAD", name, said))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
