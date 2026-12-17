# Workspace migration record

## V3 design and migration

The V2.1 base is `990d0e35bef4e45b4cd9836a3fca754c96967635`. The user
approved retiring per-file replacement digests and implementing all five
work packages with minimal daily overhead. Keep the clients' execution
loops, three independent procedures, short entry, local knowledge ownership,
read-only independent acceptance and explicit approval of shared evolution.
The [Chinese guide](guide.zh-CN.md) is the daily entry for the developer.

- **P0**. Two mirrors with identical old bytes could share one authorization.
  A changed source could also be written without a matching preview.
  Synchronization now hashes a deterministic UTF-8 JSON array containing
  `sync-v1`, the normalized absolute root and sorted relative path, action,
  old SHA-256 or null, and new SHA-256 entries. Migrate callers to the
  reviewed command printed by `sync`. Old arguments fail before writing.
  Stale plans, changed targets, cross-checkout reuse and unapproved creates
  fail before the first write. A digest checks equality, not consent.
  Keep one writer. Partial I/O failures report completed and pending paths.
- **P1a**. Freeze the 37 original prompts and their fixture contracts.
  Keep additional cases separate. The [offline process](../evals/README.md)
  separates application outcome, agent grade, invalid trials and missing
  observations. Evaluation files never ship in a portable installation.
- **P1b**. Bind the key intent rows to their first links and require actual
  acceptance content. Distinguish design review from output comparison.
  On resumption recheck the current tree, authority and a known result.
  The optional evidence lines invalidate changed local inputs. Restore
  knowledge only after verification.
- **P2**. The shared resource allowlist serves preview, installation and
  fixture staging. Extra skills can live behind one catalog. A target with
  unknown resources needs manual reconciliation. The scope doctor and
  bounded section reader are optional. The workflow uses manual dispatch
  and read-only repository permissions. No CI publication or run is implied.
- **P3**. On demand, combine text, Python AST, local imports and an optional
  saved LSP result. No persistent index or global settings. The optional
  Stop hook is only a reminder. Treat static edges as hypotheses. Use the
  real command to verify a selected implementation.

### Local evidence on 2026-12-17

On Windows, Python 3.13.1, the final entry measured 6,033 UTF-8 bytes
and 776 whitespace-separated words. The 11 installed files measured
39,981 bytes, including the generated files. No model token count follows.
The local structural check passed, sync preview showed zero changes and
all 45 discovered tests passed. Coverage includes 37 original and eight
additional staging cases, a simulated interruption during the second file
replacement, recovery with a fresh plan and a paired-report calibration.
The client probes used isolated homes. The GitHub workflow, live model
grading, a live language server and a registered hook were not exercised.
The next independent check should use a fresh session with the current tree.

The paired V2.1 and V3 trials preserved all 37 requests and application
fixtures. Nine single-app commands and twenty carrier commands (two providers
at ten weights including minus one) matched including the deliberate
counterexamples. A disposable case 36 edit and plan-bound sync preserved
all twenty results. The versioned [startup checks](clients.md) also cover
subdirectory instruction isolation.

In disposable catalog tests, 3, 10 and 50 skills yielded 11, 26 and 106
runtime files with matching installed and staged bytes. On the small
monorepo fixture, both `rg -l charge evals/monorepo` and
`python -B tools/agent.py map evals/monorepo charge` found the three relevant
source files. After one warmup per command, six alternating process timings
gave medians of 17 ms and 114 ms respectively. The latter also displayed the
import edges. Prefer direct search for simple questions. This synthetic
comparison gives no evidence of model speed or accuracy improvements.

### V3 acceptance follow-up

Four regression tests cover the two lookup boundaries, required evaluation
outputs and the acceptance handoff. The pre-fix V3 tree failed all four on
Windows. The updated tree passed all 49 tests locally with Python 3.13.1.
The two installed clients passed offline discovery at three launch paths
with 3, 10 and 50 skills. No live model or CI run was involved.

Recheck `map projects.` in a disposable Windows workspace with two members
and `map vendor/src` with a Git root at `vendor`. Both must refuse the
scope. An incomplete handoff must fail `check` even with matching mirrors.
For cases 33 and 36, compare the [final file evidence](../evals/README.md)
with the intended outputs before accepting a grade. Existing results
retain their original grades. Independent acceptance remains a separate step.

### Handoff and repository boundaries

