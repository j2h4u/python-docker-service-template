# Quality Gate Design

This map describes the QA configuration maintained in the template. Use it to
see what a check protects, what it only points out, and which properties
require project-specific checks. The template supports new projects and
selective adoption by existing projects. Docker and delivery checks apply
only to projects that use those profiles.

See [Best Practices](../BEST_PRACTICES.md) for the QA contract and adoption
procedure. The [Justfile](../../Justfile) and [CI workflow](../../.github/workflows/ci.yml)
define what actually runs.

## How To Read The Map

- **Protection** tests a stated property: a supported scenario, a declared
  architectural boundary, or a numeric limit. A hard gate blocks progress in
  the applicable lane when that requirement is not met.
- **Indicator** surfaces a possible problem or measures a property without
  imposing a limit. It does not block a merge or release. The role applies to
  a rule or analyzer mode, not to the tool as a whole.
- **Scope** is what the check actually inspects. A passing search does not
  prove absence outside its scope. A property can be untested, or it can be
  irrelevant to a project: a service without persistent storage does not need
  a migration gate.

For example, PySCN and jscpd report similarity. The clone gate checks that
each reported match is resolved or covered by a reviewed exception. It does
not require removing every similarity. Likewise, a smoke test protects a
specific startup scenario, not all behavior under load.

## Execution Order

1. **Run the applicable hard gates first.** Resolve violations of the project's
   requirements. For example, a production function with Radon CC over 10
   fails independently of its CRAP score.
