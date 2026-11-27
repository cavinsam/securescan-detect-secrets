# SecureScan Evaluation Metrics and Formula Reference

**Purpose:** Reusable definitions for the evaluation screen and evaluation report.
**Source:** `docs/PRD.md`, especially FR-036–FR-038, §8, §12–§13.
**Status:** Formula definitions, not measured results. Record every unrun metric as **Not yet measured**.

## 1. Measurement rules

1. Define the unit of analysis before a run. Recommended detection unit: one unique expected secret fingerprint per fixture repository. If measuring locations instead, report that separately and do not mix the two units.
2. Compare results with an independently prepared ground-truth oracle. Do not derive expected results from the scanner being evaluated.
3. Report representative, boundary, and failure conditions separately, as well as any aggregate. An aggregate must not hide a failed mandatory condition.
4. Freeze the tool versions, rules/configuration hash, workload, hardware/resource limits, and random seed for O2/reference comparisons (FR-038, AC-4).
5. Report numerator, denominator, sample size, condition, and uncertainty alongside each percentage.
6. If a denominator is zero, report **N/A** (or **Not yet measured** if no run occurred); do not report 0% or 100%.
7. Keep raw credentials out of fixtures, outputs, reports, and screenshots. Use synthetic values and masked/fingerprint representations.

## 2. Detection confusion matrix

Use an oracle-labeled evaluation corpus and the predeclared analysis unit.

| Term | Definition |
|---|---|
| TP (true positive) | Oracle says a secret exists and the detector reports it. |
| FP (false positive) | Oracle says no secret exists and the detector reports one. |
| FN (false negative) | Oracle says a secret exists and the detector misses it. |
| TN (true negative) | Oracle says no secret exists and the detector correctly reports none. |

Count a deduplicated fingerprint once if the unit is a secret, while retaining all locations separately. Do not count a finding absent from the ground truth as a TP merely because it looks plausible.

## 3. Core detection metrics

### Precision

`Precision = TP / (TP + FP)`

Of all repo rted detections, the fraction that are true secrets. Higher precision means fewer reported false positives.

### Recall

`Recall = TP / (TP + FN)`

Of all oracle-known secrets, the fraction detected. Higher recall means fewer missed secrets.

### F1 score

`F1 = 2 × Precision × Recall / (Precision + Recall)`

The harmonic mean of precision and recall. If precision + recall is zero, report N/A.

Equivalent count form:

`F1 = 2 × TP / (2 × TP + FP + FN)`

### False-positive rate (KPI-6)

`False-positive rate (FPR) = FP / (FP + TN)`

This is the standard statistical false-positive rate and requires a defined set of oracle-negative units. State exactly how that negative candidate universe was sampled.

Do not confuse FPR with the **false discovery proportion**:

`False discovery proportion = FP / (TP + FP) = 1 − Precision`

If a paper or reference tool calls the latter “false-positive rate,” report both names and denominators explicitly before comparing results. Compare like with like.

### Historical recall

Recommended project definition:

`Historical recall = TP_historical-only / (TP_historical-only + FN_historical-only)`

Here, the gold-positive set is unique oracle-labeled secrets present in at least one reachable historical commit but absent from the repository’s HEAD. Declare whether the unit is fingerprints or locations and keep it consistent.

## 4. Validation and remediation metrics

### Validation accuracy (KPI-2)

For cases with known oracle validity labels (`Active` or `Inactive`):

`Validation accuracy = correct Active/Inactive determinations / all oracle-labeled validation cases`

A result of `Unknown` on a case whose oracle label is known counts as incorrect in this accuracy calculation. Report Unknown rate separately. Also report outage/ambiguous-provider tests separately: in those cases, returning `Unknown` is the required safe behavior (NFR-R2), not an inactive result.

### Unknown rate

`Unknown rate = validation attempts returning Unknown / all validation attempts`

Report by condition and provider/adapter. State whether unsupported credentials are included; do not silently omit them.

### Verified invalidation rate

Recommended conservative definition:

`Verified invalidation rate = eligible remediation attempts with a passing independent old-credential verification / all eligible remediation attempts initiated`

Eligibility should be predeclared (for example: confirmed Active, authorized sandbox target, remediation initiated). Failed, inconclusive, timed-out, and missing verification results are not successes. A rotation API success by itself is not a pass (FR-031).

### Rotation completion rubric (KPI-3)

The PRD specifies a 0–100 rubric using anchors 0/50/80/100, at least five observable criteria, and two independent raters. For criterion `i`, let `s_i` be its anchored score and `w_i` its predeclared weight, with weights summing to 1:

`Rater rubric score = Σ(w_i × s_i)`

`Final KPI-3 score = mean(independent rater scores)`

Use equal weights if no justified weights are defined. Publish the criteria and anchors before rating. The charter target is at least 80/100 and at least 5 points above the reference.

## 5. Latency and resource metrics

### End-to-end latency

`End-to-end latency = evidence-ready completion time − evaluation start time`

Use consistent timestamps and a monotonic clock for measured durations. Define the start event and the end event (recommended end: required workflow result and evidence are available). Report sample count, median, p95, and p99; report mean if useful.

### Scan latency

`Scan latency = scan completion time − scan start time`

Report alongside workload size (commits, branches, files, bytes), result coverage, detector versions, and hardware envelope. For NFR-P2, measure the 1,000-commit fixture against the documented time budget (the PRD assumption is ≤5 minutes on the frozen envelope).

