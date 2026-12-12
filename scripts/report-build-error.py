#!/usr/bin/env python3
"""Turn the tail of a failed CI build log into GitHub annotations.

Reading a workflow run's log needs repository admin rights, but the checks API
answers annotations to anyone. A compile failure that only lives in the log is
therefore invisible from outside; this prints the cargo errors as workflow
commands so the next person can see why the build broke without being the
repository owner.

Usage: report-build-error.py <log-file>
"""
from pathlib import Path
import re
import sys

MAX_ANNOTATIONS = 18
MAX_MESSAGE = 2700
CHUNK = 900
TAIL_LINES = 25

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def blocks_of_interest(lines):
    """The lines after every cargo-style error line, in order."""
    blocks, current = [], []
    for line in lines:
        if line.startswith(("error[", "error: ", "Error: ")):
            if current:
                blocks.append(current)
            current = [line]
        elif current and len(current) < 6:
            current.append(line)
    if current:
        blocks.append(current)
    return ["\n".join(block) for block in blocks if block]


def annotate(message):
    flat = ANSI.sub("", message).replace("\r", "")
    for offset in range(0, min(len(flat), MAX_MESSAGE), CHUNK):
        chunk = flat[offset:offset + CHUNK].replace("\n", " | ")
        print(f"::error title=cargo::{chunk}")


def main(argv):
    if len(argv) != 2:
        print("usage: report-build-error.py <log-file>", file=sys.stderr)
        return 64
    path = Path(argv[1])
    lines = path.read_text(errors="replace").splitlines() if path.exists() else []
    for message in blocks_of_interest(lines)[-MAX_ANNOTATIONS:]:
        annotate(message)
    # The error blocks of a git or cargo subprocess can be progress noise; the
    # last lines are always the ones that ended the build.
    if lines:
        annotate("\n".join(lines[-TAIL_LINES:]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
