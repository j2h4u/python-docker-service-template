set shell := ["bash", "-uc"]
export UV_LINK_MODE := "hardlink"

# Show available repo commands.
default:
    @just --list

# Compile Python sources for syntax errors.
[group("Gates")]
gate-compile:
    uv run python -m compileall -q src scripts tests

# Verify uv.lock is synchronized with pyproject.toml.
[group("Gates")]
gate-lock:
    uv lock --check

# Lint with ruff across the whole repo.
[group("Gates")]
gate-lint:
    uv run ruff check --preview src scripts tests

# Check preview-only complexity/refactor rules explicitly.
[group("Checks on demand")]
check-preview-complexity:
    uv run ruff check --preview --select PLR0914,PLR0916,PLR0917 src scripts tests

# Check production code for accidental debug prints.
[group("Checks on demand")]
check-production-prints:
    uv run ruff check --preview --select T20 src/template_service

# Check formatting without writing.
[group("Gates")]
gate-format:
    uv run ruff format --check src scripts tests

# Check import-layer architecture contracts.
[group("Gates")]
gate-import-contracts:
    uv run lint-imports

# Check the exact module dependency graph.
[group("Gates")]
gate-module-boundaries:
    uv run tach check

# Validate GitHub Actions workflow syntax and expressions.
[group("Gates")]
gate-workflows:
    uv run actionlint

# Guard obvious supply-chain drift in workflows and container image references.
[group("Gates")]
gate-supply-chain-pins:
    uv run python scripts/check_supply_chain_pins.py

# Keep local suppressions explicit and budgeted.
[group("Gates")]
gate-suppression-budget:
    uv run python scripts/check_suppression_budget.py

# Audit the locked dependency set for known vulnerabilities.
[group("Gates")]
gate-deps-vuln:
    #!/usr/bin/env bash
    set -euo pipefail
    tmp="$(mktemp)"
    trap 'rm -f "$tmp"' EXIT
    uv export --locked --all-groups --no-emit-project --no-emit-workspace --no-emit-local --no-header --no-annotate --no-editable > "$tmp"
    uv run pip-audit -r "$tmp" --strict --no-deps --disable-pip

# Check declared Python dependencies against imports.
[group("Gates")]
gate-deps-usage:
    uv run deptry src scripts tests

# Run the canonical static type checker on production code.
[group("Gates")]
gate-types:
    uv run basedpyright src/template_service scripts

# Type-check tests separately so production and fixture issues stay easy to read.
[group("Gates")]
gate-types-tests:
    uv run basedpyright tests --warnings

# Scan for dead code with vulture.
[group("Gates")]
gate-dead-code:
    uv run vulture

# Build and install the wheel in an isolated environment, then smoke the CLI.
[group("Gates")]
gate-package-smoke:
    uv run python scripts/check_packaging_smoke.py

# Auto-fix Ruff findings with safe fixes only, then format.
[group("Operations")]
fix:
    uv run ruff check --preview --fix src scripts tests
    uv run ruff format src scripts tests

# Static quality gate.
[group("Gates")]
gate-static: gate-lock gate-format gate-lint gate-types gate-types-tests gate-import-contracts gate-module-boundaries gate-workflows gate-supply-chain-pins gate-suppression-budget gate-deps-usage gate-compile gate-dead-code gate-clones gate-package-smoke

# Require current reviewed dispositions for production clone findings.
[group("Gates")]
gate-clones:
    uv run --locked python -m scripts.check_clones

# Extended clone report; accepts --include-tests or explicit semantic/API options.
[group("Reports")]
report-clones *args:
    uv run --locked python -m scripts.clone_audit {{args}}

# Write optional design and maintainability reports for production code.
[group("Reports")]
report-fitness:
    @command -v jq >/dev/null || { printf '%s\n' 'report-fitness requires jq.' >&2; exit 1; }
    mkdir -p reports
    rm -f -- reports/fitness-pyscn.tmp.json reports/fitness-smellcheck.tmp.json
    uv run --locked pyscn analyze --select complexity,deadcode,cbo,lcom,deps,communities --min-complexity 0 --min-severity info --min-cbo 0 --json --output - src > reports/fitness-pyscn.tmp.json
    # Ruff already blocks bare or swallowed exceptions and mutable defaults.
    uv run --locked --group fitness smellcheck src --ignore SC602,SC701 --min-severity info --no-cache --fail-on error --format json > reports/fitness-smellcheck.tmp.json
    @jq -r 'if length == 0 then "Smellcheck: no findings." else group_by([.file, .pattern])[] | "\(.[0].file) · \(.[0].pattern): \(length) finding(s) [\(map(.line) | unique | map(tostring) | join(", "))]" end' reports/fitness-smellcheck.tmp.json
    @printf 'Fitness reports: %s\n' reports/fitness-pyscn.tmp.json reports/fitness-smellcheck.tmp.json

