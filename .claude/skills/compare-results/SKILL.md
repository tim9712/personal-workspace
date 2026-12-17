---
name: compare-results
description: Compare outputs, simulations, solver results, refactor equivalence or performance under controlled conditions. Skip design trade-offs and literal lookups.
---

Define the claim and expected invariants first. Resolve uncertain selection through the real entry point and record the observed implementation for each run. A match to a baseline supports preservation. Check correctness separately with an agreed specification, hand calculation, analytical case or independent implementation. Report when both versions agree and fail the reference.

Pin revisions, dependencies, entry points, input snapshots, dates and conventions, units, configuration, environment and random streams as applicable. Vary the factor under test. Call actual implementations with identical cases. Use inline probes or an isolated temporary directory. Mark uncontrolled differences and limit conclusions.

Choose only applicable checks.

- **Numbers and formulas.** Normalize units and conventions explicitly. Use exact checks when required. Otherwise justify tolerances before inspecting differences. For a reference `r` one rule is `abs(x - r) <= atol + rtol * abs(r)` with `atol` in result units covering near zero. Define missing, infinite and rounding behavior. Do not silently widen thresholds.
- **Tables.** Establish grain, types, keys and uniqueness on each side. Report duplicate counts and examples before joining. Check both key differences and null semantics, then align one-to-one and compare values. Respect contractual ordering. Do not silently aggregate or fill gaps.
- **Stochastic results.** Record seeds, sample size and dependence. Pair common draws when valid and estimate uncertainty of differences using paired or independent errors as appropriate. Use repeated runs or justified intervals. A nonsignificant shift does not establish equivalence. Require a justified equivalence margin for that claim.
- **Optimization.** Match inputs, constraints, scales, solver settings and stopping rules. Check termination, feasibility and independently recomputed objective before individual variables. Allow distinct optima only under the contract.
- **Performance.** Check output equivalence first. Match workload, hardware, concurrency, cache state and measurement boundary. Separate warm-up, alternate runs, report repetition count, central tendency and spread. Use profiling to test a suspected bottleneck.

Report coverage, failures, largest absolute difference with units and representative paired values where relevant. Trace a failing key through aligned stages to the earliest observed divergence. Bound gaps between observations, distinguish hypotheses and include a reproducible command.
