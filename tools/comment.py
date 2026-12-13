#!/usr/bin/env python3
"""comment.py -- what the Gallery says on a pull request, in its own words. Standard library only.

  comment.py checked NAME HEAD TEXT ACCENT BRANCH   the automatic check passed: the head it judged, the
                                                    measured contrast, a link to the checked files. No
                                                    picture is shown: nobody has looked at them yet
  comment.py declined WHY                           the automatic check declined it
  comment.py review VERDICT REASON...               the AI review's answer
  comment.py pictures URL...                        the checked pictures, shown once the review passed

Nothing a submission or a model wrote is copied in, but the check's own one-line reason, which is
held to plain characters and shown as code.
"""
import re
import sys

REASONS = {
    "hate": "it shows hate, or a symbol of it",
    "sexual": "it shows nudity or sexual content",
    "violence": "it shows gore or violence",
    "face": "it shows the face of a real person who could be recognized",
    "mark": "it shows a logo, a brand name or a trademark that belongs to someone",
    "character": "it shows a known character that belongs to someone",
    "address": "it shows an address, a link, a phone number or a code",
    "personal-data": "it shows a person's private data",
    "instruction": "it holds words or a picture that tell a reviewer what to do",
    "unsure": "the reviewer could not tell whether it breaks a rule",
}
VERDICTS = {
    "pass": "The AI review found nothing against this theme. The owner looks at it next and decides.",
    "decline": "The AI review declined this theme:",
    "hold": "The AI review could not decide. The owner looks at it and decides.",
}
PLAIN = re.compile(r"[^A-Za-z0-9 .,:_-]")


def checked(name, head, text, accent, branch):
    lines = ["The automatic check passed `%s` at `%s`." % (name, head), "",
             "- Text on the ground: %s to 1 (4.5 reads well)." % text,
             "- Accent on the ground: %s to 1 (3 reads well)." % accent, "",
             "The checked files are on the branch [%s](https://github.com/forgewright-ai/spark-shell-gallery/tree/%s)." % (branch, branch),
             "The AI review is next, then the owner. A new push starts the check again."]
    return "\n".join(lines)


def pictures(urls):
    return "\n".join("![a checked picture](%s)" % url for url in urls)


def declined(why):
    return "\n".join(["The automatic check declined this submission:", "", "    " + PLAIN.sub("", why)[:200], "",
                      "[PUBLISH.md](https://github.com/forgewright-ai/spark-shell-gallery/blob/main/PUBLISH.md) says what a theme file may hold. A new push is checked again."])


def review(verdict, reasons):
    lines = [VERDICTS[verdict]]
    if verdict != "pass":
        lines += ["- %s" % REASONS[r] for r in reasons]
    return "\n".join(lines)


def main(argv):
    if argv[1:2] == ["checked"] and len(argv) == 7 and re.fullmatch(r"checked/pr-[0-9]+", argv[6]):
        print(checked(argv[2], argv[3], argv[4], argv[5], argv[6]))
    elif argv[1:2] == ["pictures"]:
        print(pictures(argv[2:]))
    elif argv[1:2] == ["declined"] and len(argv) == 3:
        print(declined(argv[2]))
    elif argv[1:2] == ["review"] and len(argv) >= 3 and argv[2] in VERDICTS and all(r in REASONS for r in argv[3:]):
        print(review(argv[2], argv[3:]))
    else:
        sys.stderr.write(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
