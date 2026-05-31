#!/usr/bin/env bash
set -euo pipefail

OPENFLEXURE_PROJECT="openflexure%2Fopenflexure-microscope"
OPENFLEXURE_SHA=$(cat "$(dirname "$0")/openflexure_pin")
MAX_AGE_DAYS=365

echo "=== Checking age of pinned openflexure-microscope commit ==="
echo "Pinned SHA: $OPENFLEXURE_SHA"

COMMIT_DATE=$(curl -sL "https://gitlab.com/api/v4/projects/$OPENFLEXURE_PROJECT/repository/commits/$OPENFLEXURE_SHA" \
    | python3 -c "import sys, json; print(json.load(sys.stdin)['committed_date'])")

echo "Commit date: $COMMIT_DATE"

AGE_DAYS=$(python3 -c "
from datetime import datetime, timezone
committed = datetime.fromisoformat('$COMMIT_DATE')
now = datetime.now(timezone.utc)
print((now - committed).days)
")

echo "Age: $AGE_DAYS days (limit: $MAX_AGE_DAYS)"

if [ "$AGE_DAYS" -gt "$MAX_AGE_DAYS" ]; then
    echo ""
    echo "WARNING: pinned openflexure-microscope commit is over a year old."
    echo "Consider updating tests/openflexure_pin to a more recent commit."
    exit 1
fi

echo "Pin is fresh enough."
