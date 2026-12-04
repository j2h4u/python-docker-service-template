from __future__ import annotations

import re
from pathlib import Path

QUOTED_VALUE_MIN_LENGTH = 2
WORKFLOW_USES_PATTERN = re.compile(r"^\s*(?:-\s*)?uses:\s*(?P<value>[^#\n]+)", re.MULTILINE)
FROM_PATTERN = re.compile(r"^\s*FROM\s+(?P<args>[^#\n]+)", re.MULTILINE | re.IGNORECASE)
COPY_FROM_PATTERN = re.compile(
    r"^\s*COPY\s+(?:--(?!from=)[^\s]+\s+)*--from=(?P<image>[^\s]+)", re.MULTILINE | re.IGNORECASE
)
IMAGE_PATTERN = re.compile(r"^\s*image:\s*(?P<image>[^\s#]+)", re.MULTILINE)


def _workflow_files(root: Path) -> list[Path]:
    workflows = root / ".github" / "workflows"
    if not workflows.exists():
        return []
    return sorted([*workflows.glob("*.yml"), *workflows.glob("*.yaml")])


def _check_action_refs(root: Path) -> list[str]:
    errors: list[str] = []
    for path in _workflow_files(root):
        text = path.read_text(encoding="utf-8")
        for match in WORKFLOW_USES_PATTERN.finditer(text):
            value = _strip_quotes(match.group("value").strip())
            if value.startswith("./"):
                continue
            if value.startswith("docker://"):
                errors.extend(_check_image_ref(value.removeprefix("docker://"), str(path.relative_to(root))))
                continue
            _, separator, ref = value.rpartition("@")
            if not separator or not re.fullmatch(r"[0-9a-fA-F]{40}", ref):
                errors.append(f"{path.relative_to(root)} uses {value}; pin actions to a full commit SHA")
    return errors


def _strip_quotes(value: str) -> str:
    if len(value) >= QUOTED_VALUE_MIN_LENGTH and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def _is_local_image(image: str) -> bool:
    return "/" not in image and image.endswith(":local")


def _check_image_ref(image: str, source: str) -> list[str]:
    if image == "scratch" or _is_local_image(image):
        return []
    if not re.fullmatch(r"[^@\s]+@sha256:[0-9a-fA-F]{64}", image):
        return [f"{source} uses {image}; pin container images to a full sha256 digest"]
    return []


def _check_dockerfile_refs(root: Path) -> list[str]:
    errors: list[str] = []
    for dockerfile in (root / "Dockerfile", root / "deploy" / "Dockerfile"):
        if not dockerfile.exists():
            continue
        text = dockerfile.read_text(encoding="utf-8")
        stages: set[str] = set()
        stage_count = 0
        for match in FROM_PATTERN.finditer(text):
            stage_count += 1
            args = match.group("args")
            image = _docker_from_image(args)
            if image is not None and image.lower() not in stages:
                errors.extend(_check_image_ref(image, str(dockerfile.relative_to(root))))
            stage = re.search(r"\s+AS\s+(\S+)", args, re.IGNORECASE)
            if stage:
                stages.add(stage.group(1).lower())
        for match in COPY_FROM_PATTERN.finditer(text):
            image = match.group("image")
            if image.lower() in stages or (image.isascii() and image.isdecimal() and int(image) < stage_count):
                continue
            errors.extend(_check_image_ref(image, str(dockerfile.relative_to(root))))

    return errors


def _check_container_refs(root: Path) -> list[str]:
    errors = _check_dockerfile_refs(root)
    for directory in (root, root / "deploy"):
        for name in ("compose.yml", "compose.yaml", "docker-compose.yml", "docker-compose.yaml"):
            compose = directory / name
            if not compose.exists():
                continue
            text = compose.read_text(encoding="utf-8")
            for match in IMAGE_PATTERN.finditer(text):
                errors.extend(_check_image_ref(_strip_quotes(match.group("image")), str(compose.relative_to(root))))
    return errors


def _docker_from_image(args: str) -> str | None:
    for token in args.split():
        if token.startswith("--"):
            continue
        if token.upper() == "AS":
            return None
        return _strip_quotes(token)
    return None


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    errors = [*_check_action_refs(root), *_check_container_refs(root)]
    if errors:
        print("Supply-chain pin check failed:")
        for error in errors:
            print(f"  {error}")
        return 1

    print("Supply-chain pin check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