# Run an isolated, opt-in Hoglint experiment.
[group("Experiments")]
[positional-arguments]
experiment-hoglint *args="--help":
    uvx --isolated --python 3.14 --from hoglint==0.3.4 hoglint "$@"

# Unit tests.
[group("Checks on demand")]
check-unit:
    uv run pytest -q -n auto -m "not integration and not slow"

# Offline integration tests against installed tools and isolated fixtures.
[group("Gates")]
gate-integration:
    uv run pytest -q -m "integration and not slow"

# Non-blocking diagnostic coverage report. CRAP uses coverage as input.
[group("Reports")]
report-coverage:
    uv run pytest --cov=src/template_service --cov-report=term-missing

# Independent Radon CC <= 10 and CRAP <= 30 from one covered fast test run.
[group("Gates")]
gate-crap:
    #!/usr/bin/env bash
    set -euo pipefail
    coverage_file="$(mktemp /tmp/template-service-crap-coverage.XXXXXX.json)"; \
    trap 'rm -f "$coverage_file"' EXIT; \
    uv run pytest -m "not integration and not slow" --cov=src/template_service --cov-report=json:"$coverage_file"; \
    uv run python -m scripts.crap_gate --coverage "$coverage_file" --src src/template_service --threshold 30 --max-complexity 10

# On-demand mutation testing at idle CPU priority; fails on survivors or incomplete runs.
[group("Checks on demand")]
check-mutation children="4":
    #!/usr/bin/env bash
    set -euo pipefail
    nice -n 19 uv run mutmut run --max-children {{children}}
    uv run mutmut export-cicd-stats
    uv run python -m scripts.check_mutation_gate mutants/mutmut-cicd-stats.json

# Validate Docker and Compose files without running the service.
[group("Gates")]
gate-docker-config:
    timeout --signal=TERM --kill-after=5s 30s docker compose config --quiet
    timeout --signal=TERM --kill-after=5s 120s docker build --check .

# Build the Docker image.
[group("Operations")]
docker-build: gate-docker-config
    docker compose build

# Recreate the local Docker service.
[group("Operations")]
docker-up:
    docker compose up -d --force-recreate --remove-orphans --wait --wait-timeout 90

# CI-safe runtime smoke: build, start, wait for health, exercise the installed CLI, and clean up.
[group("Gates")]
gate-runtime-smoke: gate-docker-config
    #!/usr/bin/env bash
    set -euo pipefail
    project="python-docker-service-template-smoke-$$-${RANDOM}"
    cleanup() {
        status="$1"
        trap - EXIT INT TERM
        if [ "$status" -ne 0 ]; then
            timeout --signal=TERM --kill-after=5s 30s docker compose -p "$project" ps || true
            timeout --signal=TERM --kill-after=5s 30s docker compose -p "$project" logs --no-color --timestamps --tail=200 || true
        fi
        if ! timeout --signal=TERM --kill-after=5s 120s docker compose -p "$project" down -v --remove-orphans --rmi local; then
            printf 'Failed to clean up Docker project %s.\n' "$project" >&2
            if [ "$status" -eq 0 ]; then
                status=1
            fi
        fi
        exit "$status"
    }
    trap 'cleanup "$?"' EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    timeout --signal=TERM --kill-after=5s 600s docker compose -p "$project" up -d --build --force-recreate --remove-orphans --wait --wait-timeout 90
    timeout --signal=TERM --kill-after=5s 30s docker compose -p "$project" exec -T python-docker-service-template template-service health

# Full local gate for agents before claiming completion.
[group("Gates")]
gate-full: gate-static gate-crap gate-integration gate-deps-vuln gate-runtime-smoke

# Validate PR title, commit subjects, and release-note override before opening a PR.
[group("Checks on demand")]
check-release-metadata $title="" $body="":
    #!/usr/bin/env bash
    set -euo pipefail
    base="$(git merge-base origin/main HEAD)"
    count="$(git rev-list --no-merges --count "${base}..HEAD")"
    if [ -z "${title}" ]; then
        title="$(git log -1 --format=%s "$(git rev-list "${base}..HEAD" | tail -1)")"
    fi
    uv run python scripts/validate_pr_title.py --title "${title}"
    uv run python -m scripts.validate_pr_commits --base-sha "${base}" --head-sha "$(git rev-parse HEAD)"
    if [ -n "${body}" ]; then
        uv run python -m scripts.validate_release_notes --body-file "${body}" --commit-count "${count}"
    elif [ "${count}" -gt 1 ]; then
        printf 'note: %s commits will squash into one.\n' "${count}" >&2
        printf 'The PR body needs a BEGIN_COMMIT_OVERRIDE block; re-run with positional title and body-file arguments.\n' >&2
        exit 1
    fi
