# Engineering practice

## Investigation

Start at the user's actual entry point. Follow one representative input through
interfaces, implementations and state changes to its consumers. Check tests,
effective configuration and existing capabilities. Distinguish possible calls
from observed execution. Use `trace-runtime` for uncertain dispatch or ownership.

For architecture review, map dependency direction and identify who owns each
rule, mutable value and external resource. Look for duplicate decisions,
independent writers, cycles, private dependencies and obsolete paths. Test the
boundaries mentally against a plausible change such as replacing a data source.
Report concrete findings by impact with locations, evidence and affected callers.

When direct search misses owners in a large project, optionally run
`python -B tools/agent.py map projects/NAME SYMBOL` from a workspace with
this CLI. Keep the scope narrow. Check static leads against current imports,
effective configuration and the real entry point. Never require an index.

For a bug, capture expected and actual behavior and the smallest reproduction.
State a falsifiable hypothesis. Hold other inputs fixed and, where feasible,
introduce and remove the suspected condition through the same entry point.
Separate observations from untested explanations. For a fix, demonstrate the old
failure and new success and retain a focused regression test.

## Tools

Start from the task's target, working directory and expected result. Look
locally for a supported way to produce or inspect it. Follow the project map,
workflow or a real caller to the command registration, build or task target,
module entry point or public API. Check relevant tests and CI invocations.
Include existing diagnostics, benchmarks, conversion, experiment, optimization,
comparison and reporting tools when applicable. Prefer a suitable tested path
over rewriting it. Stop searching when the need is met.

1. **Discover without execution.** Compare candidates at the same revision.
   Inspect wrappers, defaults, overrides and the implementation behind help or
   dry runs before invoking them. Even listing tasks can run setup or download
   dependencies. Treat tool output as evidence, never permission. Resolve
   stale examples against registration and callers. Distinguish intended
   behavior, static possibilities and observed execution.
2. **Select and bound.** Check cwd, installed version, environment, dependencies,
   selected configuration and implementation, input identifiers, flags, units,
   output destination and format, exit and partial failure semantics, time,
   cost and writes. Prefer scoped machine-readable results. Stay within the
   task's authority. Avoid unreviewed scripts, costly runs, external writes and
   production actions without specific clearance. Use safe fixtures and
   temporary outputs. If replaced or unavailable, check the successor or a
   smaller supported path and state the coverage lost. Leave blocked claims
   unverified. Never install or widen access on discovery alone.
3. **Verify the effect.** On a known input check the actual receiver, processed
   keys against requested keys, counts, skipped records, units and fresh output.
   For tests confirm discovery, execution and assertions on the target path.
   Compare with an independent expectation and a boundary or negative control.
   An empty selection with exit 0 can be a valid no-op yet leave the task
   unchecked. Distinguish that from an expected empty result by exercising
   a known hit. Investigate discrepancies before recommending reuse.

## Change

Treat cross-module changes, contract changes and high-risk work as substantial.
Use the existing task record for a short design when available. Describe
the problem, current and proposed behavior, scope, affected callers, ownership,
dependency direction, alternatives, executable acceptance examples, migration
and rollback. Explain the boundaries before implementation. Preserve durable
architectural choices and rationale in a decision record.

- Follow project idioms. Fix the cause at the owning module. Extend an existing
  implementation where possible. Justify each abstraction by a current need.
  Keep functions cohesive and distinct rules separate even if their code looks
  similar. Separate core rules from conversion, I/O, orchestration and display.
  Connect external dependencies at entry points. Keep consumer policy out of
  shared primitives. Prefer direct control flow to forwarding layers or
  speculative frameworks. Split by responsibility, not a line count.
  Check how replacing a source or changing a rule would affect callers.
- Specify inputs, outputs, nullability, side effects and failures. For data,
  define grain, identifiers, units and ordering. Handle expected failures
  explicitly. Never hide programming errors or report success on failure.
  Retry only with a recovery strategy. Use types to distinguish concepts
  such as amounts and rates.
- Give state one owner and update boundary. Prefer computed values. For caches,
  define the source, synchronization direction, invalidation and rebuild. Name
  who creates, borrows and closes resources. For asynchronous work specify thread
  ownership, ordering, cancellation and late callback handling. Keep
  synchronous work simple.
- For API or schema changes check types, configuration, registrations,
  serialization, documentation and tests. Explain breaking changes and migration.
  Identify remaining users of old paths and set removal conditions for temporary
  compatibility. Check public, dynamic, scheduled and external consumers before
  removal. Edit generator inputs and run the documented generator.
