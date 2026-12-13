# Schedule Receipt

A native compiler schedule investigation and a browser-local measurement review tool, following *MOSAIC* by Hadi Esmaeilzadeh and colleagues. The source release is LiteCoOp at `7d61a9125a855883e1a74c23278222d199a79516`. That May 2026 release predates the October paper version.

The question is practical: after a small native MCTS search, should we deploy its measured winner or remeasure a shortlist first? This study adds an independently measured deployment gate to the released compiler workflow. It does not reproduce the paper's language-model router, hosted model pool, GPU results or full-model speedups.

## Result

| Saved collection | Gate / native held-out latency | Six-shape descriptive 95% interval | Gate / simple mean rerank | Switches |
|---|---:|---:|---:|---:|
| First | 0.785801× | [0.652658, 0.946107] | 1.002397× | 7/12 |
| Fresh | 0.739595× | [0.566045, 0.937229] | 1.002064× | 6/12 |

Lower latency ratios are better. The gate improved over the search winner on this small workload but did not improve over reranking by validation mean at the same measurement budget. The untuned baseline wins several small tasks, and it is included as a possible selection. The gate has no demonstrated advantage over the simpler control. There were no gate/native regressions above 5% in either collection; that is a description of these twelve tasks, not a reliability guarantee.

First and fresh are separate noisy collections, not byte-identical timing reproduction. Search schedules and timing outcomes can differ. No language-model calls were made.

## What actually ran

Six float32 matrix shapes, two search seeds and twelve native search trials per task. Each task retains three distinct search-ranked schedules plus an untuned baseline. All four candidates were compiled and compared against NumPy's float64 multiplication cast to float32 on three deterministic inputs. All 288 candidate/input checks across both collections passed the registered tolerance. This does not prove correctness for arbitrary inputs.

Selection uses three validation rounds. Nine held-out rounds are measured separately, after validation, and never used to select a policy. Every round keeps five timing values; the release retains 5,760 validation/held-out repeat values, in addition to native search measurements. Each repeat averages 20 calls. Timings are from one local Apple CPU with LLVM20 and a single TVM runtime thread. Cache effects and background system activity were not isolated. Tiny kernels are especially sensitive to timing noise and measurement overhead.

The fixed gate chooses the smallest median of round medians, then switches only for at least a 5% improvement and wins in at least two of three validation rounds. The same-budget mean control chooses the smallest validation mean. The hindsight best held-out candidate is reported only as an oracle.

## Evidence

- `PROTOCOL.md` and `cohort.json`: prospectively committed at `32e6e3b`.
- `collect.py`: actual TVM/MCTS/compiler/LLVM collection; `check_results.py`: independent saved-record checker.
- `FREEZE.json`: protocol, collector, checker, cohort and toolchain hashes committed at `0d483ee` before collection.
- `results/first` and `results/fresh`: native search records, input/output arrays, raw timings, execution logs and checked reports.
- `qa/scientific-seal.json`: preserved result and analysis hashes.
- `verify_release.py`: rechecks every candidate output, policy, summary, source hash and website projection.
- `test_browser_gate.mjs`: browser gate matches all 24 independently checked native decisions.

The native release constructs hosted-model clients even when `use_llm=False`. The collection replaces only that unused constructor within the process with a fail-on-call shim. Search methods and tracked author code remain unchanged. Remote connections are prohibited by the collector; loopback TVM workers are allowed. Full upstream source and native libraries are not redistributed.

## Application

Inspect either saved collection, any matrix shape and either search seed. The timing ruler and numeric table expose each held-out round. Candidate correctness and validation records are available on demand. Notes stay in local storage and are included in exported source-hashed receipts.

For a separate local review, paste three validation timing arrays for each candidate, a native ID and declared correctness flags. The browser runs the fixed rule without upload, compilation or model calls. It cannot establish those correctness flags or promise future performance. The authored example is separate from the measured study.

## Sources and boundaries

[MOSAIC paper](https://arxiv.org/abs/2602.01935v3) · [Pinned LiteCoOp release](https://github.com/he-actlab/LiteCoOp/tree/7d61a9125a855883e1a74c23278222d199a79516)

The paper's stationary bounded-reward assumptions are explicitly qualified by the authors; this study does not claim to discover that limitation. Its hardware, six authored workloads and small tuning budget support a bounded deployment-validation example, not a new compiler search algorithm or a general performance result.
