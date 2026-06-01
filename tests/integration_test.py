#!/usr/bin/env python3
"""Integration test: compare sca2d output between the MR branch and master."""

import argparse
import difflib
import io
import os
import subprocess
import sys
import tarfile
import tempfile
import venv
from pathlib import Path

import gitlab

IN_CI = bool(os.environ.get("CI", ""))

OPENFLEXURE_PROJECT = "openflexure/openflexure-microscope"
DEFAULT_BRANCH = os.environ.get("CI_DEFAULT_BRANCH", "master")
PROJECT_URL = (
    "git+"
    + os.environ.get(
        "CI_MERGE_REQUEST_PROJECT_URL",
        os.environ.get(
            "CI_PROJECT_URL",
            "https://gitlab.com/bath_open_instrumentation_group/sca2d",
        ),
    )
    + f"@{DEFAULT_BRANCH}"
)
PROJECT_ROOT = Path(__file__).parent.parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Integration test for sca2d",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--project_url",
        default=PROJECT_URL,
        help="URL of the sca2d project to test against (for pip install), "
        "can be a directory, package name, or git URL.",
    )
    return parser.parse_args()


def check_skip_label() -> bool:
    if not IN_CI:
        return False
    gl = gitlab.Gitlab(
        os.environ["CI_SERVER_URL"],
        job_token=os.environ["CI_JOB_TOKEN"],
    )
    project = gl.projects.get(os.environ["CI_MERGE_REQUEST_PROJECT_ID"])
    mr = project.mergerequests.get(os.environ["CI_MERGE_REQUEST_IID"])
    return "skip-integration" in mr.labels


def download_openscad(sha: str, dest: Path) -> None:
    gl = gitlab.Gitlab("https://gitlab.com")
    openflexure = gl.projects.get(OPENFLEXURE_PROJECT)

    print(f"=== Downloading openflexure-microscope ({sha}) openscad/ ===")
    archive = openflexure.repository_archive(sha=sha, format="tar.gz")
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tf:
        first_file = tf.next()
        if first_file is None:
            raise ValueError("Archive is empty")
        prefix = f"{first_file.name}/openscad/"
        for member in tf:
            if not member.name.startswith(prefix):
                continue
            member.name = member.name[len(prefix) :]
            if member.name:
                tf.extract(member, dest)


def make_sca2d_venv(venv_dir: Path, package: str) -> Path:
    """Create a venv, install `package` into it, return the sca2d executable."""
    venv.create(venv_dir, with_pip=True)
    pip = venv_dir / "bin" / "pip"
    subprocess.run([pip, "install", "--quiet", package], check=True)
    return venv_dir / "bin" / "sca2d"


def run_sca2d(executable: Path, target_dir: Path) -> str:
    result = subprocess.run(
        [executable, target_dir],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    return result.stdout


def main() -> None:
    args = parse_args()

    if check_skip_label():
        print("skip-integration label is set — skipping integration test.")
        sys.exit(0)

    pin_file = Path(__file__).parent / "openflexure_pin"
    sha = pin_file.read_text().strip()

    with tempfile.TemporaryDirectory() as work_dir_name:
        work_dir = Path(work_dir_name)
        repo_dir = work_dir / "repo"
        repo_dir.mkdir()
        download_openscad(sha, repo_dir)

        print("=== Installing sca2d (MR branch) ===")
        mr_sca2d = make_sca2d_venv(work_dir / "mr_venv", str(PROJECT_ROOT))

        print(f"=== Installing sca2d ({DEFAULT_BRANCH} branch) ===")
        master_sca2d = make_sca2d_venv(work_dir / "master_venv", args.project_url)

        print("=== Running sca2d (MR branch) ===")
        mr_out = run_sca2d(mr_sca2d, repo_dir)

        print(f"=== Running sca2d ({DEFAULT_BRANCH} branch) ===")
        master_out = run_sca2d(master_sca2d, repo_dir)

        print("=== Comparing outputs ===")
        if mr_out == master_out:
            print("Outputs match. Integration test passed.")
            return

        diff = list(
            difflib.unified_diff(
                master_out.splitlines(keepends=True),
                mr_out.splitlines(keepends=True),
                fromfile=DEFAULT_BRANCH,
                tofile="MR",
            )
        )
        sys.stdout.writelines(diff)
        print()
        print(f"ERROR: sca2d output changed between {DEFAULT_BRANCH} and this MR.")
        if IN_CI:
            print(
                "If this is intentional, add the 'skip-integration' label to the MR"
                " and retry the job."
            )
        sys.exit(1)


if __name__ == "__main__":
    main()
