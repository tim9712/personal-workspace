# Personal coding agent V2

Open the project root in Codex or Claude Code. Ask the actual question.
For a location request the agent can go straight to source. For a wrong
calculation selected by configuration, trace the active path first, then
compare its inputs and outputs. For independent acceptance start a new session
with the implementation handoff.

## Project map

| Owner | Responsibility |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Shared authority, intent routing, evidence, completion and fresh acceptance |
| [CLAUDE.md](CLAUDE.md) | One relative import of the entry for Claude |
| [Engineering](.agents/references/engineering.md) | Investigation, substantial changes, operations and bounded delegation |
| [Knowledge](.agents/references/knowledge.md) | Onboarding, project maps, domains, cross-domain workflows and maintenance |
| `.agents/skills/` | Authoritative portable procedures. `.claude/skills/` contains generated copies |
| [Maintenance CLI](tools/agent.py) and [tests](tests) | Validate the files, generate mirrors and install snapshots |
| [Evaluation](evals/README.md) | Isolated scenarios, controlled comparisons and separate grading |
| [Migration record](docs/upgrade.md) | V1 preservation, backup, decisions and verification results |

At startup the entry routes directly to selected skills or sections. References
are ordinary links. Project-specific facts, decisions and task state stay with
each project. The runtime needs neither Python nor a second client. Maintenance
uses Python 3.10+ and its standard library. Run these commands from this root
in PowerShell. There is no build, daemon, CI configuration or global install.

```powershell
python -B tools/agent.py check
python -B -m unittest discover -s tests -v
```

## Start another project

1. Use an existing independent project directory. Review local and ancestor
   instructions and confirm your target. Preview from this framework root.

   ```powershell
   $project = 'D:\Projects\Example'
   python -B tools/agent.py install $project
   ```

2. On a clean preview, apply and repeat the preview. Expect zero remaining
   changes. The ten runtime files include the two entries, two references and
   three skill pairs. No project knowledge, tooling or evaluation data travels.

   ```powershell
   python -B tools/agent.py install $project --apply
   python -B tools/agent.py install $project
   ```

3. Start a fresh session **at that project's root**. Check the
   [client instructions](docs/clients.md). Ask the agent to inspect the real entry
   point and tests and maintain the existing README using
   [Onboarding](.agents/references/knowledge.md#onboarding). For a new
   application begin with one runnable example and a known answer.
4. Link [domain routers](.agents/references/knowledge.md#domains) from the map
   only after repeated investigation. Add a [workflow](.agents/references/knowledge.md#workflows)
   when multiple owners cooperate. Maintain provenance and invalidate stale
   findings using [Maintenance](.agents/references/knowledge.md#maintenance).

Install creates missing files and leaves identical files alone. Conflicting
content, alternate root instructions, existing rules, competing commands and
redirected destinations stop the batch before writes. The preflight also checks
plain or quoted single-line names in sibling skill headers. Check other scopes,
custom YAML and client settings separately with `/skills`. For conflicts or later
upgrades, install into a clean temporary directory, compare with the project
and merge the intended differences under its review policy. Preserve existing
local policy and integrate the routes once. Regenerate shared skills here
first. Review the project's own changes before publishing. No auto-update.

## Maintain the framework

Edit a canonical `.agents/skills/<name>/SKILL.md`. To add a reusable procedure,
use a unique lowercase hyphenated name matching the directory, up to 64
characters. Use the existing two-field YAML format, `name` then a single
plain English `description` line starting with a letter, and a nonempty body.
Keep skills self-contained. Link each in the entry table by its exact name.
Add discriminating scenarios to the evaluation. Check client-specific naming
restrictions and refresh the [client notes](docs/clients.md) on version changes.

```powershell
python -B tools/agent.py sync
python -B tools/agent.py sync --apply
```

The second command can create missing mirrors. For replacements inspect each
diff first, preserve meaningful local edits and repeat with `--replace HASH`
for each reviewed old SHA-256 printed by the preview. Run `check` and the tests
again. Never edit mirrors as a second source. Retire obsolete pairs manually
after checking consumers. The tool never deletes unrelated files.

The CLI returns 0 on success or a cleanly computed preview, 1 on validation,
conflict or I/O error, 2 for invalid arguments. Preview can list pending writes.
`check` validates portable metadata, required skills and section routes, ordinary
inline Markdown links and simple heading fragments, Claude import and byte
parity. It cannot infer semantic conflicts or verify project facts. Use a
trusted local directory with no concurrent writers. Each apply preflights the
batch. Disk failure can leave partial output. Review the printed paths, recover
incomplete files from the backup and rerun the preview before continuing.

## Rollback

For a project snapshot revert only the installation change or remove only
confirmed unchanged additions from the preview. Preserve later edits.

The framework's Git history starts at V2. Use `git log --oneline` to choose
a known revision. Inspect it in a separate directory with
`git worktree add --detach ../agent-review <commit>`. Run the checks in the
[project map](#project-map) there. To undo a specific change on your branch,
review `git status`, preserve any local work and use `git revert <commit>`
for that change. Recheck the framework and restart the client.
