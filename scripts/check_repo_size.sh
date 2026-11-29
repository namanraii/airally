#!/bin/sh
set -eu
# Fail when source, excluding dependencies and git, exceeds 5 MB.
bytes=$(find . -type f \
  -not -path './.git/*' \
  -not -path '*/node_modules/*' \
  -not -path '*/.venv/*' \
  -not -path '*/dist/*' \
  -not -path '*/.pytest_cache/*' \
  -not -path '*/coverage/*' \
  -not -path '*/.mypy_cache/*' \
  -not -path '*/.ruff_cache/*' \
  -exec wc -c {} + | tail -1 | awk '{print $1}')
kb=$((bytes / 1024))
if [ "$kb" -gt 5120 ]; then
  echo "Source tree is ${kb} KB, over 5 MB" >&2
  exit 1
fi
echo "Source tree ${kb} KB"
