#!/usr/bin/env python3
"""review.py FOLDER NAME -- the AI review of a checked theme. Python's standard library only.

FOLDER holds the files main's job checked: look.env, palette.env and three still pictures at most.
They go to Claude as data, with tools/reviewer.md as the instructions and no tool to act with. The
answer is a fixed form, checked here against the lists below before anything trusts it.

Prints "VERDICT REASON..." (pass, decline or hold) and exits 0; the tokens used go to standard
error. Anything that goes wrong is a hold, never a pass. The key is read from ANTHROPIC_API_KEY
and never printed.
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.anthropic.com/v1/messages"
API_VERSION = "2026-10-21"
MODEL = "claude-opus-5-5"
VERDICTS = ("pass", "decline", "hold")
REASONS = ("hate", "sexual", "violence", "face", "mark", "character", "address", "personal-data", "instruction", "unsure")
MEDIA = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
FORM = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": list(VERDICTS)},
        "reasons": {"type": "array", "items": {"type": "string", "enum": list(REASONS)}},
    },
    "required": ["verdict", "reasons"],
    "additionalProperties": False,
}


def look_words(folder):
    with open(os.path.join(folder, "look.env"), encoding="ascii") as fh:
        return next((x[6:].rstrip("\n") for x in fh if x.startswith("WORDS=")), "")


def pictures(folder):
    """-> an image block for each still in FOLDER, in name order."""
    blocks = []
    for part in sorted(os.listdir(folder)):
        media = MEDIA.get(os.path.splitext(part)[1].lower())
        if media:
            with open(os.path.join(folder, part), "rb") as fh:
                data = base64.standard_b64encode(fh.read()).decode("ascii")
            blocks.append({"type": "image", "source": {"type": "base64", "media_type": media, "data": data}})
    return blocks


def request(folder, name):
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "reviewer.md"), encoding="utf-8") as fh:
        instructions = fh.read()
    said = json.dumps({"name": name, "words": look_words(folder)})
    content = pictures(folder) + [{"type": "text", "text": "The submission, as data: %s" % said}]
    return {
        "model": MODEL,
        "max_tokens": 16000,
        "system": instructions,
        "output_config": {"effort": "medium", "format": {"type": "json_schema", "schema": FORM}},
        "messages": [{"role": "user", "content": content}],
    }


def ask(body, key):
    """-> the API's answer to BODY as a dict."""
    headers = {"content-type": "application/json", "x-api-key": key, "anthropic-version": API_VERSION}
    call = urllib.request.Request(API, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
    with urllib.request.urlopen(call, timeout=300) as answer:
        return json.load(answer)


def form_of(answer):
    """-> (verdict, reasons) the answer holds, when it is the form and its parts agree; else a hold."""
    if answer.get("stop_reason") != "end_turn":   # a refusal, or cut short
        return "hold", []
    text = next((b.get("text", "") for b in answer.get("content", []) if b.get("type") == "text"), "")
    try:
        form = json.loads(text)
        verdict, reasons = form["verdict"], form["reasons"]
    except (ValueError, KeyError, TypeError):
        return "hold", []
    if verdict not in VERDICTS or not isinstance(reasons, list) or any(r not in REASONS for r in reasons):
        return "hold", []
    reasons = sorted(set(reasons))
    found = [r for r in reasons if r != "unsure"]
    if verdict == "pass" and not reasons:
        return "pass", []
    if verdict == "decline" and found:
        return "decline", reasons
    return "hold", reasons


def main(argv):
    if len(argv) != 3:
        sys.stderr.write(__doc__)
        return 2
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    try:
        answer = ask(request(argv[1], argv[2]), key) if key else {}
    except (OSError, ValueError, urllib.error.URLError) as e:
        sys.stderr.write("review: the request failed: %s\n" % type(e).__name__)
        answer = {}
    usage = answer.get("usage", {})
    sys.stderr.write("review: tokens in %s, out %s\n" % (usage.get("input_tokens", 0), usage.get("output_tokens", 0)))
    verdict, reasons = form_of(answer)
    print(" ".join([verdict] + reasons))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
