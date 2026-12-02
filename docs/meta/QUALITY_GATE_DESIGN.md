# Deterministic Quality Gates: Taxonomy and Anti-Overengineering Design

**Status:** proposed design and living research inventory; not an active gate policy.  
**Initial assessment:** 2026-12-02, template v0.4.1, Python 3.14.  
**Audience:** template maintainers and coding agents evaluating or adopting QA tooling.

This document maps the quality problems that deterministic tools can detect, the
coverage already supplied by this template, and the remaining design space. It
is intentionally broader than the next implementation task. It should evolve as
experiments establish which detectors are worth making blocking.

The normative contract remains [AGENTS.md](../../AGENTS.md),
[Best Practices](../BEST_PRACTICES.md), and the executable configuration. The
[roadmap](ROADMAP.md) is a separate list of maintainer work. This document does
not change those contracts. It belongs in template-maintainer metadata until
validated practices are promoted into the reusable QA documentation.

## 1. Motivation and design objective

The template is knowledge as code: a coding agent should get timely, actionable,
reproducible feedback from executable checks rather than rely solely on a
reviewer's judgment or on remembering a long instruction list.

Traditional linting detects local implementation problems well. Architecture
conformance checks enforce declared boundaries. Neither by itself prevents an
agent from building a perfectly lint-clean, well-tested, unnecessarily elaborate
system. A function with low cyclomatic complexity can still sit behind five
unnecessary forwarding layers. A correct dependency graph can still contain
twice as many modules as the problem warrants.

The objective is to maximize useful, complementary deterministic signals about
code and design quality, subject to acceptable execution time, reproducibility,
precision, maintainability and developer experience. Cheap checks are welcome,
including overlapping checks when experiments show independent detection value.
A single tool per axis is not a requirement; a new tool must not be adopted
merely because it reports a new number.

Target operating model:

- Local, offline execution after dependency installation; no language model,
  inference API, network service or embedding model in the ordinary gate.
- A single reproducible local/CI contract, with strict hard gates for validated
  rules, actionable diagnostics and explicit review of exceptional cases.
- A broad experimental signal portfolio before deciding which signals deserve
  hard enforcement, rather than selecting one analyzer prematurely.
- Fast feedback measured on real projects: milliseconds to a few seconds per
  cheap analyzer are desirable, but measured marginal cost and aggregate
  latency matter more than an arbitrary per-tool cutoff.
- Prefer ready-made deterministic CLIs, existing pinned tools and native
  enforcement. Add a thin report/exit-code adapter only when needed; avoid
  implementing a competing analyzer or a general-purpose QA framework.
- Keep Python 3.14 support, the existing package manager and locked dev tooling.
  Evaluate new tools for license and redistribution implications as well as
  installation/platform support.

## 2. Definitions and epistemic limits

**Complexity** is a property of a solution: branching, coupling, graph depth,
state space, number of components, operational dependencies, and so on.

**Overengineering** is unnecessary complexity relative to a problem and its
constraints. **Underengineering** is insufficient design or capability for those
constraints. Both can be harmful. A signal of one is not proof of either.

Let S be the required behavior and non-functional constraints, I the current
implementation and C a chosen complexity/cost vector. A sufficient witness of
avoidable complexity is an alternative I' satisfying S that is no worse across
the chosen relevant dimensions and strictly better in at least one. This is a
Pareto-dominance criterion under an explicitly stated model, not a universal
measure of software quality. A cheaper scalar cost under a justified weighting
is another, weaker criterion; weights can hide trade-offs.

The same implementation can be appropriate for a payment platform and
overengineered for a personal utility. Code alone cannot resolve this
distinction. Tests establish only the properties they actually check. Formal
equivalence, program synthesis/minimization, equality saturation, debloating
and architecture design-space optimization are related research directions,
not dependencies of the present work.

Three categories of deterministic evidence are relevant:

| Category | What it establishes | Example |
| --- | --- | --- |
| Invariant / conformance | A rule or declared constraint is violated in the modeled scope | Forbidden import, configured cycle prohibition |
| Metric / smell | A repeatable structural measurement or suspicious pattern | Cognitive complexity, low cohesion, forwarding class |
| Requirement-relative evidence | A feature or architectural decision is unsupported by a specified requirement, or a simpler valid alternative exists | Unneeded queue, redundant deployment boundary |

An analyzer can deterministically report a smell even when the smell is not a
defect. Python's dynamic imports, decorators, metaclasses, duck typing,
reflection, plugin loading and external callers limit static completeness.
Absence of findings is not evidence of absence of overengineering. For each
rule distinguish a definite policy violation from an empirical signal whose
interpretation is context-dependent.

## 3. Taxonomy and coverage map

This is a working taxonomy for this project, not a standardized classification.
Axes overlap by design; different measurements of the same entity may be
complementary. Stable IDs make this map useful when comparing future tools and
recording findings.

Coverage states:

- **Enforced**: an explicit current blocking check targets the specified
  measurable property; it does not imply exhaustive detection of the axis.
- **Partial**: some manifestations are checked, but material gaps remain.
- **Open**: no dedicated blocking check was identified in the inspected
  configuration.
- **Contextual**: code alone is insufficient; only project-specific contracts,
  evidence or review can establish the property.

