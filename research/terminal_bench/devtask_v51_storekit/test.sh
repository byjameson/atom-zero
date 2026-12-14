#!/bin/bash
set -u
mkdir -p /logs/verifier
cd /app
python -m pytest -q > /logs/verifier/pytest.log 2>&1
if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
