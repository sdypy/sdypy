## ADDED Requirements

### Requirement: The sibling test workflow template has the required shape
The hub's sibling test workflow template, `tools/templates/python-package.yml`, SHALL trigger on `push`, `pull_request`, `workflow_dispatch` and `workflow_call` (with no inputs and no secrets, so the canonical release workflow can call it), grant only `contents: read`, and run one job on `ubuntu-latest` over exactly the supported set with `fail-fast: false`, whose steps are, in this order: `actions/checkout@v7`; `actions/setup-python@v7`; an empty package-specific block, delimited by the comment lines `# >>> package-specific` and `# <<< package-specific` at step indentation; the install `python -m pip install ".[test]" flake8 build`; the two flake8 passes; `pytest`; and `python -m build`.

#### Scenario: Triggers and permissions
- **WHEN** the template is inspected
- **THEN** its `on:` block lists exactly `push`, `pull_request`, `workflow_dispatch` and `workflow_call`, the `workflow_call` trigger declares no inputs and no secrets, and the top-level `permissions` is `contents: read`

#### Scenario: The template's matrix is the supported set
- **WHEN** the template's `python-version` matrix is compared with the supported set declared in the checker
- **THEN** the two are equal, and the strategy sets `fail-fast: false`

#### Scenario: The template uses the current action majors
- **WHEN** the template is inspected
- **THEN** it uses `actions/checkout@v7` and `actions/setup-python@v7` and no older major of either

#### Scenario: The steps run in order around an empty block
- **WHEN** the template's steps are inspected
- **THEN** checkout and Python setup come first, then the two marker lines with nothing between them, then the install of `".[test]" flake8 build`, the two flake8 passes, `pytest` and `python -m build`, in that order

#### Scenario: The block sits at step level
- **WHEN** the two marker lines are inspected
- **THEN** each is indented like the step items around it, so steps placed between them are steps of the job

### Requirement: A test extra holds everything the tests need
Every first-level sdypy namespace package SHALL declare a `test` optional-dependency extra that holds everything its test suite needs beyond the runtime dependencies, including a Qt binding (listed directly, or through another extra of the package such as `sdypy-<pkg>[qt]`) where tests need Qt, so that the test workflow's install of `.[test]` is enough to run the whole suite. The `dev` extra SHALL reference the `test` extra rather than duplicating its entries.

#### Scenario: The test extra is declared and dev references it
- **WHEN** `pyproject.toml` is inspected
- **THEN** `[project.optional-dependencies]` contains a `test` key, and the `dev` list includes a self-referencing `sdypy-<pkg>[test]` entry

#### Scenario: A missing test extra is reported
- **WHEN** a sibling's `pyproject.toml` declares no `test` extra
- **THEN** the checker reports the missing extra and exits non-zero

#### Scenario: A dev extra that does not reference the test extra is reported
- **WHEN** a sibling's `dev` extra has no `sdypy-<pkg>[test]` entry
- **THEN** the checker reports it and exits non-zero

#### Scenario: Qt tests run in CI
- **WHEN** a package whose tests need Qt runs its test workflow
- **THEN** the Qt binding is installed from the `test` extra, and no Qt test is skipped because the binding is missing

## MODIFIED Requirements

### Requirement: Canonical test workflow on the supported Python set
Every first-level sdypy namespace package SHALL provide a GitHub Actions test workflow at `.github/workflows/python-package.yml` whose content is the hub's sibling test workflow template, `tools/templates/python-package.yml`, character for character apart from line endings, except inside the package-specific block: the lines strictly between the comment lines `# >>> package-specific` and `# <<< package-specific`. The file SHALL contain exactly one such block. What the package needs beyond the template, such as system libraries or environment variables, goes inside the block, which is not compared; the marker lines and everything outside them are the hub's, and a package MUST NOT edit them. Every `actions/checkout` and `actions/setup-python` reference in the file, the block included, SHALL be at `@v7` or later. No stale test workflow named `pytest.yaml` or `pytest.yml` SHALL exist; the package's other workflow files are not compared with any template.

#### Scenario: Test workflow file is named python-package.yml
- **WHEN** `.github/workflows/` is inspected
- **THEN** a file named `python-package.yml` exists and no file named `pytest.yaml` or `pytest.yml` exists

#### Scenario: A verbatim copy conforms
- **WHEN** a sibling's `python-package.yml` equals the hub's template, or differs from it only in line endings
- **THEN** no test-workflow violation is reported

#### Scenario: Steps inside the block conform
- **WHEN** a sibling's block holds steps of its own, for example installing Qt system libraries and setting `QT_QPA_PLATFORM=offscreen`, and the rest of the file equals the template
- **THEN** no test-workflow violation is reported

#### Scenario: A drifted copy is reported
- **WHEN** a sibling's `python-package.yml` differs from the template outside the block in any other character, for example a different install line, matrix or trigger list, or a missing `workflow_call` trigger
- **THEN** the checker reports that the file differs from the hub's template outside the package-specific block and exits non-zero

#### Scenario: A copy without exactly one block is reported
- **WHEN** a sibling's `python-package.yml` has no marker pair, an end marker before its start marker, or more than one start or end marker
- **THEN** the checker reports that the file needs exactly one package-specific block and exits non-zero

#### Scenario: An old action inside the block is reported
- **WHEN** the block uses `actions/checkout` or `actions/setup-python` below `@v7`, for example `actions/checkout@v4`
- **THEN** the checker reports the action as below the required `@v7` and exits non-zero

#### Scenario: An unreadable hub template is reported, not passed
- **WHEN** the checker cannot read the hub's template
- **THEN** it reports the sibling's test workflow as unchecked instead of passing it

#### Scenario: Other workflow files are not compared
- **WHEN** a sibling has another workflow file, such as `docs.yml`
- **THEN** no test-workflow violation is reported for it

#### Scenario: A conforming copy can be called by the release workflow
- **WHEN** a sibling's `python-package.yml` conforms
- **THEN** its `on:` block includes `workflow_call`, because the template's does, so the canonical release workflow can run it

### Requirement: Supported Python versions follow SPEC 0
The Python minor versions a first-level sdypy namespace package supports SHALL follow Scientific Python's SPEC 0: from the oldest minor version released less than three years ago through the newest stable CPython release for which the current NumPy and SciPy releases both publish wheels. The concrete set SHALL be declared in exactly one place, the sibling template checker; every other requirement refers to it as *the supported set*, and the sibling test workflow template repeats it only as its matrix, because a workflow cannot read the checker. At the time of this change (2026-11-04) the supported set is 3.13, 3.14 and 3.15.

#### Scenario: The declared set matches SPEC 0
- **WHEN** the supported set declared in the checker is compared with the SPEC 0 drop schedule, the CPython release list and the wheels published by the current NumPy and SciPy releases
- **THEN** it contains every stable minor version released less than three years ago for which both publish wheels, and no older one

#### Scenario: The set has a single declaration
- **WHEN** the hub's tools, tests and specs are searched for the supported Python versions of a sibling
- **THEN** the concrete versions appear only in the checker's declaration, in this requirement's dated note, and in the matrix of the sibling test workflow template, which *The sibling test workflow template has the required shape* holds equal to the declaration
