from __future__ import annotations

import subprocess
import sys
import zipfile
from pathlib import Path
from typing import cast
from venv import EnvBuilder

import pytest
from scripts import check_packaging_smoke


def _fake_wheel(path: Path, extra: str | None = None) -> None:
    dist = "python_docker_service_template-0.6.0.dist-info/"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("template_service/__init__.py", "")
        archive.writestr(dist + "METADATA", "Name: python-docker-service-template\nVersion: 0.6.0\n")
        for name in ("WHEEL", "RECORD"):
            archive.writestr(dist + name, "")
        if extra:
            archive.writestr(extra, "")


def test_wheel_accepts_package_and_matching_metadata(tmp_path: Path) -> None:
    wheel = tmp_path / "example.whl"
    _fake_wheel(wheel)
    check_packaging_smoke._check_wheel(wheel, "0.6.0")


@pytest.mark.parametrize(
    "extra",
    ["other.py", "unrelated.dist-info/payload", "template_service/../other.py", "template_service/other.dist-info/x"],
)
def test_wheel_rejects_outside_payload(tmp_path: Path, extra: str) -> None:
    wheel = tmp_path / "example.whl"
    _fake_wheel(wheel, extra)
    with pytest.raises(RuntimeError):
        check_packaging_smoke._check_wheel(wheel, "0.6.0")


def test_version_nonzero_is_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    executable = tmp_path / "cli"
    executable.write_text('#!/bin/sh\nprintf "0.6.0\\n"\nexit 7\n', encoding="utf-8")
    executable.chmod(0o755)
    monkeypatch.setattr(check_packaging_smoke, "_run", lambda *_args, **_kwargs: None)
    with pytest.raises(subprocess.CalledProcessError) as error:
        check_packaging_smoke._check_installed_wheel(tmp_path, Path(sys.executable), executable, "0.6.0")
    assert error.value.returncode == 7
    assert cast(object, error.value.stdout) == "0.6.0\n"


def test_installed_import_executes_module(tmp_path: Path, capfd: pytest.CaptureFixture[str]) -> None:
    venv = tmp_path / "venv"
    EnvBuilder(with_pip=False).create(venv)
    python = venv / "bin" / "python"
    package = (
        venv / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages" / "template_service"
    )
    package.mkdir()
    (package / "__init__.py").write_text("raise RuntimeError('import executed')\n", encoding="utf-8")
    check_packaging_smoke._run(
        [str(python), "-I", "-c", "import importlib.util; assert importlib.util.find_spec('template_service')"],
        cwd=tmp_path,
    )
    with pytest.raises(subprocess.CalledProcessError) as error:
        check_packaging_smoke._check_installed_wheel(tmp_path, python, tmp_path / "cli", "0.6.0")
    assert error.value.returncode != 0
    assert "import executed" in capfd.readouterr().err