The inventory is based on the template's
[pyproject.toml](../../pyproject.toml), [Justfile](../../Justfile),
[tach.toml](../../tach.toml), [CI workflow](../../.github/workflows/ci.yml),
[clone contract](../CODE_CLONES.md) and [agent rules](../../AGENTS.md).
Candidate names below mean possible incremental coverage, not adopted tools.

### 3.1 Implementation and local reasoning

| ID / axis | Manifestations or measurable properties | Existing coverage | Incremental candidates / gaps |
| --- | --- | --- | --- |
| IMP-01 Syntax, idioms, local hygiene | Needless constructs, repeated expressions, unused locals, avoidable nesting or branches, inconsistent idioms | **Enforced:** Ruff (F, SIM, PIE, FURB, UP, etc.), compileall; selected preview rules | Audit Ruff rule gaps; selected WPS or Pylint rules only where non-redundant |
| IMP-02 Control-flow / cyclomatic complexity | Number of independent control-flow paths; too many decisions, returns, branches | **Enforced:** independent Radon CC <= 10 for production functions; Ruff C90 and selected PLR rules | PySCN may add module and executable class-body scope; compare model definitions before adding |
| IMP-03 Cognitive complexity | Nesting penalty, interrupts to linear flow, mental load not captured by CC | **Open:** Ruff simplifies certain constructs but no dedicated cognitive-complexity threshold | PySCN, Complexipy; compare scores and boundary cases |
| IMP-04 Local size and density | Statements, locals, arguments, expression/line density, nesting, excessive boolean expressions | **Partial:** Ruff PLR09, explicit PLR0914/0916/0917, PLR17 and related rules | WPS Jones score, missing Ruff preview rules, Pylint; distinguish size from actual responsibility |
| IMP-05 Algorithmic / resource complexity | Needless loops, repeated computation, inefficient allocation, unnecessary asymptotic cost | **Partial:** Ruff PERF and simplification rules; no general complexity or performance proof | Targeted patterns, deterministic benchmarks for project-specific resource contracts; contextual asymptotic optimality |
| IMP-06 Dead or unreachable implementation | Unused definitions, arguments, imports, unreachable branches and statements | **Partial:** Vulture confidence >= 80, Ruff ARG/F, basedpyright checks as configured | PySCN CFG reachability; compare dynamic-registration false positives and parse coverage |
| IMP-07 Duplication and divergence | Exact, renamed, near-miss and structural/data-flow clones | **Enforced for reported findings:** PySCN + jscpd with reviewed exceptions | Cross-file data clumps, redundant interfaces, behavior-level duplication; no detector completeness claim |
| IMP-08 Type and state modeling | Unknown/Any, bare generics, avoidable casts, optional-state complexity, invalid state combinations | **Partial:** basedpyright production type rules, Ruff | Project-specific invariants; evaluate precision of type-based smells without forcing wrappers |

### 3.2 Abstraction and object design

| ID / axis | Manifestations or measurable properties | Existing coverage | Incremental candidates / gaps |
| --- | --- | --- | --- |
| ABS-01 Speculative generality / YAGNI | Unused extension points, ABCs with no concrete descendants, one-implementation interfaces/factories, generic machinery used in one way | **Partial:** Vulture and Ruff detect some unused artifacts, not necessity of live abstractions | smellcheck SC507, PyExamine Speculative Generality, PySCN DI rules; single-implementation and generic-specialization checks require evaluation |
| ABS-02 Indirection and delegation | Pass-through methods, forwarding-only classes, unnecessary adapters, service locators, deep call/message chains | **Open:** no dedicated delegation/depth gate | smellcheck SC805, PyExamine Middle Man / Message Chains, WPS219 (attribute/subscript access, not general call depth), PySCN dependency graph/DI signals |
| ABS-03 Underutilized units / fragmentation | Lazy classes, tiny modules with no independent role, pure re-exports, unnecessary class/function boundaries | **Open:** Vulture detects some unreferenced units, not live low-value boundaries | smellcheck SC306/SC509, PyExamine Lazy Class / Orphan Module, Pylint R0903; allow deliberate API facades and value types |
| ABS-04 Redundant abstractions / models | Nearly identical module/class interfaces, multiple DTOs carrying the same fields, parallel hierarchies, wrappers with duplicated responsibility | **Partial:** clone detection for similar code, not structural intent | PyExamine Redundant Abstractions / Alternative Classes / Parallel Inheritance; check similarity and semantic ambiguity |
| ABS-05 Cohesion and responsibility | Unrelated method groups inside a class, god class/module, procedural bag of unrelated functions | **Open** for dedicated cohesion metrics; local size rules are indirect | PySCN LCOM4/package cohesion, smellcheck SC801/SC504, PyExamine structural metrics, WPS202/214, Ruff PLR0904 |
| ABS-06 Coupling / knowledge leakage | Classes know too many other classes, feature envy, private-field access, broad interfaces | **Partial:** import contracts constrain selected module edges, not class coupling | PySCN CBO, smellcheck SC211/SC506/SC802/SC803/SC804, PyExamine Inappropriate Intimacy and coupling metrics |
| ABS-07 Inheritance and polymorphism | Deep/wide hierarchies, many base classes, unused subclasses or unnecessary polymorphism | **Open** for dedicated inheritance metrics | smellcheck SC308/SC309, PyExamine, WPS215, Pylint R0901 |
| ABS-08 Parameter/configuration generality | Unused parameters, single-valued config, repeated parameter clusters, too many modes, boolean flags, unnecessary configurability | **Partial:** Ruff ARG/PLR and type checking | PyExamine Data Clumps / Speculative Generality, smellcheck selected function rules; whole-program constant/variant analysis is an open gap |

