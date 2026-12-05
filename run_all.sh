#!/usr/bin/env bash
# One-command run: install (if needed) -> tests -> sample data + benchmark + charts + adversarial gates.
set -euo pipefail
cd "$(dirname "$0")"
START=$(date +%s)
if ! python -c "import yubi_mm" >/dev/null 2>&1; then
  python -m pip install -q -r requirements-dev.txt -e .
fi
echo "== 1/2 automated tests =="
python -m pytest -q
echo "== 2/2 simulation, benchmark, charts, adversarial gates =="
python -m yubi_mm all
END=$(date +%s)
echo "run_all.sh finished in $((END-START))s (budget 180s)"
