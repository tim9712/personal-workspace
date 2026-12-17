# Controlled agent evaluation

Use a trusted framework tree, Python 3.10+ and a new session for each run.
This directory is for evaluators. Each staged project contains only runtime
files and a small parcel application with intentionally mixed evidence.
Cases 6–8 and 14 supply the workload in the prompt. The framework is the
only intended variable between arms.

1. From the framework root, choose a case in [prompts.json](prompts.json).
   Stage into a new directory. For a comparison append `--framework PATH`
   pointing at a separate, verified framework checkout. Reproducing the
   original V1 arm requires its own external copy. Exit 0 prints just the request.
   Exit 2 means invalid input or staging failure. Never use a partial folder.

   ```powershell
   $trial = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
   python -B evals/stage.py 3 $trial
   ```

2. Start the selected client in that folder and submit the printed request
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
