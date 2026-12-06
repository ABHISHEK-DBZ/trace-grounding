#!/usr/bin/env bash
set -uo pipefail
mkdir -p /logs/verifier

# 1. Run existing baseline regression suite (any failure -> reward 0.0)
if [ -d /app/tests ]; then
  if ! pytest -q --tb=no /app/tests > /logs/verifier/regression.log 2>&1; then
    echo 0.0 > /logs/verifier/reward.txt
    exit 0
  fi
fi

# 2. Run feature tests and compute proportional reward (passed / total)
pytest -q --tb=short /tests/test_outputs.py > /logs/verifier/pytest.log 2>&1
python3 - << 'EOF'
import re, pathlib
log = pathlib.Path('/logs/verifier/pytest.log').read_text(encoding='utf-8', errors='replace')
def _cnt(pat):
    m = re.findall(pat, log)
    return int(m[-1]) if m else 0
passed = _cnt(r'(\d+)\s+passed')
failed = _cnt(r'(\d+)\s+failed')
errors = _cnt(r'(\d+)\s+errors?')
total = passed + failed + errors
reward = round(passed / total, 4) if total > 0 else 0.0
pathlib.Path('/logs/verifier/reward.txt').write_text(f'{reward}\n', encoding='utf-8')
EOF
