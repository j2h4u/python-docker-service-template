import json
from pathlib import Path

import pytest
from scripts.check_mutation_gate import check_mutation_gate
from scripts.check_supply_chain_pins import _check_action_refs, _check_container_refs
from scripts.crap_gate import main as crap_gate_main


def test_supply_chain_pin_check_rejects_dash_uses_steps(tmp_path: Path) -> None:
    workflow_dir = tmp_path / ".github" / "workflows"
    workflow_dir.mkdir(parents=True)
    (workflow_dir / "ci.yml").write_text(
        f"""
name: CI
jobs:
  test:
    steps:
      - uses: example/action@main
      - uses: example/action@v1.2.3
      - uses: example/action@{"a" * 39}
      - uses: example/action@{"b" * 40}
""",
        encoding="utf-8",
    )

    errors = _check_action_refs(tmp_path)

    assert len(errors) == 3
    assert all(any(f"example/action@{ref}" in error for error in errors) for ref in ("main", "v1.2.3", "a" * 39))


def test_supply_chain_pin_check_rejects_quoted_uses_refs(tmp_path: Path) -> None:
    workflow_dir = tmp_path / ".github" / "workflows"
    workflow_dir.mkdir(parents=True)
    (workflow_dir / "ci.yml").write_text(
        """
name: CI
jobs:
  test:
    steps:
      - uses: "example/action@main"
""",
        encoding="utf-8",
    )

    errors = _check_action_refs(tmp_path)

    assert any("example/action@main" in error for error in errors)


def test_supply_chain_pin_check_validates_container_references(tmp_path: Path) -> None:
    deploy = tmp_path / "deploy"
    deploy.mkdir()
    (tmp_path / "Dockerfile").write_text(
        "FROM --platform=$BUILDPLATFORM python:3.15-slim AS mutable\nFROM python@sha256:abcd AS short\n",
        encoding="utf-8",
    )
    (deploy / "Dockerfile").write_text(
        f"FROM python@sha256:{'a' * 64} AS build-stage\n"
        "FROM scratch\nCOPY --from=build-stage /a /a\nCOPY --from=0 /b /b\n"
        "COPY --from=external /c /c\n",
        encoding="utf-8",
    )
    (deploy / "compose.yaml").write_text("services:\n  app:\n    image: external:1.2.3\n", encoding="utf-8")

    errors = _check_container_refs(tmp_path)

    assert len(errors) == 4
    assert all(
        any(image in error for error in errors)
        for image in ("python:3.15-slim", "python@sha256:abcd", "external;", "external:1.2.3")
    )


def test_crap_gate_rejects_empty_function_metrics(tmp_path: Path) -> None:
    source_root = tmp_path / "src" / "pkg"
    source_root.mkdir(parents=True)
    (source_root / "module.py").write_text("def works() -> int:\n    return 1\n", encoding="utf-8")
    coverage = tmp_path / "coverage.json"
    coverage.write_text(json.dumps({"files": {str(source_root / "module.py"): {"functions": {}}}}), encoding="utf-8")

    assert crap_gate_main(["--coverage", str(coverage), "--src", str(source_root)]) == 1


def test_crap_gate_checks_init_file_functions(tmp_path: Path) -> None:
    source_root = tmp_path / "src" / "pkg"
    source_root.mkdir(parents=True)
    init_file = source_root / "__init__.py"
    init_file.write_text("def exported() -> int:\n    return 1\n", encoding="utf-8")
    coverage = tmp_path / "coverage.json"
    coverage.write_text(json.dumps({"files": {str(init_file): {"functions": {}}}}), encoding="utf-8")

    assert crap_gate_main(["--coverage", str(coverage), "--src", str(source_root)]) == 1


def test_mutation_gate_rejects_incomplete_totals(tmp_path: Path) -> None:
    stats = tmp_path / "stats.json"
    stats.write_text(
        json.dumps(
            {
                "total": 10,
                "killed": 1,
                "survived": 0,
                "no_tests": 0,
                "suspicious": 0,
                "timeout": 0,
                "check_was_interrupted_by_user": 0,
                "segfault": 0,
                "not_checked": 0,
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(SystemExit, match="classified mutants"):
        check_mutation_gate(stats)
