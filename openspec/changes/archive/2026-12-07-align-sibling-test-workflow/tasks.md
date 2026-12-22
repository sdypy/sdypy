## 1. Template

- [x] 1.1 Draft `tools/templates/python-package.yml` as in design.md Decisions 2–4 and 8 (empty package-specific block, install outside it)
- [x] 1.2 After review: the template parses as YAML (PyYAML) with the block empty and with the model/view block of design.md Decision 4, and passes actionlint (PyYAML 6.0.2 both ways; actionlint clean on the template and the conformance workflow)

## 2. Checker (`tools/check_sibling_template.py`)

- [x] 2.1 Constants for the template path (resolved from `HUB_ROOT`) and the two marker lines `# >>> package-specific` / `# <<< package-specific`
- [x] 2.2 `check_test_workflow`: compare the sibling's file with the template outside the block after normalising line endings; require exactly one start and one end marker, start first; report the first differing line of the sibling's file; report an unreadable template as unchecked; keep the stale `pytest.yaml`/`pytest.yml` check; drop the property checks the comparison covers (triggers, matrix, install pattern, requirements file, flake8/pytest/build)
- [x] 2.3 `MIN_ACTION_MAJORS`: `actions/checkout` and `actions/setup-python` at `@v7`, checked over the whole file, the block included
- [x] 2.4 `check_pyproject`: report a missing `test` extra, and a `dev` extra without a `sdypy-<pkg>[test]` entry
- [x] 2.5 Module docstring: the test workflow is compared with the hub's template

## 3. Tests

- [x] 3.1 `tests/test_sibling_template.py`, template shape (one test per scenario of *The sibling test workflow template has the required shape*): triggers, no `workflow_call` inputs or secrets, `contents: read`; matrix equals `SUPPORTED_PYTHON` with `fail-fast: false`; `@v7` actions; step order around an empty block; marker lines at step indentation
- [x] 3.2 `tests/test_sibling_template.py`, comparison (one test per scenario of *Canonical test workflow*): verbatim copy passes; CRLF copy passes; Qt steps inside the block pass; drift outside the block reported (install line, matrix, `workflow_call` removed); no block, reversed markers, two blocks each reported; `actions/checkout@v4` inside the block reported; unreadable template reported as unchecked; another workflow file not reported; stale `pytest.yaml` reported
- [x] 3.3 `tests/test_sibling_template.py`, test extra: present and referenced from `dev` passes; missing `test` extra reported; `dev` without `sdypy-<pkg>[test]` reported; the `CONFORMING_PYPROJECT` fixture gains a `test` extra
- [x] 3.4 Remove the tests of retired rules, which `REQUIREMENTS.md` lists as verifiers of *Canonical test workflow*: `test_pip_install_with_extras_is_accepted`, `test_requirements_txt_is_still_rejected`, `test_matrix_not_covering_the_supported_set_is_reported`, `test_matrix_covering_the_supported_set_passes`, `test_a_callable_test_workflow_passes`, `test_a_test_workflow_without_workflow_call_is_reported` (3.2 replaces them)
- [x] 3.5 Tests for `sibling-conformance.yml` (one per scenario of *The hub reports sibling conformance weekly*): triggers, permissions and no secrets; the six repositories checked out without a `ref`; the hub's checker run on each checkout; the report step's exit-code handling for 0, 1 and 2, run offline against a stub checker
- [x] 3.6 `pytest tests/test_sibling_template.py tests/test_release_workflow.py` passes locally; `check_docs.py` and `check_seps.py` pass

## 4. Conformance workflow

- [x] 4.1 `.github/workflows/sibling-conformance.yml` as in design.md Decision 9
- [x] 4.2 It parses as YAML (PyYAML) and passes actionlint
- [x] 4.3 After merge, start it once by `workflow_dispatch`; the hub maintainer confirms the summary has one section per sibling and the run is green despite findings (run 47846208614, 2026-12-07: green, one job and summary section per sibling; all six already conform after their adoption PRs, so the findings path is covered only offline, by `test_findings_are_reported_not_failed`; the maintainer confirms in the archive PR's review)

## 5. Documentation

- [x] 5.1 `AGENTS.md` repository map: a `tools/templates/` row (the sibling test workflow template) and `sibling-conformance.yml` in the `.github/workflows/` row; the paragraph on the three sibling-clone checkers says the template checker also runs weekly, report-only
- [x] 5.2 Docs pages: none describes the sibling template or the sibling test workflow (`docs/source/`, `CONTRIBUTING.rst` searched 2026-12-07), so none changes

## 6. Verification and roster

- [x] 6.1 `openspec validate align-sibling-test-workflow --strict` is clean
- [x] 6.2 CI green on the PR (#50, merged 2026-12-07)
- [x] 6.3 At archive, `REQUIREMENTS.md` rows: *Canonical test workflow* → `check_sibling_template.py` and the 3.2 tests (replacing the six removed ones); *The sibling test workflow template has the required shape* → the 3.1 tests; *A test extra holds everything the tests need* → `check_sibling_template.py` and the 3.3 tests, and for *Qt tests run in CI* the sibling's maintainer, who checks the skip reasons in the CI log of the adoption PR; *Supported Python versions follow SPEC 0* → add the 3.1 matrix test; *The hub reports sibling conformance weekly* → the 3.5 tests and the hub maintainer's check of the first dispatched run (4.3); *Every umbrella-runnable checker executes in core CI* → review of § Canonical sources by the hub maintainer
- [x] 6.4 At archive, `REQUIREMENTS.md` § Canonical sources: the `check_sibling_template.py` row and the paragraph below the table record the weekly report-only run; § Pending: the sibling adoption entry of § 7, which replaces the existing item on copying the release workflow

## 7. Sibling adoption (recommended, not part of this change)

Each sibling adopts in one PR when its owner is ready: copy the hub's current `release-and-publish-to-pypi.yml`, copy `tools/templates/python-package.yml` to `.github/workflows/python-package.yml` and fill its block, and declare a `test` extra that `dev` references. Nothing here waits on it, the archive does not depend on it, and no CI gates on it; it goes to `REQUIREMENTS.md` § Pending with the archive. What each sibling needs (survey of 2026-12-07):

- **EMA**: the `test` extra gains the Qt binding (PySide6, today only in the `qt` extra, e.g. through `sdypy-EMA[qt]`); the block installs the Qt system libraries and sets `QT_QPA_PLATFORM=offscreen` (design.md Decision 4); confirm in the PR's CI log that the Qt tests run and pass instead of skipping. Today it installs `.[dev]`. Copy the current release workflow.
- **FRF**: mostly a template copy; it already installs `.[test]` with flake8 and build. Empty block. Copy the current release workflow.
- **io**: declare a `test` extra (pytest and whatever the suite imports); CI then installs the package through `.[test]`, which it never does today. Empty block. Copy the current release workflow.
- **model**: fold the `qt` extra (PyQt6) into the `test` extra, e.g. `sdypy-model[qt]`; the block is design.md's model/view example. Today it installs `.[dev,qt]`. Copy the current release workflow.
- **view**: as model; today it installs `.[qt]` plus pytest, flake8 and build. Copy the current release workflow.
- **excitation**: a template copy; it already installs `.[test]` with flake8 and build and has `workflow_call`. Empty block. Its release workflow is already current.
