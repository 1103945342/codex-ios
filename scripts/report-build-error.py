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
import sys

MAX_ANNOTATIONS = 20
MAX_MESSAGE = 2700
CHUNK = 900


def blocks_of_interest(lines):
    """The 6 lines after every `error`/`Error` line, in order."""
    blocks, current = [], []
    for line in lines:
        if line.startswith(("error", "Error")):
            if current:
                blocks.append(current)
            current = [line]
        elif current and len(current) < 6:
            current.append(line)
    if current:
        blocks.append(current)
    return ["\n".join(block) for block in blocks if block]


def main(argv):
    if len(argv) != 2:
        print("usage: report-build-error.py <log-file>", file=sys.stderr)
        return 64
    path = Path(argv[1])
    lines = path.read_text(errors="replace").splitlines() if path.exists() else []
    messages = blocks_of_interest(lines) or ["\n".join(lines[-60:])]
    for message in messages[-MAX_ANNOTATIONS:]:
        flat = message.replace("\r", "")
        starts = range(0, min(len(flat), MAX_MESSAGE), CHUNK)
        for offset in starts:
            chunk = flat[offset:offset + CHUNK].replace("\n", " | ")
            print(f"::error title=cargo::{chunk}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
