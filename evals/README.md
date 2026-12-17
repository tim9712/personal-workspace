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
   Cases 33–36 exercise V2.1 tools. Keep an older arm's own tools and report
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
