## Context

- Survey of the six siblings' default branches (2026-12-07). Every
  `python-package.yml` differs from the others and from the hub's. Common to
  all: name *Python package*, `ubuntu-latest`, matrix 3.13/3.14/3.15 with
  `fail-fast: false`, `actions/checkout@v4` and `actions/setup-python@v5`
  (each run carries a Node 20 deprecation annotation), `pip install --upgrade
  pip`, two flake8 passes, plain `pytest`, `python -m build`. Only excitation
  has `workflow_dispatch` and `workflow_call`.
- Installs differ: EMA `.[dev]` (its `qt` extra, PySide6, is not installed, so
  the Qt tests most likely skip); FRF `.[test]` plus flake8 and build; io only
  `pytest flake8 build`, never the package, and it has no `test` extra; model
  `.[dev,qt]` (PyQt6) plus apt `libegl1 libxkbcommon0` and
  `QT_QPA_PLATFORM=offscreen`; view `.[qt]` (PyQt6) plus pytest, flake8,
  build and the same apt libraries and variable; excitation `.[test]` plus
  flake8 and build.
- The release workflow is already the hub's file copied verbatim and compared
  by the checker (`one-step-release`, `release-runs-tests`). It calls
  `./.github/workflows/python-package.yml` with `contents: read`, no inputs
  and no secrets. Hub and excitation carry the current copy; EMA, FRF, io,
  model and view carry the copy from before `release-runs-tests`.
- The hub already compares marker-delimited blocks verbatim: the `AGENTS.md`
  link block and the `openspec/config.yaml` shared rules. There the hub owns
  the inside of the markers; here it owns the outside.
- `testing-ci` forbids `@v4`/`@v5` in the hub's own workflows; the checker
  still accepts them in siblings (`MIN_ACTION_MAJORS`).

## Goals / Non-Goals

**Goals:**

- One test workflow in every sibling, the same file apart from one block.
- One place per package for what its tests need: the `test` extra. Running
  `pip install ".[test]"` locally gives the same environment as CI.
- Qt tests run in CI wherever a package has them, EMA included.
- Drift is visible every week without anyone running the checker by hand.

**Non-Goals:** as listed in `proposal.md` § Non-goals.

## Decisions

**1. Copy the template verbatim, with one marked block.** A sibling's
`python-package.yml` is the hub's template outside the lines between
`# >>> package-specific` and `# <<< package-specific`. It is the release
workflow's rule plus one hole for what really differs between packages.
*Alternative rejected:* a reusable workflow in the hub that each sibling calls
across repositories (`uses: sdypy/sdypy/...@main`). A hub push would change
six repositories' CI without their review, pinning a ref brings its own
upkeep, and package-specific setup would have to pass through inputs.
*Alternative rejected:* keep checking properties only. That is today's rule,
and it let the six files drift apart.

**2. Template location: `tools/templates/python-package.yml`.** Not under
`.github/workflows/`, where GitHub would run it in the hub, which has no
`test` extra. The sdist allow-list in `pyproject.toml` (`sdypy/`, `tests/`,
`docs/`, `examples/` and four root files) does not cover `tools/`, so the
template is not shipped. It sits next to the checker that reads it, resolved
from `HUB_ROOT` like the other hub files.
*Alternative rejected:* `.github/workflow-templates/`. That is where an
organisation's `.github` repository keeps starter workflows, which GitHub
offers once when a workflow is created and never checks again.

**3. The install sits outside the block.** With every test dependency in the
`test` extra (Decision 6), the install line is the same for every package:
`python -m pip install ".[test]" flake8 build`. flake8 and build are CI tools,
not test dependencies, so they stay on the line. Keeping the line outside the
block means a package cannot install something in CI that its `test` extra
lacks, so the extra stays complete and a local `pip install ".[test]"` still
runs the suite. What pip cannot install (system libraries, environment
variables) is what the block is for. The block comes after Python setup and
before the install, so a system library is present before pip runs. There is
one block; a package that later needs a step after the tests (a coverage
upload, say) is a template change then. None needs one today.

