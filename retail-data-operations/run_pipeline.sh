#!/usr/bin/env bash
# Run every step in order. Usage: ./run_pipeline.sh path/to/onlineretail2.rda
set -euo pipefail
cd "$(dirname "$0")"

if [ $# -ne 1 ]; then
  echo "Usage: $0 path/to/onlineretail2.rda" >&2
  exit 1
fi

PY=.venv/bin/python
$PY -I code/01_ingest.py "$1"
$PY code/02_quality_checks.py
$PY code/03_clean_and_reconcile.py
$PY code/04_load_and_report.py
$PY code/05_build_ops_pack.py
echo "Pipeline finished: see outputs/ and images/"