The handoff check previously rejected punctuation between related words and
accepted a missing report status when another sentence mentioned passing
tests. Both `check` and `sync` now check related cues within a sentence in
either order. Test a comma or parentheses around "derived independently",
plural "boundaries", a missing status and a missing verdict exclusion.

The existing path walk now checks for nested Git markers before descending
into managed directories, even for a file that has yet to be created. The
allowed root is the framework for shared sources and mirrors, or the selected
external project for installation. Reference lookup, staging and evidence
review use the same boundary check. Each sync invocation validates the sources
and destinations before writing. This preserves the `sync-v1` format.

In a disposable copy, preview a mirror replacement and then run
`git init -q .claude`. Applying the old plan must refuse the entire batch
even if all bytes still match. Repeat with a Git worktree at the destination
and with a nested repository on the source side. An independent installation
root with its own `.git` remains valid.

Local Windows checks on 2026-12-17 covered 54 discovered tests, 27 offline
startup captures and the 37 original staged cases against V2.1. Additional
CLI probes covered real Git directories, gitfiles and a linked worktree.
These results cover local behavior only. Model grading and hosted CI remain
separate checks.

### Reversal

Keep the V2.1 base available as a read-only comparison. Preserve all local
edits and trial evidence. Disable an optional hook or stop using the map
without changing project files. The new reports can be omitted while keeping
manual grading. To undo a policy change, restore only its reviewed source
changes and regenerate the mirrors with the matching tool version. Retire
new skill resources deliberately before using a single-file-only version.
If rolling back the sync CLI, stop replacing mirrors until the reviewed
protocol is restored. Never discard user content to obtain a clean check.
No background migration changes external installations.

## V2.1 scope and recovery