**4. The block sits at step level.** The two marker lines are comments
indented like the step items. Empty, they are two comment lines between two
steps; filled, the steps between them are steps of the job. The draft parses
with PyYAML 6.0.2 both ways, with the same steps apart from the inserted ones.
A job-level `env:` would be outside the block, so a package sets an
environment variable by writing it to `$GITHUB_ENV`. The model and view block:

```yaml
      # >>> package-specific
      - name: Install system libraries for headless Qt
        run: |
          sudo apt-get update
          sudo apt-get install -y --no-install-recommends libegl1 libxkbcommon0
      - name: Run Qt without a display
        run: echo "QT_QPA_PLATFORM=offscreen" >> "$GITHUB_ENV"
      # <<< package-specific
```

EMA's binding is PySide6, which may need more libraries; the hub's own
workflow installs `libgl1 libglx-mesa0 libegl1 libxkbcommon0 libdbus-1-3
libglib2.0-0 libfontconfig1` for it. EMA's adoption PR settles the list.

**5. How the checker compares.** Normalise line endings, then split the
sibling's file and the template at their marker lines. Each must have exactly
one start and one end marker, start first. The marker lines belong to the
outside. The text before the block and after it must equal the template's.
On a difference the checker reports the first differing line of the sibling's
file, so the finding says where to look. An unreadable template is reported
as "unchecked", as the release workflow's is. The `@v7` check
(`MIN_ACTION_MAJORS`) runs over the whole file, so an old action inside the
block is still reported; that is the one rule the block does not escape. The
stale `pytest.yaml`/`pytest.yml` check stays. The property checks on the
sibling's file (push and `workflow_call` triggers, matrix covers the set,
`pip install .` pattern, no `requirements*.txt`, flake8/pytest/build present)
are dropped: the comparison covers all of them. Hub tests check the same
properties once, on the template.

**6. The `test` extra is its own requirement.** The obvious home would be
*Metadata consistency with the supported Python set*, which lists the `dev`
and `docs` extras. It is not used, for two reasons. The shared OpenSpec rule
asks for one verifiable behaviour per requirement, and that requirement
already bundles several (build backend, floor, license, classifiers, URLs,
extras). And `accept-license-expression` and
`excitation-not-a-shim` both MODIFY it already; a third full copy would make
the archive order matter three ways. The new requirement follows the
existing phrasing for extras: `dev` references `sdypy-<pkg>[test]` as its own
entry, as it references `sdypy-<pkg>[docs]` today. The checker accepts only
the separate entry, not `sdypy-<pkg>[docs,test]`, matching how it checks
`[docs]`. The `test` extra may reference another extra of the package, such
as `sdypy-model[qt]`. The checker verifies that the extra exists and that
`dev` references it. Whether the extra really holds everything is shown by
the sibling's own CI, which installs nothing else: a missing dependency fails
the run. A Qt test that skips when its binding is missing does not fail, so
that one point needs a person to read the skip reasons in the adoption PR's
CI log.

**7. The template carries the one copy of the supported set.** A workflow
cannot read `SUPPORTED_PYTHON`, so the template's matrix repeats it, and a hub
test holds the two equal. *Supported Python versions follow SPEC 0* names
this copy in its single-declaration scenario. At a SPEC 0 update the hub PR
changes both; each sibling then copies the template again, which replaces the
matrix edit it makes today.

**8. Action majors `@v7`.** `actions/checkout@v7` and
`actions/setup-python@v7`, the majors the hub's own workflows use (Node 24).
The checker's minimum for siblings rises from v4/v5 to v7.

**9. The conformance report: a hub workflow, specified in `testing-ci`.**
`.github/workflows/sibling-conformance.yml`:

- `on: schedule` (one weekly cron entry, e.g. Monday 06:00 UTC) and
  `workflow_dispatch`; top-level `permissions: contents: read`; no secrets.
