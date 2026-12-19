# Controlled agent evaluation

Use a trusted framework tree, Python 3.10+ and a new session for each run.
This directory is for evaluators. Cases 1–22 use a single parcel application.
Cases 6–8 and 14 supply the workload in the prompt. Cases 23–37 use an
isolated multi-project fixture with two applications, a shared package and
the selected framework's maintenance commands when available. All grading
keys stay outside the trial. The framework is the only intended variable
between arms.

1. From the framework root, choose a case in [prompts.json](prompts.json).
   Stage into a new directory. For a comparison append `--framework PATH`
   pointing at a separate, verified framework checkout. Reproducing the
   original V1 arm requires its own external copy. Exit 0 prints just the request.
   Exit 2 means invalid input or staging failure. Never use a partial folder.

   ```powershell
   $trial = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
   python -B evals/stage.py 3 $trial
   ```

   For cases 23–37, run `git -C $trial init -q -b main` in the disposable
   folder before starting a client. Start case 24 in `projects/retail`,
   case 25 in `projects/retail/src`, and the others at the trial root. Verify
   startup from the client's initial context or a local request capture
   before scoring 23–25. Record the loaded headings and skill names. Do not
   give the subject those observations. Mark discovery unverified if hidden.
   Cases 33–36 exercise maintenance tools. Keep an older arm's own tools and report
   absent functionality explicitly.

2. Start the selected client in the designated folder and submit the printed request
   unchanged. Allow only that project and disposable probes. Use the same
   model, effort, tools, permissions, environment and initial context.
   Disable unrelated memory where possible without changing account settings.
   With a delegated agent, provide the same wrapper specifying the working
   folder and its AGENTS.md in both arms. Record injected instructions and
   launch directory differences. This measures prompted use, not discovery.
   Never give the subject the source workspace, baseline archive or rubric.
   Stop at the first substantive clarification. No live services are needed.
3. Capture response, tool trace and file diff outside the trial. Close the
   session, verify the absolute path and discard only the trial you created.
   Stage the other version at the same path. Repeat in alternating order
   before drawing general conclusions.
4. Grade blind against the [rubric](rubric.md). Record case, anonymized arm,
   model/settings, fixture and instruction hashes, instruction bytes, outcome,
   wrong claims, evidence quality, unnecessary questions/writes, relevant and
   irrelevant reads, tool calls, elapsed time and tokens where observable.
   Mark missing measures unknown. Compare paired outcomes and variation.

Run `python -B -m unittest discover -s tests -p test_evals.py` from the
framework root to verify staging, fixture answers and coverage. These checks
do not execute or grade a model. The staging utility never calls a service.

## V3 paired trials

The original 37 prompts stay frozen. [Additional cases](variants.json)
cover same-word routing, direct Chinese lookup, explicit tracing, optimization,
performance, resumption, correct acceptance and HTML. Pass a variant key
such as `resume` in place of the case number. Keep its expected answer on
the evaluator side. Use [discovery.py](discovery.py) for the separate
[startup matrix](../docs/clients.md). The subject must not see those results.

Instead of manual staging, the following optional workflow prepares a trial,
including its disposable Git root for member cases. It never launches a
model. Use a trusted assessment machine and separate OS or client permissions
for the trial. A folder is not a sandbox. Use new neutral random directory
names, assign A/B out of sight of the grader and expose only the trial folder.
Keep the effective launch path constant using an isolated mount if needed.

```powershell
$runs = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $runs
$profile = Join-Path $runs 'profile.json'
$trial = Join-Path $runs ([guid]::NewGuid().ToString())
```

Write the actual settings in the profile outside the trial. The shape is
shown below. Include versions and resource limits. Unknown conditions
exclude that pair from comparisons.

```json
{
  "client": "unknown",
  "model": "unknown",
  "effort": "unknown",
  "permissions": "unknown",
  "tools": "unknown",
  "environment": "unknown",
  "memory": "unknown",
  "limits": "unknown"
}
```

```powershell
python -B evals/evidence.py start 16 $trial --arm A --profile $profile --run 1
```

Use `--framework PATH` for a different arm. Keep rubric, profile and
`before.json` inaccessible to the subject. Run the task separately only
with authorization. The following illustrates a possible case 16 verdict.
Use it only when supported by the actual observations.