2. **Run `just report-fitness` for an advisory report when requested.** It collects
   a broad set of [design indicators](../BEST_PRACTICES.md#extended-design-reports)
   from production Python without re-running the gates. Review findings in
   context, keep justified designs, and re-run the affected hard gates after
   any fixes. A clean report is not a requirement.

Promote a signal to a gate only when it can check a named property with a
reproducible failure criterion. Verify that it adds useful protection and
that the usual fix does not undermine another requirement. For example,
lower CC is not an improvement if the work is merely spread across forwarding
wrappers. A mostly delegating adapter can still protect an important boundary.

## 1. Implementation

| Property | Template coverage | Limits and candidates |
|---|---|---|
| Syntax, formatting, idioms, and local errors | **Protection:** `gate-static` compiles Python and runs Ruff formatting and selected lint rules on `src`, `scripts`, and `tests`, with scoped exceptions. | WPS, Pylint, or additional Ruff rules may add a specific check. Formatting and lint conformance do not establish readability. A Ruff prefix does not automatically enable every preview rule. |
| Control-flow paths and local size | **Protection:** `gate-crap` applies Radon CC <= 10 to production functions. Ruff C90 and selected PLR rules apply additional limits in their own models. | PySCN module/class-body complexity and additional size metrics from WPS or Pylint are possible indicators. Path count is not nesting depth. |
| Cognitive complexity | **Indicator:** PySCN in `report-fitness` measures how branching and nesting can make control flow harder for people to follow, even when Radon CC is within bounds. | Complexipy is an alternate measure. Neither score is a template limit or a verdict on readability. |
| Types and data shapes | **Protection:** basedpyright rejects configured type violations, including Any and missing parameter types. Production additionally rejects configured Unknown diagnostics and bare generics. Tests run separately with `--warnings`. | Static typing does not validate external inputs or express every invalid business state. |
| Unused symbols and unreachable code | **Protection:** Ruff F/ARG and Vulture with confidence >= 80 check the configured scope. Vulture has explicit Typer exceptions. **Indicator:** PySCN in `report-fitness` looks for unreachable control flow. | An unused declaration and an unreachable branch are different findings. Dynamic imports, registration, and plugins can hide real consumers from a static analyzer. |
| Code duplication | **Protection:** PySCN and jscpd cover Python in `src` and `scripts`. Findings must be resolved or match a reviewed exception; stale exceptions fail. **Indicators:** raw similarity, optional test scanning, and manual semantic/API analysis. | Similar code may uphold independent contracts. See [Code Clone Detection](../CODE_CLONES.md) for review and exceptions. |
| Local efficiency | **Protection:** selected Ruff PERF and simplification rules reject specific constructs. | They do not measure latency, runtime complexity, or memory usage. Those require inputs and resource budgets for the product. |

## 2. Software Design

| Property | Template coverage | Limits and candidates |
|---|---|---|
| Unnecessary abstraction or extension points | **Indicator:** smellcheck SC507 in `report-fitness` identifies abstract classes without implementations in the analyzed scope. Ruff/Vulture find some unused code, not unnecessary live abstractions. | PyExamine Speculative Generality and PySCN DI can surface other candidates. Public extension points may have consumers outside the repository. |
| Unnecessary delegation or indirection | **Indicator:** smellcheck SC805 in `report-fitness` identifies classes dominated by forwarding methods. | PyExamine Middle Man and Message Chains and PySCN DI offer related indicators. WPS219 counts attribute/subscript accesses, not call depth. An adapter can translate errors, change a protocol, or protect permissions. |
| Over-fragmentation and tiny units | **Indicators:** smellcheck SC306 and SC509 point to small classes and re-export-only modules. | PyExamine Lazy Class/Orphan Module and Pylint R0903 are alternatives. A small value object or public facade can be justified. |
| Redundant abstractions and models | Clone checks cover similar code, not duplicate responsibility, interface shape, or hierarchy. | PyExamine Redundant Abstractions, Alternative Classes, and Parallel Inheritance are candidates. Matching fields do not imply matching lifecycle or compatibility requirements. |
| Cohesion and responsibility | **Indicators:** PySCN LCOM4 and smellcheck SC801 show how methods use shared state. SC301 counts methods, including private methods; SC504 flags large modules. | WPS202/214 offer related size indicators. Ruff PLR0904 counts public methods, not total class size. Neither size nor cohesion proves a class should be split. |
| Coupling and knowledge leakage | **Protection:** import contracts restrict module dependencies. **Indicators:** PySCN CBO and smellcheck SC211/SC506/SC802/SC804 help locate classes that know a lot about other objects. | Count a shared concern once; depending on a public protocol differs from reaching into internal state. |
| Inheritance and polymorphism | **Indicators:** smellcheck SC308 and SC309 flag deep or wide hierarchies. | WPS215 counts direct base classes, a different signal. Depth and width do not determine when inheritance is suitable. |
| Arguments, flags, and configuration | **Protection:** Ruff ARG and selected PLR rules cover some unused or overly numerous arguments. | PyExamine Data Clumps and Speculative Generality are candidates. Identical values at visible call sites do not prove external clients cannot vary them. |

## 3. Architecture

### Structural Indicators

| Property | Template coverage | Limits and candidates |
|---|---|---|
| Cycles, long paths, and intermediaries | **Protection:** Tach rejects cycles in the modeled import graph. **Indicator:** PySCN in `report-fitness` reports actual import paths, cycles, and depth without a threshold. | Import path length is not call depth, and neither proves an intermediary is unnecessary. Unresolved imports limit the graph. |
| Fan-in, fan-out, and hubs | **Indicators:** the PySCN import graph shows inbound and outbound module dependencies; smellcheck SC803 flags high fan-out. No size or density budget. | A stable public API can legitimately have many callers. |
| Decomposition and scattering | **Indicators:** PySCN communities group modules by imports and show bridge modules; smellcheck SC504 flags large modules. | Import clusters are not necessarily domain boundaries. |
| Stability and change coupling | **Protection:** declared import directions are enforced. **Indicator:** smellcheck SC508 estimates stability based on the import graph. | There is no measurement of empirical change coupling. Git history can show co-change, but a shared commit does not prove a dependency or predict failures. |

### Architecture Fitness Contracts

| Property | Template coverage | Project-specific protection |
|---|---|---|
| Allowed import directions and layers | **Protection:** Import Linter prohibits core-to-CLI dependencies. Tach declares layers and exact module edges, rejects cycles and undeclared root modules, and includes imports under `TYPE_CHECKING`. | Add named contracts for actual project boundaries. These checks establish conformance to the declared graph, not optimality of the graph or runtime call paths. |
| Public API, state ownership, and effects | Tach restricts the sample core module's exposed imports to its CLI interface. No generic check proves a single writer or rules out all indirect effects. | Additional Tach interfaces and visibility, narrow Import Linter rules, or targeted structural rules (for example, Semgrep) can enforce concrete project boundaries. |
| Interaction, atomicity, and idempotence | The template does not define database, queue, or distributed-operation contracts. | Verify schemas, legal transitions, ordering, and retry behavior against expected effects. A scoped test can assert that replaying a message does not repeat its side effect. |
| Necessity of components and dependencies | deptry checks imports against declarations. Smoke checks observe startup. Neither determines whether a cache, service, or dependency is necessary. | A project's allowlist, failure model, resource budgets, and requirements guide those decisions. Adherence to a budget does not prove the design is minimal. |

The candidate inventory is limited to open-source tools. SMART-Dal is a
research candidate, not configured coverage. Formal modeling,
program reduction, and alternative search (Alloy, Z3, PerOpteryx, Perses,
egg) address different problems and are not template checks.

## 4. Functional Behavior And Data Integrity

| Property | Template coverage | Project-specific protection |
|---|---|---|
| Expected results, failures, and boundary inputs | **Protection:** fast pytest scenarios check sample CLI output and exit codes. Offline integration focuses on the QA commands and isolated tools, not a remote service. | Use product requirements for expected results, invalid inputs, and external failures. |
| Data integrity and lifecycle | Types help with code-level shapes. There is no general migration, concurrency, or recovery gate. | Where applicable, test transactional invariants, migration before/after states, concurrent writes, recovery, and incompatible data. |

## 5. Test Strength

| Property | Template coverage | Limits |
|---|---|---|
| Risk in complex, poorly tested functions | **Protection:** `gate-crap` independently requires Radon CC <= 10 and CRAP <= 30. A single fast run collects executed lines for CRAP. **Indicator:** the separate coverage report has no floor. | Full coverage does not waive the CC limit or prove that assertions detect relevant defects. |
| Sensitivity to behavioral changes | **Protection in a separate slow lane:** `check-mutation` rejects surviving mutations and incomplete results with mutmut. It is not part of `gate-static` or `gate-full`. | Only the selected sources, tests, and generated mutations are evaluated. See [Mutation Testing](../MUTATION_TESTING.md). |
| Valid and isolated tests | **Protection:** strict pytest settings reject unknown configuration and markers, disallowed warnings, and unexpected success of xfail tests. Offline integration is separate from fast and slow tests. | This does not detect all flaky tests, hidden order dependencies, or unrealistic fixtures. |

## 6. Security And Privacy

| Property | Template coverage | Limits |
|---|---|---|
| Unsafe constructs and data flows | **Protection:** selected Ruff S rules. **Indicators:** CodeQL Python `security-extended` alerts. The [CodeQL workflow](../../.github/workflows/codeql.yml) can skip unavailable scanning on private repositories. | An alert, successful workflow, and merge policy are distinct. A clean scan does not prove authorization or absence of vulnerabilities. |
| Known vulnerable dependencies | **Protection:** pip-audit checks the locked dependency set. Dependency Review checks vulnerable additions of moderate severity and above on eligible public PRs. **Indicator:** OSV monitors the lockfile without blocking on findings. | These checks depend on known advisory data. They do not audit all transitive behavior or the entire container. |
| Access, isolation, and privacy | No universal role/object authorization, sensitive logging, retention, or deletion gate. | Protect the product's access model and data lifecycle with explicit policies and scenarios. |

## 7. Operation

| Property | Template coverage | Limits |
|---|---|---|
| Startup and basic health | **Protection for Docker:** `gate-runtime-smoke` validates Compose and Docker, builds and starts the service, waits for health, and runs the installed CLI. Logs help diagnose failure. | This is one startup scenario, not a check of alerting, availability under traffic, or recovery. |
| Fault tolerance and recovery | No generic gate for interruptions, overload, failed peers, restore, or replay. | Choose failure scenarios, acceptable data loss, and recovery time according to the service's guarantees. |
| Performance and resources | Ruff PERF checks mapped patterns; the runtime smoke does not measure service performance. | Load measurements are indicators until a project defines a representative scenario and a reproducible latency, throughput, or resource budget. |

## 8. Compatibility And Use

| Property | Template coverage | Limits |
|---|---|---|
| Installable artifact and startup contract | **Protection:** `gate-package-smoke` builds and installs a wheel into an isolated environment and runs `--help` and `health` outside the checkout. | One environment is not a platform or Python-version matrix. Neither smoke test establishes byte-for-byte reproducibility. |
| Backward compatibility and usability | Sample CLI scenarios establish selected behavior, not compatibility between releases. Manual semantic clone analysis does not compare versioned contracts. | Test supported APIs, schemas, and CLI behavior against the compatibility promise. Usability and accessibility require evaluation from the consumer's perspective. |

## 9. QA And Delivery Controls

| Control | Template coverage | Limits |
|---|---|---|
| Gate execution and cost | `gate-full` runs `gate-static`, `gate-crap`, offline `gate-integration`, `gate-deps-vuln`, and `gate-runtime-smoke`. The fast tests and image build run once each. CI uses the same recipes in separate jobs and skips heavy work for documentation-only changes. | A green run means the applicable checks passed, not that every project capability or optional report was exercised. |
| Scope and exceptions | **Protection:** configured local suppression families have a zero budget. Clone checking verifies scope, results, and reviewed exceptions. | This does not govern every tool's suppression syntax. Changing limits and exception rules is a policy change. |
| Dependencies and workflow validity | **Protection:** lock sync, deptry, actionlint, and allowed reference forms for Actions and images. Dependency submission provides data to other checks. | A permitted tag is not an immutable digest, a signature, or proof of reproducibility. |
| Release and branch protection | **Protection:** PR release metadata and commits are validated; publishing requires successful push CI on `main` at the exact release PR merge SHA. | These files do not establish live GitHub rulesets, required statuses, security settings, or whether a published release was deployed. |
