## ADDED Requirements

### Requirement: The hub reports sibling conformance weekly
The hub SHALL provide `.github/workflows/sibling-conformance.yml`, triggered only by a weekly `schedule` and by `workflow_dispatch` and granting only `contents: read`, that runs the hub's `tools/check_sibling_template.py` on the default branch of each of the six first-level sibling repositories (`sdypy/sdypy-EMA`, `sdypy/sdypy-FRF`, `sdypy/sdypy-io`, `sdypy/sdypy-model`, `sdypy/sdypy-excitation`, `sdypy/sdypy-view`) and writes each sibling's verdict and findings to the job summary. The run is report-only: a sibling's findings MUST NOT fail it; only an infrastructure error, such as a repository that cannot be checked out or a checker that cannot run to a verdict, fails it.

#### Scenario: Triggers and permissions
- **WHEN** `sibling-conformance.yml` is inspected
- **THEN** its `on:` block holds only `schedule`, with one weekly cron entry, and `workflow_dispatch`; the top-level `permissions` is `contents: read`; and no secret is referenced

#### Scenario: Every sibling is checked on its default branch with the hub's checker
- **WHEN** `sibling-conformance.yml` is inspected
- **THEN** it checks out each of the six sibling repositories without a `ref`, so their default branch is checked out, and runs `tools/check_sibling_template.py --path <checkout>` from the hub's own checkout of the run's commit

#### Scenario: Findings are reported, not failed
- **WHEN** the checker exits 1 for a sibling
- **THEN** that sibling's findings appear in the job summary and its job succeeds

#### Scenario: A conforming sibling is reported as conforming
- **WHEN** the checker exits 0 for a sibling
- **THEN** the job summary records that the sibling conforms, and its job succeeds

#### Scenario: An infrastructure error fails the run
- **WHEN** a sibling repository cannot be checked out, or the checker exits with a code other than 0 or 1
- **THEN** the job for that sibling fails

## MODIFIED Requirements

### Requirement: Every umbrella-runnable checker executes in core CI
Every `tools/check_*.py` conformance checker that is capable of running against the umbrella repository root SHALL be executed as a step in the core GitHub Actions workflows. Checkers that require a single-portion sibling clone and therefore cannot run at the umbrella root SHALL NOT be claimed as gating CI; the documentation that lists them MUST record where they do run and show an invocation that succeeds.

At the time of this requirement, `tools/check_seps.py` and `tools/check_docs.py` run at the umbrella root and SHALL both execute in `docs.yml`; `tools/check_public_api.py` and `tools/check_sibling_template.py` require a sibling clone, because they resolve exactly one portion directory under `sdypy/` and the umbrella provides none. `tools/check_sibling_template.py` also runs on sibling clones in the report-only `sibling-conformance.yml` (*The hub reports sibling conformance weekly*), whose findings fail nothing.

#### Scenario: The documentation checker runs in CI
- **WHEN** the `docs.yml` workflow runs
- **THEN** it executes `python tools/check_docs.py --path .` and fails the job if the checker exits non-zero

#### Scenario: A sibling-clone checker is not claimed as gating CI
- **WHEN** `REQUIREMENTS.md` § Canonical sources is inspected
- **THEN** it does not state that `check_public_api.py` or `check_sibling_template.py` gates this repository's CI
- **AND** it records that they audit a sibling clone
- **AND** it records that `check_sibling_template.py` runs weekly, report-only, in `sibling-conformance.yml`

#### Scenario: Documented invocations succeed as written
- **WHEN** a reader runs any checker invocation shown in `AGENTS.md` § Common commands, in the directory that entry specifies
- **THEN** the command runs to a verdict — it does not fail with "expected exactly one portion under .../sdypy"
