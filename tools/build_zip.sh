#!/bin/sh
# Build the claude.ai upload ZIP of the skill: dist/felpra-trading-intelligence-<version>.zip,
# dist/felpra-trading-intelligence.zip and dist/SHA256SUMS.
# The work and the checks are in build_zip.py (Python's zipfile, so the bytes are the same on every
# machine and no `zip` program is needed). This wrapper only finds Python and lists the result.
set -eu
cd "$(dirname "$0")/.."

PY="${PYTHON:-}"
if [ -z "$PY" ]; then
  for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1 &&
       "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1; then
      PY="$candidate"
      break
    fi
  done
fi
if [ -z "$PY" ]; then
  echo "build_zip.sh: Python 3.8 or later not found (set PYTHON=/path/to/python3)" >&2
  exit 1
fi

"$PY" tools/build_zip.py

if command -v unzip >/dev/null 2>&1; then
  echo
  echo "unzip -l dist/felpra-trading-intelligence.zip (every entry must start with felpra-trading-intelligence/):"
  unzip -l dist/felpra-trading-intelligence.zip
fi
if command -v sha256sum >/dev/null 2>&1; then
  (cd dist && sha256sum -c SHA256SUMS)
fi
