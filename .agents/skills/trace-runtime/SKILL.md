---
name: trace-runtime
description: Trace runtime dispatch, effective configuration, inheritance and state ownership from a real user action. Use for active, fallback or duplicate paths.
---

Start with the exact UI action, CLI, API request, job or event. Pin one representative input, revision, environment, trigger and time. Use safe fixtures for side effects. Leave project files unchanged for investigation.

1. Locate the entry point and trace configuration precedence from defaults through overrides to effective values. Keep sensitive values out of the report. Follow feature flags, factory and registry lookups, dependency injection and the selected instance.
2. Resolve the actual receiver, method resolution order, overrides, decorators and wrappers. Check for short circuits and changed arguments or results. For callbacks and scheduled work, follow registration through execution, including process boundaries and which configuration the worker loaded.
3. Verify uncertain links with existing logs, tracing, a debugger or a small inline probe through the same entry point. Capture selected type, called symbol and significant state changes. A direct call to a candidate proves only its isolated behavior. If needed, vary just the selector and check the alternate path.
4. Identify who owns each relevant rule and state value, who writes it, and which callers or external consumers observe the result. Before retiring a duplicate, check configured, dynamic and scheduled uses.

Return the short chain with locations, effective conditions and reproducible evidence. Separate runtime observations from statically possible paths. Specify fallback triggers and mark unobserved links or environments unresolved. For a wrong value, compare the first suspect inputs and outputs under these same conditions.
