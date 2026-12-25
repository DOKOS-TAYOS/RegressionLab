"""Check that installation helpers never replace existing user files or environments."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
IS_WINDOWS = os.name == "nt"


def _run_script(
    tmp_path: Path, name: str, **env_overrides: str
) -> subprocess.CompletedProcess[str]:
    extension = ".bat" if IS_WINDOWS else ".sh"
    script_name = name + extension
    shutil.copyfile(ROOT / script_name, tmp_path / script_name)
    if IS_WINDOWS:
        command = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", script_name]
    else:
        if shutil.which("bash") is None:
            pytest.skip("Bash is unavailable")
        command = ["bash", script_name]
    env = os.environ.copy()
    env.update(env_overrides)
    return subprocess.run(
        command,
        cwd=tmp_path,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )


def test_setup_preserves_invalid_existing_environment(tmp_path: Path) -> None:
    environment = tmp_path / ".venv"
    environment.mkdir()
    marker = environment / "preserve.txt"
    marker.write_text("keep", encoding="utf-8")
    result = _run_script(tmp_path, "setup")
    assert result.returncode != 0
    assert "Existing .venv is not a usable" in result.stdout
    assert marker.read_text(encoding="utf-8") == "keep"
    assert not (tmp_path / ".env").exists()


def test_install_preserves_existing_directory(tmp_path: Path) -> None:
    if shutil.which("git") is None:
        pytest.skip("Git is unavailable")
    existing = tmp_path / "regressionlab"
    existing.mkdir()
    marker = existing / "user-data.txt"
    marker.write_text("keep", encoding="utf-8")
    result = _run_script(tmp_path, "install")
    assert result.returncode != 0
    assert "already exists and has not been changed" in result.stdout
    assert marker.read_text(encoding="utf-8") == "keep"
    assert not (existing / ".venv").exists()


@pytest.mark.skipif(IS_WINDOWS, reason="Unix interpreter selection")
def test_unix_setup_rejects_missing_explicit_interpreter(tmp_path: Path) -> None:
    result = _run_script(
        tmp_path, "setup", REGRESSIONLAB_PYTHON=str(tmp_path / "missing-python")
    )
    assert result.returncode != 0
    assert "REGRESSIONLAB_PYTHON must name" in result.stdout
    assert not (tmp_path / ".venv").exists()


@pytest.mark.skipif(IS_WINDOWS, reason="Unix symlink handling")
def test_unix_setup_does_not_use_python_outside_project_venv(tmp_path: Path) -> None:
    bin_dir = tmp_path / ".venv" / "bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "python").symlink_to(sys.executable)
    result = _run_script(tmp_path, "setup")
    assert result.returncode != 0
    assert "Existing .venv is not a usable" in result.stdout
    assert not (tmp_path / ".env").exists()


@pytest.mark.skipif(IS_WINDOWS, reason="Unix symlink handling")
def test_unix_setup_does_not_modify_linked_environment(tmp_path: Path) -> None:
    shared = tmp_path / "shared"
    shared.mkdir()
    marker = shared / "preserve.txt"
    marker.write_text("keep", encoding="utf-8")
    (tmp_path / ".venv").symlink_to(shared, target_is_directory=True)
    result = _run_script(tmp_path, "setup")
    assert result.returncode != 0
    assert ".venv is a symbolic link" in result.stdout
    assert marker.read_text(encoding="utf-8") == "keep"