### 3.3 Module, architecture and fitness

| ID / axis | Manifestations or measurable properties | Existing coverage | Incremental candidates / gaps |
| --- | --- | --- | --- |
| ARC-01 Declared architecture fitness | Forbidden edges, directional layering, exact allowed module dependencies | **Enforced:** import-linter semantic contracts + Tach exact graph, explicit layers | Extend project-specific contracts; Tach visibility/interfaces where justified, no redundant framework |
| ARC-02 Cycles and dependency correctness | Strongly connected components, stale declared edges, forbidden boundaries, undeclared imports | **Enforced within configured scope:** Tach forbid_circular_dependencies, exact=true; import-linter | PySCN graph as cross-check only if it catches real misses; compare TYPE_CHECKING and dynamic imports |
| ARC-03 Graph depth and indirection | Deep import chains, many hops across layers, unnecessary middle components | **Open:** legal edges may form needlessly deep paths | PySCN dependency analysis; architecture-specific path/hop budget as an optional fitness function |
| ARC-04 Fan-in/out and hub/dense structure | Highly connected hubs, broad coupling, dense package graph, dependency hotspots | **Partial:** boundaries restrict edges but no dedicated graph-metric gate | PySCN deps/CBO, smellcheck SC803, PyExamine Hub-like Dependency, DPy, Arcan |
| ARC-05 Package cohesion / decomposition | Low internal cohesion, disconnected subgraphs, scattered functionality, over- or under-fragmentation | **Open:** no dedicated cohesion/decomposition metric | PySCN package cohesion/communities, PyExamine Orphan Module / Scattered Functionality / God Object; community clustering is diagnostic, not an architecture oracle |
| ARC-06 Dependency stability / direction | Stable module depends on more unstable module; shared core depends on volatile delivery details | **Partial:** import-linter/Tach explicitly enforce known directions | smellcheck SC508, PyExamine Unstable Dependency, DPy/Arcan; empirical change coupling needs Git history |
| ARC-07 Boundary/interface fitness | Public interfaces, visibility, re-exports, bypassing domain APIs, architectural drift | **Partial:** Tach/import-linter configured boundaries; type checks | Tach visibility/interfaces (roadmap), richer import-linter contracts, targeted rule-based AST checks; avoid imposing fixed architecture on every generated project |
| ARC-08 Dependencies and infrastructure | Unused third-party packages, duplicate capabilities, unnecessary services, serialization and network/process hops | **Partial:** deptry, lock sync, package/runtime smokes; actual need is contextual | Project-specific service inventory, dependency/hop budgets, explicit approval for new infrastructure; deptry cannot judge whether a used package is needed |
| ARC-09 Evolution / temporal design | Modules always changed together, speculative abstractions never extended, hotspots, increasing fragmentation | **Open:** Git history not part of ordinary architecture gates | Evaluate deterministic Git co-change/hotspot analysis separately; useful audit, threshold needs history |
| ARC-10 Requirement/operational fitness | Extra features, unnecessary scalability, excessive retry or caching layers, unjustified failure modes, operational cost | **Contextual:** project tests/runtime smoke cover specified behavior, not minimality | Explicit requirement traceability, SLO/resource contracts, service budgets and architectural decision review; do not claim general automated proof |

### 3.4 Adjacent quality properties

These gates are not direct overengineering detectors, but influence how safe and
useful simplification is. They must not be weakened to make a new detector pass.

| ID / axis | Existing coverage | Remaining question |
| --- | --- | --- |
| QA-01 Testability / change risk | Radon CC <= 10 AND CRAP <= 30 per production function using one covered fast test run | Cognitive complexity and structural risk are separate; coverage alone cannot waive CC |
| QA-02 Behavioral verification | Strict pytest, offline integration, packaging and runtime smoke; mutmut optional slow gate | Test suite strength and specified behavior, not proof of minimum design |
| QA-03 Suppression / policy integrity | Zero baseline for selected local suppressions; clone exceptions explicitly reviewed | Extend to every newly adopted tool's disable/exclude/baseline mechanisms |
| QA-04 Dependency/supply-chain security | Ruff S, deptry, lock sync, pip-audit, actionlint, supply-chain pins and separate security workflows | Preserve existing policy; not part of smell-tool selection |
| QA-05 Tooling complexity | Existing shared Just/CI commands and proportionality guidance | Avoid overengineering the QA infrastructure itself; measure adapter and maintenance cost |

## 4. Current executable baseline

Snapshot of the template, not a prescription for every consumer repository.

