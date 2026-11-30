#!/usr/bin/env sh
# Supports: any AI coding tool or a plain terminal (POSIX sh). Needs Python 3.8 or later and git.
# Rebuild the "Exact rule text" in docs/rules.html. Usage: build-rules-page.sh [--check]
dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
for p in python3 python; do
  # Run it first: on Windows, "python3" can be a Microsoft Store stub.
  if "$p" -c 'import sys; sys.exit(sys.version_info < (3, 8))' >/dev/null 2>&1; then
    exec "$p" "$dir/build-rules-page.py" "$@"
  fi
done
echo "error: Python 3.8 or later was not found." >&2
exit 1
