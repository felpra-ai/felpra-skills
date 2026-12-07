#!/usr/bin/env python3
"""Build the claude.ai upload ZIP of the felpra-trading-intelligence skill.

Writes, under dist/:
  felpra-trading-intelligence-<version>.zip   pinned to this release
  felpra-trading-intelligence.zip             latest (same bytes)
  SHA256SUMS                                  both files, in `sha256sum -c` format

The build fails (exit 1) unless:
  1. evals/ is left out of the ZIP;
  2. every entry starts with felpra-trading-intelligence/, SKILL.md is in it, and the folder name
     equals the `name` in SKILL.md (claude.ai does not recognise a SKILL.md at the ZIP root);
  3. `version` in plugins/felpra/.claude-plugin/plugin.json equals `metadata.version` in SKILL.md.

The ZIP is reproducible: entries are sorted, timestamps and modes are fixed, entries are stored
uncompressed and text files are written with LF line endings, so the bytes depend only on the
committed files and not on the machine, its Git line-ending settings, its zlib build or the
checkout time.

Standard library only; Python 3.8 or later.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = "felpra-trading-intelligence"
PLUGIN_DIR = ROOT / "plugins" / "felpra"  # the folder submitted to the directory; tools/ stays outside it
SKILL_DIR = PLUGIN_DIR / "skills" / SKILL
PLUGIN_JSON = PLUGIN_DIR / ".claude-plugin" / "plugin.json"
DIST = ROOT / "dist"
EXCLUDED_TOP = {"evals"}  # folders directly under the skill that stay out of the ZIP
EXCLUDED_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini", "__pycache__"}
FIXED_TIME = (1980, 1, 1, 0, 0, 0)  # the earliest time a ZIP entry can hold


class BuildError(Exception):
    """A check failed; the message says which."""


def read_frontmatter(text: str) -> dict:
    """Return the flat keys of SKILL.md's front matter, nested ones as `parent.child`.

    Only the subset SKILL.md uses is read: `key: value` lines and one level of indented
    `child: value` lines under a `parent:` line.
    """
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise BuildError("SKILL.md does not start with a '---' front matter block")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise BuildError("SKILL.md front matter has no closing '---'")
    out: dict = {}
    parent = None
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.strip().partition(":")
        if not sep:
            continue
        key, value = key.strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if line[:1] in (" ", "\t"):
            if parent:
                out[f"{parent}.{key}"] = value
        else:
            parent = key if value == "" else None
            out[key] = value
    return out


def skill_entries() -> list:
    """(archive name, path or None for a folder) pairs, sorted, folders before their contents."""
    files = []
    for path in SKILL_DIR.rglob("*"):
        rel = path.relative_to(SKILL_DIR)
        if rel.parts[0] in EXCLUDED_TOP or any(part in EXCLUDED_NAMES for part in rel.parts):
            continue
        if path.is_symlink():
            raise BuildError(f"symbolic link in the skill folder: {rel.as_posix()}")
        if path.is_file():
            files.append(rel)
    folders = {pathlib.PurePosixPath()}
    for rel in files:
        folders.update(pathlib.PurePosixPath(p.as_posix()) for p in rel.parents)
    entries = [(f"{SKILL}/" + (f"{d.as_posix()}/" if str(d) != "." else ""), None) for d in folders]
    entries += [(f"{SKILL}/{rel.as_posix()}", SKILL_DIR / rel) for rel in files]
    return sorted(entries, key=lambda e: e[0])


def canonical_bytes(path: pathlib.Path) -> bytes:
    """The file's bytes with CRLF line endings turned into LF if it is UTF-8 text, else unchanged.

    Git for Windows checks text files out with CRLF by default (core.autocrlf), so a working copy
    can differ from the committed LF bytes. Writing LF keeps the ZIP the same on every checkout.
    """
    data = path.read_bytes()
    if b"\0" in data:
        return data
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    return data.replace(b"\r\n", b"\n")


def entry_info(name: str, is_folder: bool) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
    info.create_system = 3  # Unix, so the mode bits below read the same on every system
    info.compress_type = zipfile.ZIP_STORED
    if is_folder:
        info.external_attr = (0o40755 << 16) | 0x10  # drwxr-xr-x plus the MS-DOS folder flag
    else:
        info.external_attr = 0o100644 << 16  # -rw-r--r--
    return info


def build() -> int:
    plugin_version = json.loads(PLUGIN_JSON.read_text(encoding="utf-8")).get("version")
    skill_md = SKILL_DIR / "SKILL.md"
    if not skill_md.is_file():
        raise BuildError(f"missing {skill_md.relative_to(ROOT).as_posix()}")
    front = read_frontmatter(skill_md.read_text(encoding="utf-8"))
    skill_version = front.get("metadata.version")
    if not plugin_version:
        raise BuildError(f"{PLUGIN_JSON.relative_to(ROOT).as_posix()} has no version")
    if plugin_version != skill_version:
        raise BuildError(
            f"version mismatch: plugin.json {plugin_version!r} vs SKILL.md metadata.version "
            f"{skill_version!r} - raise both together"
        )
    if front.get("name") != SKILL:
        raise BuildError(f"folder name {SKILL!r} differs from SKILL.md name {front.get('name')!r}")

    DIST.mkdir(exist_ok=True)
    pinned = DIST / f"{SKILL}-{plugin_version}.zip"
    latest = DIST / f"{SKILL}.zip"
    entries = skill_entries()
    with zipfile.ZipFile(pinned, "w") as zf:
        for name, path in entries:
            zf.writestr(entry_info(name, path is None), b"" if path is None else canonical_bytes(path))

    with zipfile.ZipFile(pinned) as zf:
        names = zf.namelist()
        bad = zf.testzip()
    if bad:
        raise BuildError(f"corrupt entry in the ZIP: {bad}")
    outside = [n for n in names if not n.startswith(f"{SKILL}/")]
    if outside:
        raise BuildError(f"entries outside {SKILL}/: {outside}")
    if f"{SKILL}/SKILL.md" not in names:
        raise BuildError(f"{SKILL}/SKILL.md is not in the ZIP")
    leaked = [n for n in names if n.split("/")[1:2] and n.split("/")[1] in EXCLUDED_TOP]
    if leaked:
        raise BuildError(f"excluded folders reached the ZIP: {leaked}")

    data = pinned.read_bytes()
    latest.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    sums = "".join(f"{digest}  {p.name}\n" for p in sorted((pinned, latest), key=lambda p: p.name))
    (DIST / "SHA256SUMS").write_bytes(sums.encode("ascii"))

    files = [n for n in names if not n.endswith("/")]
    print(f"skill {SKILL} {plugin_version}: {len(files)} files, {len(names) - len(files)} folders, "
          f"{len(data)} bytes, evals/ left out")
    with zipfile.ZipFile(pinned) as zf:
        sizes = {info.filename: info.file_size for info in zf.infolist()}
    for name, _ in entries:
        print(f"  {sizes[name]:>7}  {name}")
    print(f"sha256 {digest}")
    for p in (pinned, latest, DIST / "SHA256SUMS"):
        print(f"wrote {p.relative_to(ROOT).as_posix()}")
    return 0


def main() -> int:
    try:
        return build()
    except BuildError as exc:
        print(f"build_zip: FAILED - {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