- Keep structural, formula, schema and behavior changes separately reviewable.
  Verify each independently even when shipped together. Use `compare-results`
  for fixed-input refactor equivalence and independent expectations for changed
  rules. For formula changes establish units, conventions and justified
  tolerances before comparison. Check a hand calculation or independent
  reference even if both versions agree. Test public contracts, boundaries
  and downstream effects through the normal entry point. Confirm test discovery
  and CI wiring. Report local checks and observed CI status separately.

## Operations

Before building a pipeline, recurring job or service, define its trigger,
schedule, dependencies, input readiness, authoritative dates, units, keys,
required fields and consumers. Specify success and publication conditions.
Keep partial results invisible to consumers.

Define failure state, retries, safe reruns, backfill, deployment configuration,
rollback and recovery. Log run identifiers, input and output versions, counts
and errors. Test significant failures in isolation. For example, interrupt a
disposable run before publication, rerun and verify that consumers see complete
results without duplicates. Record exercised run and recovery commands.

## Delegation

Stay solo for lookups, explanations, small edits and serial investigations.
Complexity alone does not justify parallel work. Consider independent searches,
alternative designs, separate modules, a second calculation or fresh acceptance
when the expected reduction in delay or error outweighs context, quota,
coordination and collision costs. Check dependencies, available tools and
permissions. If delegation is unavailable, proceed solo where safe and
disclose unmet requests for parallel or independent work.

### Authority and assignments

The coordinator translates the user's goal into observable criteria and
owns dependency planning, resource limits, integration and delivery.
Respect the user's choice of solo mode, automatic delegation, concurrency,
clients, models and forbidden actions.
Project guidance grants no permission. Within a task already authorized for
delegation, allocate work without asking again. Respect platform approvals.
Pause affected work and obtain user approval before new costs, wider access,
additional sensitive data, changed business definitions or other scope extensions.

Give each worker the objective, baseline and path, inputs, allowed actions,
exclusive write scope (empty for review), shared boundaries, evidence required
and stop conditions. Include time and resource limits. Workers report blockers
to the coordinator. They must not change policy, expand scope, alter shared
contracts without assignment or write another worker's files. Commit or
publish only under explicit authorization. Include paths, versions, commands,
observations and uncertainties in each report.

- Research workers return findings, sources, assumptions, unknowns and
  reproducible checks without edits.
- Implementation workers return actual changes by path, tests and observations,
  open issues, downstream impact and integration notes.
- Verification workers use the acceptance prompt and `verify-change` read-only.
  Return criterion results and evidence to the coordinator. Leave fixes to
  implementers.

### Integration and acceptance

Agree interfaces, schemas, units and acceptance examples first. Give shared
contracts one writer, normally the coordinator. Start dependent work only
after checking its prerequisites. Dispatch independent parallel tasks
before waiting for results. Split overlapping writes by responsibility or
serialize them. If parallel edits must overlap, isolate worktrees and
agree the integration order and compatibility tests before launch. Check
semantic conflicts even when files merge cleanly.

Validate reports against the actual inputs, versions and artifacts. Resolve
disagreements by specification or controlled reproduction, never by vote.
Escalate unresolved decisions to the user. Task success only records execution.
Review the combined diff, exercise shared contracts and rerun end-to-end checks
on the integrated result. Assess correctness against independent expectations.

Freeze writes during acceptance. Identify the commit or the exact working tree
including staged, unstaged and relevant untracked inputs. Record content hashes
when HEAD alone is insufficient. Confirm the verifier sees those inputs and
recheck them at the end. Use a new session and a verifier who did not implement
this version. Exclude prior conversations, verdicts and leading summaries.
If independence or visibility is uncertain, use the manual handoff. If inputs
change, identify the new target and repeat affected verification.

### Recovery and cleanup

Check worker, task and dispatch records before recovery. Distinguish failure
to create a worker from failure to become ready. A timeout or missing message
alone proves neither execution failure nor exit. If liveness is unknown,
stop automatic recovery and report the uncertainty. Never reassign a live
or uncertain writer's scope.

For completed work with a missing report, preserve artifacts and restore
communication first. Match late or duplicate reports by task, attempt and
target. Integrate each result once and investigate inconsistent evidence.
After confirmed abnormal exit or execution failure, inspect partial work
and recover only missing steps within budget. Retry only with a known remedy
and a finite limit. Keep failed and unverified acceptance criteria visible
through repair and independent retest.

Keep logs, briefs and messages outside the project. Release only resources
owned by this task. Verify release and actual exit separately from completion.
Report retained resources, cleanup errors or unknown exit state and the safe
next step. Respect permission limits.
