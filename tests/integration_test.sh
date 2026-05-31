#!/usr/bin/env bash
set -euo pipefail

OPENFLEXURE_PROJECT="openflexure%2Fopenflexure-microscope"
OPENFLEXURE_SHA=$(cat "$(dirname "$0")/openflexure_pin")
OPENFLEXURE_ARCHIVE="https://gitlab.com/openflexure/openflexure-microscope/-/archive/$OPENFLEXURE_SHA/openflexure-microscope-$OPENFLEXURE_SHA.tar.gz"

WORK_DIR=$(mktemp -d)
trap 'rm -rf "$WORK_DIR"' EXIT

echo "=== Downloading openflexure-microscope ($OPENFLEXURE_SHA) openscad/ ==="
mkdir -p "$WORK_DIR/repo"
curl -sL "$OPENFLEXURE_ARCHIVE" \
    | tar -xz --strip-components=2 -C "$WORK_DIR/repo" "openflexure-microscope-$OPENFLEXURE_SHA/openscad"

echo "=== Running sca2d (MR branch) ==="
sca2d "$WORK_DIR/repo" > "$WORK_DIR/mr.out" || true

echo "=== Installing sca2d ($CI_DEFAULT_BRANCH branch) ==="
pip install --quiet "git+$CI_PROJECT_URL@$CI_DEFAULT_BRANCH"

echo "=== Running sca2d ($CI_DEFAULT_BRANCH branch) ==="
sca2d "$WORK_DIR/repo" > "$WORK_DIR/master.out" || true

echo "=== Comparing outputs ==="
if diff "$WORK_DIR/master.out" "$WORK_DIR/mr.out"; then
    echo "Outputs match. Integration test passed."
else
    echo ""
    echo "ERROR: sca2d output changed between $CI_DEFAULT_BRANCH and this MR."
    echo "If this is intentional, add the 'skip-integration' label to the MR."
    exit 1
fi
