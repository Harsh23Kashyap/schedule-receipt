# Schedule Receipt — prospective native compiler study

Question: after a small native MCTS search, does an independent, conservative measurement gate reduce held-out latency relative to deploying the search's measured winner? This extends the released compiler's deployment validation workflow. It is not a MOSAIC model-router reproduction, new search algorithm, GPU result, or general CPU performance claim.

The May 2026 LiteCoOp source is pinned at 7d61a9125a855883e1a74c23278222d199a79516; the October MOSAIC manuscript is newer. Real LLVM/TVM schedules, compilation, execution and timings are required. No hosted or local language-model calls. Replace only the otherwise unused hosted-client constructor by a fail-on-call shim with use_llm=False; search methods remain native.

## Cohort and search

Six float32 matrix multiplications (M,K,N): (16,16,16), (31,17,29), (32,64,32), (63,31,65), (64,64,64), (96,48,80). Two search seeds, 90220 and 90221, give twelve fixed tasks, not twelve independent populations. No replacement tasks. Twelve measured search trials per task, four per iteration; population3, initial minimum3, depth3, single search thread/core, one rollout per expansion; all other preflight settings retained. Target llvm -num-cores=1; constrain runtime TVM_NUM_THREADS=1, OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1. Search evaluator number10/repeat5/min_repeat_ms0. This is a small-budget authored CPU workload, not the paper's kernels or ten-run experiment.

Read all measured records. Sort valid finite positive search mean latency, tie by original record index. Deduplicate exact serialized schedule traces; retain the first three distinct schedules. Include an untuned baseline. If fewer than three distinct valid schedules exist, preserve the smaller shortlist. Native winner is the first valid search-ranked schedule; no search record means the task is incomplete and the primary is not computed on a surviving subset.

## Correctness and independent measurements

Compile each shortlisted schedule and baseline. Compare outputs on three deterministic random input pairs (seed 100000 + task index*10 + input index) against NumPy float64 multiplication, converted to float32, rtol1e-4/atol1e-4. Save maximum absolute/relative errors and any failed outputs. A failed candidate cannot be deployed. Do not silently repair schedules. If the original winner fails correctness, report it separately and withhold the all-task latency primary.

Validation: three rounds, rotating schedule order by task index plus round. Each evaluation number20, repeat5, min_repeat_ms0. Nine held-out rounds, rotating independently by task index plus round plus3, with the same evaluator. Save all individual times, not only means. These local timings are noisy, hardware-specific and influenced by cache/order; no isolated-machine claim. Hold-out outcomes cannot affect any selection.

Policies frozen before measurement:
1. Native: search's fastest mean valid record, no validation-based change.
2. Mean rerank: smallest arithmetic mean of all validation measurements, tie native search rank; same measurement budget as gate.
3. Conservative gate: smallest per-round median's median; switch away from native only if candidate median is at least5% lower than native and candidate wins at least2 of3 validation rounds; otherwise retain native. Baseline may be selected by either reranker. If a proposed challenger fails the rule, retain native rather than try subsequent challengers.

Primary: geometric mean held-out latency ratio gate/native over all twelve tasks. Per-task held-out latency is median of nine round medians. Also report gate/mean-rerank and all three versus baseline, switches, per-task >5% regressions and improvements, and search/validation/held-out measurement costs. Do not call a ratio below1 a general gain. Descriptive shape-cluster bootstrap95% interval (seed90222,10000 replicates) resamples the six shapes with both seeds together; six clusters give limited uncertainty resolution. No tuning threshold after outcomes. Baseline and hindsight best held-out candidate are controls; hindsight is explicitly an oracle, never deployable.

## Replay and failure handling

First collection: exactly one prospective twelve-task run. No outcomes inspected until terminal. Save errors and partial records. Independent checker reconstructs every policy choice, correctness decision, metric and uncertainty from saved raw records. A fresh collection, using the identical protocol/cohort/runner, is a separate noisy replication; do not require timing equality or pool it with first. Report both even if signs disagree. Schedule diversity and exact trace identity are reported, not presumed deterministic. A 900-second per-task wall-clock cap stops and preserves the task; no substitution or cherry-picked primary. Build/setup feasibility fixtures are excluded from this cohort.

No claim is authorized until the independent checker passes. No API requests, emails, forms or paid resources.
