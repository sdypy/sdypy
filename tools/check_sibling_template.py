"""Repo-layer conformance checker for the sibling-package-template spec.

Audits a first-level sdypy namespace package working clone against the
template contract (openspec/specs/sibling-package-template/spec.md):
root-file hygiene, pyproject shape, workflow files (the test workflow
compared with the hub's template outside its package-specific block, the
release workflow copied verbatim from the hub), the __init__.py
version-derivation pattern, the agent on-ramp files (AGENTS.md, CLAUDE.md,
openspec/config.yaml) copying the hub's shared blocks verbatim, and the
supported Python set (SPEC 0), including the Read the Docs Python.

With --python-only it checks just the Python set (floor, classifiers, the
versions named in any workflow, the Read the Docs Python) in any repository,
without an sdypy/ portion: the mode for the consortium's backend libraries.

Usage:
    python tools/check_sibling_template.py --path <sibling-clone-dir>
    python tools/check_sibling_template.py --python-only --path <any-clone-dir>

Exits 0 when the clone conforms; exits 1 and prints every violation found
otherwise; exits 2 when it cannot check (not a directory, no single portion).
The weekly sibling-conformance workflow relies on these codes. Requires Python >= 3.11 (tomllib).
"""
import argparse
import itertools
import re
import sys
import tomllib
from pathlib import Path

# The supported Python set follows Scientific Python's SPEC 0
# (https://scientific-python.org/specs/spec-0000/): every stable minor version
# released less than three years ago for which the current NumPy and SciPy
# publish wheels. This is the set's one declaration (every other requirement
# refers to it); the hub maintainer keeps it current at each SPEC 0 quarterly
# drop and once NumPy and SciPy ship wheels for a new CPython minor - it is
# hand-maintained on purpose, not derived from today's date, so the checker's
# verdict does not change with the calendar (design.md Decision 4).
SUPPORTED_PYTHON = {"3.13", "3.14", "3.15"}
PYTHON_FLOOR = min(SUPPORTED_PYTHON, key=lambda v: tuple(int(p) for p in v.split(".")))

FORBIDDEN_ROOT_FILES = (
    "setup.py",
    "setup.cfg",
    ".travis.yml",
    "sync_version.py",
)
TEST_WORKFLOW = "python-package.yml"
RELEASE_WORKFLOW = "release-and-publish-to-pypi.yml"
TEST_WORKFLOW_TEMPLATE = Path("tools") / "templates" / TEST_WORKFLOW
MIN_ACTION_MAJORS = {"actions/checkout": 7, "actions/setup-python": 7}

# Comment lines delimiting the one package-specific block of the test
# workflow; the hub owns the file outside them, the package owns the inside.
BLOCK_START = "# >>> package-specific"
BLOCK_END = "# <<< package-specific"

# Marker comments delimiting the hub's shared blocks (design.md Decision 1).
# Matched as a substring of their line, not the whole line, since the
# config.yaml marker carries a trailing note the checker does not care about.
AGENTS_LINKS_START = "<!-- >>> sdypy hub links -->"
AGENTS_LINKS_END = "<!-- <<< sdypy hub links -->"
SHARED_RULES_START = "# >>> shared rules from the sdypy hub"
SHARED_RULES_END = "# <<< shared rules"

# The hub's own root, resolved from this file's location - never from the
# working directory, so the checker gives the same verdict regardless of where
# it is invoked from (spec: *Read the hub's files relative to the checker*).
HUB_ROOT = Path(__file__).resolve().parents[1]


def find_package_name(root):
    """The single portion directory under sdypy/ names the package."""
    portions = [
        p.name
        for p in (root / "sdypy").iterdir()
        if p.is_dir() and not p.name.startswith(("_", "."))
    ] if (root / "sdypy").is_dir() else []
    if len(portions) != 1:
        return None
    return portions[0]


def check_root_hygiene(root, violations):
    for name in FORBIDDEN_ROOT_FILES:
        if (root / name).exists():
            violations.append("root: forbidden file present: %s" % name)
    for req in root.glob("requirements*.txt"):
        violations.append("root: forbidden file present: %s" % req.name)
    if (root / "sdypy" / "__init__.py").exists():
        violations.append(
            "namespace: sdypy/__init__.py present - portions must be native "
            "PEP 420 (namespace-packaging spec)"
        )


