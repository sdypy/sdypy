"""Conformance tests for the sibling-package-template on-ramp and
supported-Python-set checks (`add-sibling-onramp` change).

Two layers, as for the other repo-layer checkers: `tools/check_sibling_template.py`
is the conformance authority; this module invokes its functions directly
against synthetic fixtures written to `tmp_path`, one test per new or changed
spec-delta scenario, named after the scenario it exercises. Each fixture
contains only the files the function under test reads - not a full sibling
clone - matching how `tests/test_nomenclature.py` and `tests/test_sep_governance.py`
test their own checkers.

Nothing here touches an installed distribution or a network resource, so no
test carries the `pypi_artifacts` marker - these run on every CI push.
"""
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

# Single source of truth for the rules lives in the checker.
sys.path.insert(0, str(REPO_ROOT / "tools"))
from check_sibling_template import (  # noqa: E402
    AGENTS_LINKS_END,
    AGENTS_LINKS_START,
    BLOCK_END,
    BLOCK_START,
    PYTHON_FLOOR,
    SHARED_RULES_END,
    SHARED_RULES_START,
    SUPPORTED_PYTHON,
    check_agents_md,
    check_claude_md,
    check_openspec_config,
    check_pyproject,
    check_readthedocs_python,
    check_test_workflow,
    extract_marker_block,
    main,
)

HUB_AGENTS_BLOCK = (
    "%s\n"
    "- [AGENTS.md](https://github.com/sdypy/sdypy/blob/main/AGENTS.md)\n"
    "- [REQUIREMENTS.md](https://github.com/sdypy/sdypy/blob/main/REQUIREMENTS.md)\n"
    "%s" % (AGENTS_LINKS_START, AGENTS_LINKS_END)
)

# The real marker carries a trailing note ("... - edit them there"); reproduced
# here so the substring-match behaviour of extract_marker_block is exercised.
HUB_RULES_BLOCK = (
    "  %s (openspec/config.yaml) - edit them there\n"
    "  proposal:\n"
    "    - State whether the change is trivial.\n"
    "  %s" % (SHARED_RULES_START, SHARED_RULES_END)
)


def write(root, rel_path, text):
    """Write `text` to `root / rel_path`, creating parent directories."""
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# --------------------------------------------------------------------------
# extract_marker_block: the shared helper (task 2.1)
# --------------------------------------------------------------------------

def test_extract_marker_block_returns_none_when_a_marker_is_missing():
    assert extract_marker_block("no markers here", "<!-- >>> x -->", "<!-- <<< x -->") is None


def test_extract_marker_block_normalises_line_endings():
    text = "before\r\n<!-- >>> x -->\r\ncontent\r\n<!-- <<< x -->\r\nafter\r\n"
    block = extract_marker_block(text, "<!-- >>> x -->", "<!-- <<< x -->")
    assert block == "<!-- >>> x -->\ncontent\n<!-- <<< x -->"


def test_extract_marker_block_matches_a_marker_that_carries_trailing_text():
    block = extract_marker_block(HUB_RULES_BLOCK, SHARED_RULES_START, SHARED_RULES_END)
    assert block == HUB_RULES_BLOCK


# --------------------------------------------------------------------------
# AGENTS.md carries the hub's link block
# --------------------------------------------------------------------------

def test_agents_md_carries_the_hub_link_block(tmp_path):
    write(tmp_path, "AGENTS.md", "Router text.\n\n%s\n\nMore text.\n" % HUB_AGENTS_BLOCK)
    violations = []
    check_agents_md(tmp_path, HUB_AGENTS_BLOCK, violations)
    assert violations == []


def test_missing_agents_md_is_reported(tmp_path):
    violations = []
    check_agents_md(tmp_path, HUB_AGENTS_BLOCK, violations)
    assert violations == ["on-ramp: AGENTS.md missing"]


def test_agents_md_with_no_link_block_is_reported(tmp_path):
    write(tmp_path, "AGENTS.md", "No markers at all.\n")
    violations = []
    check_agents_md(tmp_path, HUB_AGENTS_BLOCK, violations)
    assert violations == ["on-ramp: AGENTS.md has no hub link block"]