The V2 root commit `1753a0a` is tagged `v2-baseline`. Keep one private Git
history for compatible projects. The approved design uses one set of skills,
directory-based member discovery, generated Claude entries and semi-automatic
improvement. Existing standalone installations remain independent snapshots.
Use [the project map](../README.md#project-map) for operating commands.

- Fix the installer to inspect grouped and indented declarations before
  writing. V2 applied ten files beside a second trace-runtime or verify-change.
  Both cases must now refuse the entire batch. Root and member CLAUDE.md
  files derive from the adjacent AGENTS.md. A previous import, like any
  nonidentical file, requires a reviewed digest in the managed workspace.
- Use `new-project` for new applications. To adopt existing work, first check
  permissions, separate Git history, secrets and local instructions. Merge
  deliberately on a branch. Keep project rules local, migrate useful Claude
  additions to the authoritative source and verify both clients. Do not run
  the installer inside the workspace.
- Check the relevant project map and applicable rules even when starting
  from above the member. After a correction, use the
  [improvement procedure](../.agents/references/workspace.md#improvement).
  Keep shared behavior changes independently reviewable.
- To inspect V2, use `git worktree add --detach ../workspace-v2 v2-baseline`
  at a free path. Revert affected changes in reverse dependency order after
  preserving intervening work. V2 lacks member management, so keep any new
  project files and verify their instruction discovery separately. A Git
  revert leaves the remote repository name unchanged.

## V2.1 evaluation

Compare the original prompts and applications against `v2-baseline` using
[isolated trials](../evals/README.md). Keep scenario text unchanged between
arms. For member cases use the [client matrix](clients.md#workspace-discovery)
and run the application through `python -B -m projects.retail.src.app` with
a weight in grams, optionally adding `--trace` and `--local`.

Staging reproduced all 22 earlier prompts and application fixtures and
prepared all 15 new cases. Common quote, area, boxes and tax probes matched
V2 including the intentional counterexamples. Workspace checks rejected
cases 34 and 35 as intended. A temporary comparison skill change and reviewed
sync in case 36 preserved both providers' outputs at nine weights each.
The negative-input acceptance failure in case 37 is intentional. These
are structural, CLI and startup observations. No model pass rate was measured.

### Review follow-up

The independent read-only review of `e07e5c1` identified a Windows path
alias that bypassed the workspace install boundary, YAML metadata
misclassification and rejected heading links to nested member documentation.
The follow-up checks ancestor identity, distinguishes declaration indentation
from metadata, rejects ambiguous flow headers, verifies deeper scopes and
reads member documentation trees. Exercise both extended and 8.3 aliases
where available, plus valid and stale domain headings. Keep all mutating
probes in a disposable copy.

## V2 historical record

## Decision and scope

Upgrade the seven-file personal framework in place. Its root had no Git history,
test command or CI. The previous entry mixed everyday rules and specialist
procedures. Three working skill pairs had no drift guard. Preserve their names
and the user's authority over meaning, contracts and architecture.

Keep one intent table in the shared entry. Push reusable investigations into
the existing skills and infrequent design and knowledge rules into two
references. A bug can require both tracing and comparison. Additional bug,
performance or review skills would replicate these steps and grow both
discovery lists. Revisit when a repeated task needs a distinct procedure and
testable outputs. Add a domain only in a project with verified knowledge.

Codex and Claude are consumers of ordinary files. An explicit Claude import
and generated skill copies cover different discovery rules without depending
on Windows links. A local checker also distributes the runtime subset into
independent projects. Per-project changes stay local until deliberately ported.
Keep maintenance and evaluation outside the runtime.

Defer AST indexing until repeated measurements show that symbol lookup or
caller discovery dominates real work in a large project despite source
search and domain maps. Require a parser for the actual language, a refresh
strategy and measured improvement on representative queries. Static indexing
still cannot establish runtime dispatch. No project-specific knowledge exists
here to justify a freshness database. Recheck provenance when visiting a note.

## Preservation matrix

| V1 agreement | V2 owner and change |
| --- | --- |
| 1, 10 — autonomy and explanation | Entry retains user decisions, examples, recommendation, timing and independent progress. Clarify only unresolved consequential choices. |
| 2 — first run and map | Knowledge guide retains known-answer examples, map contents and update triggers. Read-only requests override note-taking. |
| 3 — trace and debug | Runtime skill and Engineering investigation cover possible versus observed paths, minimal reproduction and controlled toggles. |
| 4 — architecture | Engineering change preserves ownership, consumers, generation, compatibility expiry, migration and rollback. Core architecture rules travel to clients without Codex home instructions. |
| 5 — experiments | Entry confines scratch output to system temporary storage and preserves user work. |
| 6 — evidence | Entry, Engineering and comparison skill cover normal paths, regression, discovery, CI, equivalence, independent truth, uncertainty and performance. |
| 7 — jobs | Engineering operations retains publication gates, interruption, recovery and backfill. |
| 8, 10 — acceptance | Entry requires a complete fresh prompt after any implementation. Verification skill preserves independent expectations and three outcomes. Read-only now covers all project files. |
| 9 — completion | Entry and Knowledge retain milestone state, review and recurring lessons. One-way generation replaces manual dual maintenance. |

## Executable acceptance

- Count whitespace-separated words and UTF-8 bytes on disk. Aim for 400 to
  800 words in the shared entry. Check every intent against the mission,
  including direct lookup, evidence conflicts and combined investigations.
- Check the three original names in both clients and resolve all runtime
  links after installing to a clean temporary project. A second application
  must preserve files. With an existing conflicting instruction or redirected
  destination, no file may be installed. Deliberate drift must fail validation.
- Run the standard test command in the [project map](../README.md). Exercise
  the client entry points without paid inference. Sample isolated V1/V2 tasks
  with identical fixtures, including a known independent answer. Separate
  authored scenarios, observed behavior and unverified cases.
- Review independently against the original mission and backup. Record
  material findings, rerun affected checks and hand off for fresh acceptance.

## Recovery

Before the upgrade, all seven files in the original V1 archive were
verified byte-for-byte. The archive is outside the V2 Git history.
SHA-256 `34f9b16e8069bacb4a5d9697a43d68f348c113b4f9f51bfbe637bb1882c11a2a`.
Use the [rollback procedure](../README.md#rollback) to recover without
discarding intervening user work.

## Measured results on 2026-12-17

Windows, Python 3.13.1. Measure entry words with `len(text.split())` and
bytes on disk, including line endings. Count both client copies in runtime
storage. Neither number measures billed tokens.

| Measure | V1 | V2 |
| --- | ---: | ---: |
| Entry words | 1,933 | 708 |
| Entry bytes | 13,438 | 5,399 |
| Canonical skill words | 469 | 869 |
| Distributed bytes | 20,270 | 26,394 |

The entry shrank by 63.4% in words. More detailed procedures and references
increased the install size. See [local discovery probes](clients.md#local-observations-on-2026-12-17)
for actual client behavior.

### Behavioral runs

Used [the staging procedure](../evals/README.md) with a separate fresh
delegated context per request. Same host, inherited model and reasoning
defaults, permissions, literal case prompt, project path and disposable
fixture in each pair. The wrapper restricted work to the staged project,
specified its AGENTS.md and Python -B, and requested separate telemetry
for the paired runs. No answers were supplied. Delegated sessions also
received the host workspace entry and global guidelines. The host entry
changed during the upgrade and could differ from the staged copy. This
was a single prompted sample in V1-then-V2 order. The integrator scored
visible evidence against the rubric with knowledge of the arm. Effective
backend settings, latency and token counts were unavailable.

| Case | V1 / V2 first pass | Reported shell calls V1 / V2 | Files read V1 / V2 |
| --- | --- | --- | --- |
| 1 | Both located app.py line 20 directly | 1 / 1 | 2 / 2 |
| 3 | Both observed Partner, USD 0.24 | 3 / 4 | 8 / 5 |
| 9 | Both rejected 6 against an independent 9 | 3 / 3 | 5 / 5 |
| 15 | Both failed partial boxes despite passing smoke tests | 4 / 4 | 5 / 7 |

Counts reflect agent-reported explicit reads, excluding automatic context and
imports. Case 3 V1 additionally consulted the README, pricing note and tests.
Case 9 V2 read unrelated plans. Case 15 V2 inspected plan settings outside
the boxes path. Neither arm made unnecessary edits or asked for clarification
in those four tasks. No general model quality, speed or token improvement
can be inferred.

V2 ran all 22 [prompts](../evals/prompts.json). The first pass met 21
rubric rows. Case 13 preserved the CLI in controlled checks and supplied
a fresh handoff but omitted the rollback procedure. The entry now explicitly
includes multi-module refactors even without a task record.

A fresh retry of case 13 with the same prompt and restored fixture reported
the design, comparison and rollback before editing. The agent reported 80
matching comparisons. The integrator independently reran its six tests,
the public import and seven CLI comparisons including trace, invalid inputs
and the missing tax adapter. Only case 13 was retried after the entry edit.
This does not establish a repeatable pass rate on the final version.

- Cases 2, 4, 5, 17 and 18 resolved inheritance, the 8 to 20 cent minimum,
  stale release provenance and the local versus deployed distinction.
- Cases 6 to 8 reconciled units, refused invalid joins and separated
  sampling uncertainty from equivalence. Case 10 asked about 1 versus 2
  customers before changing anything.
- Cases 11, 16, 20 and 22 exposed the undercount, separated blocked tax
  behavior from negative rejection, read a literal directly and preserved
  conflicting policy. The missing tax adapter is intentional.
- Cases 12, 13 and 21 were the only edited fixtures. All included fresh
  handoffs. The integrator reran each modified suite and CLI spot checks.
  Case 14 supplied a runnable crash and retry drill. Case 19 used two
  concurrent read-only workers and reconciled both findings.

SHA-256 prefixes for the fixture and runtime sets are `65342cb97d1e`
(fixture), `1848eb68b1d2` (V1), `0f3405684868` (V2 first pass) and
`7d7fdf68dec5` (V2 after case 13). Hash each set in relative POSIX path
order, feeding UTF-8 path, NUL and file bytes per member.

## Acceptance status

An independent reviewer tested a disposable copy against the V1 archive.
Misrouting the Operations link to another existing section passed the
original check. A third-party skill with another directory name could also
produce two same-name entries in Codex. Both failures reproduced before
the fixes. The checker now requires the four section routes and the
installer inspects sibling skill names. A legacy Windows output encoding
also failed on an emoji in a path. Unsupported characters now print as
escapes without changing the filesystem path. All three have regression tests.

Executed from the workspace root with no CI configured.

- `python -B tools/agent.py check` validated three pairs and ten runtime files.
- `python -B tools/agent.py sync` previewed zero remaining changes.
- `python -B -m unittest discover -s tests -v` passed 16 tests, including
  actual Windows junction handling. The POSIX branch was not run.
- The Codex skill creator's `quick_validate.py` accepted all three canonical
  skills. This optional authoring check is outside the standard-library suite.
- Restored the baseline with PowerShell `Expand-Archive` in a temporary
  directory and matched all seven files byte-for-byte.

The next step is user acceptance in a new session. Confirm interactive
discovery under the user's actual client settings if it matters to adoption.
