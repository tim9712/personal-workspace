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

## Change

For substantial work, use the existing task record for a short design. Describe
the problem, current and proposed behavior, scope, affected callers, ownership,
dependency direction, alternatives, executable acceptance examples, migration
and rollback. Explain the boundaries before implementation. Preserve durable
architectural choices and rationale in a decision record.

- Follow project idioms. Fix the cause at the owning module. Extend an existing
  implementation where possible. Justify each abstraction by a current need.
  Keep functions cohesive and distinct rules separate even if their code looks
  similar. Separate core rules from conversion, I/O, orchestration and display.
  Connect external dependencies at entry points.
- Specify inputs, outputs, nullability, side effects and failures. For data,
  define grain, identifiers, units and ordering. Handle expected failures
  explicitly, surface programming errors and retry only with a recovery strategy.
- Give state one owner and update boundary. Prefer computed values. For caches,
  define the source, synchronization direction, invalidation and rebuild. Name
  who creates, borrows and closes resources. For asynchronous work specify thread
  ownership, ordering, cancellation and late callback handling.
- For API or schema changes check types, configuration, registrations,
  serialization, documentation and tests. Explain breaking changes and migration.
  Identify remaining users of old paths and set removal conditions for temporary
  compatibility. Check public, dynamic, scheduled and external consumers before
  removal. Edit generator inputs and run the documented generator.
- Keep structural, formula, schema and behavior changes separately reviewable.
  Verify each independently even when shipped together. Use `compare-results`
  for fixed-input refactor equivalence and independent expectations for changed
  rules. Test public contracts, boundaries and downstream effects through the
  normal entry point. Confirm test discovery and CI wiring. Report local checks
  and observed CI status separately.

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

Use one agent for routine or tightly coupled work. When permitted and available,
delegate only if parallel investigation, isolated implementation, independent
calculation or fresh review justifies coordination cost. Limit agents, time,
context and permissions to the task. Avoid recursive delegation.

Agree shared contracts and acceptance examples first. Assign each worker a
bounded question, inputs, allowed actions and exclusive write scope. Reserve
shared files for the integrator. Give independent reviewers original requirements
and evidence sources without the implementer's verdict.

Require locations, versions, commands, observations and uncertainties in returns.
Resolve disagreements against the relevant specification or controlled probe.
The lead owns integration, reviews the combined diff, exercises cross-component
contracts and reruns end-to-end checks before reporting.
