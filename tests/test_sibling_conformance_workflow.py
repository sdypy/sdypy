"""Tests for `.github/workflows/sibling-conformance.yml` (`align-sibling-test-workflow`
change): one test per scenario of *The hub reports sibling conformance weekly*.

The workflow's report step is run offline with bash against a stub checker, so
the exit-code handling is exercised without a network or a sibling clone.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "sibling-conformance.yml"
TEXT = WORKFLOW.read_text(encoding="utf-8")

SIBLINGS = [
    "sdypy/sdypy-EMA", "sdypy/sdypy-FRF", "sdypy/sdypy-io",
    "sdypy/sdypy-model", "sdypy/sdypy-excitation", "sdypy/sdypy-view",
]

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")


def top_level(key):
    m = re.search(r"(?ms)^%s:\n(.*?)(?=^\S|\Z)" % re.escape(key), TEXT)
    return m.group(1)


def test_triggers_permissions_and_secrets():
    on = top_level("on")
    assert re.findall(r"(?m)^  (\w+):", on) == ["schedule", "workflow_dispatch"]
    assert len(re.findall(r"- cron:", on)) == 1
    assert re.search(r'- cron: "0 6 \* \* 1"', on)  # Monday 06:00 UTC
    assert top_level("permissions").strip() == "contents: read"
    assert "secrets" not in TEXT


def test_every_sibling_is_checked_out_on_its_default_branch_and_checked_by_the_hub_checker():
    matrix = top_level("jobs")
    assert re.findall(r"(?m)^          - (\S+)$", matrix) == SIBLINGS
    assert "fail-fast: false" in matrix
    sibling_checkout = re.search(
        r"(?ms)- name: Check out \$\{\{ matrix.repository \}\}\n(.*?)(?=^      - )", matrix).group(1)
    assert "repository: ${{ matrix.repository }}" in sibling_checkout
    assert "path: sibling" in sibling_checkout
    assert not re.search(r"(?m)^\s+ref:", TEXT)
    # The hub's own commit is checked out first, with no repository override.
    hub_checkout = re.search(r"(?ms)- name: Check out the hub\n(.*?)(?=^      - )", matrix).group(1)
    assert "repository:" not in hub_checkout
    assert "python tools/check_sibling_template.py --path sibling" in matrix
    assert re.findall(r"actions/(?:checkout|setup-python)@(v\d+)", TEXT) == ["v7"] * 3


def run_report_step(tmp_path, stub_exit):
    """Run the workflow's report step in a scratch tree with a stub checker."""
    script = re.search(r"(?ms)- name: Check the sibling.*?run: \|\n(.*)\Z", TEXT).group(1)
    script = "\n".join(line[10:] for line in script.splitlines())
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "check_sibling_template.py").write_text(
        "import sys\nprint('stub findings')\nsys.exit(%d)\n" % stub_exit, encoding="utf-8")
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "python").symlink_to(sys.executable)
    summary = tmp_path / "summary.md"
    env = {
        **os.environ,
        "PATH": "%s%s%s" % (tmp_path / "bin", os.pathsep, os.environ["PATH"]),
        "RUNNER_TEMP": str(tmp_path),
        "GITHUB_STEP_SUMMARY": str(summary),
        "REPOSITORY": "sdypy/sdypy-EMA",
    }
    # GitHub runs `run:` steps as `bash -e`; do the same.
    result = subprocess.run(["bash", "-e", "-c", script], cwd=tmp_path, env=env,
                            capture_output=True, text=True)
    return result, summary.read_text(encoding="utf-8")


def test_findings_are_reported_not_failed(tmp_path):
    result, summary = run_report_step(tmp_path, 1)
    assert result.returncode == 0
    assert "sdypy/sdypy-EMA" in summary and "has findings" in summary and "stub findings" in summary


def test_a_conforming_sibling_is_reported_as_conforming(tmp_path):
    result, summary = run_report_step(tmp_path, 0)
    assert result.returncode == 0
    assert "Verdict: conforms" in summary


def test_a_checker_that_cannot_give_a_verdict_fails_the_job(tmp_path):
    result, summary = run_report_step(tmp_path, 2)
    assert result.returncode == 2
    assert "could not be checked" in summary
