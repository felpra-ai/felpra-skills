#!/usr/bin/env python3
"""Copy a built release into a checkout of the felpra.ai site (github.com/felpra-ai/site).

    sh tools/build_zip.sh
    python3 tools/stage_site.py /path/to/site [--date YYYY-MM-DD]

Writes into <site>/skill/:
  felpra-trading-intelligence.zip             latest
  felpra-trading-intelligence-<version>.zip   this version (pinned ZIPs of earlier versions stay)
  SHA256SUMS                                  every ZIP in that folder, in `sha256sum -c` format
  skill-md-source.txt                         SKILL.md as the ZIP holds it, served unchanged at /skill/SKILL.md

and rewrites the release values on <site>/skill/index.html: the elements marked data-skill="version",
"updated", "sha256" and "tag", and the data-skill="pinned" link. Nothing else changes; review the
site's diff, then commit and push it.

Why skill-md-source.txt: GitHub Pages runs Jekyll, which turns *.md files into HTML. A .txt file with
a front matter block (permalink /skill/SKILL.md, layout null) is written out at that path with its
body unchanged, so the address serves the raw skill text.

Standard library only; Python 3.8 or later.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import pathlib
import re
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = "felpra-trading-intelligence"
PLUGIN_DIR = ROOT / "plugins" / "felpra"
SKILL_MD = PLUGIN_DIR / "skills" / SKILL / "SKILL.md"
DIST = ROOT / "dist"
FRONT = ("---\n"
         "# Jekyll writes the body below unchanged at /skill/SKILL.md (a .md file would become HTML).\n"
         "# The body is a byte copy of plugins/felpra/skills/felpra-trading-intelligence/SKILL.md from\n"
         "# github.com/felpra-ai/felpra-skills; tools/stage_site.py writes this file.\n"
         "permalink: /skill/SKILL.md\n"
         "layout: null\n"
         "---\n")


def fail(message: str) -> None:
    print(f"stage_site: FAILED - {message}", file=sys.stderr)
    sys.exit(1)


def replace_marked(html: str, marker: str, value: str) -> tuple:
    pattern = re.compile(r'(<(\w+)\b[^>]*\bdata-skill="' + marker + r'"[^>]*>)[^<]*(</\2>)')
    return pattern.subn(lambda m: m.group(1) + value + m.group(3), html)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("site", type=pathlib.Path, help="checkout of github.com/felpra-ai/site")
    parser.add_argument("--date", default=_dt.date.today().isoformat(), help="release date shown on the page")
    args = parser.parse_args()

    version = json.loads((PLUGIN_DIR / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    pinned_name = f"{SKILL}-{version}.zip"
    pinned, latest = DIST / pinned_name, DIST / f"{SKILL}.zip"
    if not pinned.is_file() or not latest.is_file():
        fail(f"dist/{pinned_name} or dist/{SKILL}.zip missing - run sh tools/build_zip.sh first")
    data = pinned.read_bytes()
    if latest.read_bytes() != data:
        fail("dist ZIPs differ - run sh tools/build_zip.sh again")
    digest = hashlib.sha256(data).hexdigest()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.date):
        fail("--date must be YYYY-MM-DD")

    folder = args.site / "skill"
    page = folder / "index.html"
    if not page.is_file():
        fail(f"{page} not found - is {args.site} the felpra.ai site checkout?")
    with zipfile.ZipFile(pinned) as zf:
        skill_text = zf.read(f"{SKILL}/SKILL.md")  # the same bytes the ZIP gives users
    if SKILL_MD.read_bytes().replace(b"\r\n", b"\n") != skill_text:
        fail("SKILL.md changed since the ZIP was built - run sh tools/build_zip.sh again")
    if b"{{" in skill_text or b"{%" in skill_text:
        fail("SKILL.md contains Liquid markers ({{ or {%), which Jekyll would execute")

    (folder / pinned_name).write_bytes(data)
    (folder / f"{SKILL}.zip").write_bytes(data)
    zips = sorted(p for p in folder.glob(f"{SKILL}*.zip"))
    sums = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in zips)
    (folder / "SHA256SUMS").write_bytes(sums.encode("ascii"))
    (folder / "skill-md-source.txt").write_bytes(FRONT.encode("utf-8") + skill_text)

    raw = page.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    html = raw.replace("\r\n", "\n")
    counts = {}
    for marker, value in (("version", version), ("updated", args.date), ("sha256", digest),
                          ("tag", f"felpra--v{version}")):
        html, counts[marker] = replace_marked(html, marker, value)
    pinned_url = f"https://felpra.ai/skill/{pinned_name}"
    html, counts["pinned"] = re.subn(
        r'(<a\b[^>]*\bdata-skill="pinned"[^>]*\bhref=")[^"]*("[^>]*>)[^<]*(</a>)',
        lambda m: m.group(1) + pinned_url + m.group(2) + pinned_name + m.group(3), html)
    missing = [k for k, n in counts.items() if n == 0]
    if missing:
        fail(f"skill/index.html has no data-skill element for: {', '.join(missing)}")
    page.write_bytes((html.replace("\n", "\r\n") if crlf else html).encode("utf-8"))

    print(f"staged {SKILL} {version} into {folder}")
    print(f"  sha256 {digest}")
    for p in zips:
        print(f"  {p.name}")
    print("  SHA256SUMS, skill-md-source.txt (-> /skill/SKILL.md)")
    print("  index.html values: " + ", ".join(f"{k} x{n}" for k, n in counts.items()))
    print("review the site diff, then commit and push the site")
    return 0


if __name__ == "__main__":
    sys.exit(main())