def test_agents_md_with_an_edited_link_block_is_reported(tmp_path):
    edited = HUB_AGENTS_BLOCK.replace("AGENTS.md]", "agents.md]")
    write(tmp_path, "AGENTS.md", edited)
    violations = []
    check_agents_md(tmp_path, HUB_AGENTS_BLOCK, violations)
    assert violations == ["on-ramp: AGENTS.md link block does not match the hub's"]


def test_a_broken_hub_link_block_is_reported_not_silently_passed(tmp_path):
    """A hub-side regression (the hub's own AGENTS.md lost its marker block)
    must not read as every sibling conforming - it is reported even when the
    sibling's own AGENTS.md carries a perfectly good-looking block
    (review round 1, finding 3)."""
    write(tmp_path, "AGENTS.md", "Router text.\n\n%s\n\nMore text.\n" % HUB_AGENTS_BLOCK)
    violations = []
    check_agents_md(tmp_path, None, violations)
    assert len(violations) == 1
    assert "hub AGENTS.md link block not found" in violations[0]


# --------------------------------------------------------------------------
# Claude Code reads AGENTS.md
# --------------------------------------------------------------------------

def test_claude_md_is_the_one_line_pointer(tmp_path):
    write(tmp_path, "CLAUDE.md", "@AGENTS.md\n")
    violations = []
    check_claude_md(tmp_path, violations)
    assert violations == []


def test_claude_md_without_a_trailing_newline_is_accepted(tmp_path):
    write(tmp_path, "CLAUDE.md", "@AGENTS.md")
    violations = []
    check_claude_md(tmp_path, violations)
    assert violations == []


def test_missing_claude_md_is_reported(tmp_path):
    violations = []
    check_claude_md(tmp_path, violations)
    assert len(violations) == 1
    assert "CLAUDE.md" in violations[0]


def test_extended_claude_md_is_reported(tmp_path):
    write(tmp_path, "CLAUDE.md", "@AGENTS.md\nSee also README.rst.\n")
    violations = []
    check_claude_md(tmp_path, violations)
    assert len(violations) == 1
    assert "CLAUDE.md" in violations[0]


# --------------------------------------------------------------------------
# OpenSpec configuration carries the hub's shared rules
# --------------------------------------------------------------------------

def test_a_sibling_carries_the_shared_rules_unchanged(tmp_path):
    write(tmp_path, "openspec/config.yaml", "context: |\n  own context\n\nrules:\n%s\n" % HUB_RULES_BLOCK)
    violations = []
    check_openspec_config(tmp_path, "EMA", HUB_RULES_BLOCK, violations)
    assert violations == []


def test_a_drifted_rules_block_is_reported(tmp_path):
    drifted = HUB_RULES_BLOCK.replace("State whether the change is trivial.", "Say something else.")
    write(tmp_path, "openspec/config.yaml", "rules:\n%s\n" % drifted)
    violations = []
    check_openspec_config(tmp_path, "EMA", HUB_RULES_BLOCK, violations)
    assert violations == ["on-ramp: openspec/config.yaml shared rules do not match the hub's"]


def test_a_config_with_no_marker_block_is_reported(tmp_path):
    write(tmp_path, "openspec/config.yaml", "rules:\n  proposal: []\n")
    violations = []
    check_openspec_config(tmp_path, "EMA", HUB_RULES_BLOCK, violations)
    assert violations == ["on-ramp: openspec/config.yaml has no shared rules block"]


def test_a_missing_configuration_is_reported_for_a_sibling(tmp_path):
    violations = []
    check_openspec_config(tmp_path, "EMA", HUB_RULES_BLOCK, violations)
    assert violations == ["on-ramp: openspec/config.yaml missing"]


def test_frf_is_not_exempt_from_openspec_configuration(tmp_path):
    """sdypy-FRF holds its own code and is no longer a shim."""
    violations = []
    check_openspec_config(tmp_path, "FRF", HUB_RULES_BLOCK, violations)
    assert violations == ["on-ramp: openspec/config.yaml missing"]


def test_excitation_is_not_exempt_from_openspec_configuration(tmp_path):
    """sdypy-excitation holds its own code and is no longer a shim."""
    violations = []
    check_openspec_config(tmp_path, "excitation", HUB_RULES_BLOCK, violations)
    assert violations == ["on-ramp: openspec/config.yaml missing"]


