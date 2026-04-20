#!/usr/bin/env bash
# Enforce constitution Quality Gates:
#   total coverage >= 85%
#   patch coverage (new/modified files vs COVERAGE_BASE) >= 90%
#
# Prereqs: `coverage.xml` produced by a prior pytest run.
# Env:
#   COVERAGE_BASE  base git ref for diff (default: origin/main)
set -euo pipefail

TOTAL_MIN=85
PATCH_MIN=90
BASE="${COVERAGE_BASE:-origin/main}"

if [[ ! -f coverage.xml ]]; then
    echo "coverage.xml missing — run 'uv run pytest' first" >&2
    exit 2
fi

TOTAL=$(uv run python -c "
import xml.etree.ElementTree as ET
root = ET.parse('coverage.xml').getroot()
print(f\"{float(root.attrib['line-rate']) * 100:.2f}\")
")

echo "TOTAL coverage: ${TOTAL}% (min ${TOTAL_MIN}%)"
awk -v v="$TOTAL" -v m="$TOTAL_MIN" 'BEGIN{ if (v+0 < m+0) exit 1 }'

echo "Running diff-cover against ${BASE}..."
uv run diff-cover coverage.xml --compare-branch="$BASE" --fail-under="$PATCH_MIN"
