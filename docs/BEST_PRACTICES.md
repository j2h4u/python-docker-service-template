# Best Practices

This repository is knowledge as code: executable QA, runtime and repository
practices with durable rationale. It serves two workflows: bootstrapping new
projects and upgrading existing repositories' quality gates. Both adoption
checklists live in [README](../README.md). Keep `AGENTS.md` short and operational.

This document is reusable in both workflows; adapt paths and selected runtime
layers to the target project. Maintainer-only plans for this template belong in
`docs/meta/`; start with `docs/meta/ROADMAP.md` for template-repository
planning.

## Documentation Model

- `README.md` is the human-facing overview.
- `AGENTS.md` is the compact agent contract: hard gates, non-negotiable rules,
  and links to deeper runbooks.
- `docs/BEST_PRACTICES.md` is the canonical place for reusable engineering
  rationale and audit checklists.
- `docs/meta/` contains maintainer documentation for this template repository
  itself. It is copied by GitHub templates, but new projects should remove or
  rewrite it.

When a practice becomes stable enough to reuse across projects, document it here
by domain. If it needs exact commands for agents, include the commands here and
link to this document from `AGENTS.md`.

## Adopting Into An Existing Repository

Use this procedure when an agent imports QA practices into an established
project. For a new project, use the separate [bootstrap checklist](../README.md).
Complete the checklist in the target's adoption PR; it need not become a
permanent report or decision history.

Use a committed template revision and its matching documentation as the source.
For later refreshes, compare only the adopted capabilities against the new
revision; do not overwrite the target configuration wholesale.

- [ ] Inspect the target's supported Python/runtime versions, source/test roots,
  packaging and entrypoints, local commands, CI triggers, required checks,
  deployment/release ownership and current failures before editing.
- [ ] Select missing capabilities by their purpose. Keep equivalent or stronger
  existing tools. Explain applicability exclusions, such as no Docker runtime;
  an existing failure is not a reason to omit enforcement.
- [ ] Map each selected gate to its complete dependency set: tool versions,
  configuration, helper scripts, tests, Just recipe and CI invocation. Copying
  a single visible script is not enough if it imports other QA helpers.
- [ ] Merge selected QA settings without replacing the target's identity,
  license, version/history, build backend, runtime dependencies, entrypoints or
  supported Python range. QA adoption does not authorize a runtime or package
  manager migration. Choose compatible tool versions or explicitly separate
  the QA interpreter from the supported product runtime.
- [ ] Adapt all source paths: Ruff/Pyright, coverage/CRAP, mutation, Deptry,
  Vulture, suppressions, clone checking, package smoke and workflow filters.
  Build import-linter/Tach contracts and interfaces from actual target
  boundaries. The sample service's architecture and CLI health command are
  examples, not prescriptions.