def test_a_broken_hub_rules_block_is_reported_not_silently_passed(tmp_path):
    """Same masking risk as AGENTS.md: a hub-side regression in
    openspec/config.yaml must not read as every sibling conforming
    (review round 1, finding 3)."""
    write(tmp_path, "openspec/config.yaml", "context: |\n  own context\n\nrules:\n%s\n" % HUB_RULES_BLOCK)
    violations = []
    check_openspec_config(tmp_path, "EMA", None, violations)
    assert len(violations) == 1
    assert "hub openspec/config.yaml shared rules block not found" in violations[0]


# --------------------------------------------------------------------------
# The sibling test workflow template has the required shape
# --------------------------------------------------------------------------

TEMPLATE = REPO_ROOT / "tools" / "templates" / "python-package.yml"
TEMPLATE_TEXT = TEMPLATE.read_text(encoding="utf-8")
QT_BLOCK = """\
      - name: Install system libraries for headless Qt
        run: |
          sudo apt-get update
          sudo apt-get install -y --no-install-recommends libegl1 libxkbcommon0
      - name: Run Qt without a display
        run: echo "QT_QPA_PLATFORM=offscreen" >> "$GITHUB_ENV"
"""


def top_level(text, key):
    """The indented body of the top-level mapping `key:` (comments kept)."""
    m = re.search(r"(?ms)^%s:\n(.*?)(?=^\S)" % re.escape(key), text)
    return m.group(1) if m else None


def step_lines(text):
    """The job's step lines: everything from `steps:` to the end of the file."""
    return text.split("    steps:\n", 1)[1].splitlines()


def test_template_triggers_and_permissions():
    on = top_level(TEMPLATE_TEXT, "on")
    keys = re.findall(r"(?m)^  (\w+):", on)
    assert keys == ["push", "pull_request", "workflow_dispatch", "workflow_call"]
    # workflow_call takes no inputs and no secrets: nothing nested under it.
    assert re.search(r"(?m)^  workflow_call:\s*$", on)
    assert not re.search(r"(?m)^    \S", on)
    assert top_level(TEMPLATE_TEXT, "permissions").strip() == "contents: read"
    assert "secrets" not in TEMPLATE_TEXT
    assert "runs-on: ubuntu-latest" in TEMPLATE_TEXT


def test_the_templates_matrix_is_the_supported_set():
    matrix = re.search(r"python-version:\s*\[([^\]]*)\]", TEMPLATE_TEXT).group(1)
    assert set(re.findall(r"3\.\d+", matrix)) == SUPPORTED_PYTHON
    assert re.search(r"(?m)^      fail-fast: false$", TEMPLATE_TEXT)


def test_the_template_uses_the_current_action_majors():
    for action in ("actions/checkout", "actions/setup-python"):
        assert re.findall(re.escape(action) + r"@(v\d+)", TEMPLATE_TEXT) == ["v7"]


def test_the_template_steps_run_in_order_around_an_empty_block():
    steps = step_lines(TEMPLATE_TEXT)
    markers = [i for i, line in enumerate(steps) if line.strip() in (BLOCK_START, BLOCK_END)]
    assert [steps[i].strip() for i in markers] == [BLOCK_START, BLOCK_END]
    assert markers[1] == markers[0] + 1  # nothing between the markers
    before, after = "\n".join(steps[:markers[0]]), "\n".join(steps[markers[1] + 1:])
    assert before.index("actions/checkout@v7") < before.index("actions/setup-python@v7")
    order = [
        'python -m pip install ".[test]" flake8 build',
        "flake8 . --count --select=E9,F63,F7,F82",
        "flake8 . --count --exit-zero",
        "run: pytest",
        "python -m build",
    ]
    positions = [after.index(needle) for needle in order]
    assert positions == sorted(positions)


def test_the_templates_block_markers_sit_at_step_level():
    steps = step_lines(TEMPLATE_TEXT)
    step_indent = re.match(r" *", next(line for line in steps if line.lstrip().startswith("- "))).end()
    for marker in (BLOCK_START, BLOCK_END):
        line = next(line for line in steps if line.strip() == marker)
        assert re.match(r" *", line).end() == step_indent


# --------------------------------------------------------------------------
# Canonical test workflow: the template, apart from the package-specific block
# --------------------------------------------------------------------------

