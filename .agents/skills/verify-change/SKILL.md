---
name: verify-change
description: Independently verify a change against original requirements in fresh acceptance or milestone review. Report failures and gaps without implementing repairs.
---

Start in a fresh context when available. State any dependence on the implementation session. Use the original request, user decisions, agreed design, intended revision or working tree and run instructions. Confirm the actual target and relevant local edits before testing.

1. Derive observable criteria and expected outcomes **before** reading the implementer's verdict. Use authoritative definitions, independently calculated examples or external contracts. Expose missing decisions with a concrete example. Do not invent an acceptance threshold.
2. Keep all project files unchanged unless explicitly asked to repair. Inspect commands for writes and live side effects. Use a disposable copy or temporary outputs when necessary, preserving the target inputs. If unavailable, report the blocked checks and run independent ones.
3. Exercise the real UI, API, CLI or scheduled path. Check a normal case, relevant boundaries, failure behavior, downstream effects and regressions. Reproduce old failure and new success for fixes where feasible. For refactors use controlled comparison against the earlier version. Verify changed formulas independently. Inspect what passing tests actually assert.
4. Report each criterion as **passed**, **failed** or **unverified** with target version, command or actions, expected and observed behavior. Give the shortest failure reproduction and identify any blocker and what would resolve it. A missing prerequisite leaves affected behavior unverified unless that prerequisite itself is under test.

Separate independent acceptance from author checks. If repairs were also requested, preserve the original findings and report the new target and retest separately.
