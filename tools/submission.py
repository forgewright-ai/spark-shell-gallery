#!/usr/bin/env python3
"""submission.py -- what main's job asks of a pull request that offers a theme. Python's standard library only.

Everything read from a pull request is data: nothing of it is imported, run or followed.

  submission.py claim FILES.json           the NAME and the blob's id, when the pull request adds
                                           published/NAME.spark-theme and nothing else
  submission.py stated BODY.txt            passes when the pull request's text holds the statement, ticked
  submission.py outside LOGIN ROOT         passes when LOGIN is not an owner of published/ in ROOT's CODEOWNERS
  submission.py free NAME ROOT             passes when nothing in the catalog at ROOT goes by NAME
  submission.py waiting PULLS.json LOGIN   passes when LOGIN has three open pull requests at most
  submission.py stills DIR NAME            passes when DIR holds settings, colors and three stills at most
  submission.py contrast DIR               the text's and the accent's contrast on the ground, "TEXT ACCENT"

A refusal is one line on standard output and exit 1.
"""
import json
import os
import re
import sys

NAME = re.compile(r"[a-z][a-z0-9-]{0,39}")   # every pattern is used with fullmatch: $ would match before a new line
THEME_FILE = re.compile(r"published/([a-z][a-z0-9-]{0,39})\.spark-theme")
STILL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\.(png|jpg)")
BLOB = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
STATEMENT = "- [x] This theme is my own work, I give it to the public domain under CC0 1.0, and it shows no one else's marks or faces."
WAITING_MOST = 3
STILL_MAX = 4194304   # bytes: 4 MiB a picture
STILLS_MOST = 3


class Refused(Exception):
    """One line saying why a submission is declined."""


def claim(files):
    """-> (NAME, blob id) of the one file a submission adds. FILES is GitHub's list of a pull request's files."""
    if not isinstance(files, list) or len(files) != 1 or not isinstance(files[0], dict):
        raise Refused("a submission adds one theme file, published/NAME.spark-theme, and changes nothing else")
    path, status, blob = (str(files[0].get(k, "")) for k in ("filename", "status", "sha"))
    named = THEME_FILE.fullmatch(path)
    if not named or status != "added" or not BLOB.fullmatch(blob):
        raise Refused("a submission adds one theme file, published/NAME.spark-theme, and changes nothing else")
    return named.group(1), blob


def stated(body):
    """The statement of .github/pull_request_template.md, ticked, on a line of its own."""
    if STATEMENT not in (line.strip().replace("[X]", "[x]", 1) for line in body.splitlines()):
        raise Refused("the statement in the pull request's text is not ticked: my own work, CC0 1.0, no one else's marks or faces")


def owners(root):
    """-> the logins ROOT's CODEOWNERS names for published/, or for everything."""
    with open(os.path.join(root, ".github", "CODEOWNERS"), encoding="ascii") as fh:
        lines = [line.split() for line in fh if not line.startswith("#")]
    return {word[1:] for line in lines if line and line[0] in ("published/", "*") for word in line[1:] if word.startswith("@")}


def outside(login, root):
    """A submission is approved by the owner, who cannot approve his own: his themes are the Gallery's own."""
    if login in owners(root):
        raise Refused("the owner's own themes go in themes/")


def catalog_names(root):
    """-> every name taken in the catalog at ROOT: a theme, a wallpaper, a work of ours, a published theme."""
    names = set()
    for folder in ("themes", "works", "published", "wallpapers"):
        d = os.path.join(root, folder)
        if os.path.isdir(d):
            names.update(x.split(".")[0] for x in os.listdir(d))   # a folder NAME, NAME.png, NAME.spark-theme
    return names


def free(name, root):
    if not NAME.fullmatch(name):
        raise Refused("a theme's name is lowercase letters, digits and -, 40 at most")
    if name in catalog_names(root):
        raise Refused("the Gallery has a %s already: another name" % name)


def waiting(pulls, login):
    """PULLS is GitHub's list of the repository's open pull requests."""
    mine = [p for p in pulls if isinstance(p, dict) and (p.get("user") or {}).get("login") == login]
    if len(mine) > WAITING_MOST:
        raise Refused("%d themes of one author wait at most, and this is one more" % WAITING_MOST)


def look_value(folder, key):
    with open(os.path.join(folder, "look.env"), encoding="ascii") as fh:
        return next((x[len(key) + 1:].rstrip("\n") for x in fh if x.startswith(key + "=")), "")


def stills(folder, name):
    """A published theme is settings, colors and still pictures: its PICTURE, NAME-landscape-1 and
    NAME-portrait at most, 4 MiB each. Until spark-shell's own check holds every arriving theme to this,
    the catalog holds it here."""
    picture = look_value(folder, "PICTURE")
    own = {picture} if picture else set()
    own.update("%s-%s.%s" % (name, part, ext) for part in ("landscape-1", "portrait") for ext in ("jpg", "png"))
    count = 0
    for part in sorted(os.listdir(folder)):
        if part in ("look.env", "palette.env"):
            continue
        if part not in own or not STILL.fullmatch(part):
            raise Refused("it holds %s, and a published theme holds settings, colors and still pictures alone" % part)
        if os.path.getsize(os.path.join(folder, part)) > STILL_MAX:
            raise Refused("its %s is over 4 MiB" % part)
        count += 1
    if count > STILLS_MOST:
        raise Refused("it holds %d pictures, and a published theme holds %d at most" % (count, STILLS_MOST))


def luminance(color):
    parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    parts = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def ratio(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def contrast(folder):
    """-> (text, accent): each one's contrast on the ground. 4.5 and 3 read well; the reviewers weigh less."""
    with open(os.path.join(folder, "palette.env"), encoding="ascii") as fh:
        colors = dict(x.rstrip("\n").split("=", 1) for x in fh if "=" in x)
    ground = colors["THEME_BG"]
    return ratio(colors["THEME_FG"], ground), ratio(colors["THEME_ACCENT"], ground)


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def main(argv):
    try:
        if argv[1:2] == ["claim"] and len(argv) == 3:
            print("%s %s" % claim(load(argv[2])))
        elif argv[1:2] == ["stated"] and len(argv) == 3:
            with open(argv[2], encoding="utf-8", errors="replace") as fh:
                stated(fh.read())
        elif argv[1:2] == ["outside"] and len(argv) == 4:
            outside(argv[2], argv[3])
        elif argv[1:2] == ["free"] and len(argv) == 4:
            free(argv[2], argv[3])
        elif argv[1:2] == ["waiting"] and len(argv) == 4:
            waiting(load(argv[2]), argv[3])
        elif argv[1:2] == ["stills"] and len(argv) == 4:
            stills(argv[2], argv[3])
        elif argv[1:2] == ["contrast"] and len(argv) == 3:
            print("%.1f %.1f" % contrast(argv[2]))
        else:
            sys.stderr.write(__doc__)
            return 2
    except Refused as e:
        print(e)
        return 1
    except (OSError, ValueError, KeyError) as e:
        print("it could not be read: %s" % type(e).__name__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