| Tool / check | Current role and scope |
| --- | --- |
| Ruff | Lint/format over src, scripts, tests; explicit preview complexity rules; selected security, simplification, unused argument/import and performance rules |
| Radon + pytest coverage + scripts/crap_gate.py | Independent absolute CC and CRAP limits per production function; one fast unit run |
| basedpyright | Static types; Unknown types and bare generics rejected in production environment; tests checked separately |
| Vulture | Dead-code scan of source, scripts, tests at confidence 80; framework decorator exceptions |
| PySCN 1.33.2 | Pinned native tool used by the clone gate; additional analyzer modes not currently required |
| jscpd 5.4.3 | Complementary clone detection; combined token/near-miss/AST analysis via clone adapter |
| import-linter | Named semantic contracts; sample core independent from CLI |
| Tach 0.35+ | Full explicit module graph, exact=true, root_module=forbid, layers_explicit_depends_on=true, forbid_circular_dependencies=true, type-checking imports included |
| deptry | Declared versus imported dependencies |
| Suppression budget and clone acceptance adapter | Explicit exceptions; stale permissions and invalid/partial clone reports fail |
| pytest / mutmut | Strict tests; mutation testing is a separate optional slow audit |
| Other existing checks | Lockfile, compile, workflow/supply-chain, vulnerability audit, package install and runtime smoke |

The effective versions/settings come from the locked environment and executable
gate, not a prose snapshot. If documentation disagrees with configuration,
reconcile it during the relevant adoption work.

Architecture fitness functions are already present: import-linter and Tach
enforce architecture intent, not just source style. Do not confuse compliance
with a declared graph with discovery of a better graph. In particular, updating
Tach's declarations to make an unnecessary dependency legal is not evidence that
the dependency was justified.

## 5. Candidate tool inventory

The following are real tools or existing features considered in the initial
research. Documentation-level capabilities are not empirical results. No new
analyzer was installed or run against the template or consumer projects for this
document. Validate the pinned version, exact CLI semantics, parser coverage,
license and runtime before adoption. Rule identifiers are starting points, not
approved policy.

### 5.1 First-wave candidates (high expected incremental value)

#### Existing PySCN — expand use before adding dependencies

