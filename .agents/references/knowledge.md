# Project knowledge

Use project knowledge to find evidence. Check consequential claims against current
sources, runtime observations or the agreed specification. During read-only work,
report gaps and stale entries without editing files. Keep secrets, credentials
and unnecessary personal information out of all records.

## Onboarding

Identify the project root and applicable instructions. Inspect the existing
documentation, build and test configuration, actual entry points and tests before
proposing structure. For a new project, establish one runnable example early.
Specify the input, invocation, independently expected output and check.

Use the README or existing project documentation as the map. Link to the
authoritative sources for details and include only applicable facts.

- Record purpose, supported environment, setup, required configuration and exact
  build, run and test commands. Verify commands by running them where safe.
  Label unverified commands and known limitations.
- Connect real user entry points to modules, dependency direction, rule and
  state owners, authoritative data and configuration sources.
- Identify protected and generated files, generator inputs and commands, CI
  checks, deployment targets, operational assumptions, logs and recovery steps.
- For a reusable tool link its registration and one tested caller. Include
  when to choose it, a minimal input, expected coverage and important side
  effects. Follow [Tools](engineering.md#tools) on changes. Keep volatile
  options in the tool's own help.

## Domains

When a responsibility repeatedly needs investigation, link a short router from
the map. Follow project conventions or use `docs/domains/<domain>/router.md`.
Define the scope, owner, source roots, key interfaces and dependencies. For each
common question list the first symbol or test to inspect, a skill if needed,
the verification point and any handoff to another domain or workflow.

Put costly, reusable findings in `curated/<topic>.md` beside the router.
State the scoped claim, source paths and symbols, relevant configuration,
revision or fingerprint where available, verification date, method and observed
result. Include limitations and specific changes that invalidate the claim.

## Workflows

For an established outcome spanning domains, link all participating routers
to one guide such as `docs/workflows/<outcome>.md`. Follow a real input
from trigger to output and consumer. For each step record the responsible
domain, configuration choice, data transformation, state transition and how to
verify the handoff. Include important failure and recovery paths. Link to local
rules and apply the same provenance standard as for curated findings.

## Shared knowledge

Look in knowledge/README.md at the workspace root only when the question
crosses projects or the local map points there. Keep source facts with their
owner. Link rather than duplicate a specification or implementation. Share a
claim only after verifying its reuse across contexts and agreeing any change
to a common definition. Apply the provenance rules from [Domains](#domains).
Record consumers and where conventions differ. A shared description of two
date conventions does not choose the convention for a particular project.

Recheck affected consumers when a shared dependency changes. Suspend stale
claims at their source and flag affected links. During investigation report
the issue without changing the index. For proposals affecting general agent
behavior use [Improvement](workspace.md#improvement).

## Maintenance

- Search before writing. In authorized changes, update affected commands,
  contracts, owners and links together. Merge duplicate entries and retire
  obsolete guidance. Skip trivial investigation logs.
- If sources, dependencies or configuration change, suspend affected claims
  and recheck their evidence. For conflicts compare versions and effective
  inputs. Mark unresolved claims stale and keep hypotheses in the task record.
  Restore guidance only after verification.
- Preserve significant architectural choices, alternatives, rationale and
  consequences in the project's decision record. Link superseding decisions.
  For corrections and proposals use [Improvement](workspace.md#improvement).
- At milestones update the existing task record with the target revision or
  working state, decisions, completed work, exact checks and results, blockers,
  pending user actions and next step. To resume, compare that record with the
  current tree, then follow only the relevant map links.
- After compaction or in a new session, recover the original goal, scope and
  decisions first. Check changed inputs and rerun one known example before
  relying on saved results. For example, a different configured provider
  invalidates the old default even if the old provider still works.
- For costly findings, where the workspace CLI is available, optionally use
  `python -B tools/agent.py context --fingerprint PATH ...` on relevant
  non-sensitive sources. Keep its evidence lines with the owning note.
  `python -B tools/agent.py context --review NOTE.md` checks for changed
  bytes only. Recheck assumptions, configuration and consumers independently.
