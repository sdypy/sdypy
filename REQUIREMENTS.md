# SDyPy — Requirements (single source of truth)

This file is the top-level, human- and agent-readable roster of the SDyPy core
umbrella's **functional, measurable requirements**. It exists so that both
reviewers and AI agents can see, in one place, *what the package must do* and
*how each requirement is verified*.

It is an **index, not a second copy** of the contracts. The full normative text
of every requirement lives in the canonical capability specs under
`openspec/specs/<capability>/spec.md`; each row below links to that spec and to
the automated check that measures it. When a requirement changes, change it in
the spec (via an OpenSpec change) — then update the corresponding row here.

**Legend — "Verified by"**
- `pytest::<name>` — a test in `tests/` (run `pytest -m "not pypi_artifacts"` in
  CI; `pytest` locally to include the PyPI-artifact gate).
- `tools/check_*.py` — a repo-layer conformance checker. Those that can run at
  the umbrella root (`check_seps.py`, `check_docs.py`) run in `docs.yml`; the
  others audit a **sibling clone** and cannot run here — see § Canonical sources.
- `manual` — a human/governance act with no automated gate (tracked in
  [§ Pending requirements](#pending-requirements)).

---

## Canonical sources

| Source | What it governs |
|---|---|
| `openspec/specs/*/spec.md` | Normative requirements (8 capabilities, below) |
| `docs/seps/sep-000*.rst` | SEP governance (SEP 1 levels, 2 API, 3 namespace, 5 sep005) |
| `tools/check_seps.py` | Executable `sep-governance` (SEP metadata) conformance — **runs in `docs.yml`** |
| `tools/check_docs.py` | Executable `documentation` conformance — **runs in `docs.yml`** |
| `tools/check_public_api.py` | Executable `public-api` (`__all__`) conformance — **audits a sibling clone**, `--path ../sdypy-EMA` |
| `tools/check_nomenclature.py` | Executable SEP 2 nomenclature conformance — **audits a sibling clone**; its own logic is covered by `tests/test_nomenclature.py` in CI |
| `tools/check_sibling_template.py` | Executable `sibling-package-template` conformance — **audits a sibling clone**; its own logic is covered by `tests/test_sibling_template.py` in CI; runs weekly, report-only, on the six siblings in `sibling-conformance.yml` |
| `tests/` | Functional + interop + conformance test suite |

The three clone-auditing checkers cannot run against this repository: each
resolves exactly one portion under `sdypy/`, and the umbrella provides none (it
ships the facade plus the `sdypy/core` and `sdypy/testing` stubs). They are run
by hand against a sibling checkout, or by that sibling's own CI.
`check_sibling_template.py` also runs every week on the default branch of each
sibling in `.github/workflows/sibling-conformance.yml`; it reports findings in
the job summary and fails nothing.

---

## Current requirements

**Scope** — each capability is either **umbrella-local** (governs the `sdypy`
umbrella's own code) or **org-wide** (binds all six first-level sibling
packages). Mixed capabilities tag the exception rows inline. The scope also
appears at the top of each `openspec/specs/<capability>/spec.md`.

### namespace-packaging
Spec: `openspec/specs/namespace-packaging/spec.md` (SEP 3) · Scope: **umbrella-local** (except the native-portions row → **org-wide**)

| Requirement | Verified by |
|---|---|
| Umbrella exposes first-level sub-packages by attribute access | `pytest::test_attribute_access_resolves_subpackage`, `test_from_import_style`, `test_submodule_import_style` |
| Importing the umbrella is lightweight (no heavy backends on bare import) | `pytest::test_bare_import_does_not_pull_heavy_backends` |
| Version is sourced from installed metadata | `pytest::test_version_is_non_empty_string` |
| Sub-packages are native PEP 420 portions (no sibling ships `sdypy/__init__.py`) **(org-wide)** | `pytest::test_sibling_ships_no_namespace_init`, `test_published_wheel_ships_only_own_portion` (`pypi_artifacts`) |

### public-api
Spec: `openspec/specs/public-api/spec.md` (SEP 2) · Checker: `tools/check_public_api.py` · Scope: **org-wide** (except the umbrella `__all__` row → umbrella-local)

| Requirement | Verified by |
|---|---|
| Every first-level package declares a non-empty `__all__` | `pytest::test_subpackage_declares_nonempty_all`; `check_public_api.py` |
| Every `__all__` entry resolves | `pytest::test_every_all_entry_resolves` |
| No leaked third-party/stdlib names in curated surfaces | `pytest::test_no_banned_leak_names_in_all` |
| Module-type entries in `__all__` only where sanctioned | `pytest::test_module_entries_only_where_sanctioned` |
| Curated surface matches the SEP 2 table | `pytest::test_curated_surface_matches_spec` |
| Umbrella `__all__` = the six names (+ `sep005` alias) **(umbrella-local)** | `pytest::test_umbrella_all_is_the_six_subpackages_plus_sep005` |
| Shim packages use explicit curated re-exports (no `import *`) | `check_public_api.py` (star-import check, run against a sibling clone) |
| Public naming conventions for new and renamed names (CapWords classes, snake_case functions and parameters) | `check_nomenclature.py` (snake_case rules); `pytest::test_conforming_clone_passes`; CapWords and the criterion-function exception are `manual` (hub PR reviewer) |
| Renamed names keep deprecated aliases through v1.x | sibling repos' suites (EMA, model; pyFRF `tests/test_deprecations.py`); no hub test — not verified from the umbrella |
| Advisory drift check for shims (reports, never fails CI) | `pytest::test_shim_drift_check_is_advisory`; `check_public_api.py` drift report |
| SEP 2 contains the amended naming rules | `manual` (docs) — review of `docs/seps/sep-0002.rst` |
| Canonical table wins over the word-order heuristic | `manual` (SEP 2 prose) — checker planned, see `enforce-sep2-nomenclature` |
| Canonical names for modal quantities (`mode_shape`, `damping_ratio`, `n_modes`) | sibling repos' suites; checker planned |
| Canonical names for system matrices (`mass_matrix`, `stiffness_matrix`, `damping_matrix`) | sibling repos' suites; checker planned |
| Canonical names for mesh geometry (`nodes`, `elements`) | sibling repos' suites; checker planned |
| Counts are `n_<plural>`, indices are `<name>_idx` | sibling repos' suites; checker planned |
| SEP 2 declares the extended table + precedence rule | `manual` (docs) — verified by review of `docs/seps/sep-0002.rst` |
| SEP 2 declares the divergent spellings each canonical name replaces ("Instead of" column) | `pytest::test_sep2_instead_of_column_parses`; the two-way mirror tests below |
| Canonical names for element natural coordinates (`xi`, `eta`, `zeta`) | `pytest::test_bare_xi_is_not_enforced_as_a_damping_spelling`, `test_element_coordinates_are_not_reported` |
| `EI` is not a divergent spelling of `stiffness_matrix` | `pytest::test_ei_is_reported_without_a_canonical_name` |
| The checker mirrors SEP 2 in **both** directions | `pytest::test_every_enforced_spelling_appears_in_sep2`, `test_every_sep2_spelling_is_enforced` |
| Evidenced divergences carry deprecated aliases (Bucket C), including the pyFRF `frf_type`/`type`/`form` renames | sibling repos' suites — see [§ Pending](#c-align-sibling-nomenclature-with-sep-2-org-wide); pyFRF `tests/test_deprecations.py` for the backend renames |
| Canonical name for the FRF estimator (`frf_estimator`: `'H1'`, `'H2'`, `'Hv'`, `'ODS'`; ISO 18431-1 wording on record) | `pytest::test_every_sep2_spelling_is_enforced` and `test_frf_estimator_and_its_context_spellings_are_documented_in_sep2` in `tests/test_nomenclature.py` for the column and notes; pyFRF `tests/test_deprecations.py` for the `frf_estimator` keyword; `manual` (docs) — review of "Relation to ISO 7626" in `docs/seps/sep-0002.rst` |
| SEP 2 binds the signatures of re-exported backend objects (not-re-exported backend names stay out of scope) | `manual` (hub PR reviewer) — scope rule; `pytest::test_get_frf_with_type_and_form_is_not_reported`; pyFRF `tests/test_deprecations.py` verifies the re-exported `FRF` |
| Nomenclature conformance is mechanically enforced | `tools/check_nomenclature.py`; `pytest::test_conforming_clone_passes` and the rule tests in `tests/test_nomenclature.py` |
| Deprecated aliases are not reported as divergences (a `DeprecationWarning`-guarded parameter, or any parameter of a deprecated function) | `check_nomenclature.py`; `pytest::test_a_warned_parameter_alias_is_not_reported`, `test_parameters_of_a_deprecated_method_are_not_reported`, `test_an_unguarded_divergent_name_is_still_reported`, `test_a_warning_of_another_category_does_not_exempt_a_name` and the other alias tests in `tests/test_nomenclature.py` |
| The checker declares its coverage boundary | review of the `check_nomenclature.py` docstring; `pytest::test_every_canonical_name_appears_in_sep2` |
| A bare `xi` is not statically decidable (damping vs element coordinate) | `manual` — declared in the `check_nomenclature.py` docstring; sibling suites own it |
| Sibling nomenclature conformance is a pre-release gate | `pytest::test_installed_package_uses_canonical_names` (`pypi_artifacts`) |
| SEP 2 records its relation to ISO 7626 and every divergence from it | `manual` (docs) — review of the "Relation to ISO 7626" section in `docs/seps/sep-0002.rst` |
| A name for an uncovered quantity satisfies the guidelines and ISO 7626 | `manual` (SEP 2 prose) — human judgement; not mechanically checkable |
| The pull-request author declares new public names | `manual` (process) — no tool detects an undeclared name; see [§ Pending D](#d-pr-template-and-checker-invocation-deferred) |
| Declared names reach the table via a ledger and a triggered amendment | `manual` (process) — a *SEP 2 pending terms* issue, opened on first declaration and closed by the amendment PR; the mirror tests gate the resulting edit |
| The narrative docs carry the worked procedure | `manual` (docs) — review of `docs/source/dev/nomenclature.rst`; `check_docs.py` |

### sep005-standard
Spec: `openspec/specs/sep005-standard/spec.md` (SEP 5) · Scope: **umbrella-local**

| Requirement | Verified by |
|---|---|
| Umbrella exposes `sep005` as a facade alias to the standalone distribution | `pytest::test_sep005_alias_resolves_to_standalone_distribution` |
| `sep005` is listed in the umbrella public surface | `pytest::test_star_import_of_umbrella_yields_subpackages_and_sep005` |
| SEP 5 dict-format contract (data/name/unit/fs-or-time; no timestamp key) | `pytest` interop: `test_valid_sep005_list_accepted`, `test_missing_*_raises`, `test_prohibited_timestamp_key_raises` |
| `sep005` documented as the SEP 5 standard; ratification path recorded | `manual` (docs) — see Pending |

### distribution-packaging
Spec: `openspec/specs/distribution-packaging/spec.md` · Scope: **umbrella-local**

| Requirement | Verified by |
|---|---|
| Single build definition (hatchling, `pyproject.toml`, no `setup.py`) | build in CI (`python -m build`); `manual` — review that no `setup.py`/`requirements*.txt` exists (the umbrella has no gate; `check_sibling_template.py` audits siblings only) |
| No dead CI configuration | `manual` — review that no `.travis.yml` exists; no checker tests it |
| No tracked build artefacts | `.gitignore` (bare `_build/`); sdist excludes `docs/**/_build` |
| Version single-sourced everywhere (installed metadata) | docs build (`docs.yml`) — `docs/source/conf.py` reads `importlib.metadata.version("sdypy")`; `pytest::test_version` only checks that `__version__` is a string; the no-duplicate rule is `manual` review |
| sdist contains only source artefacts (explicit allow-list) | `pytest::test_published_sdist_has_no_stale_packaging` (`pypi_artifacts`) |
| Classifiers reflect the tested support matrix (the supported set) | `pytest::test_the_hub_follows_the_supported_set` |
| Read the Docs install is complete and canonical | `readthedocs.yaml`; `check_docs.py` |

### documentation
Spec: `openspec/specs/documentation/spec.md` · Checker: `tools/check_docs.py` · Scope: **umbrella-local**

| Requirement | Verified by |
|---|---|
| No foreign-project residue; unified pydata Sphinx theme | `check_docs.py` |
| Docs extras/requirements aligned with theme | `check_docs.py`; docs build (`docs.yml`) |
| README standardised as reStructuredText | `check_docs.py` |
| Umbrella landing page + unified toctree; autodoc for own-code | docs build (`docs.yml`) |
| Unified SEP rendering via `build_index.py` | `python docs/seps/tools/build_index.py` (in `docs.yml`) |
| Canonical variable table surfaced in the narrative docs by transclusion (single definition) | `manual` — `docs/source/dev/nomenclature.rst` includes the marker-delimited region of `sep-0002.rst`; verified by docs build |
| Standardised `readthedocs.yaml` on the oldest supported Python | docs Python: `check_sibling_template.py` (siblings), `pytest::test_the_hub_follows_the_supported_set` (core), `test_a_docs_python_other_than_the_oldest_supported_version_is_reported`; `pip install .[docs]`: `check_sibling_template.py`; other shape fields: review |
| Docs conformance checker and CI job | `check_docs.py` in CI |

### sep-governance
Spec: `openspec/specs/sep-governance/spec.md` (SEP 0) · Checker: `tools/check_seps.py` · Scope: **umbrella-local**

| Requirement | Verified by |
|---|---|
| Every SEP declares `:Authors:`, `:Status:`, `:Type:`, `:Created:` (and `:Resolution:` once ratified) | `pytest::test_missing_field_is_reported`, `test_deprecated_author_spelling_is_reported`, `test_accepted_without_resolution_is_reported`, `test_multi_line_authors_is_read_in_full`; `check_seps.py` |
| `:Status:` is one of the nine values `index.rst.tmpl` renders (case-sensitive) | `pytest::test_unknown_status_is_reported`, `test_miscased_status_is_reported`, `test_template_declares_vocabularies`; `check_seps.py` |
| `:Type:` is one of SEP 0's three kinds (`Standards Track`, `Informational`, `Process`) | `pytest::test_out_of_vocabulary_type_is_reported`, `test_template_declares_vocabularies`; `check_seps.py` |
| `:Created:` is an ISO 8601 `yyyy-mm-dd` date | `pytest::test_non_iso_date_is_reported`, `test_other_non_iso_dates_are_reported`; `check_seps.py` |
| SEP metadata conformance is mechanically enforced, ahead of the index generator | `pytest::test_all_seps_conform`; `check_seps.py` in `.github/workflows/docs.yml` |

### sibling-package-template
Spec: `openspec/specs/sibling-package-template/spec.md` · Checker: `tools/check_sibling_template.py` · Scope: **org-wide**

| Requirement | Verified by |
|---|---|
| Single build definition; version single-sourced via metadata | `check_sibling_template.py` |
| Native namespace portion + wheel contents (no `sdypy/__init__.py`) | `check_sibling_template.py`; `pytest::test_published_wheel_ships_only_own_portion` (`pypi_artifacts`) |
| sdist is an explicit allow-list | `check_sibling_template.py` |
| Repository scaffolding | `check_sibling_template.py` |
| Conformance checking (distribution layer is the local `pypi_artifacts` release gate, not core CI; repo layer by `check_sibling_template.py`) | `pytest::test_published_sdist_has_no_stale_packaging`, `test_published_wheel_ships_only_own_portion`, `test_sibling_version_resolvable_from_metadata` (`pypi_artifacts`); `check_sibling_template.py` with `tests/test_sibling_template.py` |
| Release workflow is the hub's file, copied verbatim | `check_sibling_template.py`; `pytest::test_a_verbatim_copy_of_the_hub_workflow_passes`, `test_a_drifted_copy_is_reported`, `test_the_old_tag_triggered_workflow_is_reported`, `test_a_missing_release_workflow_is_reported`, `test_an_underscore_named_release_workflow_is_reported`, `test_an_unreadable_hub_copy_is_reported_not_silently_passed` in `tests/test_release_workflow.py` |
| Releases start only by hand from the default branch | `pytest::test_the_workflow_is_started_only_by_hand_with_a_version`, `test_a_hand_pushed_tag_publishes_nothing`, `test_a_run_off_the_default_branch_fails` (the first job refuses, and the tests wait for it) |
| The release runs the repository's tests first | `check_sibling_template.py` (test workflow is callable); `pytest::test_the_release_job_needs_the_test_job`, `test_a_release_not_gated_on_the_tests_is_detected`, `test_the_test_workflow_can_be_called_and_keeps_its_triggers` in `tests/test_release_workflow.py` |
| The release workflow writes the version into `pyproject.toml` | `pytest::test_the_bump_writes_the_project_version_only` |
| The release tag sits on the version commit | `pytest::test_the_tag_sits_on_the_bump_commit` |
| The release is pushed atomically before it is published (runs serialised) | `pytest::test_the_release_commit_and_tag_are_pushed_atomically_before_publishing`, `test_releases_are_serialised` |
| The release workflow refuses an inconsistent version | `pytest::test_a_malformed_version_is_refused`, `test_an_existing_tag_is_refused`, `test_a_version_not_newer_than_the_current_one_is_refused`, `test_a_dynamic_version_is_refused`, `test_a_distribution_with_another_version_is_refused`, `test_a_missing_sdist_is_refused` |
| Releasing is documented once, in the hub | `pytest::test_the_hub_agents_md_has_a_releasing_section`, `test_the_hub_link_block_links_to_the_releasing_section` |
| Canonical test workflow on the supported Python set (the hub's template, verbatim outside the package-specific block) | `check_sibling_template.py`; `pytest::test_a_verbatim_copy_conforms`, `test_a_copy_with_crlf_line_endings_conforms`, `test_steps_inside_the_block_conform`, `test_drift_outside_the_block_is_reported`, `test_the_finding_shows_the_template_line_and_the_siblings_line`, `test_the_line_number_counts_the_siblings_own_lines`, `test_a_truncated_copy_is_reported`, `test_a_copy_without_exactly_one_block_is_reported`, `test_an_old_action_inside_the_block_is_reported`, `test_an_unreadable_template_is_reported_not_silently_passed`, `test_another_workflow_file_is_not_reported`, `test_a_stale_pytest_workflow_is_reported`, `test_a_missing_test_workflow_is_reported`, `test_a_conforming_copy_can_be_called_by_the_release_workflow` |
| The sibling test workflow template has the required shape | `pytest::test_template_triggers_and_permissions`, `test_the_templates_matrix_is_the_supported_set`, `test_the_template_uses_the_current_action_majors`, `test_the_template_steps_run_in_order_around_an_empty_block`, `test_the_templates_block_markers_sit_at_step_level` |
| A test extra holds everything the tests need (`dev` references it) | `check_sibling_template.py`; `pytest::test_a_test_extra_referenced_from_dev_passes`, `test_a_test_extra_referenced_together_with_other_extras_passes`, `test_a_missing_test_extra_is_reported`, `test_a_dev_extra_without_the_test_extra_is_reported`; Qt tests run in CI: `manual` — the sibling's maintainer checks the skip reasons in the CI log of the adoption PR |
| Metadata consistency with the supported Python set | `check_sibling_template.py`; `pytest::test_requires_python_floor_is_the_oldest_supported_version`, `test_wrong_requires_python_floor_is_reported`, `test_classifiers_not_matching_the_supported_set_are_reported` |
| Agent instructions link to the hub's org-wide rules (`AGENTS.md` link block) | `check_sibling_template.py`; `pytest::test_agents_md_carries_the_hub_link_block`, `test_missing_agents_md_is_reported`, `test_agents_md_with_an_edited_link_block_is_reported` and the other `AGENTS.md` tests in `tests/test_sibling_template.py` |
| Claude Code reads AGENTS.md (`CLAUDE.md` is `@AGENTS.md`) | `check_sibling_template.py`; `pytest::test_claude_md_is_the_one_line_pointer`, `test_missing_claude_md_is_reported`, `test_extended_claude_md_is_reported` |
| OpenSpec configuration carries the hub's shared rules (non-shims) | `check_sibling_template.py`; `pytest::test_a_sibling_carries_the_shared_rules_unchanged`, `test_a_drifted_rules_block_is_reported`, `test_a_missing_configuration_is_reported_for_a_non_shim_sibling`, `test_a_shim_is_not_required_to_carry_openspec_configuration` |
| Supported Python versions follow SPEC 0 (a new minor once NumPy and SciPy publish wheels); one declaration, `SUPPORTED_PYTHON` in the checker | `manual` — hub maintainer, at each SPEC 0 drop and each new CPython minor; the template's matrix equals the declaration: `pytest::test_the_templates_matrix_is_the_supported_set` |
| Backend libraries (pyFRF, pyExSi, pyEMA, pyuff, pyLump, lvm_read, pyMRAW) support the supported Python set | `check_sibling_template.py --python-only`; `pytest::test_a_conforming_backend_passes_the_python_only_check`, `test_an_old_floor_is_reported_by_the_python_only_check`, `test_a_matrix_missing_a_supported_version_is_reported_by_the_python_only_check`, `test_only_the_python_points_are_checked` |

### testing-ci
Spec: `openspec/specs/testing-ci/spec.md` · Scope: **mixed** (see rows)

| Requirement | Verified by |
|---|---|
| `pypi_artifacts` marker registered and applied to PyPI-dependent tests | `pyproject.toml` `[tool.pytest.ini_options]`; marker usage in `tests/` |
| GitHub CI deselects `pypi_artifacts`; matrix (the supported set) green | `.github/workflows/python-package.yml` |
| Core test + release workflows have the required shape | review of `python-package.yml`; `workflow_call` trigger: `pytest::test_the_test_workflow_can_be_called_and_keeps_its_triggers`; release workflow: `pytest::test_the_workflow_uses_current_actions_and_publishes_with_either_auth` (`tests/test_release_workflow.py`); matrix equals the supported set: `pytest::test_the_hub_follows_the_supported_set` |
| Every first-level package has a functional test baseline **(org-wide)** | sibling repos' suites |
| Core interop suite exercises cross-package composition | `pytest tests/test_interop.py` (EMA/FRF/io/excitation/model chains, ±2–5 % tolerances) |
| Every umbrella-runnable checker executes in core CI | `check_seps.py` + `check_docs.py` steps in `.github/workflows/docs.yml`; review of § Canonical sources by the hub maintainer |
| The hub reports sibling conformance weekly (report-only) | `pytest::test_triggers_permissions_and_secrets`, `test_every_sibling_is_checked_out_on_its_default_branch_and_checked_by_the_hub_checker`, `test_findings_are_reported_not_failed`, `test_a_conforming_sibling_is_reported_as_conforming`, `test_a_checker_that_cannot_give_a_verdict_fails_the_job` in `tests/test_sibling_conformance_workflow.py`; `manual` — the hub maintainer's check of the first dispatched run (2026-12-07) |

---

## Pending requirements

Post-merge work that is **not** spec-driven (the target state is already
canonical above, or the act is pure governance), so it is tracked here rather
than as OpenSpec changes. Preserved in full in the archived change tasks under
`openspec/changes/archive/2026-07-01-*/tasks.md`.

### A. Release siblings to PyPI (infra / maintainer)
Acceptance: the `pypi_artifacts`-marked tests flip from red to green from a fresh
`pip install`.

- [x] Fix the published wheels of **`sdypy-view`** (0.1.6) and **`sdypy-model`**:
      remove the top-level `sdypy/__init__.py` so each is a native PEP 420
      portion; bump patch versions. *(genuine code fix, in the sibling repos)*
      Done in view 0.2.0 and model 0.2.0 (2026-11-06).
- [ ] Publish the coordinated releases: minor releases EMA 0.30.0, io 0.4.0,
      FRF 0.2.0, excitation 0.2.0, view 0.2.0, model 0.2.0 (public-api round) and
      the template patch releases. Published so far (2026-11-17): EMA 0.32.0,
      io 0.4.0, FRF 0.4.0, excitation 0.2.0, view 0.2.0, model 0.3.0. Still open:
      the template release — `sdypy-io` 0.4.0 declares `requires-python >=3.10`
      (the floor is 3.13).
- [x] First hub release made by the canonical workflow (`one-step-release`):
      umbrella 0.7.0, 2026-11-17.
- [x] Each sibling adopts the hub's workflows (`align-sibling-test-workflow`):
      copies `release-and-publish-to-pypi.yml` verbatim, copies
      `tools/templates/python-package.yml` and fills its package-specific
      block, and declares a `test` extra that `dev` references. Done
      2026-12-07 (EMA #36, FRF #14, io #10, model #13, excitation #9, view #10);
      the first `sibling-conformance.yml` run reports all six conforming.
- [ ] Optional: a `v*` tag ruleset on each repository, so a hand-pushed tag is
      refused as well as ignored.
- [ ] Protect `main` on `sdypy/sdypy` (required checks: Testing, Docs; PRs
      required; the release workflow needs a bypass). On hold while active work
      lands, decided 2026-11-17.
- [ ] `sdypy-FRF` 0.4.0 on PyPI still has its Documentation URL pointing to
      `pyfrf.readthedocs.io`, and the hub docs (`docs/source/packages.rst`,
      `index.rst`) still say "built on the upstream pyFRF library". Both predate
      `frf-not-a-shim`; fix the sibling's `project.urls` in its next release and
      the hub text in a docs PR.
- [x] After releases land: fresh-venv `pip install sdypy` runs the conformance
      tests green (`test_public_api`, `test_namespace_conformance` flip green).
      Green on 2026-11-06; `test_nomenclature` stayed red then. On 2026-11-17
      only the `view` case is still red, see § C.
- [ ] Register `sdypy-FRF`, `sdypy-excitation`, `sdypy-view` on Read the Docs;
      rebuild the stale `sdypy-model` RTD site; decide the `sdypy.org` domain.

### B. Ratify SEP status (governance)
Acceptance: SEP 2/3/5 show `:Status: Accepted` with a `:Resolution:` line, after
recorded team sign-off.

These flips are now gated by `tools/check_seps.py` (see § sep-governance): a
`Draft → Accepted` flip that omits `:Resolution:` fails CI, and the checker runs
before the index generator so the error is a named violation rather than a
traceback. The gate makes the flips safe to perform; it does not perform them —
they stay team-gated.

- [ ] Team sign-off on the curated `__all__` lists and the project-lead
      decisions of 2026-06-12 (view helpers public; FEM material parameters
      unified on `young_modulus`/`poisson_ratio`/`density`; SEP 2 table extended
      with `frf_form` + material params; umbrella `__all__` with eager
      star-import). Gate before the Bucket A releases.
- [ ] Flip `docs/seps/sep-0002.rst` (SEP 2, public API) `Draft` → `Accepted` + `:Resolution:`.
- [ ] Flip `docs/seps/sep-0003.rst` (SEP 3, namespace) `Draft` → `Accepted` + `:Resolution:`.
- [ ] Flip `docs/seps/sep-0005.rst` (SEP 5, sep005) `Draft` → `Accepted` + `:Resolution:`.
- [ ] Rebuild the SEP index (`python docs/seps/tools/build_index.py`).
- [ ] Agree on the revised SEP 4 (package content roadmap, December 2026) and
      settle the open points in its issues (per-package priority lists). SEP 4
      stays `Draft`: it is a living roadmap, and its content has no spec delta.

### C. Align sibling nomenclature with SEP 2 (org-wide)
Acceptance: every name below is available under its canonical spelling, the
divergent name still works and emits `DeprecationWarning`, and positional
callers are unaffected. Established by the `extend-sep2-nomenclature` change;
the contract is `openspec/specs/public-api/spec.md`, not this list.

This inventory is **derived from `tools/check_nomenclature.py` output**, not
asserted independently of it — per the `public-api` spec, a name the checker no
longer reports is dropped from the list. Baseline at the
`canonicalize-sep2-migration-map` change, audited against the **installed**
(published) packages: EMA 0.29.1 → 27 findings, model 0.1.5 → 82, view 0.

**Audit the installed package, not a local clone.** The local `../sdypy-model`
checkout is at 0.1.2 and its `acoustic_external` sources are untracked and
absent, so auditing it reports 68 findings and silently misses 16 — including
every `frequency` site. `../sdypy-EMA` is faithful (identical output either
way), but the model discrepancy is why the counts above are taken from the
installed distributions.

All six first-level packages are checked: EMA 0.29.1 → 27, io 0.4.0 → 0,
FRF 0.1.0 → 0, excitation 0.1.1 → 0, view 0.1.6 → 0, model 0.1.5 → 82.

**A zero for a shim package is vacuous.** `sdypy-excitation` contains no code of
its own: it is a single `__init__.py` that does `from pyExSi import *`.
`sdypy-FRF` was a shim over pyFRF until 0.4.0; it now carries pyFRF's code, so
its zero is real (`frf-not-a-shim`). `sdypy-io` re-exports `pyuff`,
`lvm_read` and `pyMRAW` as module aliases beside its own `sfmov`. The names a
caller actually touches therefore come from the backend distributions, which the
checker cannot reach: it resolves one portion under `sdypy/`, and the backend is
not there.

SEP 2 binds a backend class or function that a first-level package re-exports
(for example the pyExSi functions re-exported by `sdypy-excitation`); backend names that are
not re-exported are out of scope. The checker cannot reach a backend, so these
renames are verified by the backend's own tests, not by `check_nomenclature.py`.
Whether a star-import shim should republish everything the backend exposes is a
shim-curation question for the `public-api` spec, not a nomenclature one.

- [x] `sdypy-EMA` (27 findings): `nat_freq` → `natural_freq` (public attribute of `Model` —
      needs a class-level `__getattr__` shim, not a plain assignment); `nat_xi` and
      `pole_xi` → `damping_ratio` (`Model.select_closest_poles`, `Model.get_poles`);
      `phi` → `mode_shape` (`Model.get_constants` — a genuine mode shape, but the
      checker no longer reports a bare `phi`, so this one is `manual`; `MAC`/`MSF`/`MCF`
      keep `phi_X`/`phi_A`/`phi` as a recorded SEP 2 exception);
      `lower`/`upper`/`f_lower`/`f_upper` → `freq_lower`/`freq_upper` (`Model.__init__`,
      `Model.get_constants`); `frf_type` → `frf_form` (`Model.__init__`,
      `Model.read_uff`, `LSFD`, `LSFD_old`, `LSFD_proportional`);
      `FRF_ind`/`lower_ind`/`upper_ind`/`pole_ind` → the `_idx` spellings.
      Done in sdypy-EMA 0.32.0; `pole_xi` became `pole_damping_ratio`, a new name
      for the SEP 2 pending-terms ledger. `check_nomenclature.py` reports 0.
- [x] `sdypy-model` (82 findings): `nat_freq` → `natural_freq` (`Beam.solve`,
      `Tetrahedron.solve`); `K`/`M` → `stiffness_matrix`/`mass_matrix` (`Beam.assemble`,
      `Shell.construct_global_matrices`, `solve_eigenvalue`, `lump_mass_matrix`);
      `org`/`conec` → `nodes`/`elements` (`Beam`, `Tetrahedron`, `construct_loce`);
      `n` → `n_modes` (`Beam.solve`); `E`/`Young` → `young_modulus`, `nu`/`Poisson` →
      `poisson_ratio`, `rho`/`ro`/`Density` → `density` (`Shell`, `Tetrahedron`,
      `MITC4_element`, `MITC4_global`, `H_matrix`, `get_constitutive_tensor`,
      `matrices_k_e_timoshenko`); `derivative_E_ind`/`derivative_ro_ind`/`eig_ind` →
      the `_idx` spellings (`Tetrahedron.matrix_derivative`, `Tetrahedron.S_matrix`).
      The bare uppercase parameters `I`, `A`, `J` and `EI` each need a descriptive
      snake_case name of the maintainer's choosing: SEP 2 has no canonical entry for
      them, so the checker reports the snake_case violation without proposing a
      replacement. In particular `EI` (`matrices_k_e`, `Beam`) is a scalar bending
      rigidity (E·I), **not** a stiffness matrix — SEP 2's `stiffness_matrix` row
      explicitly disclaims it.
      Done in sdypy-model 0.3.0 (`sep2-renames` change in sdypy-model); `I`, `J`,
      `EI` became `area_moment`, `jacobian`, `bending_stiffness`, new names for the
      SEP 2 pending-terms ledger. `check_nomenclature.py` reports 0.
- [x] `sdypy-model`, `acoustic_external` and `mesh` (16 further findings, present in the
      published 0.1.5 but absent from the local 0.1.2 checkout): `frequency` → `freq`
      (`AcousticExternalProblem.__init__`, `Body.__init__`, and three more sites);
      `rho` → `density`; `n` → `n_<plural>`; and the bare
      uppercase parameters `N`, `R`, `G`, which need maintainer-chosen descriptive
      names as `I`/`A`/`J` above do. Done in sdypy-model 0.3.0 (`N`, `R`, `G` became
      `shape_functions`, `rotation_matrix`, `greens_function`).
- [x] `pyFRF` (backend of `sdypy-FRF`, re-exported `FRF`): `frf_type` → `frf_estimator`
      (`FRF.__init__` and the instance attribute); `type` → `frf_estimator` and `form` →
      `frf_form` (`FRF.get_FRF`). Done in pyFRF 1.5.0 and `sdypy-FRF` 0.3.0 by the
      `canonicalize-frf-estimator` change; verified by pyFRF `tests/test_deprecations.py`.
- [ ] `sdypy-view` (1 finding, new in 0.2.0; still reported by the `pypi_artifacts`
      gate on 2026-11-17): the bare uppercase parameter `R` of
      `Plotter3D.add_camera_poses` needs a descriptive snake_case name, as `N`/`G` above.
- [ ] `sdypy-io`, `sdypy-FRF`, `sdypy-excitation`: nothing to do — all three
      report zero.
- [x] Core repo follow-up: `tests/test_interop.py` reads `natural_freq`, not
      `nat_freq`.
- [ ] Umbrella 0.6.0 shipped with `test_nomenclature` red for EMA, view and model
      (decided 2026-11-06): the failures are sibling names, which an umbrella release
      neither causes nor fixes. EMA 0.32.0 and model 0.3.0 now pass; the gate is
      green again once `sdypy-view` is done.
- [ ] Every rename keeps its alias through all of v1.x; removal is gated at v2.0 by the
      SEP 2 deprecation policy.

### D. PR template and checker invocation (deferred)
Acceptance: the declaration line exists in a PR template that contributors
actually see, and a decision is recorded on whether `check_nomenclature.py`
runs automatically.

Established by the `add-sep2-term-governance` change, which deliberately left
these out of scope.

- [ ] No PR or issue template exists in the umbrella, in any of the six
      siblings, or in `sdypy_template_project`. The "new public names introduced
      by this PR" declaration line belongs in one. Creating it touches the
      `sibling-package-template` capability (§ *Repository scaffolding*) and all
      six sibling repos.
- [ ] `tools/check_nomenclature.py` is never run automatically: the umbrella
      `docs.yml` excludes it by design, and no sibling CI invokes it. It is run
      by hand against a clone. Decide whether that stays true.
- [x] The *SEP 2 pending terms* issue convention is used: the first one, issue
      #43, is open (2026-11-17). It closes with the amendment PR.
- [ ] Generating the author's declaration from a public-name diff would automate
      the one step that is currently pure discipline. Revisit once the human
      path has been used a few times.

**Out of scope, tracked elsewhere.** How the rules defined here propagate to the
sibling namespace packages is being solved centrally, not in this repo.
