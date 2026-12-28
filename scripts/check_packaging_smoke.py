from __future__ import annotations

import os
import stat
import subprocess
import tempfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path
from typing import cast
from venv import EnvBuilder


def _run(command: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    subprocess.run(command, cwd=cwd, env=env, check=True)


def _check_wheel(wheel_path: Path, expected_version: str) -> None:
    dist_info = f"python_docker_service_template-{expected_version}.dist-info/"
    required = {"template_service/__init__.py", *(f"{dist_info}{name}" for name in ("METADATA", "WHEEL", "RECORD"))}
    with zipfile.ZipFile(wheel_path) as wheel:
        names = wheel.namelist()
        if len(names) != len(set(names)) or not required.issubset(names):
            raise RuntimeError("wheel contains duplicate or missing files")
        for info in wheel.infolist():
            name = info.filename
            parts = name.rstrip("/").split("/")
            if (
                any(part in {"", ".", ".."} for part in parts)
                or "\\" in name
                or stat.S_ISLNK(info.external_attr >> 16)
                or any(part.endswith(".dist-info") for part in parts[1:])
                or not name.startswith(("template_service/", dist_info))
            ):
                raise RuntimeError(f"wheel contains unexpected or unsafe file: {name}")
        metadata = BytesParser().parsebytes(wheel.read(f"{dist_info}METADATA"))
        if metadata.get("Name") != "python-docker-service-template" or metadata.get("Version") != expected_version:
            raise RuntimeError("wheel metadata does not match project name and version")


def _check_installed_wheel(workdir: Path, venv_python: Path, executable: Path, expected_version: str) -> None:
    smoke_dir = workdir / "smoke"
    smoke_dir.mkdir()
    smoke_env = {**os.environ, "PYTHONSAFEPATH": "1"}
    for variable in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
        smoke_env.pop(variable, None)
    _run([str(venv_python), "-c", "import template_service"], cwd=smoke_dir, env=smoke_env)
    _run([str(executable), "--help"], cwd=smoke_dir, env=smoke_env)
    version_result = subprocess.run(
        [str(executable), "--version"], capture_output=True, check=True, text=True, cwd=smoke_dir, env=smoke_env
    )
    if version_result.stdout.strip() != expected_version:
        raise RuntimeError(
            f"installed CLI version {version_result.stdout.strip()!r} does not match {expected_version!r}"
        )
    _run([str(executable), "health"], cwd=smoke_dir, env=smoke_env)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    metadata = cast(dict[str, object], tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8")))
    project = metadata.get("project")
    if not isinstance(project, dict) or not isinstance(project.get("version"), str):
        raise RuntimeError("pyproject.toml must declare [project].version")
    expected_version = cast(str, project["version"])

    with tempfile.TemporaryDirectory(prefix="template-service-packaging-") as tmp:
        workdir = Path(tmp)
        dist_dir = workdir / "dist"
        venv_dir = workdir / "venv"
        constraints_file = workdir / "runtime-constraints.txt"

        _run(["uv", "build", "--wheel", "--out-dir", str(dist_dir), "--no-build-logs", str(repo_root)])

        wheel_files = sorted(dist_dir.glob("*.whl"))
        if len(wheel_files) != 1:
            raise RuntimeError(f"expected exactly one wheel, found {len(wheel_files)} in {dist_dir}")

        _check_wheel(wheel_files[0], expected_version)
        EnvBuilder(with_pip=False, clear=True).create(venv_dir)
        executable = venv_dir / "bin" / "template-service"
        venv_python = venv_dir / "bin" / "python"
        if not venv_python.is_file():
            raise RuntimeError(f"venv python not found: {venv_python}")

        _run(
            [
                "uv",
                "export",
                "--locked",
                "--no-dev",
                "--no-emit-project",
                "--no-emit-workspace",
                "--no-emit-local",
                "--no-header",
                "--no-annotate",
                "--no-hashes",
                "--no-editable",
                "--output-file",
                str(constraints_file),
            ],
            cwd=repo_root,
        )
        install_env = {**os.environ, "UV_LINK_MODE": "copy"}
        _run(
            [
                "uv",
                "pip",
                "install",
                "--python",
                str(venv_python),
                "--constraint",
                str(constraints_file),
                str(wheel_files[0]),
            ],
            env=install_env,
        )
        _check_installed_wheel(workdir, venv_python, executable, expected_version)

    print("packaging smoke passed: wheel built, installed, CLI version, help and health ran")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
