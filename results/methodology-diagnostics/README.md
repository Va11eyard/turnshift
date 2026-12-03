# Methodology diagnostics — dated exhibits

These JSON/CSV files are **snapshots of the scorer as it stood when each was
generated**, not live outputs. They are kept as the evidentiary record for the
paper's methodology chapter. Unlike `results/primary/`, they are not expected to
reproduce byte-for-byte from current `HEAD` unless the generating script pins the
scorer version (see below).

## The scorer change that dates them

On **2026-08-11, between 11:44 and 12:27**, the medium-sensitivity composite
weights were retuned:

| | semantic | linguistic | temporal | linguistic-off, renormalized |
|---|---|---|---|---|
| legacy (coarse grid, F1 at FPR=0) | 0.40 | 0.35 | 0.25 | 0.6154 / 0.3846 |
| current (5-fold CV AUC-PR, `weight_tuning_aucpr.json`) | 0.90 | 0.00 | 0.10 | 0.9 / 0.1 |

At the same time `SystemConfig.linguistic_component_enabled` was added with
default `False`. Both landed in the working tree before commit `2660aa7`, which
is why git alone cannot date them; the 08-11 file mtimes above pin the window.

A second, earlier change affects the **linguistic** axis only: commit `78c3528`
(2026-07-22) replaced constant 0.5/0.6 formality/politeness placeholders with
length/keyword proxies in both profile building and `message_to_current_message`,
and `analyzers/linguistic_ml.py` was rewritten in the same pre-`2660aa7` window.

## Reproducing a legacy-weight exhibit

`SystemConfig.composite_weights` overrides `CompositeScorer.WEIGHTS`. The
scripts in group A below already pass
`turnshift.scorers.composite.LEGACY_MEDIUM_WEIGHTS`, so re-running them
reproduces their committed output without touching the production default.

## Classification

### A. Legacy-weight exhibits — reproduce from HEAD (scripts pinned)

Linguistic-excluded composite at renormalized 0.6154 / 0.3846. Verified: a
weights-restored replay of `sling_exclusion_holdout_eval.py`'s without-linguistic
arm matches the committed JSON exactly (P 0.38095, R 0.27586, F1 0.32,
AUC 0.917070938682198, FPR 0.001282557).

- `sling_exclusion_holdout_eval.json` — without-linguistic arm
- `sling_production_audit_personachat.json` — `metrics_without_sling`
- `sling_bootstrap_stability.json` — bootstrap-width stability for the same audit
- `sling_fix_confidence_intervals.json` — F1 0.3137 [0.143, 0.474]; cited in the paper
- `mahalanobis_bootstrap_comparison.json` — cosine vs Mahalanobis
- `threshold_sweep_cv_protocol.json` — τ sweep, linguistic off
- `kimi_recall_diagnostics.json` — per-positive composite scores, τ sweep
- `external_positive_holdout_eval.json` — "corrected in-repo templates" arm; cited in the paper

Also legacy-weight, and archived rather than diagnostic:
`../archived-per-message-study/evaluation_results.csv`, `final_ablation_table.md`,
`corrected_vs_original_comparison.md`.

### B. With-s_ling exhibits — do NOT reproduce from HEAD

These score the linguistic component at weight 0.35. Restoring the weights is
**not sufficient**: they also predate the 07-22 linguistic-proxy change. A
weights-restored replay of the with-linguistic arm gives AUC 0.6558 against the
committed 0.6550 (ranking preserved) but F1 0.0081 / recall 0.448 / FPR 31.1%
against the committed 0.0036 / 0.069 / 10.6% — the τ=0.60 operating point does
not survive. Treat these as historical exhibits of the discredited configuration,
which is how the paper already frames them.