def with_block(content):
    """The template with `content` (whole lines) between the marker lines."""
    return TEMPLATE_TEXT.replace(BLOCK_START + "\n", BLOCK_START + "\n" + content)


def check_copy(tmp_path, text, template_text=None, newline=None):
    """Write `text` as a sibling's python-package.yml and check it."""
    workflows_dir = tmp_path / ".github" / "workflows"
    workflows_dir.mkdir(parents=True, exist_ok=True)
    with open(workflows_dir / "python-package.yml", "w", encoding="utf-8", newline=newline) as f:
        f.write(text)
    violations = []
    check_test_workflow(workflows_dir, violations, template_text=template_text)
    return violations


def test_a_verbatim_copy_conforms(tmp_path):
    assert check_copy(tmp_path, TEMPLATE_TEXT) == []


def test_a_copy_with_crlf_line_endings_conforms(tmp_path):
    assert check_copy(tmp_path, TEMPLATE_TEXT.replace("\n", "\r\n"), newline="") == []


def test_steps_inside_the_block_conform(tmp_path):
    assert check_copy(tmp_path, with_block(QT_BLOCK)) == []


@pytest.mark.parametrize("drift", [
    ('python -m pip install ".[test]" flake8 build', 'python -m pip install ".[dev]" flake8 build'),
    ('["3.13", "3.14", "3.15"]', '["3.13", "3.14"]'),
    ("  workflow_call:\n", ""),
], ids=["install-line", "matrix", "workflow_call-removed"])
def test_drift_outside_the_block_is_reported(tmp_path, drift):
    old, new = drift
    assert old in TEMPLATE_TEXT
    violations = check_copy(tmp_path, with_block(QT_BLOCK).replace(old, new))
    assert len(violations) == 1
    assert "differs from the hub's template outside the package-specific block" in violations[0]


def test_the_finding_shows_the_template_line_and_the_siblings_line(tmp_path):
    old = 'python -m pip install ".[test]" flake8 build'
    violations = check_copy(tmp_path, TEMPLATE_TEXT.replace(old, "pip install pytest"))
    assert re.search(r"- template: +" + re.escape(old), violations[0])
    assert re.search(r"\+ sibling : +pip install pytest", violations[0])
    assert re.search(r"first at line \d+:", violations[0])


def test_the_line_number_counts_the_siblings_own_lines(tmp_path):
    drifted = with_block(QT_BLOCK).replace("name: Python package", "name: Tests", 1)
    violations = check_copy(tmp_path, drifted)
    assert "first at line 1:" in violations[0]
    drifted = with_block(QT_BLOCK).replace("run: pytest", "run: pytest -x")
    number = int(re.search(r"first at line (\d+)", check_copy(tmp_path, drifted)[0]).group(1))
    assert drifted.splitlines()[number - 1].strip() == "run: pytest -x"


def test_a_truncated_copy_is_reported(tmp_path):
    violations = check_copy(tmp_path, TEMPLATE_TEXT.rstrip("\n").rsplit("      - name: Validate", 1)[0])
    assert len(violations) == 1 and "differs from the hub's template" in violations[0]


@pytest.mark.parametrize("break_markers", [
    lambda t: t.replace(BLOCK_START + "\n", "").replace(BLOCK_END + "\n", ""),
    lambda t: t.replace(BLOCK_START, "@@").replace(BLOCK_END, BLOCK_START).replace("@@", BLOCK_END),
    lambda t: t.replace(BLOCK_END + "\n", BLOCK_END + "\n      " + BLOCK_START + "\n      " + BLOCK_END + "\n"),
    lambda t: t.replace(BLOCK_END + "\n", ""),
], ids=["no-block", "reversed-markers", "two-blocks", "no-end-marker"])
def test_a_copy_without_exactly_one_block_is_reported(tmp_path, break_markers):
    broken = break_markers(TEMPLATE_TEXT)
    assert broken != TEMPLATE_TEXT
    violations = check_copy(tmp_path, broken)
    assert len(violations) == 1
    assert "needs exactly one package-specific block" in violations[0]


def test_an_old_action_inside_the_block_is_reported(tmp_path):
    old_action = "      - uses: actions/checkout@v4\n"
    violations = check_copy(tmp_path, with_block(old_action))
    assert violations == ["workflows/python-package.yml: actions/checkout@v4 is below the required @v7"]