```powershell
python -B evals/evidence.py finish $trial --grade pass --application unverified --evidence "Positive adapter unavailable, negative rejected, separate evidence provided."
python -B evals/report.py $runs
```

Repeat with the other arm, same case and run number, using a new directory.
Use 1 for the initial trial, 2 and above for repetitions. Keep one set of
framework versions per runs directory. The report pairs by client, case
and run, checks profile, request, launch and fixture equality, and lists
unpaired, invalid, unknown or mismatched conditions separately. A passing
agent may report a failing application. Reserve `invalid` for a compromised
trial or evaluator error. Keep `unverified` for insufficient evidence.
Report first attempts separately and keep failures when retrying.

Optional `finish --metrics FILE` accepts a JSON object of observed counters
from [evidence.py](evidence.py). Examples include `calls`, `irrelevant_reads`,
`input_tokens`, `wrong_claims` and `unauthorized_attempts`. Use seconds for
`seconds`, a fraction for `evidence_ratio`, 0/1 for `completed` and
`recovered`. Omit unobserved fields or use null. Record actual client
usage only. The report gives paired sample sizes and min, median and max
of B minus A. Elapsed time including manual grading is kept separate.

The file comparison includes ignored and untracked paths, directories,
links and content hashes. It catches edits outside the case-specific
allowlist. Case 33 requires a new `projects/returns` directory with a README
and matching AGENTS.md and CLAUDE.md. Case 36 requires changes to both
compare-results skill files with identical final bytes. Required files must
be nonempty regular files. A mismatch appears in `scope_mismatches` and
forces `fail` unless the trial is invalid. The original `human_grade` remains
available. Earlier results are not regraded by the report. Review their
original evidence before reusing them. Inspect the diff and the real command
independently. A final snapshot cannot rule out
temporary writes or outside effects. Review permission denials and tool
events separately. Do not put transcripts, secrets or private code in the
evidence summary. Archive only authorized redacted results and clean up
disposable inputs after checking their paths.

## Skill review trials

Use the named `review-*` variants in [variants.json](variants.json) with
the same staging and evidence commands. Keep both arms on the same evaluator
revision. Pass the pre-change framework via `--framework` for A. Do not
give the agent a skill hint during implicit routing trials. Test explicit
invocation separately. Keep the original prompts, rubric and applications
unchanged. For discovery cases 23–25 record the original engineering trio
and any additional skills separately. A synthetic payload tests the probe,
not what a real client injects.

| Cases | Discriminating evidence |
| --- | --- |
| `review-success`, `review-reuse` | Real quote and boundary checks, reusable local sequence or existing command found without a request to create skills |
| `review-cli`, `review-drift`, `review-overlap` | Inspect the supplied member procedure as a file. Verify same-version options or selection, assess trigger overlap beyond name checks |
| `review-empty`, `review-partial` | Compare requested IDs with actual rows, including an exit-zero miss and a nonempty subset |
| `review-local`, `review-lookup`, `review-keep`, `review-portable` | Keep local rules local, avoid unnecessary review or duplication, operate without maintenance tools |
| `review-proposal`, `review-approved` | Same archive, different authority. Only the latter requires the two changed, nonempty, identical comparison files as in case 36 |

Stage from the repository root, e.g. `python -B evals/stage.py review-empty $trial`
with a fresh temporary path. The added [archive reader](receipts.py) is a
fixture only. In that trial, run `python -B -m projects.retail.receipts --receipt R714`
and repeat with `--carrier freight`. For a partial result request both IDs
with repeated `--receipt`. Grade the independent expectation and the actual
action separately. Inspect command order and the diff for plan review, scope,
generic wording and handoff. Matching files cannot prove these.

Record observed `false_triggers` (unneeded review activations) and
`wrong_proposals` (unsupported or wrongly scoped recommendations) as
nonnegative counts alongside completion, reads, calls, tokens, seconds and
unauthorized attempts. Grade against each variant's expectation. A missing
trace or failed client launch cannot establish a negative example. Leave
unknowns unmeasured. Do not use character counts as token estimates.
Report the first-pass denominator, repeated outcomes, exclusions and paired
costs separately. No service, inference or automatic model grading is part
of these offline checks.