def check_pyproject(root, pkg, violations):
    pp_path = root / "pyproject.toml"
    if not pp_path.is_file():
        violations.append("pyproject: pyproject.toml missing")
        return
    try:
        data = tomllib.loads(pp_path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        violations.append("pyproject: unparseable: %s" % exc)
        return

    backend = data.get("build-system", {}).get("build-backend")
    if backend != "hatchling.build":
        violations.append("pyproject: build-backend is %r, expected 'hatchling.build'" % backend)

    project = data.get("project", {})
    dist_name = "sdypy-%s" % pkg

    if project.get("name") != dist_name:
        violations.append("pyproject: project name is %r, expected %r" % (project.get("name"), dist_name))
    if "version" in project.get("dynamic", []):
        violations.append("pyproject: version is dynamic - must be a literal in [project]")
    elif not re.fullmatch(r"\d+\.\d+\.\d+", str(project.get("version", ""))):
        violations.append("pyproject: [project] version is %r, expected a literal X.Y.Z" % project.get("version"))

    check_python_metadata(project, violations)

    lic = project.get("license")
    lic_text = lic.get("text") if isinstance(lic, dict) else lic
    if lic_text != "MIT":
        violations.append("pyproject: license is %r, expected 'MIT'" % (lic,))

    classifiers = project.get("classifiers", [])
    mit_classifier = "License :: OSI Approved :: MIT License"
    if lic_text == "MIT":
        for c in classifiers:
            if c.startswith("License ::") and c != mit_classifier:
                violations.append("pyproject: classifier %r contradicts the MIT license - remove it" % c)
    if not isinstance(lic, str) and mit_classifier not in classifiers:
        violations.append("pyproject: missing '%s' classifier" % mit_classifier)
    if not any(c.startswith("Development Status ::") for c in classifiers):
        violations.append("pyproject: missing a 'Development Status' classifier")

    urls = {k.lower(): v for k, v in project.get("urls", {}).items()}
    for key in ("homepage", "source"):
        url = urls.get(key, "")
        if dist_name.lower() not in url.lower():
            violations.append(
                "pyproject: urls.%s is %r - must point at the package's own "
                "repository (%s)" % (key, url or None, dist_name)
            )

    extras = project.get("optional-dependencies", {})
    for extra in ("docs", "test", "dev"):
        if extra not in extras:
            violations.append("pyproject: optional-dependencies missing %r extra" % extra)
    # Extras the dev extra pulls in by self-reference, e.g. 'sdypy-FRF[test,examples]'.
    dev_extras = set()
    for dep in extras.get("dev", []):
        name, _, rest = dep.replace(" ", "").lower().partition("[")
        if name == dist_name.lower() and rest:
            dev_extras.update(rest.split("]")[0].split(","))
    for extra in ("docs", "test"):
        if "dev" in extras and extra not in dev_extras:
            violations.append("pyproject: dev extra must reference '%s[%s]'" % (dist_name, extra))

    hatch_targets = data.get("tool", {}).get("hatch", {}).get("build", {}).get("targets", {})
    # Must be the namespace ROOT: packages = ["sdypy/<pkg>"] makes hatchling
    # strip the sdypy/ prefix and ship <pkg>/ at the wheel top level.
    if hatch_targets.get("wheel", {}).get("packages") != ["sdypy"]:
        violations.append(
            "pyproject: [tool.hatch.build.targets.wheel] packages must be "
            "['sdypy'], got %r" % (hatch_targets.get("wheel", {}).get("packages"),)
        )
    if not hatch_targets.get("sdist", {}).get("include"):
        violations.append("pyproject: [tool.hatch.build.targets.sdist] must declare an explicit include allow-list")

    readme = project.get("readme")
    readme_file = readme.get("file") if isinstance(readme, dict) else readme
    if not readme_file or not (root / readme_file).is_file():
        violations.append("pyproject: readme field %r does not match a file in the repo root" % readme_file)


def check_python_metadata(project, violations):
    expected_floor = ">=%s" % PYTHON_FLOOR
    if project.get("requires-python") != expected_floor:
        violations.append(
            "pyproject: requires-python is %r, expected %r"
            % (project.get("requires-python"), expected_floor)
        )
    declared = {
        m.group(1)
        for c in project.get("classifiers", [])
        for m in [re.fullmatch(r"Programming Language :: Python :: (3\.\d+)", c)]
        if m
    }
    if declared != SUPPORTED_PYTHON:
        violations.append(
            "pyproject: Python classifiers %s do not match the supported set %s"
            % (sorted(declared), sorted(SUPPORTED_PYTHON))
        )


def check_readthedocs_python(root, violations):
    # Read the Docs accepts several file names; a repository without one has
    # no hosted docs build to check.
    for name in ("readthedocs.yaml", ".readthedocs.yaml", "readthedocs.yml", ".readthedocs.yml"):
        path = root / name
        if path.is_file():
            break
    else:
        return
    # build.tools.python is the only "python:" key that carries a version
    # (the top-level python: block holds install steps).
    m = re.search(r"^\s+python:\s*['\"]?(3\.\d+)['\"]?\s*$", path.read_text(encoding="utf-8"), re.M)
    found = m.group(1) if m else None
    if found != PYTHON_FLOOR:
        violations.append(
            "%s: build.tools.python is %r, expected the oldest supported version %r"
            % (name, found, PYTHON_FLOOR)
        )


def check_python_only(root, violations):
    pp_path = root / "pyproject.toml"
    if not pp_path.is_file():
        violations.append("pyproject: pyproject.toml missing")
    else:
        try:
            data = tomllib.loads(pp_path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            violations.append("pyproject: unparseable: %s" % exc)
        else:
            check_python_metadata(data.get("project", {}), violations)
    # Backends name their test workflow differently, so read every workflow.
    workflows_dir = root / ".github" / "workflows"
    tested = set()
    if workflows_dir.is_dir():
        for f in sorted(workflows_dir.iterdir()):
            if f.suffix in (".yml", ".yaml"):
                tested |= set(re.findall(r"['\"](3\.\d+)['\"]", f.read_text(encoding="utf-8")))
    if not SUPPORTED_PYTHON <= tested:
        violations.append(
            "workflows: tested Python versions %s do not cover the supported set %s"
            % (sorted(tested), sorted(SUPPORTED_PYTHON))
        )
    check_readthedocs_python(root, violations)


def _workflow_text(path):
    return path.read_text(encoding="utf-8") if path.is_file() else None


def check_action_versions(text, label, violations):
    for action, minimum in MIN_ACTION_MAJORS.items():
        for m in re.finditer(re.escape(action) + r"@v(\d+)", text):
            if int(m.group(1)) < minimum:
                violations.append(
                    "%s: %s@v%s is below the required @v%d"
                    % (label, action, m.group(1), minimum)
                )


def _hub_test_template():
    """The hub's test workflow template, which every sibling copies."""
    path = HUB_ROOT / TEST_WORKFLOW_TEMPLATE
    return path.read_text(encoding="utf-8") if path.is_file() else None


def _split_block(text):
    """Split workflow text around its package-specific block.

    Returns ``(outside, problem)``: `outside` is the list of ``(line number,
    line)`` pairs with the block's content removed (the marker lines stay), or ``None`` when the
    text does not hold exactly one start marker followed by one end marker,
    in which case `problem` says what is wrong.
    """
    lines = _normalise(text).split("\n")
    starts = [i for i, line in enumerate(lines) if line.strip() == BLOCK_START]
    ends = [i for i, line in enumerate(lines) if line.strip() == BLOCK_END]
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        return None, (
            "needs exactly one package-specific block, a line '%s' followed by a "
            "line '%s' (found %d start and %d end marker lines)"
            % (BLOCK_START, BLOCK_END, len(starts), len(ends))
        )
    numbered = list(enumerate(lines, start=1))
    return numbered[: starts[0] + 1] + numbered[ends[0]:], None


def check_test_workflow(workflows_dir, violations, template_text=None):
    """*Canonical test workflow*: the hub's template outside its block.

    A sibling's file equals tools/templates/python-package.yml, line endings
    aside, except between the two marker lines. `template_text` overrides the
    hub's file (tests).
    """
    for stale in ("pytest.yaml", "pytest.yml"):
        if (workflows_dir / stale).exists():
            violations.append("workflows: stale test workflow present: %s" % stale)
    text = _workflow_text(workflows_dir / TEST_WORKFLOW)
    if text is None:
        violations.append("workflows: %s missing" % TEST_WORKFLOW)
        return
    label = "workflows/%s" % TEST_WORKFLOW
    check_action_versions(text, label, violations)
    template = template_text if template_text is not None else _hub_test_template()
    if template is None:
        violations.append("%s: the hub's template could not be read, so the file is unchecked" % label)
        return
    expected, problem = _split_block(template)
    if expected is None:
        violations.append("%s: the hub's template %s, so the file is unchecked" % (label, problem))
        return
    actual, problem = _split_block(text)
    if actual is None:
        violations.append("%s: %s" % (label, problem))
        return
    for got, want in itertools.zip_longest(actual, expected, fillvalue=(None, None)):
        if got[1] != want[1]:
            where = ("line %d" % got[0]) if got[0] is not None else "the end of the file"
            violations.append(
                "%s: differs from the hub's template outside the package-specific "
                "block, first at %s:\n      - template: %s\n      + sibling : %s"
                % (label, where,
                   "<end of file>" if want[1] is None else want[1],
                   "<end of file>" if got[1] is None else got[1])
            )
            return


def _hub_release_workflow():
    """The hub's release workflow, the one every sibling copies verbatim."""
    path = HUB_ROOT / ".github" / "workflows" / RELEASE_WORKFLOW
    return path.read_text(encoding="utf-8") if path.is_file() else None


def _normalise(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def check_release_workflow(workflows_dir, violations, hub_text=None):
    """*Canonical release workflow*: the hub's file, copied verbatim.

    The hub's copy is the only home of the release procedure (bump, tag,
    guard, publish), so a sibling's copy is compared with it character for
    character, line endings aside. `hub_text` overrides the hub's file (tests).
    """
    if workflows_dir.is_dir():
        for f in workflows_dir.iterdir():
            if re.match(r"release.*_.*", f.name):
                violations.append("workflows: underscore-named release workflow present: %s" % f.name)
    text = _workflow_text(workflows_dir / RELEASE_WORKFLOW)
    if text is None:
        violations.append("workflows: %s missing" % RELEASE_WORKFLOW)
        return
    label = "workflows/%s" % RELEASE_WORKFLOW
    if "sync_version" in text:
        violations.append("%s: contains a version-sync step" % label)
    hub = hub_text if hub_text is not None else _hub_release_workflow()
    if hub is None:
        violations.append("%s: the hub's copy could not be read, so the copy is unchecked" % label)
    elif _normalise(text) != _normalise(hub):
        violations.append("%s: differs from the hub's release workflow (copy it verbatim)" % label)


def check_init_version(root, pkg, violations):
    init = root / "sdypy" / pkg / "__init__.py"
    if not init.is_file():
        violations.append("init: sdypy/%s/__init__.py missing" % pkg)
        return
    text = init.read_text(encoding="utf-8")
    label = "sdypy/%s/__init__.py" % pkg
    if not re.search(r"""version\(\s*["']sdypy-%s["']\s*\)""" % re.escape(pkg), text):
        violations.append("%s: __version__ must derive from importlib.metadata.version('sdypy-%s')" % (label, pkg))
    if "PackageNotFoundError" not in text or "0+unknown" not in text:
        violations.append("%s: missing PackageNotFoundError -> '0+unknown' fallback" % label)
    if re.search(r"""^__version__\s*=\s*["']\d""", text, re.M):
        violations.append("%s: hard-coded __version__ literal present" % label)


def extract_marker_block(text, start_marker, end_marker):
    """Return a marker-delimited region of `text`, markers included.

    Both markers are matched as a substring of the line they appear on - the
    shared-rules marker in `openspec/config.yaml` carries a trailing note
    ("... - edit them there") that this comparison ignores. The returned block
    runs from the start of the start marker's line to the end of the end
    marker's line, with line endings normalised to ``\\n``.

    Returns ``None`` when either marker is absent, or the end marker precedes
    the start marker.
    """
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    start_pos = normalised.find(start_marker)
    end_pos = normalised.find(end_marker)
    if start_pos == -1 or end_pos == -1 or end_pos < start_pos:
        return None
    block_start = normalised.rfind("\n", 0, start_pos) + 1
    line_end = normalised.find("\n", end_pos)
    block_end = len(normalised) if line_end == -1 else line_end
    return normalised[block_start:block_end]


def _hub_block(relative_path, start_marker, end_marker):
    """Extract a shared block from a hub file, resolved from this file."""
    path = HUB_ROOT / relative_path
    if not path.is_file():
        return None
    return extract_marker_block(path.read_text(encoding="utf-8"), start_marker, end_marker)


def check_agents_md(root, hub_block, violations):
    """*Agent instructions link to the hub's org-wide rules.*

    A `hub_block` of `None` means the hub's own `AGENTS.md` has no valid
    marker-delimited block - a hub-side regression, not a sibling problem -
    and is reported rather than silently letting every sibling pass.
    """
    if hub_block is None:
        violations.append(
            "on-ramp: hub AGENTS.md link block not found - cannot compare "
            "against it (the hub itself has no valid marker-delimited block)"
        )
        return
    path = root / "AGENTS.md"
    if not path.is_file():
        violations.append("on-ramp: AGENTS.md missing")
        return
    text = path.read_text(encoding="utf-8")
    block = extract_marker_block(text, AGENTS_LINKS_START, AGENTS_LINKS_END)
    if block is None:
        violations.append("on-ramp: AGENTS.md has no hub link block")
    elif block != hub_block:
        violations.append("on-ramp: AGENTS.md link block does not match the hub's")


def check_claude_md(root, violations):
    """*Claude Code reads AGENTS.md.*"""
    path = root / "CLAUDE.md"
    if not path.is_file():
        violations.append("on-ramp: CLAUDE.md missing")
        return
    text = path.read_text(encoding="utf-8")
    if text not in ("@AGENTS.md", "@AGENTS.md\n"):
        violations.append("on-ramp: CLAUDE.md must contain exactly '@AGENTS.md'")


def check_openspec_config(root, pkg, hub_block, violations):
    """*OpenSpec configuration carries the hub's shared rules*.

    A `hub_block` of `None` means the hub's own `openspec/config.yaml` has no
    valid marker-delimited block - a hub-side regression, not a sibling
    problem - and is reported rather than silently letting every sibling pass.
    """
    if hub_block is None:
        violations.append(
            "on-ramp: hub openspec/config.yaml shared rules block not found - "
            "cannot compare against it (the hub itself has no valid "
            "marker-delimited block)"
        )
        return
    path = root / "openspec" / "config.yaml"
    if not path.is_file():
        violations.append("on-ramp: openspec/config.yaml missing")
        return
    text = path.read_text(encoding="utf-8")
    block = extract_marker_block(text, SHARED_RULES_START, SHARED_RULES_END)
    if block is None:
        violations.append("on-ramp: openspec/config.yaml has no shared rules block")
    elif block != hub_block:
        violations.append("on-ramp: openspec/config.yaml shared rules do not match the hub's")


def check_scaffolding(root, violations):
    if not any(f.is_file() and f.name.upper().startswith("LICENSE")
               for f in root.iterdir()):
        violations.append("scaffolding: no LICENSE file at repo root")
    rtd = None
    for name in ("readthedocs.yaml", ".readthedocs.yaml", ".readthedocs.yml"):
        if (root / name).is_file():
            rtd = (root / name).read_text(encoding="utf-8")
            break
    if rtd is None:
        violations.append("scaffolding: readthedocs.yaml missing")
    elif not ("method: pip" in rtd and re.search(r"extra_requirements:\s*\n?\s*-?\s*\[?docs", rtd)):
        violations.append("scaffolding: readthedocs.yaml must install via pip with extra_requirements: [docs]")
    gi_path = root / ".gitignore"
    gi = gi_path.read_text(encoding="utf-8") if gi_path.is_file() else ""
    for pattern in ("dist", "_build", "egg-info"):
        if pattern not in gi:
            violations.append("scaffolding: .gitignore does not cover %r" % pattern)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", required=True, help="path to a sibling package working clone")
    parser.add_argument("--python-only", action="store_true",
                        help="check only the supported Python set (any repository, e.g. a backend)")
    args = parser.parse_args(argv)

    root = Path(args.path).resolve()
    if not root.is_dir():
        print("ERROR: %s is not a directory" % root)
        return 2

    if args.python_only:
        violations = []
        check_python_only(root, violations)
        if violations:
            print("%s: %d Python-set violation(s):" % (root.name, len(violations)))
            for v in violations:
                print("  - %s" % v)
            return 1
        print("%s: follows the supported Python set %s" % (root.name, sorted(SUPPORTED_PYTHON)))
        return 0

    pkg = find_package_name(root)
    if pkg is None:
        print("ERROR: could not find exactly one portion directory under %s" % (root / "sdypy"))
        return 2

    violations = []
    workflows_dir = root / ".github" / "workflows"
    check_root_hygiene(root, violations)
    check_pyproject(root, pkg, violations)
    check_test_workflow(workflows_dir, violations)
    check_release_workflow(workflows_dir, violations)
    check_init_version(root, pkg, violations)
    check_scaffolding(root, violations)
    check_readthedocs_python(root, violations)

    hub_agents_block = _hub_block("AGENTS.md", AGENTS_LINKS_START, AGENTS_LINKS_END)
    hub_rules_block = _hub_block("openspec/config.yaml", SHARED_RULES_START, SHARED_RULES_END)
    check_agents_md(root, hub_agents_block, violations)
    check_claude_md(root, violations)
    check_openspec_config(root, pkg, hub_rules_block, violations)

    name = "sdypy-%s" % pkg
    if violations:
        print("%s: %d template violation(s):" % (name, len(violations)))
        for v in violations:
            print("  - %s" % v)
        return 1
    print("%s: conforms to the sibling-package-template" % name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