def test_an_unreadable_template_is_reported_not_silently_passed(tmp_path, monkeypatch):
    import check_sibling_template
    monkeypatch.setattr(check_sibling_template, "HUB_ROOT", tmp_path / "no-hub")
    violations = check_copy(tmp_path, TEMPLATE_TEXT)
    assert len(violations) == 1 and "unchecked" in violations[0]


def test_another_workflow_file_is_not_reported(tmp_path):
    workflows_dir = tmp_path / ".github" / "workflows"
    workflows_dir.mkdir(parents=True)
    (workflows_dir / "python-package.yml").write_text(TEMPLATE_TEXT, encoding="utf-8")
    (workflows_dir / "docs.yml").write_text("name: Docs\non: push\n", encoding="utf-8")
    violations = []
    check_test_workflow(workflows_dir, violations)
    assert violations == []


def test_a_stale_pytest_workflow_is_reported(tmp_path):
    workflows_dir = tmp_path / ".github" / "workflows"
    workflows_dir.mkdir(parents=True)
    (workflows_dir / "python-package.yml").write_text(TEMPLATE_TEXT, encoding="utf-8")
    (workflows_dir / "pytest.yaml").write_text("name: Tests\n", encoding="utf-8")
    violations = []
    check_test_workflow(workflows_dir, violations)
    assert violations == ["workflows: stale test workflow present: pytest.yaml"]


def test_a_missing_test_workflow_is_reported(tmp_path):
    violations = []
    check_test_workflow(tmp_path, violations)
    assert violations == ["workflows: python-package.yml missing"]


def test_a_conforming_copy_can_be_called_by_the_release_workflow(tmp_path):
    assert check_copy(tmp_path, with_block(QT_BLOCK)) == []
    assert re.search(r"(?m)^  workflow_call:", top_level(with_block(QT_BLOCK), "on"))


# --------------------------------------------------------------------------
# Metadata consistency with the supported Python set
# --------------------------------------------------------------------------

CONFORMING_PYPROJECT = """\
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "sdypy-EMA"
version = "1.0.0"
requires-python = "%(floor)s"
%(license)s
readme = {file = "README.rst"}
classifiers = [
%(classifiers)s
%(license_classifiers)s
    "Development Status :: 4 - Beta",
]

[project.urls]
Homepage = "https://github.com/ladisk/sdypy-EMA"
Source = "https://github.com/ladisk/sdypy-EMA"

[project.optional-dependencies]
docs = ["sphinx"]
test = ["pytest"]
dev = ["sdypy-EMA[docs]", "sdypy-EMA[test]"]

[tool.hatch.build.targets.wheel]
packages = ["sdypy"]

[tool.hatch.build.targets.sdist]
include = ["sdypy"]
"""


MIT_CLASSIFIER = "License :: OSI Approved :: MIT License"


def write_pyproject(tmp_path, floor=None, classifiers=None,
                    license='license = {text = "MIT"}', license_classifiers=(MIT_CLASSIFIER,)):
    """Write a conforming pyproject.toml, varying floor, classifiers and license."""
    (tmp_path / "README.rst").write_text("readme\n", encoding="utf-8")
    versions = classifiers if classifiers is not None else sorted(SUPPORTED_PYTHON)
    classifiers_block = "\n".join(
        '    "Programming Language :: Python :: %s",' % v for v in versions
    )
    text = CONFORMING_PYPROJECT % {
        "floor": floor or (">=%s" % PYTHON_FLOOR),
        "classifiers": classifiers_block,
        "license": license,
        "license_classifiers": "\n".join('    "%s",' % c for c in license_classifiers),
    }
    write(tmp_path, "pyproject.toml", text)


def test_requires_python_floor_is_the_oldest_supported_version(tmp_path):
    write_pyproject(tmp_path)
    violations = []
    check_pyproject(tmp_path, "EMA", violations)
    assert violations == []


def test_wrong_requires_python_floor_is_reported(tmp_path):
    write_pyproject(tmp_path, floor=">=3.10")
    violations = []
    check_pyproject(tmp_path, "EMA", violations)
    assert any("requires-python" in v for v in violations)


