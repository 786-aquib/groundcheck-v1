#!/bin/sh
# Build an isolated Vercel directory using the CLI's source and examples.
set -eu
cd "$(dirname "$0")/.."
mkdir -p .deployment/public .deployment/api .deployment/groundcheck
cp web/vercel.json web/requirements.txt web/.vercelignore .python-version .deployment/
cp web/public/index.html examples/cases.json .deployment/public/
cp web/api/check.py .deployment/api/
cp groundcheck/*.py .deployment/groundcheck/