- [ ] Preserve stricter typing/lint/architecture rules and reviewed target
  exceptions. Do not copy another project's suppression budgets, clone
  acceptances, mutation exclusions or debt baselines without individual review.
  See [clone adoption](CODE_CLONES.md#adoption-and-review).
- [ ] Resolve initial findings. If inherited debt needs a transition, implement
  and retain only justified existing custom-gate behavior checks; define an
  exit condition for any temporary transition. Prefer a tool's native
  configuration validator and an explicit audit over custom duplicate
  validation. Do not add a regression test for each finding or expand tests
  mechanically to mirror validator behavior. The shipped CRAP script has
  absolute thresholds; this template has no generic ratchet switch. Describe
  unresolved work honestly rather than calling a weakened or skipped gate
  fully adopted.
- [ ] Run focused checks during migration, then the target's complete applicable
  gate. Confirm intended source scope and installed artifact/runtime behavior;
  template demo tests are insufficient.
- [ ] Confirm target CI invokes the same local recipes, triggers for adopted
  policy changes and produces its required merge signal. Retain suitable
  schedules, caching and resource limits rather than blindly adding new jobs.
- [ ] Inspect existing GitHub restrictions and active security/release setup
  before changing them. Do not replay the bootstrap command block wholesale:
  it can broaden action permissions or replace working CodeQL setup. Change
  only prerequisites for adopted capabilities, preserve stronger protection,
  read settings back and wait for relevant successful workflow runs.
- [ ] Update the target's compact agent instructions and links, document any
  scoped transition debt, and clean task-owned probes and temporary resources.

Adoption is complete when selected gates scan the correct target code, enforce
their declared policy locally and in CI, and the applicable target verification
passes. Omitted non-applicable layers and any incomplete transitional work must
remain explicit. Do not copy the template service, template release state or
maintainer-only `docs/meta/` merely to import QA.

## Python QA Gates

The dedicated [Code Clone Detection](CODE_CLONES.md) guide covers the enforced
clone-review policy, exception lifecycle, both adoption workflows, and optional
manual embedding audits. `just gate-clones` is included in `just gate-static`.

Local and CI verification must share the same command surface. CI should call
`just` recipes instead of reimplementing local checks in workflow YAML.

- `just gate-static` is the static gate: formatting, one Ruff pass with security and explicit
  preview rules and per-file production-print exceptions, types, import
  contracts, Tach module boundaries, GitHub Actions lint, dependency hygiene,
  suppression budgets, compile checks, dead-code checks, lockfile sync,
  supply-chain pin checks, and packaging smoke. Standalone preview-complexity
  and print lint recipes do not need to be added to the aggregate gate.
- `just gate-crap` enforces independent Radon CC <= 10 and CRAP <= 30 limits
  for every production function. It runs the fast unit lane with coverage once
  and evaluates both limits from the same function metrics.
- Coverage is measured as CRAP input, not as a standalone blocking floor.
  Validate the underlying statement and covered-line counts as integers in a
  valid range, and report the affected file and function when they are invalid.
- Pin `core = "sysmon"` in `[tool.coverage.run]` to use Python 3.14's built-in
  `sys.monitoring` backend for low-overhead branch coverage. Tools that require
  dynamic test contexts (such as Gremlins) should set `COVERAGE_CORE=ctrace`
  only in their own subprocess environment, never globally in `pyproject.toml`.
- `just gate-integration` checks installed QA tools and command wiring through
  isolated offline fixtures. It is included in `just gate-full` and the CI test job.
- `just check-mutation` is the slow mutation-testing gate for test-suite
  strength; it is an optional manual audit, not a default gate to copy blindly.
- `just gate-deps-vuln` is the locked dependency vulnerability gate.
- `just gate-runtime-smoke` is the container runtime gate: it depends on
  Docker/Compose validation, builds the image, starts the service, waits for
  health, and exercises a real installed command or protocol.
- `just gate-full` runs `gate-static`, `gate-crap`, `gate-integration`, `gate-deps-vuln`, and
  `gate-runtime-smoke`. Do not add separate `check-unit` or `docker-build` steps to full
  verification; those remain useful standalone recipes for focused checks.

Do not weaken, skip, or locally suppress gates to make a change pass. If a gate
is wrong, change the gate deliberately and explain why in the same change.

### Extended Design Reports

**Advisory only:** Run `just report-fitness` on request after the applicable hard
gates pass. It does not rerun tests, builds, or the clone gate. It writes two
Git-ignored JSON reports for production Python:

- **PySCN:** complexity, nesting, potentially unreachable code, class coupling
  and cohesion, the import graph, and module communities. Inspect
  `system.dependency_analysis` for cycles and longest paths; check for
  unresolved imports before interpreting the graph.
- **smellcheck:** code, design, and architecture smells down to info severity,
  including method count (SC301, including private methods), inheritance,
  coupling, and unnecessary delegation. SC602 and SC701 are excluded from
  this report because Ruff already gates bare or swallowed exceptions and
  mutable defaults.

The recipe uses `jq` to print one smellcheck row per file and rule, with the
finding count and source lines. The raw JSON retains every finding; a group is
not a single diagnosed problem. Filter both reports by the design question
under review before investigating their locations. A class with many
methods may have one cohesive responsibility; an adapter whose methods mostly
delegate may still translate errors or protect a boundary. Change code when
inspection identifies a concrete problem. Do not chase a clean report, a
summary score, or an analyzer's suggested refactor. An unsuccessful scan is
not evidence of no findings.

When transferring this recipe, carry its locked `fitness` dependency group
and use the target's actual production source roots. Do not add it to
`gate-static`, `gate-full`, or required CI.

### Hoglint Experiment

`just experiment-hoglint` shows help. To explore a Git repository with its own
root `hoglint.toml`, run `just experiment-hoglint --repo ../project check --all`
or `just experiment-hoglint --repo ../project map`. The target can be a plain
Python project; Django is not required. See
[Hoglint configuration](https://github.com/PostHog/hoglint#configure).

The recipe runs pinned Hoglint 0.3.4 through an isolated `uvx` environment with
Python 3.14. It is opt-in, outside standard verification and the project's
dependency environment. The template ships no Hoglint policy or ledger.

### Hard Gate Configuration

Treat the radon-backed CRAP calculation as the authoritative complexity model.
Ruff complexity rules are still blocking because they are cheap and catch some
bad shapes early, but they are not the source of truth for formulas or quality
decisions. Ruff's complexity signal is narrower; it can miss complexity from
boolean expressions, comprehensions, conditional expressions, and other Python
constructs that radon counts. When discussing or tuning CRAP, use the
radon-based complexity value from `just gate-crap` / `scripts/crap_gate.py`,
not Ruff's C901 score.

The Radon CC ceiling is independent of coverage. A fully covered function has
CRAP equal to CC, so CRAP <= 30 alone still allows CC 30. Enforce CC <= 10 as
well; do not compute a second function inventory or repeat covered tests to do
so. The limits are explicit in the shared `gate-crap` recipe, used locally
and in CI.

Only consider a separate early Radon check when measurement shows an actionable
time saving; do not add a duplicate scan by default.

Enable Ruff's native `S` security rules in the main lint pass. Dependency audits
and CodeQL do not replace these cheap checks for unsafe source constructs.
Review exceptions by rule and path: pytest needs `S101` for assertions; local
Coverage fixtures may need `S102` for controlled `exec`; reviewed argv-only QA
subprocess adapters need `S603`, and PATH-based tool fixtures may need `S607`.
Keep these exceptions confined to their actual owners in `pyproject.toml`.
Do not globally ignore security rules or exempt all test/script security checks.
Re-review argv sources if an exempt adapter starts accepting untrusted input.

Production Basedpyright rejects Unknown variables, arguments, members,
parameters and lambda types, plus missing generic type arguments. This closes
the untyped-data escape path that banning `Any` alone does not cover. The
`src` execution environment applies those diagnostics within the existing
checker run; scripts and fixtures retain the root configuration. Adapt that
environment's root for flat or differently named source layouts during
[adoption](#adopting-into-an-existing-repository). New projects need no diagnostic
baseline. For vendor-heavy or brownfield code, first review actual findings and
type external boundaries with useful stubs or protocols; do not conceal Unknown
values behind casts or copy another project's baseline or broad exceptions.

Prefer absolute gates over baseline ratchets in new repositories. Ratchets are
useful for paying down inherited debt, but they can also preserve debt while
spending CI time on bookkeeping. A new project should usually start with a
fixed rule, such as a per-function CRAP threshold, and add a ratchet only when
there is real legacy debt to manage. When this repository is used to bring a
brownfield project under control, CRAP ratchets are appropriate: freeze the
current debt, require new changes to improve or hold the line, then replace the
ratchet with absolute thresholds as the codebase gets clean.

Keep suppression budgets explicit and small. The default template budget is
zero for `noqa`, `type: ignore`, `pyright: ignore`, `pylint: disable`, and
file-level Ruff suppression because suppressions are policy exceptions, not
normal development tools. If a mature project needs exceptions, raise the
budget deliberately and explain the reason in the same change.

When the project has domain contracts, prefer its native schema/configuration
validators and an explicit audit. Keep an existing justified custom behavior
gate when it catches a real invariant that native tools do not express; avoid
duplicating validator or detector behavior, and do not add a test for every
individual finding. Wire a necessary custom gate through the shared local/CI
recipe.

As the project gains real behavior, add narrow project-specific boundary checks
instead of broad heuristic lint. Good examples are import-boundary scripts,
configuration schema validators, generated-artifact provenance checks, source
span budgets, and installer/unit-file validation. Keep these checks small,
deterministic, and wired through `just gate-static`.

Use import-linter and Tach together. Import-linter is best for named semantic
contracts such as "core must not import CLI" or "persistence must not know the
transport." Tach is stricter in a different dimension: it describes the whole
module dependency graph, can require every edge to be explicit, can forbid
cycles, can treat `TYPE_CHECKING` imports as real coupling, and with
`exact = true` fails when a declared dependency is no longer used. That makes
the architecture file both a gate and a living map, not a loose set of examples.
Both tools intentionally cover the same small sample boundary in this template.
On adoption, keep both installed and add named semantic contracts for meaningful
boundaries beyond the graph rules, rather than duplicating checks.

A fresh project should keep `tach.toml` small but real: define the current
layers, set `root_module = "forbid"`, keep `layers_explicit_depends_on = true`,
and declare actual module edges as soon as modules appear. Define a narrow
`[[interfaces]]` rule once a real stable consumer exists, as the template does
for the CLI's core imports. Adapt interfaces to the target project on adoption.
Add `visibility` and `cannot_depend_on` for reviewed ownership boundaries as
needed. Require reasons for Tach ignore directives and remove unused directives.
Do not use deprecated edges as a default; reserve them for named brownfield
cleanup work with a removal plan.

For manual impact analysis, inspect usages and dependent modules with:

```sh
uv run tach report src/template_service/core.py --usages
uv run tach map --direction dependents --closure src/template_service/core.py
```

Use pytest markers to keep the existing fast and offline lanes distinct:

- unmarked tests belong to the fast default unit lane;
- `integration` marks tests that cross process, service, container, or network
  boundaries;
- `slow` marks tests that are too slow for the default unit gate.

The template's offline integration tests run in the normal full local gate and
the existing CI test job. They require no provider credentials or external
services. Keep existing justified behavior checks when QA wiring changes; do
not expand the suite mechanically for each reported finding.
Slow or live-service integration tests need an explicit separate lane as the
project grows; do not silently drop offline checks when introducing that lane.

When slow tests become expensive enough to hide signal in the fast PR lane, move
them to an explicit scheduled or manual slow workflow. Keep `gate-static`,
`gate-crap`, and offline integration gates blocking on ordinary PRs; use the
slow lane for backend matrices, statistical tests, live integrations, and soak
checks. `gate-crap` should collect coverage from the same fast lane, not from
slow or live tests. Add focused tests only when a concrete behavior or risk
requires them; do not mechanically expand tests to duplicate gate validation.
If measured runtime or memory pressure justifies sharding the fast lane, use
the same supported Python version and deterministic, nonoverlapping shards.
Validate each raw branch-coverage artifact, combine them once, and run CRAP once
on the combined result. Do not add a duplicate default matrix or memory wrapper.
Docs-only changes should not spend CI on runtime-affecting gates. Docs-only
pushes are filtered; docs-only PRs still run the classifier and produce required
statuses. A PR title/body-only edit runs only the independent lightweight
`pr-release-contract` job: CI and CodeQL must not subscribe to `edited`, since
a later skipped suite can discard an existing required result. Code updates
trigger both workflows. After retargeting to `main`, if current-base checks are
missing, reopen the PR or mark it ready for review from draft to start real CI
and CodeQL checks; strict protection waits for those results. Group push CI by
SHA so release publication checks the exact candidate rather than reusing
another commit's result.
Do not schedule full CI just to prove the repository is still quiet. Full gates
should run on pull requests, on pushes to `main` that touch code/runtime/config,
and on explicit manual dispatch. Keep background security workflows rare:
Dependabot should open grouped weekly PRs, CodeQL can run on code changes plus a
monthly schedule, and lockfile vulnerability scanners such as OSV can run
monthly or manually.

Mutation testing is a separate slow audit lane with its own methodology,
runner configuration, and operational rules: see
[Mutation Testing](MUTATION_TESTING.md) for scope, baselines, timeouts, and
the mutmut >= 3.8.1 inside-tree operational notes.

## Python Environment And Dependencies

This template uses `uv`; keep its `uv.lock` current. When adopting QA into an
existing project, retain its package manager (including Poetry or PDM) unless
migration is explicitly in scope. Outside Docker, `uv` projects should use
hardlink mode so virtual environments are fast and disk-efficient:

```bash
export UV_LINK_MODE=hardlink
uv sync --locked
```

For this template, keep local `.python-version`, CI and the Docker runtime smoke
on Python 3.14. Pin the Docker image to a compatible OCI digest when updating it.
Existing projects retain their supported runtime unless migration is in scope.

If `.venv` was created before hardlink mode was enabled, recreate it instead of
trying to repair it in place:

```bash
rm -rf .venv
UV_LINK_MODE=hardlink uv sync --locked
```

For `uv` projects, when dependency constraints change, update the lockfile
first, then sync:

```bash
uv lock
UV_LINK_MODE=hardlink uv sync --locked
```

Inside Docker, use copy mode for the project environment. Container layers and
host cache mounts do not need the same hardlink behavior as local development.

For `uv` projects, check `uv.lock` explicitly:

```bash
uv lock --check
```

This catches stale lockfiles before Docker or CI fails later in the workflow.
On pull requests, remember that CI often checks the merged PR state; a
lockfile can be locally consistent on a branch and still stale after merging
with current `main`.

For GitHub repositories, submit `uv.lock` to the Dependency Graph with a
dedicated dependency-submission workflow. Dependency review catches PR deltas,
but dependency submission keeps GitHub's repository-level dependency graph
aligned with the lockfile.

Run a locked dependency vulnerability audit from local and CI gates:

```bash
just gate-deps-vuln
```

This audits the resolved lockfile instead of a hand-written requirements view.
Keep scheduled lockfile vulnerability scans, such as OSV-Scanner, as a second
signal for long-lived pinned dependencies. Scheduled scans can be detection-only
when fixes require deliberate coordination, while `just gate-deps-vuln` remains the
developer-facing gate.

If Vulture needs exceptions, prefer an explicit reviewed whitelist file over
lowering the confidence threshold globally. A whitelist makes false positives
auditable without weakening dead-code detection everywhere.

Pin external actions and reusable workflows to immutable 40-character commit
SHAs, with version comments for Dependabot. Pin external container images to
sha256 digests. Check workflow calls in both mapping and step-list forms, and
image references in root and deployment paths. Account for local builds and
Docker build-stage references separately; they are not external images. When an
external image is used only by `COPY --from`, expose it as a digest-pinned named
`FROM` stage so Dependabot can track it.

Disable persisted checkout credentials by default: set
`persist-credentials: false` on checkout steps, alongside the immutable pin.

Enable credentials only for jobs that intentionally push, tag, or update
repository content.

CI should classify PR changes explicitly. The aggregate `ci` job remains
visible for docs-only PRs while expensive code gates are skipped; docs-only
pushes are filtered at workflow level. Pure PR metadata edits run only the
independent release-contract check.

For private repositories, remember that GitHub-hosted runner minutes are billed
per job and rounded up. Splitting gates into many parallel jobs improves signal
and speed for active PRs, but it makes scheduled no-op runs disproportionately
expensive. Prefer event-driven gates plus rare security schedules.

### Hugging Face Model Weight Updates

Pin Hugging Face model weights to a full commit SHA. For Dependabot-style updates,
use a [scheduled GitHub Actions workflow](https://github.com/j2h4u/gigaam-v4-openai/blob/089f733387ad5a86e901f89a037f9523c16895ad/.github/workflows/model-revision.yml)
to [compare the upstream branch head with the pin](https://github.com/j2h4u/gigaam-v4-openai/blob/089f733387ad5a86e901f89a037f9523c16895ad/scripts/check_model_revision.py)
weekly and open a PR on change.
Check which files changed and evaluate model quality before merging.

## Docker Build Context

Docker build context must be whitelist-based. Treat `.dockerignore` as the
container equivalent of a strict allowlist, not as a growing blacklist of local
artifacts.

Docker is a default layer in this template, not a requirement for every project
created from it. For non-Docker services, adapt these together:

- Remove `Dockerfile`, Compose and `.dockerignore` files, Docker Just recipes,
  `tests/test_runtime_smoke.py`, and Docker references in README requirements
  and agent instructions.
- Remove the Docker smoke dependency from `gate-full` and references to
  `tests/test_runtime_smoke.py` in `pyproject.toml`.
- Remove the Docker entry in `.github/dependabot.yml` and the `runtime-smoke`
  CI job, its aggregate `ci` job `needs` entry, `SMOKE_RESULT` environment
  variable, and result check.

Keep Python QA, dependency, security and release gates, and retain or add the
runtime smoke appropriate to the service.

Preferred pattern:

```dockerignore
*

!Dockerfile
!.dockerignore
!README.md
!pyproject.toml
!uv.lock
!src/
!src/**
```

Dockerfiles should also use explicit `COPY` instructions. Avoid broad copies
such as `COPY . .`; they make images larger, weaken reviewability, and increase
the chance of accidentally shipping local state.

If a new file is required in the image, update both the `.dockerignore`
allowlist and the relevant Dockerfile `COPY` line in the same change.

Runtime containers should stay small and boring:

- install only runtime dependencies in the final image;
- run as a non-root user;
- define a healthcheck for long-running services;
- keep default Compose resource limits conservative, such as a memory limit,
  unless the service needs otherwise.
- avoid fixed `container_name` values in Compose files; they break isolated
  project names and make CI/runtime smoke checks collide with local services.

Docker image builds are not the same as runtime verification. Add a runtime
smoke gate that builds the image, starts the container in a CI-safe Compose
project, waits for health, and exercises one real interface. The first smoke can
be tiny, such as an installed CLI `health` command; replace it with a
domain-level protocol smoke when the service grows a real interface.

Give every smoke invocation a unique Compose project and use Compose-generated
image names rather than a shared custom tag. On exit, remove only that project's
containers, network, volumes and local images. Normal `docker-build` should use
the same Compose naming as `docker-up`.

For protocol services, runtime smoke should exercise the protocol surface, not
only process liveness. For example, list MCP tools over the real transport, call
a harmless read-only endpoint, or run a redacted stdio smoke. Allocate temporary
ports and isolated runtime directories in CI so the smoke cannot collide with a
developer service or persistent data.

For non-Docker services, replace Docker runtime smoke with the equivalent
deployment smoke, such as `systemd-analyze verify`, an installer dry-run, a
one-shot CLI health command, or a read-only protocol check against a temporary
runtime directory.

Python packages should also have a packaging smoke gate. Build the wheel,
constraining build dependencies to locked inputs while retaining isolation, then
install it into an isolated virtual environment using the locked runtime
constraints, and run the installed entrypoint from an empty directory outside
the checkout. Clear `PYTHONPATH`, `PYTHONHOME` and `VIRTUAL_ENV` for those smoke
commands and set `PYTHONSAFEPATH=1`. Otherwise checkout imports or local resources
can make an incomplete wheel appear healthy. Reuse the existing wheel/install;
isolation must not introduce another build or test lane. This catches missing
package data, broken script entrypoints, and wheel/install issues that
source-tree tests can miss.

## Releases

Use release-please for changelog, version bump and release PR preparation in
new projects. Publish the merged release through native GitHub tooling only
after checking successful CI for its exact commit, not merely an earlier green
run on a moving branch. This template scans pending merged release PRs, checks
their latest `CI` push run on `main`, reads the version at that immutable SHA,
and calls `gh release create --target SHA`. Both automatic and manual workflow
runs use this boundary. GitHub generates release notes; release-please remains
the changelog owner. A conflicting tag or unpublished draft is an error, never
a reason to move a tag or silently claim publication. Successful publication
transitions the normal `autorelease: pending` label to `autorelease: tagged`.
Publication-blocked warnings must be resolved before claiming a release.

Other repositories may reuse PR verification only when there are no post-merge
publish jobs or other consumers requiring their own push verification, and they
can prove the merged tree exactly matches the tested tree. This template keeps
the exact release merge SHA push-CI requirement described above.

Do not clone or monkeypatch upstream release internals to implement this policy.
When importing QA into an established project, preserve its
working release process unless release migration is explicitly in scope.
PR titles and squash commit subjects must be releasable Conventional Commits
because they are the primary release input. Python projects should use
`release-type: python` so release PRs bump `pyproject.toml`, not only
`CHANGELOG.md` and `.release-please-manifest.json`. Keep
`release-please-config.json`, `.release-please-manifest.json`, `pyproject.toml`,
`uv.lock`, and `CHANGELOG.md` together; release-please owns changelog headings,
dates, comparison links, and release PR updates.

Validate release input before CI has to reject it:

```bash
just check-release-metadata "feat(api): add import endpoint" pr-body.md
```

The release-note override is a `BEGIN_COMMIT_OVERRIDE` /
`END_COMMIT_OVERRIDE` block in the PR body. Use it for every multi-commit PR
unless the PR is an exempt automation branch. Entries in the override block
should be Conventional Commit messages separated by blank lines. Commit subjects
are validated individually. Ordinary body bullets in both raw commits and
overrides must be indented instead of starting at column zero. Bullets directly
following `BREAKING CHANGE:` may remain unindented; do not insert a blank line
between that note and its bullets. The same validator enforces both inputs.

After creating a new repository from this template, decide the initial release
state before the first implementation commit. Set `.release-please-manifest.json`
and `pyproject.toml` to the chosen initial version, run `uv lock`, and either
replace `CHANGELOG.md` with a product changelog or keep a short archived note
that the earlier history belongs to the template repository. Do not accidentally
ship the template's version and changelog as the new product's release history.

Release automation is not the same as publishing a container. Keep release-please
as the default release layer for both Docker and non-Docker projects. Add GHCR
publishing, image scanning, SBOM generation, provenance attestations, and
runtime release contracts only for projects that actually ship containers.

For resource-heavy repositories or multi-agent workloads, add explicit resource
containment as a maturity-stage practice: per-worktree locks, bounded temporary
directories, cgroup or systemd transient-unit limits, and fail-closed checks that
the effective limits are actually applied. Do not make heavyweight containment a
starter-template default unless the project already needs it.

## GitHub Template Security Setup

GitHub template creation copies repository files, including workflows and
`.github/dependabot.yml`, but repository security settings are not reliable
template outputs. After creating a new repository from this template, use `gh` to
enable and verify the security features that live in repository settings.

Run this from the new repository checkout:

```bash
REPO="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"

if ! gh label list --limit 1000 --json name --jq 'any(.[]; .name == "dependencies")' | grep -qx true; then
  gh label create dependencies --description "Dependency updates" --color 0366d6
fi

gh api -X PUT "repos/$REPO/vulnerability-alerts" --silent
gh api -X PUT "repos/$REPO/automated-security-fixes" --silent

gh api -X PATCH "repos/$REPO" -f squash_merge_commit_title=PR_TITLE --silent

gh api -X PATCH "repos/$REPO" --input - <<'JSON'
{
  "security_and_analysis": {
    "secret_scanning": {"status": "enabled"},
    "secret_scanning_push_protection": {"status": "enabled"}
  }
}
JSON

gh api -X PATCH "repos/$REPO/code-scanning/default-setup" \
  -f state=not-configured \
  --silent || true

gh api "repos/$REPO/actions/permissions"
gh api "repos/$REPO/actions/permissions/workflow"
```

Inspect the Actions policy before opting in to workflow permissions. If Actions
is disabled, enable it under the repository's allowed-action policy; preserve
existing restrictions. If release-please uses the built-in token, enable GitHub
Actions to create and approve pull requests using the
[Actions permissions API](https://docs.github.com/en/rest/actions/permissions):

```bash
gh api -X PUT "repos/$REPO/actions/permissions/workflow" --input - <<'JSON'
{
  "default_workflow_permissions": "read",
  "can_approve_pull_request_reviews": true
}
JSON
```

Then start the verification runs and read back the results:

```bash
gh workflow run ci.yml --ref main
gh workflow run codeql.yml --ref main
gh workflow run dependency-submission.yml --ref main

gh run list --workflow ci.yml --branch main --limit 1
gh run list --workflow codeql.yml --branch main --limit 1
gh run list --workflow dependency-submission.yml --branch main --limit 1

gh api "repos/$REPO/dependabot/alerts?state=open&per_page=100" --jq length
gh api "repos/$REPO/code-scanning/alerts?state=open&per_page=100" --jq length
gh api "repos/$REPO/secret-scanning/alerts?state=open&per_page=100" --jq length
```

Confirm the runs completed successfully and check the repository settings
before marking the checklist done. Alert counts do not prove a scanner ran.

The label is required by `.github/dependabot.yml`; the command preserves it if
it already exists. Set the merge and protection policy explicitly. Enable squash
merges, configure the squash commit subject to use the PR title, and, where
supported, protect `main` strictly with `ci`, `Analyze Python`, and the separate
`pr-release-contract` required. Preserve stronger existing policies; inspect
them before changing an existing repository. Avoid making path-filtered workflows
such as dependency review the only required check. If a ruleset is preferred over
classic branch protection, document its exact name in the generated README.

Release-please creates or updates release PRs through GitHub automation. Current
GitHub behavior can require a write-access user to approve workflow runs created
from bot-authored PRs, including later release PRs. Keep that approval step in
the repository bootstrap checklist, or replace the default token with a
deliberately managed GitHub App token.

Private repositories need an explicit security-workflow mode. Dependency Review
and SARIF uploads require GitHub code-security entitlement on private
repositories; if that entitlement is absent, keep dependency review skipped,
keep OSV as a detection-only scan without SARIF upload, and skip CodeQL analysis
instead of silently running an upload that cannot produce repository alerts.

If GitHub exposes a separate malware-alerts toggle for the new repository, check
it manually in **Settings -> Code security and analysis**. Do not assume it was
copied from the template.

This template uses the copied CodeQL workflow. Do not also enable CodeQL default
setup, because GitHub rejects SARIF from advanced and default setup when both
are active.

## Future Agent Skill

If this repository grows into an agent skill, the skill should treat
`docs/BEST_PRACTICES.md` as its canonical source of project QA policy. The
maintainer roadmap for that work lives in `docs/meta/ROADMAP.md`. The skill can
route by domain, but it should not duplicate the same policy in multiple files.