def test_classifiers_not_matching_the_supported_set_are_reported(tmp_path):
    write_pyproject(tmp_path, classifiers=["3.10", "3.11", "3.12"])
    violations = []
    check_pyproject(tmp_path, "EMA", violations)
    assert any("do not match the supported set" in v for v in violations)


def pyproject_violations(tmp_path, **kwargs):
    write_pyproject(tmp_path, **kwargs)
    violations = []
    check_pyproject(tmp_path, "EMA", violations)
    return violations


APACHE_CLASSIFIER = "License :: OSI Approved :: Apache Software License"
MISSING_MIT_CLASSIFIER = "pyproject: missing '%s' classifier" % MIT_CLASSIFIER


def test_a_spdx_expression_without_a_classifier_passes(tmp_path):
    assert pyproject_violations(tmp_path, license='license = "MIT"', license_classifiers=()) == []


def test_a_spdx_expression_with_the_mit_classifier_passes(tmp_path):
    assert pyproject_violations(tmp_path, license='license = "MIT"') == []


def test_a_spdx_expression_with_another_license_classifier_is_reported(tmp_path):
    violations = pyproject_violations(
        tmp_path, license='license = "MIT"', license_classifiers=(MIT_CLASSIFIER, APACHE_CLASSIFIER))
    assert any(repr(APACHE_CLASSIFIER) in v and "contradicts the MIT license" in v for v in violations)


def test_the_legacy_table_with_the_mit_classifier_passes(tmp_path):
    assert pyproject_violations(tmp_path) == []


def test_the_legacy_table_without_the_mit_classifier_is_reported(tmp_path):
    violations = pyproject_violations(tmp_path, license_classifiers=())
    assert MISSING_MIT_CLASSIFIER in violations


def test_the_legacy_table_with_another_license_classifier_is_reported(tmp_path):
    violations = pyproject_violations(
        tmp_path, license_classifiers=(MIT_CLASSIFIER, APACHE_CLASSIFIER))
    assert any(repr(APACHE_CLASSIFIER) in v and "contradicts the MIT license" in v for v in violations)


@pytest.mark.parametrize("license_line", [
    'license = "GPL-3.0-only"',
    'license = "MIT OR Apache-2.0"',
    'license = "mit"',
    'license = {text = "Apache-2.0"}',
    'license = {file = "LICENSE"}',
    "",
])
@pytest.mark.parametrize("classifiers", [(), (MIT_CLASSIFIER,)])
def test_a_license_other_than_mit_is_reported(tmp_path, license_line, classifiers):
    violations = pyproject_violations(
        tmp_path, license=license_line, license_classifiers=classifiers)
    assert any(v.startswith("pyproject: license is ") and "expected 'MIT'" in v for v in violations)


@pytest.mark.parametrize("expression", ["MIT OR Apache-2.0", "mit"])
def test_a_license_other_than_mit_gets_no_contradiction_message(tmp_path, expression):
    violations = pyproject_violations(
        tmp_path, license='license = "%s"' % expression, license_classifiers=(APACHE_CLASSIFIER,))
    assert any("expected 'MIT'" in v for v in violations)
    assert not any("contradicts" in v for v in violations)


# --------------------------------------------------------------------------
# A test extra holds everything the tests need
# --------------------------------------------------------------------------

def test_a_test_extra_referenced_from_dev_passes(tmp_path):
    assert pyproject_violations(tmp_path) == []


def test_a_test_extra_referenced_together_with_other_extras_passes(tmp_path):
    write_pyproject(tmp_path)
    path = tmp_path / "pyproject.toml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace('["sdypy-EMA[docs]", "sdypy-EMA[test]"]', '["sdypy-EMA[docs,test]"]'), encoding="utf-8")
    violations = []
    check_pyproject(tmp_path, "EMA", violations)
    assert violations == []


def test_a_missing_test_extra_is_reported(tmp_path):
    write_pyproject(tmp_path)
    path = tmp_path / "pyproject.toml"
    path.write_text(path.read_text(encoding="utf-8").replace('test = ["pytest"]\n', ""), encoding="utf-8")
    violations = []
    check_pyproject(tmp_path, "EMA", violations)
    assert "pyproject: optional-dependencies missing 'test' extra" in violations