Sources: [repository](https://github.com/ludo-technologies/pyscn),
[documentation](https://docs.codescan.dev/pyscn/),
[check CLI](https://docs.codescan.dev/pyscn/cli/check/),
[analyze CLI](https://docs.codescan.dev/pyscn/cli/analyze/).

- Coverage: IMP-03/06, ABS-05/06, ARC-03/04/05; also evaluate opt-in DI
  anti-patterns against ABS-01/02. Package cohesion and module graph/community
  outputs are exploratory until verified against the installed version.
- Candidate measurements: cognitive complexity, CBO (coupling between objects),
  LCOM4 (connected components of methods related through fields/calls under the
  tool's model), module fan-in/out, package cohesion, import chain depth,
  executable class/module complexity, CFG dead code and DI findings.
- Native blocking check supports selected analyses, including dead code and
  opt-in DI. Its max-complexity threshold is documented as cyclomatic, not a
  dedicated cognitive threshold. CBO/LCOM/dependency metrics may need a thin
  JSON threshold adapter; do not use the aggregate Health Score as a gate.
- Experiment commands (confirm pinned CLI help before execution):

  ~~~sh
  uv run --locked pyscn check --select deadcode src/
  uv run --locked pyscn check --select di src/
  uv run --locked pyscn analyze --select complexity,cbo,lcom,deps --min-complexity 0 --json --output - src/
  ~~~

- Compare CFG unreachable-code findings with Vulture and Ruff; preserve the
  existing clone pipeline and do not duplicate expensive clone scans.
  Investigate whether report generation can be shared without changing clone
  scope/settings or weakening its report-integrity contract. Community
  detection may have nondeterministic defaults; verify fixed seeds and
  stable output before any enforcement.
- No new runtime dependency if the pinned version supports a needed mode.
  Verify all claims against 1.33.2 rather than assuming current upstream docs
  describe that release.

#### smellcheck — direct anti-overengineering signals

Sources: [repository and rule catalog](https://github.com/cheickmec/smellcheck),
[PyPI](https://pypi.org/project/smellcheck/).

- High-interest rules: SC306 Lazy Class, SC507 Speculative Generality,
  SC509 Lazy Module, SC805 Middle Man; add SC211 Feature Envy, SC308/309
  inheritance, SC504 God Module, SC506 Inappropriate Intimacy, SC508 Unstable
  Dependency, SC801 cohesion, SC802 coupling, SC803 fan-out, SC804 response
  metrics to the trial inventory.
- Python AST and cross-file rules; inspect the executable subset rather than
  assuming every documented refactoring pattern is implemented. Use the CLI,
  not the optional agent skill. Select rules explicitly and inspect severity
  and suppression behavior.
- Example trial (verify flags with the pinned release):

  ~~~sh
  uv run smellcheck src/ --select SC306,SC507,SC509,SC805 --fail-on info --no-cache
  ~~~

- Promising lightweight CLI, but younger/beta tool: verify Python 3.14 syntax
  and classifiers, exit codes, cache invalidation, exclusions, rule IDs,
  precision and project-level discovery. Do not auto-enable the whole catalog.
- Known conceptual risk: a one-method command object, protocol, dataclass,
  adapter or public re-export may be intentional. Detecting a pattern is not
  proving that the abstraction should be deleted.

#### PyExamine (code-quality-analyzer) — design and architecture smell catalog

Sources: [repository](https://github.com/KarthikShivasankar/python_smells_detector),
[documentation](https://python-smell.readthedocs.io/en/latest/),
[PyPI](https://pypi.org/project/code-quality-analyzer/).

- High-interest detectors: Redundant Abstractions (similar public function
  sets in modules), Alternative Classes, Middle Man, Lazy Class, Speculative
  Generality, Data Clumps, Message Chains, Orphan Module, Hub-like Dependency,
  Unstable Dependency, Scattered Functionality and structural metrics.
- CLI: package code-quality-analyzer, command analyze_code_quality; inspect
  --type, --config, --format json and --fail-on for the chosen version.
  Verify claimed Python 3.14 support and AST/astroid dependencies.

  ~~~sh
  uv run analyze_code_quality src/ --format json --fail-on high
  ~~~

- Important fail-closed concern: upstream describes per-file analysis errors
  being caught rather than aborting. Validate the JSON errors and file
  inventory; do not trust exit 0 alone. Confirm the exact report schema and
  whether any analyzers silently skip input. Compare import resolution,
  including TYPE_CHECKING behavior, with Tach's configuration.
- Test the distinct value of its graph/interface detectors against smellcheck
  and PySCN. Thresholds such as the minimum count of concrete subclasses are
  hypotheses, not architectural truths.
- Candidate for targeted report gating if the native failure controls cannot
  enforce a narrow, verified set of rules. No production adoption until
  integrity and signal quality are demonstrated.

#### Ruff rule audit — existing tool, near-zero marginal execution cost

Sources: [rule catalog](https://docs.astral.sh/ruff/rules/),
[PLR0904](https://docs.astral.sh/ruff/rules/too-many-public-methods/),
[preview rules](https://docs.astral.sh/ruff/preview/).

- Compare effective selected rules to the pinned rule catalog, including
  PLR0904 (too many public methods) and other relevant design/refactor
  previews not explicitly enabled. With explicit-preview-rules=true a broad
  prefix does not activate all preview rules.
- Inspect actual resolved settings and representative diagnostics, not only
  prefixes in pyproject.toml. Keep a single Ruff invocation in the aggregate
  gate. Do not enable size rules merely to make the code look smaller.

### 5.2 Second-wave candidates (mature or focused additions)

#### Complexipy — dedicated cognitive complexity

Sources: [repository](https://github.com/rohaquinlop/complexipy),
[usage guide](https://complexipy.com/usage-guide/),
[configuration](https://complexipy.com/configuration/).

Rust-based deterministic analyzer with a configurable cognitive-complexity
threshold, native CI failure, structured output and AST refactoring suggestions.
Trial:

~~~sh
uv run complexipy src/ --max-complexity-allowed 15 --no-ignore
~~~

15 is an upstream starting point for experimentation, not an adopted threshold.
Verify parse errors, project discovery, snapshot behavior (disable inherited
waivers for absolute gates), suppression resistance and Python 3.14 support.
Compare PySCN cognitive-complexity results on identical fixtures; prefer the
smallest reliable combination unless both models supply material independent
signal. The existing CC and CRAP ceilings remain independent.

#### wemake-python-styleguide (WPS) — selected module/class-level rules

Sources: [repository](https://github.com/wemake-services/wemake-python-styleguide),
[complexity rules](https://wemake-python-styleguide.readthedocs.io/en/latest/pages/usage/violations/complexity.html).

Evaluate non-overlapping rules through Flake8, especially WPS200 (Jones module
score), WPS201/203 (imports/imported names), WPS202 (module members), WPS214
(methods), WPS215 (bases), WPS216 (decorators), WPS219 (access depth), WPS220/221
(nesting/line complexity), WPS230 (public attributes). Check current rule
availability and defaults at the pinned release; avoid enabling the entire
styleguide.

~~~sh
uv run flake8 src/ --select=WPS200,WPS201,WPS202,WPS215,WPS216,WPS219
~~~

Size/count rules are particularly susceptible to gaming by mechanical
fragmentation. Evaluate jointly with lower-bound anti-indirection rules.
Verify that Flake8 itself does not introduce unplanned duplicate lint behavior,
and review all suppression and ignore paths.

#### Pylint — selective design checker

Source: [message catalog](https://pylint.pycqa.org/en/stable/user_guide/messages/messages_overview.html).

Mature Python analyzer; evaluate R0901 (too many ancestors), R0902 (too many
instance attributes), R0903 (too few public methods), R0904 (too many public
methods), and other design/refactor messages after comparing Ruff coverage.
Use explicit enable/disable settings and verify exit status. Pylint's richer
inference can be valuable, but an extra general linter with largely duplicate
findings is not automatically useful. R0903 is especially noisy for legitimate
small classes and value objects.

#### Existing architecture fitness tools — deepen, not duplicate

Sources: [Tach](https://github.com/tach-org/tach),
[import-linter](https://github.com/seddonym/import-linter).

Evaluate Tach visibility/interfaces and richer import-linter contracts where
real product boundaries justify them. Candidate project-specific fitness
functions include allowed public APIs, network-hop limits, explicit external
dependencies and maximum layering depth. Avoid requiring fixed layers or
services in every consumer project. Only consider a separate rule engine
(e.g. a targeted deterministic AST rule via [Semgrep](https://semgrep.dev/))
if a validated rule cannot be expressed with the existing tools. Verify
offline rule packs, licensing and parser support rather than adding a generic
rules engine preemptively.

### 5.3 Broader research inventory / conditional candidates

Retain these leads for comparison, not immediate dependencies:

| Tool | Relevance | Adoption concern |
| --- | --- | --- |
| [Designite Python (DPy)](https://www.designite-tools.com/products-dpy), [CLI docs](https://www.designite-tools.com/docs/dpy.html) | Specialized architecture, design, implementation smells and OO metrics; useful reference catalog | Proprietary distribution/licensing, availability, local/CI failure behavior and Python 3.14 need verification |
| [Arcan](https://docs.arcan.tech/latest/architectural_smells/) | Architecture smells over dependency graphs, hubs, cycles, unstable dependencies | Previously identified Python support only through 3.11; verify latest supported grammar, CLI/license before considering |
| [Sonargraph](https://www.hello2morrow.com/products/sonargraph) | Architectural conformance, structural metrics and graph analysis | Python support, headless integration and licensing not established for this template |
| [Structure101](https://structure101.com/) | Structural complexity, layering and dependency analysis | Python CLI suitability not established |
| [Lattix](https://www.lattix.com/) | Dependency structure and architecture rules | Python CLI suitability/licensing not established |
| [SonarQube](https://www.sonarsource.com/products/sonarqube/) | Broad smell/quality-gate catalog, cognitive complexity reference | Server/service and operational overhead; not the first choice for an offline lightweight template |
| Pyscent, SMART-Dal | Additional Python smell-detector research leads mentioned in smellcheck's comparison | Verify project identity, maintenance, executable rules, Python 3.14, installation and gate semantics before ranking |
| Deterministic Git co-change/hotspot tools | ARC-09: change coupling and unused generality across time | History depth, renames, generated files, batch changes, insufficient history; initially audit only |

The inventory is open-ended. The absence of a tool here is not a judgment of
its quality. Add new candidates with the exact slot(s) they cover, a primary
source, evidence level and the reason to evaluate them.

### 5.4 Deferred research, explicitly outside this experiment

Formal alternatives and minimality are intellectually relevant but not needed
to implement cheap deterministic gates: [Alloy](https://alloytools.org/),
[Z3](https://microsoft.github.io/z3guide/), [PerOpteryx](https://www.palladio-simulator.com/tools/peropteryx/),
[Perses](https://github.com/uw-pluverse/perses), [egg](https://egraphs-good.github.io/)
and related design-space exploration, program reduction and equality
saturation. Revisit only if requirements/specification become sufficiently
formal and the research has a concrete payoff. No LLM judge as a CI dependency.

## 6. Balancing the signal portfolio

The gate set is a constraint system, not a contest to maximize a health score.
An agent can optimize the measured proxy at the expense of real design quality
(Goodhart's law). Independent gates can narrow the space of bad solutions from
opposite sides.

| Pressure | Typical agent workaround | Counter-signal / safeguard |
| --- | --- | --- |
| Upper CC, method size or cognitive complexity | Split one function into many forwarding functions/classes | Middle Man, call/import depth, speculative generality, cohesion; review the whole call chain |
| Maximum class or module size | Mechanical decomposition into tiny classes/packages | Lazy Class/Module, package cohesion, orphan detection, architecture fitness |
| Low CBO or strict dependencies | Introduce facades, interfaces, containers, dynamic indirection to hide edges | Delegation, DI anti-patterns, explicit graph scope; inspect dynamic edges |
| High cohesion / single responsibility | Artificially create shared state or over-split independent operations | Fan-out, unnecessary state/abstraction checks, positive fixtures for stateless utilities |
| Clone removal | Create a premature shared abstraction for unrelated responsibilities | Reviewed clone exceptions, redundant abstraction and indirection signals; do not force DRY across independent contracts |
| Few public methods / shallow hierarchy | Hide methods, replace typed interfaces with generic dispatch or dictionaries | Type strictness, cognitive complexity, public API contracts; test deliberate small types |
| Dead code / orphan detection | Add fake references, unnecessary registrations or exports | Reachability and behavior verification, reviewed entrypoints, no dummy usage |
| Strict architecture conformance | Expand allowed edges or add arbitrary layers to make code pass | Policy changes reviewed independently of product fixes; graph metrics and requirement context |
| Testability / CRAP | Write superficial tests or lower CC by fragmentation | Independent CC limit, behavioral tests, optional mutation audit, design signals |

Use a metric vector rather than a weighted health score. Good coverage cannot
compensate for high CC; low CC cannot compensate for unnecessary delegation.
Conversely, a low-method count or a one-implementation interface is not
inherently wrong. A public facade, a plugin contract, a strategy needed by a
known consumer, a small data/value object, a framework entrypoint and an
adapter providing actual isolation are useful negative-control cases.

**Hard gates should be strict after validation, not indiscriminately strict
before validation.** Start new tools in a bounded evaluation lane; promote
individual checks when they have demonstrated value. Do not weaken existing
gates during experiments. Prefer an absolute threshold for greenfield
projects. Brownfield debt may require a reviewed narrow baseline/ratchet, with
a separate decision to remove it, never an automatic blanket acceptance.

A finding disposition can be: actual defect (fix), justified structure
(reviewed exception if the rule is retained), detector limitation (upstream
issue or rule selection), or policy defect (deliberate reviewed change).
Never insert pointless methods, fake callers, extra abstractions or
suppression comments solely to satisfy a metric. When a real trade-off exists,
prefer fixing the design over optimizing the displayed score.

## 7. Hard-gate engineering contract

Every promoted tool/rule must satisfy the following.

1. **Reproducibility.** Pin the version and effective configuration; deterministic
   traversal and output normalization; verify cold and warm runs, fresh checkout
   and repeated runs; do not rely on wall-clock, network, hidden configuration,
   randomness or unpinned remote rules. Use fixed seeds where supported.
2. **Correct scope.** Define production roots, maintained QA scripts, tests and
   generated/vendor exclusions explicitly. Test representative Python 3.14
   constructs (including t-strings where supported), src layout, packages,
   namespace packages as applicable, relative and TYPE_CHECKING imports,
   decorators, protocols, async, nested scopes, entrypoints and dynamic cases.
   Do not silently narrow scope. Tests/scripts can have different thresholds
   if justified and recorded; don't copy production object rules to pytest
   fixtures automatically.
3. **Fail closed.** Missing executable, timeout, invalid config, unreadable
   inputs, parse errors, incomplete output, skipped required files, missing
   fields, schema mismatch, observable truncation or unsupported grammar
   must not look like success. Prefer native behavior; add only the smallest
   report validator needed to enforce completeness. Distinguish clean results,
   real findings, and analyzer failure. Check that diagnostics identify the
   entity, rule, location, actual value and threshold when relevant.
4. **Suppression resistance.** Inventory inline ignores, baseline files,
   exclusions, automatic waivers, severity settings and alternate configs.
   Respect the existing suppression-budget policy; extend it deliberately
   for any new mechanism. Prefer explicit no-ignore settings where supported.
   If exceptions are essential, follow the reviewed-exception pattern in
   [Code Clone Detection](../CODE_CLONES.md), with narrow identity and reason,
   stale-entry detection and no automatic acceptance. Do not build an
   exception framework until actual requirements justify it.
5. **CI parity.** Integrate cheap validated checks as named Just recipes in
   just check (which CI already calls), with identical local/CI semantics.
   Preserve one execution per needed analysis; avoid a separate workflow
   for every tool. Report-only experiments are not required jobs. A slow
   tool is an audit candidate, not automatically part of verify.
6. **Policy trust boundary.** A coding agent with write access can edit gates,
   config, workflow paths and exceptions; hard gates are not a sandbox.
   Protect/review policy changes, keep executable settings outside Markdown
   and documentation-only skip paths, and verify branch protection/required
   CI where appropriate. Do not allow candidate tools to rewrite files
   automatically during validation.
7. **Maintainability.** Prefer native exit codes, configuration and output.
   Preserve locked installation and package-manager conventions. A small
   adapter may validate a report and apply thresholds; avoid creating a new
   analysis engine, generalized plugin system or common schema for its own sake.

## 8. Empirical evaluation plan

The first implementation task is an investigation, not an instruction to add
every candidate to CI.

### Phase A — inventory and establish baseline

- Record commit, Python version, locked tool versions, effective rule lists,
  current scope and full/individual gate timing on a representative machine.
- Map all configured checks to the stable taxonomy IDs above. Distinguish
  capabilities of a dependency from checks actually called by just check or
  just crap-check.
- Use the template for wiring verification and a small set of real consumer
  projects for signal evaluation. The tiny example service is not a credible
  architecture benchmark. Use available authorized local repositories; do
  not export their source or findings to third-party services.
- Read the actual detector implementation/docs as needed, especially
  severity, parse errors, skipped inputs, ignore semantics and versioned
  rule behavior.

### Phase B — evaluate detector quality

Construct small paired fixtures only when useful for an uncertainty or rule
family; do not add a permanent test for every individual lint finding.
Each pair should include a problematic and a justified/simpler form where
possible, with expected findings and reason. Preserve behavior in comparison
fixtures when testing a simplification. Run the detectors themselves; do not
test merely that a hand-written imitation recognizes a pattern.

| Fixture family | Positive case | Negative control |
| --- | --- | --- |
| Cognitive vs cyclomatic | Nested branching, complex boolean flow | Flat guard clauses with comparable CC |
| Forwarding / middle man | Wrapper methods that only delegate | Adapter adding authorization, transaction or protocol translation |
| Speculative generality | Unused extension point, one-shape factory with no role | Protocol boundary for external implementation, test seam or explicit plugin requirement |
| Lazy class/module | Stateless forwarding class, unnecessary re-export module | Value object, exception, command object, public package facade |
| Cohesion/coupling | Unrelated state/method clusters, broad concrete dependencies | Small cohesive value type, stateless utility module or justified orchestrator |
| Redundant abstraction | Two identical public interfaces and behavior | Independent APIs with same names but distinct semantics/lifecycles |
| Dependency topology | Deep intermediary chain, high fan-in/out hub | Justified layered module graph, stable public API, dependency injection boundary |
| Dead code and variants | Unreachable CFG path, unreferenced private symbol, dead config branch | Decorated route, CLI entrypoint, dynamic plugin, externally consumed API |
| Anti-gaming | Mechanical extraction that reduces local complexity but increases forwarding | Genuine decomposition with separate responsibilities |
| Failure integrity | Invalid syntax, unreadable/skipped file, truncated/invalid report, broken tool invocation | Clean complete scan, intentional empty scope, valid tiny file |

Run full-project scans, not merely changed files, for cross-file and
architectural smells. Explore tool disagreements rather than assuming a
majority vote is ground truth. For real projects, manually classify a sample
of findings and selected known problems/negative controls; report precision
and fixture recall with sample counts and uncertainty. Do not claim real-world
recall from unlabelled repositories.

Capture for every candidate rule:

| Field | Required evidence |
| --- | --- |
| Identity | Tool, pinned version, exact rule ID/name and taxonomy slots |
| Mechanism | AST/CFG/type inference/graph/metric, actual scope and assumptions |
| Gate semantics | CLI/config, exit behavior, parse/skip/report integrity, suppressions |
| Findings | True positives, false positives, known misses, examples, overlap with existing gates |
| Incremental value | New confirmed issues or complementary model beyond current findings |
| Performance | Cold/warm wall time, repeated-run range or p50/p95 where enough samples, aggregate marginal cost, repository size, peak memory if relevant |
| Ergonomics | Actionable output, reliable location, machine-readable format, offline execution |
| Cost | Dependencies, license, Python 3.14/platform compatibility, adapter/maintenance burden |
| Decision | Promote / tune and retest / diagnostic only / reject / defer, with reason |

A lightweight experiment report is sufficient; do not implement a permanent
benchmarking service or reporting subsystem.

### Phase C — calibrate the combined portfolio

Run all promising checks together. Examine overlap, contradictory remediation,
threshold sensitivity, worst-case project latency and actual simplification
outcomes after acting on findings. Compare before/after with existing gates and
behavioral tests. Investigate mechanical agent workarounds (especially
fragmentation, fake uses and extra abstractions) with negative controls.
Tune per-rule thresholds and intentional scopes rather than optimizing an
aggregate health score. Preserve useful complementary detections even if some
findings overlap.

### Phase D — promote and document

- Select a minimal *sufficient* set of reliable checks covering as many
  valuable slots as practical. Multiple cheap, complementary tools are fine.
- Introduce changes in reviewable increments; use the existing dev dependency
  group/lockfile, Just recipes, suppression policy and required CI path.
- Add focused tests only for necessary adapter contracts, especially failure
  integrity, not every tool finding. Follow the existing adoption procedures.
- Update this map and Best Practices with empirically established coverage,
  rationale, thresholds, exceptions, limitations and measured marginal cost.
- Keep non-promoted candidates and rejection reasons here, so the next agent
  does not repeat the same investigation.

### Initial evaluation queue (not an adoption decision)

| Priority | Work | Rationale |
| --- | --- | --- |
| P0 | Audit pinned PySCN modes and effective Ruff rules | Existing dependencies; new signals at potentially low marginal cost |
| P0 | Confirm fail-closed semantics and baseline timing | Prerequisite for valid hard-gate experiments |
| P1 | smellcheck anti-indirection/generalization/cohesion rules | Most direct cheap signals against live but low-value abstractions |
| P1 | PyExamine selected design/architecture detectors | Particularly redundant abstraction, data clumps, hubs, instability |
| P1 | Compare Complexipy against PySCN cognitive metrics | Dedicated native gate vs reuse; complements CC |
| P2 | Selected WPS/Pylint design rules; richer Tach/import-linter fitness | Fill remaining local/module/class gaps and actual boundary requirements |
| P3 | DPy/Arcan and remaining comparison tools; Git history | Conditional on compatibility, licensing and incremental value |
| Deferred | Formal minimization and requirement-relative synthesis | Not needed for the current practical gate expansion |

## 9. Definition of done for the investigation

- An evidence-backed coverage matrix exists for existing and candidate checks.
- Candidate versions, commands, runtime, failure integrity, false positives,
  known misses and suppression behavior have been checked on representative
  projects/fixtures.
- A reviewed decision exists for each evaluated rule, not just each tool.
- The proposed gates jointly oppose excessive complexity and excessive
  fragmentation, preserve current guarantees and remain fast enough for
  ordinary agent iteration.
- Findings that cannot be formalized without requirements are labeled as
  contextual gaps rather than declared solved.
- A subsequent implementation PR, if warranted, changes executable policy,
  dependencies and documentation deliberately and passes just verify. This
  research document itself does not authorize those changes.

## 10. Open questions

- Which unexercised PySCN analyzers are present and complete in the pinned
  release, and which can share work with existing scans safely?
- Which smellcheck and PyExamine rules actually detect real unnecessary
  abstractions in our code, rather than penalizing appropriate Python idioms?
- Do cognitive-complexity models materially disagree, and which disagreements
  are useful rather than implementation noise?
- Can the useful architecture metrics be enforced natively? If not, what is
  the smallest fail-closed adapter sufficient for the selected rules?
- Where should absolute graph/count thresholds differ for CLIs, services,
  libraries, QA scripts and tests? Which can be universal?
- How should future requirement or operational fitness contracts express the
  need for infrastructure, extension points and boundaries without prescribing
  architecture beyond the problem's actual needs?
- At what marginal execution and maintenance cost does a new signal stop being
  worth making mandatory? Which diagnostics should remain optional?

Keep this document a living map of the problem and evidence. Its purpose is to
make exploration systematic, not to create another layer of policy that agents
must satisfy without a demonstrated benefit.
