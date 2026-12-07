## Why

The six siblings' test workflows (`.github/workflows/python-package.yml`) differ
from each other and from the hub. Each installs its test dependencies its own
way: `sdypy-io` never installs the package, and `sdypy-EMA` installs `.[dev]`
without its Qt binding, so its Qt tests skip in CI. All six still use the
Node 20 majors `actions/checkout@v4` and `actions/setup-python@v5`, which the
hub's own `testing-ci` spec no longer allows, and only `sdypy-excitation` can
be called by the release workflow. The checker accepts all of this, because it
checks a handful of properties of the file, not the file. The release workflow
is already one hub file copied verbatim; the test workflow it calls should be
one file too.

Non-trivial: it changes spec requirements of `sibling-package-template` and
`testing-ci`.

## What Changes

- **One test workflow, copied verbatim.** The hub keeps the sibling test
  workflow template at `tools/templates/python-package.yml` (not shipped in the
  sdist). Every sibling's `python-package.yml` is that file, apart from line
  endings, except one package-specific block between the comment lines
  `# >>> package-specific` and `# <<< package-specific`. Anything goes inside
  the block (system libraries, environment variables); everything outside it
  is the hub's. Other workflow files of a sibling are not compared with
  anything.
- **The template's shape.** Triggers `push`, `pull_request`,
  `workflow_dispatch` and `workflow_call`; `permissions: contents: read`;
  `ubuntu-latest`; the supported set with `fail-fast: false`;
  `actions/checkout@v7` and `actions/setup-python@v7`; the block; the install
  `python -m pip install ".[test]" flake8 build`; the two flake8 passes;
  `pytest`; `python -m build`.
- **A `test` extra in every package.** It holds everything the tests need, a
  Qt binding included where tests need Qt, and the `dev` extra references it.
  CI installs `.[test]`, so the install line is the same everywhere and
  `pip install ".[test]"` reproduces CI locally.
- **Checker.** `tools/check_sibling_template.py` compares a sibling's test
  workflow with the template outside the block, requires exactly one block,
  raises the minimum for `actions/checkout` and `actions/setup-python` to
  `@v7` (anywhere in the file, the block included), and requires the `test`
  extra and its reference from `dev`. The separate property checks on a
  sibling's file (triggers, matrix, install line, flake8, pytest, build) give
  way to the comparison; hub tests check those properties on the template.
- **The supported set has one copy.** The template's matrix repeats
  `SUPPORTED_PYTHON`, because a workflow cannot read the checker. A hub test
  keeps the two equal, and the single-declaration rule names this copy.
- **Weekly conformance report.** A new hub workflow,
  `.github/workflows/sibling-conformance.yml` (weekly `schedule` and
  `workflow_dispatch`, `contents: read`), checks out the default branch of
  each sibling, runs the template checker on it and writes the result to the
  job summary. It is report-only: findings never fail the run, only
  infrastructure errors do. Making it a failing check is a later decision.
- `AGENTS.md`: the repository map lists `tools/templates/` and the new
  workflow.

## Non-goals

- A shared reusable workflow in the hub that siblings call across
  repositories.
- Branch protection (on hold, `REQUIREMENTS.md` § Pending).
- Docs CI in the siblings.
- Making the conformance report a failing check.
- Any change to the release workflow.
- The hub's own `python-package.yml`. It is umbrella-specific (installs all
  siblings and PySide6, deselects `pypi_artifacts`) and stays governed by
  `testing-ci` *Core test workflow has the required shape*.
- Running `check_public_api.py` or `check_nomenclature.py` in the report.
- Backend libraries: the `--python-only` mode is unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sibling-package-template`: MODIFIED *Canonical test workflow on the
  supported Python set* (verbatim copy of the template outside one block;
  `@v7` minimum); MODIFIED *Supported Python versions follow SPEC 0* (the
  template's matrix is the one allowed copy of the set); ADDED *The sibling
  test workflow template has the required shape*; ADDED *A test extra holds
  everything the tests need*.
- `testing-ci`: ADDED *The hub reports sibling conformance weekly*; MODIFIED
  *Every umbrella-runnable checker executes in core CI* (the documentation may
  record the report-only run, never a gate).

## In-flight changes

No delta here touches a requirement that `accept-license-expression` or
`excitation-not-a-shim` modifies. Both of them MODIFY *Metadata consistency
with the supported Python set*; this change gives the `test` extra its own
requirement instead of a third full copy of that one (design.md, Decision 6).

Not caused by this change, but found while checking: the two in-flight changes
collide with each other. Each carries a full copy of *Metadata consistency*
(one with the license-expression wording and the old shim scenario, the other
with the shim exception removed and the old license wording), so whichever is
archived second replaces the other's edit unless its block is merged first.

## Impact

- Hub: `tools/templates/python-package.yml` (new),
  `tools/check_sibling_template.py`, `tests/test_sibling_template.py`,
  `.github/workflows/sibling-conformance.yml` (new), `AGENTS.md`,
  `REQUIREMENTS.md` (at archive). No docs page describes the sibling template
  (`docs/source/dev/` checked), so the docs do not change.
- Six tests in `tests/test_sibling_template.py` that `REQUIREMENTS.md` lists as
  verifiers of *Canonical test workflow* check rules this change retires; they
  are replaced by comparison tests and the roster row is updated at archive.
- Siblings: adoption is recommended, not required. Nothing waits on it, the
  archive does not depend on it and no CI gates on it. Until a sibling adopts,
  the checker, by hand or in the weekly report, reports its test workflow and
  missing `test` extra. Each sibling adopts in one PR (current release
  workflow, template copy with its block, `test` extra); `tasks.md` § 7 lists
  what each needs, and it goes to `REQUIREMENTS.md` § Pending at archive.
- When SPEC 0 changes the supported set, the hub PR updates
  `SUPPORTED_PYTHON` and the template together, and each sibling copies the
  template again, the same edit to its matrix it makes today.
