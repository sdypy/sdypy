"""Exercise the repo-layer public API checker without importing a sibling."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from check_public_api import CURATED, main  # noqa: E402


@pytest.fixture
def sibling(tmp_path):
    package = tmp_path / "sdypy" / "model"
    package.mkdir(parents=True)
    return package / "__init__.py"


def test_final_assignment_can_replace_a_placeholder(sibling, tmp_path):
    sibling.write_text(
        f"__all__ = []\n__all__: list[str] = {CURATED['model']!r}\n",
        encoding="utf-8",
    )
    assert main(["--path", str(tmp_path)]) == 0


@pytest.mark.parametrize(
    "replacement, diagnostic",
    [
        ("[]", "__all__ is empty"),
        ("get_exports()", "no literal __all__"),
    ],
)
def test_invalid_final_assignment_is_reported(
    sibling, tmp_path, capsys, replacement, diagnostic
):
    sibling.write_text(
        f"__all__ = {CURATED['model']!r}\n__all__ = {replacement}\n",
        encoding="utf-8",
    )
    assert main(["--path", str(tmp_path)]) == 1
    assert diagnostic in capsys.readouterr().out


@pytest.mark.parametrize("exports", [["Beam", 1], [[]]])
def test_non_string_entries_are_reported(sibling, tmp_path, capsys, exports):
    sibling.write_text(f"__all__ = {exports!r}\n", encoding="utf-8")
    assert main(["--path", str(tmp_path)]) == 1
    assert "__all__ entries must be strings" in capsys.readouterr().out