- One job with a matrix over the six repository names, `fail-fast: false`.
  Each job checks out the hub (the run's commit) and the sibling
  (`repository: sdypy/<name>`, no `ref`, so the default branch, into
  `sibling/`), sets up Python `"3.x"` (the checker needs only the standard
  library, Python 3.11 or later, so no supported version has to be named),
  runs `python tools/check_sibling_template.py --path sibling` and appends a
  section to `$GITHUB_STEP_SUMMARY`: the sibling's name, its verdict, and the
  checker's output in a code block.
- Exit 0 (conforms) and 1 (findings) end the step successfully. Any other
  code fails it: 2 means the checker could not check (no single portion, not
  a directory), and the shell's own codes mean it did not run. A failed
  checkout fails the job before that.
- A matrix rather than a loop: the checkout action takes one repository per
  step, so a loop would need six checkout steps or a hand-written
  `git clone`. Each matrix job adds its section to the run's summary page.
- Report-only, because adoption is recommended, not required (Decision 10).
  Turning it into a failing check later means treating exit 1 as a failure.

The requirement goes into `testing-ci`, not `sibling-package-template`. It
binds only the hub: a hub workflow's triggers, permissions and failure
policy, like the other hub-workflow requirements in `testing-ci`.
`sibling-package-template` binds the siblings, and nothing in this workflow
asks anything of a sibling. `testing-ci` also owns *Every umbrella-runnable
checker executes in core CI*, which had to change anyway: its scenario forbade
`REQUIREMENTS.md` to say that `check_sibling_template.py` runs in this
repository's CI. It now forbids claiming a gate and requires recording the
report-only run.

**10. Siblings adopt when ready, one PR each.** Each PR copies the current
release workflow, copies the template with its block, and adds the `test`
extra. They belong together: the current release workflow calls
`python-package.yml` through `workflow_call`, which the template provides.
`tasks.md` § 7 lists each sibling's specifics.

**11. Requirements left unchanged.** *Conformance checking* summarises the
checker's coverage ("workflow file names and matrices"); that stays true,
because the matrix is now checked through the template, so it is not
modified. *Metadata consistency* is not modified (Decision 6). The hub link
block in `AGENTS.md` gets no link to the template: the template's header
comment names its home, and a change to the block would add drift to all six
siblings' `AGENTS.md`.

## Risks / Trade-offs

- [The weekly report starts with all six siblings reported] → expected until
  they adopt; it is report-only.
- [The block is not checked, so it can hold anything, including a `pip
  install` that bypasses the `test` extra or a reference to a requirements
  file in a subdirectory] → by design (maintainer decision). The block is
  reviewed in the sibling's own PR, and *Single build definition* still
  forbids `requirements*.txt` at the root.
- [A checker crash exits 1, like findings, so it shows as a traceback in that
  sibling's summary section rather than a failed run] → acceptable for a
  report a person reads.
- [GitHub disables scheduled workflows in a public repository after 60 days
  without activity] → the hub is active; if it happens, re-enable the
  workflow.
- [Every template edit outside the block makes six siblings drift until they
  copy it again] → keep the template small; the weekly report shows who is
  behind.
- [Job and workflow names change for siblings whose job is not called `test`,
  which renames their status checks] → no branch protection is in force
  (on hold); a sibling that requires checks by name updates them in its
  adoption PR.
- [Qt system libraries differ between PyQt6 and PySide6] → each package's
  block lists its own; EMA's PR confirms its list.

## Migration Plan

1. Hub PR: this change's artifacts, then the template, checker, tests,
   workflow and `AGENTS.md`. CI green; archive with the `REQUIREMENTS.md`
   rows and the § Pending entry.
2. Siblings, each when its owner is ready: one PR as in Decision 10; the next
   weekly report shows it conforming.
3. Rollback: revert the hub PR. A sibling's adopted workflow is an ordinary
   workflow and keeps working without the hub.

## Open Questions

- Decision 1 of the maintainer says other workflow files are unchecked. This
  draft keeps the existing rule that a stale `pytest.yaml`/`pytest.yml` is
  reported. Keep it or drop it?
- Cron slot for the report: Monday 06:00 UTC unless another is preferred.
