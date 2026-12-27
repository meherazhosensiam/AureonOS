#!/usr/bin/env python3
"""Check local Markdown links and image targets in repository documentation."""
import glob
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FENCE_RE = re.compile(r"```.*?```", re.S)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")

errors = []
checked = 0

files = sorted(glob.glob(os.path.join(ROOT, "*.md")) + glob.glob(os.path.join(ROOT, "docs", "*.md")))
for path in files:
    rel = os.path.relpath(path, ROOT)
    text = open(path, encoding="utf-8").read()
    text = FENCE_RE.sub("", text)
    text = INLINE_CODE_RE.sub("", text)
    for match in LINK_RE.finditer(text):
        target = match.group(1).split("#", 1)[0].strip()
        if not target or "://" in target or target.startswith("mailto:"):
            continue
        checked += 1
        resolved = os.path.normpath(os.path.join(os.path.dirname(path), target))
        if not os.path.exists(resolved):
            errors.append(f"{rel}: broken local link: {target}")

if errors:
    print("\n".join("[FAIL] " + error for error in errors), file=sys.stderr)
    sys.exit(1)
print(f"[ OK ] {checked} local Markdown links across {len(files)} documentation files resolve")
