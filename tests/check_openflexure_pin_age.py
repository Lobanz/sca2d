#!/usr/bin/env python3
"""Check that the pinned openflexure-microscope commit is not too old."""

import sys
from datetime import datetime, timezone
from pathlib import Path

import gitlab

MAX_AGE_DAYS = 365
OPENFLEXURE_PROJECT = "openflexure/openflexure-microscope"


def main() -> None:
    sha = (Path(__file__).parent / "openflexure_pin").read_text().strip()

    print("=== Checking age of pinned openflexure-microscope commit ===")
    print(f"Pinned SHA: {sha}")

    gl = gitlab.Gitlab("https://gitlab.com")
    project = gl.projects.get(OPENFLEXURE_PROJECT)
    commit = project.commits.get(sha)

    created_at = datetime.fromisoformat(commit.created_at)
    age_days = (datetime.now(timezone.utc) - created_at).days

    print(f"Commit date: {commit.committed_date}")
    print(f"Age: {age_days} days (limit: {MAX_AGE_DAYS})")

    if age_days > MAX_AGE_DAYS:
        print()
        print("WARNING: pinned openflexure-microscope commit is over a year old.")
        print("Consider updating tests/openflexure_pin to a more recent commit.")
        sys.exit(1)

    print("Pin is fresh enough.")


if __name__ == "__main__":
    main()
