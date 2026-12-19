# Client discovery and compatibility

Start from the installed project root and reopen after changes. Verify the
loaded sources before relying on implicit selection. Ordinary Markdown links
are navigation hints, resolved from the containing document. For file tools,
join them to that document's directory explicitly. No global setup is required.

## V3 startup and optional checks

For normal work, open a fresh session at the desired root or project. No
diagnostic command, hook or configuration change is required. From this
workspace root, `python -B tools/agent.py doctor projects/NAME/src` inspects
only the specified ancestor chain. Its default 32,768 byte budget is a
Codex project estimate. Set `--budget` if necessary. Client settings, global
instructions and runtime injection remain unobserved.

For a local smoke check with trusted installed executables, use
[discovery.py](../evals/discovery.py). The Codex executable must support
`debug prompt-input`. Use the native binary rather than an npm shell
wrapper. Repeat `--codex` for another version. Use the Claude probe only
with a version and local policy that support a loopback API endpoint.
The probe makes a fresh temporary home for every launch, sets a dummy key,
disables nonessential traffic, rejects the Claude request locally with HTTP
400 and prints only the observed version, launch scope and checks. No
production credentials or genuine model response are needed. This is an
input probe, not a general network sandbox. Unknown capture fails the run.

```powershell
$codex = (Get-Command codex.exe).Source
$claude = (Get-Command claude.exe).Source
python -B evals/discovery.py --codex $codex --claude $claude
```

The default probe counts the actual staged set, now including `review-skills`.
Use `--skills N` for an exact total up to 50. A smaller target than the
installed set is rejected. Omit the former `--skills 3` for a normal run.
Check the new name separately from the original engineering trio in frozen
cases 23–25. The historical captures below predate this addition.

On 2026-12-17, the V3 entry and the three skill names were present in both
Codex binaries and Claude Code listed below at all three launch paths.
Adding `--skills 10` or `--skills 50` adds synthetic names in the
disposable fixture to stress discovery. The 27 captures matched the scope
matrix, including full member text where applicable. No sampled skill or
reference body was observed. Global profiles, interactive approvals,
automatic selection, compaction and model responses were not tested.

If someone deliberately registers a client Stop hook, the optional command
`python -B tools/hook.py` from the repository root accepts a JSON event on
stdin. It runs a five-second, read-only check and emits a system message on
validation failure or timeout. Use an absolute path if the client may change
directories. Set `WORKSPACE_HOOK_DISABLED=1` to skip it. Nothing registers it
automatically. It grants no write permission and does not retry or log input.
For Git pre-commit, the direct check is usable as a local opt-in guard. It
sees the working tree, which can differ from staged files.

## V3.1 optional collaboration