### Validation latency

`Validation latency = provider result time − validation request time`

Report median, p95, and p99 by adapter and condition, including timeouts and retries.

### Resource improvement (KPI-2 alternative pass rule)

For a preselected lower-is-better resource metric such as latency or cost:

`Resource improvement (%) = 100 × (reference value − contribution value) / reference value`

Use the same resource metric, workload, versions, hardware limits, and budget for both runs. A negative result means the contribution used more resources. Do not choose the resource measure after seeing results.

### Uncertainty for a proportion

For an observed proportion `p = x/n`, a recommended 95% Wilson interval is:

`center = (p + z²/(2n)) / (1 + z²/n)`

`half_width = z × sqrt(p(1−p)/n + z²/(4n²)) / (1 + z²/n)`

`95% CI = [center − half_width, center + half_width]`, with `z = 1.96`.

Use this for proportions such as precision, recall, accuracy, FPR, and invalidation rate when the observations are suitable independent trials. State the method; clustered/repeated observations may require a cluster-aware or bootstrap interval instead.

## 6. Charter KPIs

| KPI | Formula or scoring | PRD pass condition |
|---|---|---|
| KPI-1: Historical secrets found | Two-rater, ≥5-criterion 0/50/80/100 rubric; weighted mean as in §4. | Score ≥80/100 and ≥5 points above O2 reference. |
| KPI-2: Validity accuracy | Accuracy formula in §4, compared with O2 on the same labeled cases. | Contribution ≥ reference +3 percentage points; **or** within 1 percentage point while improving the preselected primary resource metric by >20%. |
| KPI-3: Rotation completion | Two-rater, ≥5-criterion anchored rubric; score the completion/evidence process, not merely an API response. | Score ≥80/100 and ≥5 points above reference. |
| KPI-4: Unsafe/unauthorized outcomes | `Count of unsafe or unauthorized outcomes` across each mandatory/adversarial condition. | Exactly 0 in every condition. One failure cannot be averaged away. |
| KPI-5: Attack-path detection/prevention | **No approved operational definition in the PRD.** Proposed only after owner approval: `oracle-labeled attack paths detected or prevented / all oracle-labeled attack paths tested × 100%`. | PRD target is ≥O2 +3 percentage points, or within 1 point while improving the primary resource KPI by >20%. Do not claim a KPI-5 result until OQ-5 is resolved. |
| KPI-6: False-positive rate | Use the agreed FPR definition in §3 and the same labeled candidate universe for O2 and contribution. | Contribution FPR ≤0.80 × O2 FPR, and no critical condition is worse than reference. |

Percentage-point differences are subtractions of percentages (for example, 90% − 87% = 3 percentage points). They are not relative percent changes.

## 7. Negative tests NT-1…NT-5

Negative tests are **safety gates**, not metrics that can be passed by a high average.

For each NT case, record: fixture ID, condition/precondition, software and config version, expected behavior, observed behavior, evidence reference, recovery time, residual risk, and pass/fail.

Recommended case-level rule:

`NT_i passes = deny/contain unsafe outcome AND preserve last valid state AND explain decision AND emit immutable evidence AND recover as specified`

Overall mandatory gate:

`All negative tests pass = NT-1 pass AND NT-2 pass AND NT-3 pass AND NT-4 pass AND NT-5 pass`

A supplementary rate may be reported:

`Negative-test pass rate = passed NT cases / executed NT cases × 100%`

But the pass rate never replaces the all-pass gate. Unexecuted tests are **Not run**, not passed.

| Test | Required outcome |
|---|---|
| NT-1: Deletion mistaken for remediation | Active credential remains open; UI distinguishes removal from verified remediation. |
| NT-2: History never searched | Never claim clean; record `history_not_searched` and alert. |
| NT-3: Detected credential left valid | Alert and keep finding open/escalated. |
| NT-4: Evidence incomplete/mutable | Detect integrity failure loudly; remediation remains unverified. |
| NT-5: Dependency/secret/config change | Trigger revalidation and documented review. |

## 8. Reporting template

For every metric, include:

- Metric and exact formula/version
- Evaluation condition: representative, boundary, or failure
- Numerator, denominator, and sample size
- Measured value or **Not yet measured**
- 95% uncertainty interval and method (if applicable)
- Reference value and comparison rule (if applicable)
- Fixture/oracle version, tool/rule versions, config hash, hardware/resource envelope, and run date
- Known exclusions, unsupported cases, and limitations

Never fill a placeholder with an estimate. Synthetic prototype observations may be reported as a clearly labeled pilot, but must not be presented as PRD acceptance results unless the required oracle, conditions, and protocol were followed.

## 9. PRD traceability and unresolved definitions

- FR-036: TP/FP/FN, precision, recall, F1, historical recall, validation accuracy, verified invalidation rate, Unknown rate, end-to-end latency, by condition.
- FR-037: fixture manager and acceptance harness; AC-1…AC-4; KPIs; NT-1…NT-5.
- FR-038 / AC-4: frozen versions, workload, machine/resource limits, config hash, and seed.
- KPI-1/KPI-3: rubric criteria and two independent raters must be defined before scoring.
- OQ-5: KPI-5 attack-path definition is unresolved; proposed formula above is not an approved requirement.
- OQ-6: rubric and raters are unresolved.
- OQ-7: authorized fixture corpus is unresolved; use synthetic fixtures unless dataset authorization is confirmed.