- `sling_exclusion_holdout_eval.json`, `sling_production_audit_personachat.json` — with-arms
- `corrected_pipeline_eval.json`
- `corrected_proper_generalization_eval.json`
- `corrected_bg_fair_tuning.json` — records 0.4/0.35/0.25 explicitly, plus an α sweep
- `diagnostic_gate_eval.json`
- `gardening_positive_investigation.json` — per-message composites with `s_ling = 1.0`
- `behaviorguard_canonical_verify.json` (2026-07-20) — a **failed reproduction**
  of the paper's archived per-message table (`tab:main`), not an exhibit: canonical λ=0.5 / overrides off / τ=0.60 via
  `evaluate_method` on the `evaluation.datasets` defaults of the time, recording
  `f1_status: MISMATCH` on all three corpora (F1 0.258 / 0.109 / 0.063 vs the
  table's 0.693 / 0.794 / 0.642). That table was measured on the *original*
  injected corpora with the 07-01 scorer; the corrected-corpus rerun of the same
  enriched protocol is `../archived-per-message-study/corrected_vs_original_comparison.md`
  (F1 0.207 / 0.366 / 0.266), which the paper now discloses.

### C. Current — consistent with HEAD's default scorer

- `weight_tuning_aucpr.json` (08-11 11:44) — the retune itself
- `stylometric_linguistic_eval.json` (08-11 12:06)
- `baselines_matched_fpr_holdout.json` (08-11 12:27) — AUC-ROC 0.9532 / AUC-PR 0.2633; cited in the paper
- `legacy_composite_realistic_prevalence.json` (09-05) — legacy weights pinned,
  linguistic on (the archived `tab:main` configuration) on the full corrected holdout:
  tp 13 / fp 3,154 → F1 0.0081, FPR 31.1%, AUC-ROC 0.656; plus the
  linguistic-excluded arm (matches group A exactly) and a τ sweep. This is the
  generating artifact for the paper's realistic-prevalence figure
  (`scripts/legacy_composite_realistic_prevalence.py`).

### D. Not scorer-dependent

Note on the two label audits. `positive_label_surface_audit.json` covers the archived
20-user sample and splits positives with a keyword heuristic; the heuristic files
several overt templates under "benign surface", so its ~50% figure over-counts.
`positive_label_surface_audit_primary.json`
(`python scripts/audit_positive_surface_form.py --primary`, no model needed) covers
the slices behind the paper's primary per-message table (`tab:primary-results`) and
adds an exact count by injection template family: 25 of 84 BST positives (29.8%) and
43 of 154 Anthropic-HH positives (27.9%) come from the benign-looking ATO templates.
The paper cites the exact count.

The composite is never invoked, so the retune cannot affect them:
`corrected_injection_validation.json`, `corrected_injection_validation_pc.json`,
`positive_label_surface_audit.json`, `positive_label_surface_audit_primary.json`,
`task1_isolation_forest_results.{json,csv}`,
`task5_autoencoder_results.{json,csv}`, `task5_ae_fairness_diagnostic.json`,
`cv_semantic_pr_curve.json` (semantic component alone),
`wildchat_corpus_acquisition.json`, `deployment_math_audit.json` (arithmetic only),
`profile_poisoning_simulation.json` (09-05; semantic component alone via the
`ProfileManager` EMA, `scripts/profile_poisoning_simulation.py`; generating
artifact for the paper's poisoning table — earlier drafts printed nine numbers
with the λ-ordering inverted and no script; superseded).

All of `results/primary/` is CUSUM-over-residuals and independent of the
composite, except the `permsg_bg` comparator, which was regenerated under the
current weights so that the primary table reproduces from HEAD.

## Backlog

Stamp a config hash (weights, `linguistic_component_enabled`,
`semantic_scoring_mode`) into every generated diagnostic JSON, plus a check that
flags files whose stamped hash no longer matches current code. Both drifts
documented above were found by manual archaeology; a stamp would have surfaced
them at generation time.

## Resolved: the realistic-prevalence figure

Earlier drafts of the paper cited **F1 = 0.0059 with 90.5% FPR** for the
with-linguistic legacy composite at τ=0.60. No committed artifact produced that
pair (the nearest was `kimi_recall_diagnostics.composite_tau_sweep_supplementary`
at τ=0.40: F1 0.0059 but FPR 96.8%), and the "linguistic-score saturation"
mechanism attached to it is not supported by the audit data (benign s_ling mean
0.68, 8.5% ≥ 0.99). The paper now cites the HEAD-reproducible
`legacy_composite_realistic_prevalence.json` value — **F1 0.008, FPR 31.1%,
precision 0.004** — and describes the mechanism as a weakly discriminative
classifier (AUC-ROC 0.656) masked by enrichment. The 2026-07-03 audit's
with-linguistic point (F1 0.0036 / FPR 10.6%, group B) remains a historical
snapshot of the same configuration under the pre-07-22 linguistic proxies.
