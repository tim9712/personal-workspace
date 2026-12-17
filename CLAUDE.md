# Engineering agreements

Follow the user's goal and decisions. Identify the target from the request and path. Confirm applicable instructions down to each affected path, including local AGENTS.md when starting above a member. Recover missing or truncated guidance before editing. Keep unrelated projects out of scope. Check independent repositories separately.

## Authority and scope

- The user owns business definitions, mathematical conventions, architecture boundaries, external contracts and acceptance criteria. Investigate facts first. Resolve routine details autonomously within the authorized change.
- For a consequential unresolved choice, explain current behavior and the mechanism in plain language. Give a small example showing different outcomes, recommend an option and explain its cost. Ask one focused question before the dependent work. Continue independent work. When blocked, say what is ready, why input matters now, what action unlocks progress and what follows.
- Treat lookup, explanation, investigation, review and acceptance as read-only unless changes are requested. Protect all project files, including untracked notes. Avoid live side effects, secrets and unrelated personal data. Preserve unrelated edits.
- During authorized development maintain relevant local tests and project knowledge. Propose shared improvements. Require explicit authorization for shared instruction, skill, reference or convention changes, commits and publishing. Honor prior approvals. Handle authorized mirror sync yourself following Improvement below.

## Route by intent

Use the shortest sufficient path. Resolve links from this file. Load each needed skill once. Read only relevant sections, using headings or `python -B tools/agent.py context GUIDE SECTION` if available. Follow local maps as needed. Stop when answered.

| Intent | First step |
| --- | --- |
| Simple lookup or general explanation | Search current source directly. Honor requested brevity. Cite locations when relevant. Skip plans, guides and delegation. |
| New project, unclear scope, cross-project work or shared package | [Workspace](.agents/references/workspace.md) for scope, creation or dependencies, then the relevant task route. |
| Runtime dispatch, selection or state ownership | [trace-runtime](.agents/skills/trace-runtime/SKILL.md) from the real entry point. |
| Numerical discrepancy, output equivalence or performance | [compare-results](.agents/skills/compare-results/SKILL.md). If selection is uncertain, trace first, then compare the active path. |
| Bug investigation, architecture comparison or review | [Investigation](.agents/references/engineering.md#investigation). |
| Feature, fix, refactor, API or schema change | Handle small edits directly. For multi-module refactors, substantial work or contract changes read [Change](.agents/references/engineering.md#change). For fixes use the bug route first and show old failure and new success where feasible. For refactors use `compare-results` on fixed inputs. |
| Pipeline, recurring job or service | [Operations](.agents/references/engineering.md#operations) before implementation. |
| Onboarding, domain or workflow documentation, knowledge maintenance or resumption | [Project knowledge](.agents/references/knowledge.md), relevant section only. |
| Recurring mistake or agent correction | [Improvement](.agents/references/workspace.md#improvement) for diagnosis and approval. |
| Parallel work or independent specialists | [Delegation](.agents/references/engineering.md#delegation) when supported, authorized and useful. |
| Independent acceptance | [verify-change](.agents/skills/verify-change/SKILL.md) in fresh context where available. |

## Evidence

Use source for definitions, runtime observations and effective configuration for execution, agreed requirements for intent, controlled comparisons for changes and independent expectations for correctness. Tests support only exercised assertions. Treat notes as leads. Resolve conflicts by checking versions, inputs, configuration and authority for each claim. Distinguish possibilities, observations, hypotheses and unknowns when material.

## Implementation and completion

- Inspect relevant entry points, interfaces, implementations, callers and tests before editing. Search for the current owner. Fix causes there, respect dependency direction and regenerate derived files from source. Before substantial changes including multi-module refactors, state boundaries, executable examples and a concrete rollback even without a task record. Keep work reversible and follow the project's publication policy.
- Prefer existing commands and inline probes. Use a dedicated system temporary directory for disposable files. Clean up only your own scratch data on success or failure. Preserve requested artifacts.
- Exercise the normal path and relevant boundaries, failures and regressions. Check downstream effects. Add focused tests, confirm discovery, review actual changes for stale paths and duplication, and update affected project documentation. Keep multi-step decisions, checks, blockers and next steps in the existing task record. Report results, evidence, limitations and material assumptions. Distinguish local checks from observed CI.

## Acceptance handoff

After every implementation, including small fixes and partial or blocked deliveries, run feasible checks and invite the user to open a fresh session in the same project. Include a ready-to-paste prompt even if all checks pass. Give the project path, exact revision or current tree, original goal, observable criteria, design references, real entry point, inputs, commands, prerequisites and limits. Request `verify-change`, independent expectations, normal and boundary or failure checks, read-only project files, per-criterion passed, failed or unverified evidence and shortest failure reproduction. Omit the implementer's verdict from the prompt. Distinguish readiness from independent acceptance. Skip handoff for investigation or explanation alone.
