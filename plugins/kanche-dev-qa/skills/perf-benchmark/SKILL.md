---
name: perf-benchmark
description: Profile hot paths, N+1 queries, bundle sizes, and Web Vitals with repeatable before/after measurements.
---

# /kanche-dev-qa:perf-benchmark

**Summary.** Measure baseline latency, query counts, or bundle budgets (`@perf-profiler`), identify bottlenecks, and verify optimizations with repeatable runs.

## Steps

1. **Establish Baseline:** Run targeted benchmark/test command or inspect bundle/build output sizes.
2. **Profile Bottlenecks:** Audit DB queries (N+1, missing indexes), synchronous I/O in hot loops, or oversized client bundles.
3. **Recommend & Verify:** Propose minimal surgical optimizations and re-run the exact baseline command to confirm measurable improvement.