Use the same project entry in a standalone CLI or an installed snapshot.
Ask in ordinary language, for example "Work alone" or "Use up to two
read-only workers if useful. Have a fresh Claude session verify the final
tree." Only request clients available in that environment. For assignments
and recovery follow [Delegation](../.agents/references/engineering.md#delegation).
This keeps project rules portable across clients and leaves scheduling,
approvals and personal preferences with the host.

When using Orca, read the installed `orca-cli` and `orchestration` guides.
Confirm the selected workspace in the receipt and inside the worker.
For a dirty target, a new session must see the integrated files, including
local inputs. A new checkout at the base commit will miss those edits.
Reopen after instruction changes. Without a reliable fresh worker, use the
[acceptance handoff](../AGENTS.md#acceptance-handoff) in a new session.

On Windows, run the native executable from disposable storage with an
explicit workspace where supported to keep runtime logs out of the tree.
Use a quoted `--body` for simple messages or a supported file option with
a real temporary file for complex text. Do not assume `/proc/self/fd/0`.
If Git rejects a different owner, verify the path and ownership first.
For a trusted checkout only, scope the exception to each command, for
example `git -c safe.directory=D:/verified/worktree status --short`.
Check the exit code before interpreting output. This grants no write
access and requires no global configuration change.

## Codex

[OpenAI instruction discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
uses one nonempty file in Codex home, preferring `AGENTS.override.md` to
`AGENTS.md`. It then walks from the project root, normally the nearest Git
root, to the launch directory. Per directory the same preference applies,
then configured fallback names. Closer guidance takes precedence. The
default project budget is 32 KiB. Without a root only the launch directory
is checked for project instructions.

[OpenAI skill discovery](https://learn.chatgpt.com/docs/build-skills)
includes `.agents/skills` along the path up to the repository root, plus
user, admin and bundled skills. Same-name entries can coexist. Inspect
`/skills` or type `$` to check the source. Try `$trace-runtime`,
`$compare-results` or `$verify-change` with the concrete task. Implicit
selection depends on context. From CLI 0.176.0 descriptions can be omitted
by default, so the entry maps intents directly to names.

## Claude Code

[Anthropic instruction discovery](https://code.claude.com/docs/en/memory)
combines managed, user and project guidance. Ancestor files can cross Git
boundaries. Within the directory chain closer instructions load later and
local instructions can add another layer. Reconcile conflicts explicitly.
Nested instructions can enter context as files are accessed.

Since 2.1.277 the usual default can read `AGENTS.md` directly when there is
no current or ancestor project Claude instruction file. This depends on mode,
settings and built-in plugin availability. V3 generates `CLAUDE.md` from
`AGENTS.md` in the same directory. This avoids an external import when
launching below that directory. Edit only the source and use `sync` to
review changes to all generated files. Managed-only
settings or safe mode can suppress project content. Inspect `/memory` and
`/context all` after launch.

[Anthropic skill discovery](https://code.claude.com/docs/en/skills)
uses `.claude/skills` up to the repository root, with nested discovery as
work proceeds. For same-name skills, enterprise settings outrank personal
then project scope. Avoid reserved names including `synced` and
`anthropic-skills`. Inspect `/skills`. Try `/trace-runtime`, `/compare-results`
or `/verify-change` with a task. Claude can also select a matching skill.
The generated ordinary files avoid junctions, Git symlink checkout settings
and Windows privilege requirements.

## Workspace discovery

Use [cases 23–26](../evals/README.md) with a Git root and matching local
instruction pairs. On Windows the two Codex versions and Claude version
listed below exposed the following initial context with temporary profiles.

| Launch folder | Root entry | Retail rules | Freight rules | Shared skills |
| --- | ---: | ---: | ---: | ---: |
| Repository root | 1 | 0 | 0 | 3 |
| projects/retail | 1 | 1 | 0 | 3 |
| projects/retail/src | 1 | 1 | 0 | 3 |

The direct lookup prompt at the root produced the same startup markers as
the root discovery prompt. No checked reference or skill body markers were
present. The probes used Codex debug input and local-only Claude capture
as described below. They did not exercise interactive approvals or model
responses. When launched above a target, explicitly check its local rules
before editing. Never assume all subdirectories were loaded.

The earlier root import was missing from Claude's noninteractive request
when launched below the root. Both native AGENTS.md discovery without a
Claude entry and full mirrors worked in isolated trials. We use full mirrors
to avoid depending on the native fallback setting. After editing AGENTS.md,
run the [reviewed synchronization procedure](../README.md#maintain-the-framework).
Restart the client and recheck discovery after changing versions or settings.

## Local observations on 2026-12-17

The following V1/V2 observations predate the change to full entry mirrors.

Windows, Python 3.13.1, Git 2.48.1.windows.1, `core.symlinks=false`.
At the time of these probes the workspace had no Git root. The initial Codex session contained both user
coding guidelines and project instructions. No matching user Claude entry or
same-name personal skill was found. The following isolated probes used
temporary homes and local fixtures, without modifying either user profile.

| Probe | Observed at V1 and V2 roots |
| --- | --- |
| `codex.cmd debug prompt-input probe`, npm 0.173.0 | One entry, three named skill listings including descriptions |
| `codex.exe debug prompt-input probe`, editor binary 0.179.0-alpha.5.1 | One entry, three named skill listings without descriptions |
| `claude -p`, 2.1.335, isolated local request capture | One entry in request content and all three skills in the initialization event |

To repeat the Codex smoke check, use a disposable copy with an empty
`CODEX_HOME`. Inspect only the project heading and skill-list entries.
For Claude the probe used project settings only, no session persistence,
an empty temporary `CLAUDE_CONFIG_DIR`, a dummy key and `ANTHROPIC_BASE_URL`
pointing at a loopback stub. The stub counted known markers and rejected
requests with HTTP 400. The nonzero exit was expected. No real inference,
interactive approval, account-specific settings or model response was tested.

Starting instead in an empty nested Git repository under V2, neither Codex
binary saw the parent entry or skills. Claude listed no parent skills. A
parent Claude text marker arrived but its external import did not in this
noninteractive probe. Removing the parent bridge in the disposable copy
allowed native parent `AGENTS.md` to appear. Install at each independent root,
check ancestors and verify discovery there. Prefer sibling projects when
practical. If selection fails, inspect effective settings and explicitly open
the installed entry and relevant skill before proceeding.

With V2 installed in the nested repository, preview, apply and preview
reported 10, 10 and 0 changes. Both Codex binaries and the Claude probe
then showed one entry and all three skill names from that launch root.
