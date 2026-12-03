# evaluation_results.csv — superseded-data notice

These results are retained as a diagnosed evaluation-methodology artifact per
the paper section on the base-rate fallacy. They are not primary performance
claims. See `results/primary/` for the supported sequential detection findings.

Retained for reproducibility of the original per-message protocol (paper `tab:main`). These numbers do
NOT reflect realistic-prevalence performance — see
`results/methodology-diagnostics/sling_fix_confidence_intervals.json`,
`results/methodology-diagnostics/threshold_sweep_cv_protocol.json`, and
`results/primary/sequential_ato_study*.json` for the corrected methodology and results.

Background: that protocol evaluates on a 20-user sample with ~48%
positive prevalence, and these rows were measured on the *original* (confounded)
`*_processed.json` corpora; the same protocol on the corrected corpora is in
`corrected_vs_original_comparison.md` (F1 0.207 / 0.366 / 0.266). At the realistic prevalence of the full corrected holdout
(10,165 messages, 29 positives, 0.29%), the same fixed-threshold configuration
collapses (F1 = 0.008, FPR 31.1%;
`results/methodology-diagnostics/legacy_composite_realistic_prevalence.json`).
Fixed-threshold F1/precision measured on
positive-enriched samples do not generalize to realistic base rates.

The anomaly-first user sampling that produced this artifact has since been
removed from `evaluation.py` (`--max-users` now draws a seeded uniform random
sample); `evaluate.py --max-users 20` no longer regenerates these numbers.
This file is retained unchanged as the historical record.

`table_v_canonical_verify_2026-07-01.log` is the console log of the run that
produced the TurnShift rows of the paper's archived per-message table (`tab:main`): it records the FP/TN counts behind
the FPR column (23/5, 27/28, 55/9) and the cold-start count (13/20 PersonaChat
test users with fewer than 10 prior messages) cited in the paper. The FPR values
also follow arithmetically from `evaluation_results.csv` (precision, recall, n).
