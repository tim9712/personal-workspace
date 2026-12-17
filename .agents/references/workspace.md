# Workspace practice

## Scope

Use the named target, file path and working directory to find the owner.
In this workspace, projects/<name> owns an application or study. A direct
child of packages/ owns a reusable library. Inspect the relevant ancestor
instructions down to each affected path, even when launched from the root.
Use a member's AGENTS.md for local additions. A generated CLAUDE.md in the
same directory carries the same rules. Avoid reloading identical content.
Check for closer overrides before editing. Surface consequential conflicts.

For an unambiguous lookup search the target directly. For an ambiguous name
check the narrowest likely locations or list the member directories. Use
the local README to locate a real entry point, environment or contract when
needed. If two plausible targets remain and the choice affects the result,
give both paths and ask which one. Keep unrelated projects out of context.
On task switches re-establish the active scope and drop prior assumptions.

## New project

Use one Git history. From the workspace root preview
`python -B tools/agent.py new-project <name>`. Check the paths, then append
`--apply` when creation is authorized. Use a lowercase hyphenated directory
name. Preserve existing directories. Never run install or git init inside
a member. For a standalone checkout without this CLI use the local project
conventions and the [onboarding guide](knowledge.md#onboarding).

Investigate existing capabilities before choosing a stack. Agree consequential
definitions and one independently checkable input and output. Establish that
first runnable example and its test before expanding the structure. Record
exercised commands and owners in the project's README. Keep additions to
project instructions short and local. Regenerate mirrors after authorized
edits. Allow separate environment, dependency and test commands per project.

## Dependencies

Trace real imports, configuration, public APIs and producers through to
consumers. A matching symbol in a sibling is only a lead. Identify the
owner of each transformation, units, version and contract at the boundary.
Read affected consumers as necessary. Reading a dependency grants no
additional write scope. Report work needed outside the authorized scope.

Keep application policy in projects. Extract a package when consumers need
the same stable contract. Packages must not depend on project internals.
Prefer public interfaces across projects. Before changing a package, search
for direct, configured and indirect consumers, including jobs. Test its
public contract plus each affected consumer through its normal entry point.
Report skipped consumers and why. Keep unrelated changes out of commits.
Scope the fresh acceptance prompt to the affected members and shared paths.

## Improvement

On a correction or repeated mistake, reproduce the failure with a small
counterexample. Compare what was requested, which guidance was actually
loaded and the observed behavior. Check existing tests and decisions. Mark
unobservable steps unknown. Do not assume a rule is absent because it was
missed. Preserve the user's original goal and continue independent work.

- For a code defect, use the local regression suite. For a missing project
  fact, update the project's map, test or scoped note during authorized work.
  A read-only task ends with findings only, including any proposed learning.
- For a general failure identify the narrowest owner. A missing procedure
  belongs in a skill or reference. A missed route calls for a routing test.
  A clear rule that was ignored needs a discriminating evaluation. Consider
  a deterministic check for a repeatable mechanical mistake.
- Raise a proposal only for a demonstrated, consequential or reusable gap.
  Give evidence, cause or uncertainty, affected consumers, minimal change,
  cost, verification and rollback. Ask one focused question only when the
  decision is needed. Keep unapproved proposals in the response. Do not edit
  shared guidance, its generated copies or shared definitions on the strength
  of a local fix. A request to explain a mistake grants no write permission.
- After approval, capture a failing example, edit the authoritative source,
  review and regenerate affected mirrors, rerun targeted and broader checks,
  compare on fixed inputs and hand off for independent acceptance. Separate
  changes to shared behavior from unrelated delivery. Follow the authorized
  scope for committing and publishing. Do not claim automatic model learning.

For authorized edits to managed instructions or skills, handle mirror upkeep
within the task. Run `python -B tools/agent.py sync`, inspect every source and
target difference, and use the printed `sync --apply --plan` command only if
the whole batch is in scope. Do not overwrite unexplained notes. Re-preview
and review after any drift. Run `check` and confirm zero pending changes.
Do not ask the user to copy hashes or repeat an existing authorization.
