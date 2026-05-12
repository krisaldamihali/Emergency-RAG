#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is not installed. Install it with: sudo apt install python3 python3-venv python3-pip"
  exit 1
fi

rm -rf venv
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo
echo "WSL virtual environment is ready."
echo "Run: source venv/bin/activate && python run.py"