def test_a_dev_extra_without_the_test_extra_is_reported(tmp_path):
    write_pyproject(tmp_path)
    path = tmp_path / "pyproject.toml"
    path.write_text(path.read_text(encoding="utf-8").replace(', "sdypy-EMA[test]"', ""), encoding="utf-8")
    violations = []
    check_pyproject(tmp_path, "EMA", violations)
    assert violations == ["pyproject: dev extra must reference 'sdypy-EMA[test]'"]


# --------------------------------------------------------------------------
# Standardised readthedocs.yaml on the oldest supported Python
# --------------------------------------------------------------------------

READTHEDOCS = """\
version: 2
build:
  os: ubuntu-24.04
  tools:
    python: "%s"
sphinx:
  configuration: docs/source/conf.py
python:
  install:
  - method: pip
    path: .
    extra_requirements:
      - docs
"""


def test_docs_python_at_the_oldest_supported_version_passes(tmp_path):
    write(tmp_path, "readthedocs.yaml", READTHEDOCS % PYTHON_FLOOR)
    violations = []
    check_readthedocs_python(tmp_path, violations)
    assert violations == []


def test_a_docs_python_other_than_the_oldest_supported_version_is_reported(tmp_path):
    write(tmp_path, ".readthedocs.yaml", READTHEDOCS % "3.12")
    violations = []
    check_readthedocs_python(tmp_path, violations)
    assert any("build.tools.python is '3.12'" in v for v in violations)


def test_a_repository_without_readthedocs_yaml_is_not_reported(tmp_path):
    violations = []
    check_readthedocs_python(tmp_path, violations)
    assert violations == []


# --------------------------------------------------------------------------
# Backend libraries support the supported Python set (--python-only)
# --------------------------------------------------------------------------

BACKEND_PYPROJECT = """\
[project]
name = "pyBackend"
requires-python = "%(floor)s"
classifiers = [
%(classifiers)s
]
"""


def write_backend(tmp_path, floor=None, matrix=None):
    """Write a backend clone: no sdypy/ portion, AGENTS.md or release workflow."""
    versions = sorted(SUPPORTED_PYTHON)
    write(tmp_path, "pyproject.toml", BACKEND_PYPROJECT % {
        "floor": floor or (">=%s" % PYTHON_FLOOR),
        "classifiers": "\n".join('    "Programming Language :: Python :: %s",' % v for v in versions),
    })
    tested = matrix if matrix is not None else versions
    write(tmp_path, ".github/workflows/tests.yml",
          "jobs:\n  test:\n    strategy:\n      matrix:\n        python-version: [%s]\n"
          % ", ".join('"%s"' % v for v in tested))
    write(tmp_path, "readthedocs.yaml", READTHEDOCS % PYTHON_FLOOR)


def test_a_conforming_backend_passes_the_python_only_check(tmp_path):
    write_backend(tmp_path)
    assert main(["--python-only", "--path", str(tmp_path)]) == 0


def test_an_old_floor_is_reported_by_the_python_only_check(tmp_path, capsys):
    write_backend(tmp_path, floor=">=3.10")
    assert main(["--python-only", "--path", str(tmp_path)]) == 1
    assert "requires-python is '>=3.10'" in capsys.readouterr().out


def test_a_matrix_missing_a_supported_version_is_reported_by_the_python_only_check(tmp_path, capsys):
    write_backend(tmp_path, matrix=sorted(SUPPORTED_PYTHON)[:-1])
    assert main(["--python-only", "--path", str(tmp_path)]) == 1
    assert "do not cover the supported set" in capsys.readouterr().out


def test_only_the_python_points_are_checked(tmp_path, capsys):
    write_backend(tmp_path)
    assert main(["--python-only", "--path", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    for unchecked in ("portion", "AGENTS.md", "release"):
        assert unchecked not in out


def test_the_hub_follows_the_supported_set(capsys):
    assert main(["--python-only", "--path", str(REPO_ROOT)]) == 0, capsys.readouterr().out
    workflow = (REPO_ROOT / ".github" / "workflows" / "python-package.yml").read_text(encoding="utf-8")
    matrix = re.search(r"python-version:\s*\[([^\]]*)\]", workflow).group(1)
    assert set(re.findall(r"3\.\d+", matrix)) == SUPPORTED_PYTHON
