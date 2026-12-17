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
  For recurring mistakes identify the cause and improve the narrowest test,
  instruction or project fact that would prevent recurrence.
- At milestones update the existing task record with the target revision or
  working state, decisions, completed work, exact checks and results, blockers,
  pending user actions and next step. To resume, compare that record with the
  current tree, then follow only the relevant map links.
