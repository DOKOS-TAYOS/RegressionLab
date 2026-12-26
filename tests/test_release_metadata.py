"""Release metadata consistency tests."""

import re
import tomllib
from pathlib import Path

from config import __version__

_ROOT = Path(__file__).resolve().parents[1]


def test_runtime_and_citation_versions_match_project_metadata() -> None:
    """Keep package, runtime and citation metadata synchronized."""
    project = tomllib.loads((_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    citation = (_ROOT / "CITATION.cff").read_text(encoding="utf-8")
    match = re.search(r"^version:\s*(.+)$", citation, flags=re.MULTILINE)
    assert match is not None
    assert __version__ == project["project"]["version"]
    assert match.group(1).strip().strip('"') == __version__
