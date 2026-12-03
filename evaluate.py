#!/usr/bin/env python3
"""
TurnShift evaluation CLI.

Usage:
  python evaluate.py                    # Full evaluation (overrides on)
  python evaluate.py --overrides off   # Override ablation: run both on/off, produce comparison table
  python evaluate.py --datasets personachat  # Single dataset
  python evaluate.py --datasets all    # All datasets (default)
  python evaluate.py --threshold-sweep --overrides both --datasets all
      # Calibrated threshold sweep → results/override_ablation_sweep.csv
  python evaluate.py --upgrade-eval
      # Adaptive τ_t / k_t + stylo fusion → results/adaptive_stylo_upgrade.csv
      # Overrides forced OFF. Primary slice: anthropic_hh + blended_skill_talk.
"""

import argparse
import csv
import json
import math
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
from datetime import datetime

SEED = 42
np.random.seed(SEED)

SWEEP_CSV = Path("results") / "override_ablation_sweep.csv"
TAU_GRID = [round(0.10 + i * 0.05, 2) for i in range(18)]  # 0.10 .. 0.95 inclusive
FPR_TARGETS = (0.01, 0.05, 0.10)

UPGRADE_CSV = Path("results") / "adaptive_stylo_upgrade.csv"
UPGRADE_SLICE_JSON = Path("results") / "adaptive_stylo_upgrade_slice.json"
# Slice B primary (Valleyard APPROVED). PersonaChat demoted (n_pos=6 << 100).
UPGRADE_PRIMARY_DATASETS = ["anthropic_hh", "blended_skill_talk"]
UPGRADE_OPTIONAL_DATASETS = ["personachat"]  # footnote only unless clean reinjection


def _recall_at_fpr(y_true, y_scores, target_fpr: float) -> float:
    """Max TPR among ROC points with FPR <= target_fpr; 0.0 if none."""
    from sklearn.metrics import roc_curve

    y_true = np.asarray(y_true, dtype=int)
    y_scores = np.asarray(y_scores, dtype=float)
    if len(np.unique(y_true)) < 2:
        return 0.0
    fpr, tpr, _thresholds = roc_curve(y_true, y_scores)
    mask = fpr <= target_fpr
    if not np.any(mask):
        return 0.0
    return float(np.max(tpr[mask]))


def _safe_auroc(y_true, y_scores) -> float:
    from sklearn.metrics import roc_auc_score

    y_true = np.asarray(y_true, dtype=int)
    y_scores = np.asarray(y_scores, dtype=float)
    if len(np.unique(y_true)) < 2:
        print("    [NOTE] single-class labels for AUROC → returning nan")
        return float("nan")
    return float(roc_auc_score(y_true, y_scores))


def _safe_pr_auc(y_true, y_scores) -> float:
    from sklearn.metrics import average_precision_score

    y_true = np.asarray(y_true, dtype=int)
    y_scores = np.asarray(y_scores, dtype=float)
    if len(y_true) == 0 or not np.any(y_true == 1):
        print("    [NOTE] no positive labels for PR-AUC → returning nan")
        return float("nan")
    return float(average_precision_score(y_true, y_scores))


def run_threshold_sweep(args, dataset_names):
    """Calibrated threshold sweep; writes results/override_ablation_sweep.csv only."""
    import evaluation
    from evaluation import (
        CANONICAL_LAMBDA,
        _build_profile_with_pm,
        compute_metrics,
        datasets,
        evaluate_method,
    )

    if args.overrides == "on":
        override_modes = [("on", True)]
    elif args.overrides == "off":
        override_modes = [("off", False)]
    else:  # both
        override_modes = [("on", True), ("off", False)]

    print("=" * 80)
    print("TURNSHIFT CALIBRATED THRESHOLD SWEEP")
    print("=" * 80)
    print(f"Start: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Overrides modes: {[m for m, _ in override_modes]}")
    print(f"Datasets: {dataset_names}")
    print(f"max_users: {args.max_users if args.max_users is not None else 'all (full holdout)'}")
    print(f"Seed: {SEED}")
    print(f"ProfileManager λ=CANONICAL_LAMBDA={CANONICAL_LAMBDA}")
    print(f"τ grid: {TAU_GRID[0]}..{TAU_GRID[-1]} step 0.05 ({len(TAU_GRID)} values)")
    print(f"Decision rule: predicted = (score >= τ)")
    print(f"CSV: {SWEEP_CSV}")
    sys.stdout.flush()

    pm_builder = _build_profile_with_pm(evaluation.CANONICAL_LAMBDA)
    run_datasets = {k: v for k, v in datasets.items() if k in dataset_names}

    fieldnames = [
        "dataset",
        "overrides",
        "tau",
        "auroc",
        "pr_auc",
        "recall_at_fpr_1pct",
        "recall_at_fpr_5pct",
        "recall_at_fpr_10pct",
        "precision",
        "recall",
        "f1",
        "fpr",
        "tp",
        "fp",
        "tn",
        "fn",
        "n_users",
        "n_scores",
    ]

    SWEEP_CSV.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    for ds_name in dataset_names:
        if ds_name not in run_datasets:
            print(f"  [SKIP] dataset not loaded: {ds_name}")
            continue
        for overrides_label, overrides_enabled in override_modes:
            print(
                f"\n[SWEEP] dataset={ds_name} overrides={overrides_label} "
                f"(evaluate_method once, then τ grid)..."
            )
            sys.stdout.flush()
            _metrics, predictions = evaluate_method(
                "behaviorguard",
                ds_name,
                datasets[ds_name],
                max_users=args.max_users,
                overrides_enabled=overrides_enabled,
                profile_builder=pm_builder,
            )
            y_true = [bool(p["true_label"]) for p in predictions]
            y_scores = [float(p["predicted_score"]) for p in predictions]
            n_scores = len(y_scores)
            n_users = len({p.get("user_id") for p in predictions})
            # Prefer metrics from evaluate_method when available
            n_users = int(_metrics.get("n_test_users", n_users))

            auroc = _safe_auroc(y_true, y_scores)
            pr_auc = _safe_pr_auc(y_true, y_scores)
            rec1 = _recall_at_fpr(y_true, y_scores, 0.01)
            rec5 = _recall_at_fpr(y_true, y_scores, 0.05)
            rec10 = _recall_at_fpr(y_true, y_scores, 0.10)

            print(
                f"    n_users={n_users} n_scores={n_scores} "
                f"AUROC={auroc} PR-AUC={pr_auc} "
                f"R@FPR1/5/10%={rec1:.4f}/{rec5:.4f}/{rec10:.4f}"
            )
            sys.stdout.flush()

            for tau in TAU_GRID:
                y_pred = [s >= tau for s in y_scores]
                # Manual counts so single-class holdouts still get real TP/FP/TN/FN
                tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt and yp)
                fp = sum(1 for yt, yp in zip(y_true, y_pred) if (not yt) and yp)
                tn = sum(1 for yt, yp in zip(y_true, y_pred) if (not yt) and (not yp))
                fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt and (not yp))
                precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
                recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
                f1 = (
                    2 * precision * recall / (precision + recall)
                    if (precision + recall) > 0
                    else 0.0
                )
                fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
                # Cross-check via compute_metrics when both classes present
                if len(set(y_true)) >= 2:
                    m = compute_metrics(y_true, y_pred, y_scores)
                    precision, recall, f1, fpr = m["precision"], m["recall"], m["f1"], m["fpr"]
                    tp, fp, tn, fn = (
                        m["true_positives"],
                        m["false_positives"],
                        m["true_negatives"],
                        m["false_negatives"],
                    )
                rows.append(
                    {
                        "dataset": ds_name,
                        "overrides": overrides_label,
                        "tau": f"{tau:.2f}",
                        "auroc": auroc,
                        "pr_auc": pr_auc,
                        "recall_at_fpr_1pct": rec1,
                        "recall_at_fpr_5pct": rec5,
                        "recall_at_fpr_10pct": rec10,
                        "precision": precision,
                        "recall": recall,
                        "f1": f1,
                        "fpr": fpr,
                        "tp": tp,
                        "fp": fp,
                        "tn": tn,
                        "fn": fn,
                        "n_users": n_users,
                        "n_scores": n_scores,
                    }
                )

    with open(SWEEP_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print("\n" + "=" * 80)
    print(f"[OK] Wrote {len(rows)} rows → {SWEEP_CSV.resolve()}")
    print(f"Expected for overrides=both × 3 datasets × 18 τ: 108")
    print(f"End: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    return len(rows)


def run_upgrade_eval(args, dataset_names):
    """Adaptive + stylo upgrade harness; writes ONLY results/adaptive_stylo_upgrade.csv.

    Compares fixed-τ overrides-off vs adaptive_tau_t (and adaptive_k_t) in one run.
    Forces overrides_enabled=False on every path.
    """
    import evaluation
    from evaluation import (
        CANONICAL_LAMBDA,
        _build_profile_with_pm,
        compute_metrics,
        datasets,
        evaluate_method,
    )

    print("=" * 80)
    print("TURNSHIFT ADAPTIVE + STYLO UPGRADE EVAL")
    print("=" * 80)
    print(f"Start: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("Overrides: FORCED OFF on all upgrade paths")
    print(f"Datasets requested: {dataset_names}")
    print(f"Primary slice B: {UPGRADE_PRIMARY_DATASETS}")
    print(f"adaptive modes: fixed_tau_overrides_off, adaptive_tau_t, adaptive_k_t")
    print(f"stylo_alpha={args.stylo_alpha}  cusum_z={args.cusum_z}  adaptive_W={args.adaptive_W}")
    print(f"ProfileManager λ=CANONICAL_LAMBDA={CANONICAL_LAMBDA}")
    print(f"CSV: {UPGRADE_CSV}")
    sys.stdout.flush()

    pm_builder = _build_profile_with_pm(evaluation.CANONICAL_LAMBDA)
    run_datasets = {k: v for k, v in datasets.items() if k in dataset_names}

    fieldnames = [
        "dataset",
        "mode",
        "auroc",
        "pr_auc",
        "recall_at_fpr_1",
        "recall_at_fpr_5",
        "recall_at_fpr_10",
        "precision",
        "recall",
        "f1",
        "fpr",
        "n_pos",
        "n_scores",
        "notes",
    ]

    # mode -> evaluate_method kwargs
    mode_specs = [
        (
            "fixed_tau_overrides_off",
            dict(adaptive_threshold="off", stylo_alpha=0.0),
            "bit-identical fixed τ=0.60; overrides off; no stylo fusion",
        ),
        (
            "adaptive_tau_t",
            dict(adaptive_threshold="tau_t", stylo_alpha=args.stylo_alpha),
            "Hawkins-like τ_t=μ0+z*σ0/√t; stylo late fusion α; overrides off",
        ),
        (
            "adaptive_k_t",
            dict(adaptive_threshold="k_t", stylo_alpha=args.stylo_alpha),
            "Sparks-inspired k_t variance-normalized slack + stylo α; overrides off",
        ),
    ]
    # Allow CLI to restrict adaptive mode (still always includes fixed baseline)
    if getattr(args, "adaptive_threshold", "tau_t") == "tau_t":
        # default: run all three for Ren Zu deltas; if user passed explicit off only, still compare
        pass

    UPGRADE_CSV.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    n_pos_by_ds = {}

    for ds_name in dataset_names:
        if ds_name not in run_datasets:
            print(f"  [SKIP] dataset not loaded: {ds_name}")
            continue
        for mode_name, kw, note in mode_specs:
            print(f"\n[UPGRADE] dataset={ds_name} mode={mode_name} ...")
            sys.stdout.flush()
            try:
                _metrics, predictions = evaluate_method(
                    "behaviorguard",
                    ds_name,
                    datasets[ds_name],
                    max_users=args.max_users,
                    overrides_enabled=False,
                    profile_builder=pm_builder,
                    cusum_z=args.cusum_z,
                    adaptive_W=args.adaptive_W,
                    **kw,
                )
            except TypeError as exc:
                # Older evaluation.py without kwargs: fail clearly
                print(
                    f"  [ERROR] evaluate_method missing upgrade kwargs ({exc}). "
                    "Apply patches/evaluation_evaluate_method_ADD.md first."
                )
                raise

            y_true = [bool(p["true_label"]) for p in predictions]
            y_scores = [float(p["predicted_score"]) for p in predictions]
            y_pred = [bool(p["predicted_label"]) for p in predictions]
            n_scores = len(y_scores)
            n_pos = int(sum(1 for yt in y_true if yt))
            n_pos_by_ds[ds_name] = n_pos

            auroc = _safe_auroc(y_true, y_scores)
            pr_auc = _safe_pr_auc(y_true, y_scores)
            rec1 = _recall_at_fpr(y_true, y_scores, 0.01)
            rec5 = _recall_at_fpr(y_true, y_scores, 0.05)
            rec10 = _recall_at_fpr(y_true, y_scores, 0.10)

            if len(set(y_true)) >= 2:
                m = compute_metrics(y_true, y_pred, y_scores)
                precision, recall, f1, fpr = m["precision"], m["recall"], m["f1"], m["fpr"]
            else:
                tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt and yp)
                fp = sum(1 for yt, yp in zip(y_true, y_pred) if (not yt) and yp)
                tn = sum(1 for yt, yp in zip(y_true, y_pred) if (not yt) and (not yp))
                fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt and (not yp))
                precision = tp / (tp + fp) if (tp + fp) else 0.0
                recall = tp / (tp + fn) if (tp + fn) else 0.0
                f1 = (
                    2 * precision * recall / (precision + recall)
                    if (precision + recall)
                    else 0.0
                )
                fpr = fp / (fp + tn) if (fp + tn) else 0.0

            ds_note = note
            if ds_name == "personachat":
                ds_note += (
                    f" | PersonaChat DEMOTED: n_pos={n_pos} << 100; "
                    "no clean mid-conversation reinjection this sprint"
                )
            elif ds_name not in UPGRADE_PRIMARY_DATASETS:
                ds_note += " | non-primary dataset"

            rows.append(
                {
                    "dataset": ds_name,
                    "mode": mode_name,
                    "auroc": auroc,
                    "pr_auc": pr_auc,
                    "recall_at_fpr_1": rec1,
                    "recall_at_fpr_5": rec5,
                    "recall_at_fpr_10": rec10,
                    "precision": precision,
                    "recall": recall,
                    "f1": f1,
                    "fpr": fpr,
                    "n_pos": n_pos,
                    "n_scores": n_scores,
                    "notes": ds_note,
                }
            )
            print(
                f"    n_pos={n_pos} n_scores={n_scores} "
                f"AUROC={auroc} PR-AUC={pr_auc} "
                f"P/R/F1/FPR={precision:.4f}/{recall:.4f}/{f1:.4f}/{fpr:.4f}"
            )
            sys.stdout.flush()

    with open(UPGRADE_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    # Slice doc for Ren Zu
    slice_doc = {
        "slice": "B",
        "primary_datasets": UPGRADE_PRIMARY_DATASETS,
        "personachat_status": "demoted",
        "personachat_reason": (
            "n_pos=6 on archived 80/20 test-tail protocol << 100; "
            "clean mid-conversation reinjection with seed+manifest "
            "(no train/calib/test user leakage) not available this sprint"
        ),
        "n_pos": n_pos_by_ds,
        "overrides": "forced_off",
        "stylo_alpha_default": args.stylo_alpha,
        "adaptive_forms": {
            "tau_t": "mu0 + z * sigma0 / sqrt(max(t,1))  # Hawkins-like cold-start",
            "k_t": "k_base * clip(sigma_hat/sigma_ref, 0.25, 2.0)  # Sparks-inspired",
        },
        "out_of_scope_this_sprint": ["ICAD", "ACI", "full StyleDistance/BERT/n-gram stack"],
        "csv": str(UPGRADE_CSV),
    }
    with open(UPGRADE_SLICE_JSON, "w", encoding="utf-8") as f:
        json.dump(slice_doc, f, indent=2)

    print("\n" + "=" * 80)
    print(f"[OK] Wrote {len(rows)} rows → {UPGRADE_CSV.resolve()}")
    print(f"[OK] Slice doc → {UPGRADE_SLICE_JSON.resolve()}")
    print(f"End: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    return len(rows)



def main():
    parser = argparse.ArgumentParser(
        description=(
            "TurnShift per-message evaluation pipeline (archived protocol). Loads "
            "datasets/*_processed_corrected.json and scores the 80/20 tail of the 750-user "
            "test split (PersonaChat: 1,521 messages, 6 positives). The paper's realistic-"
            "prevalence figures (10,165 messages / 29 positives / 0.29%%) use all users' tails; "
            "reproduce them with scripts/sling_exclusion_holdout_eval.py. Primary results are "
            "the sequential study (scripts/sequential_ato_study.py)."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--overrides",
        choices=["on", "off", "both"],
        default=None,
        help=(
            "Override mode: 'on'=enabled only; 'off'=disabled only in threshold-sweep, "
            "or paired ablation in normal mode; 'both'=on and off. "
            "Default: 'both' with --threshold-sweep, else 'on'."
        ),
    )
    parser.add_argument(
        "--datasets",
        default="all",
        help="Comma-separated dataset names or 'all' for personachat,blended_skill_talk,anthropic_hh",
    )
    parser.add_argument(
        "--bootstrap",
        type=int,
        default=0,
        help="Number of bootstrap iterations for 95%% CI (0=disabled)",
    )
    parser.add_argument(
        "--max-users",
        type=int,
        default=None,
        help=(
            "Cap sampled test users via a seeded uniform random subsample at natural "
            "prevalence. Default None = full holdout / all test users."
        ),
    )
    parser.add_argument(
        "--output",
        default="full_evaluation_results.json",
        help="Output JSON file path",
    )
    parser.add_argument(
        "--threshold-sweep",
        action="store_true",
        help=(
            "Calibrated threshold sweep (skip heavy run_evaluation). Writes only "
            "results/override_ablation_sweep.csv. Uses EMA ProfileManager at "
            "CANONICAL_LAMBDA; decision rule scores>=τ for τ in 0.10..0.95 step 0.05."
        ),
    )
    parser.add_argument(
        "--upgrade-eval",
        action="store_true",
        help=(
            "Adaptive threshold + stylometric fusion upgrade eval (overrides forced off). "
            "Writes only results/adaptive_stylo_upgrade.csv; primary slice B = HH+BST."
        ),
    )
    parser.add_argument(
        "--adaptive-threshold",
        choices=["off", "tau_t", "k_t"],
        default="tau_t",
        help="Adaptive barrier mode for upgrade-eval (default tau_t). off keeps fixed tau=0.60.",
    )
    parser.add_argument(
        "--cusum-z",
        type=float,
        default=2.0,
        help="z multiplier for tau_t = mu0 + z*(sigma0/sqrt(t)).",
    )
    parser.add_argument(
        "--stylo-alpha",
        type=float,
        default=0.25,
        help="Late-fusion weight alpha for stylometric distance vs embedding residual.",
    )
    parser.add_argument(
        "--adaptive-W",
        type=int,
        default=5,
        help="Conversation-local cold-start calibration window (turns) for mu0/sigma0.",
    )
    args = parser.parse_args()

    dataset_names = (
        ["personachat", "blended_skill_talk", "anthropic_hh"]
        if args.datasets == "all"
        else [d.strip() for d in args.datasets.split(",")]
    )

    # Upgrade-eval: primary slice B unless user overrode --datasets.
    if args.upgrade_eval:
        if args.datasets == "all":
            # Primary HH+BST; PersonaChat optional footnote (include for n_pos doc).
            dataset_names = list(UPGRADE_PRIMARY_DATASETS) + list(UPGRADE_OPTIONAL_DATASETS)
        return_code_rows = run_upgrade_eval(args, dataset_names)
        if return_code_rows == 0:
            sys.exit(1)
        return

    # Threshold-sweep mode: interpret --overrides literally; default both.
    if args.threshold_sweep:
        if args.overrides is None:
            args.overrides = "both"
        return_code_rows = run_threshold_sweep(args, dataset_names)
        # Non-zero exit only on hard failure; row count is informational.
        if return_code_rows == 0:
            sys.exit(1)
        return

    # Normal mode defaults / both→off remap (existing harness behavior).
    if args.overrides is None:
        args.overrides = "on"
    if args.overrides == "both":
        args.overrides = "off"  # both = run ablation

    print("=" * 80)
    print("TURNSHIFT EVALUATION")
    print("=" * 80)
    print(f"Start: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Overrides: {args.overrides}, Datasets: {dataset_names}")
    print(f"max_users: {args.max_users if args.max_users is not None else 'all (full holdout)'}")
    print(f"Seed: {SEED}")

    # Import evaluation components
    from evaluation import (
        compute_bootstrap_ci,
        datasets,
        evaluate_method,
        run_evaluation,
        results,
        convert_to_json_serializable,
    )

    # Run full evaluation pipeline
    dataset_filter = set(dataset_names) if dataset_names != ["all"] else None
    run_evaluation(dataset_filter=dataset_filter)

    run_datasets = {k: v for k, v in datasets.items() if k in dataset_names}

    # Override ablation: run TurnShift with overrides ON and OFF, produce comparison
    if args.overrides == "off":
        print("\n[OVERRIDE ABLATION] Running TurnShift with overrides ON and OFF...")
        results["override_ablation"] = {"overrides_on": {}, "overrides_off": {}}

        for ds_name in run_datasets:
            m_on, _ = evaluate_method(
                "behaviorguard",
                ds_name,
                datasets[ds_name],
                max_users=args.max_users,
                overrides_enabled=True,
            )
            m_off, _ = evaluate_method(
                "behaviorguard",
                ds_name,
                datasets[ds_name],
                max_users=args.max_users,
                overrides_enabled=False,
            )
            results["override_ablation"]["overrides_on"][ds_name] = m_on
            results["override_ablation"]["overrides_off"][ds_name] = m_off

        # Print override ablation table
        print("\n" + "=" * 80)
        print("OVERRIDE ABLATION TABLE (overrides=on vs overrides=off)")
        print("=" * 80)
        for ds_name in run_datasets:
            on = results["override_ablation"]["overrides_on"][ds_name]
            off = results["override_ablation"]["overrides_off"][ds_name]
            print(f"\n{ds_name}:")
            print(
                f"  {'Metric':<12} {'Overrides ON':<14} {'Overrides OFF':<14}"
            )
            print(
                f"  {'Precision':<12} {on['precision']:<14.4f} {off['precision']:<14.4f}"
            )
            print(
                f"  {'Recall':<12} {on['recall']:<14.4f} {off['recall']:<14.4f}"
            )
            print(f"  {'F1':<12} {on['f1']:<14.4f} {off['f1']:<14.4f}")
            print(f"  {'FPR':<12} {on['fpr']:<14.4f} {off['fpr']:<14.4f}")
            print(f"  {'AUC':<12} {on['roc_auc']:<14.4f} {off['roc_auc']:<14.4f}")

    # Bootstrap confidence intervals (when requested)
    if args.bootstrap > 0:
        print("\n[BOOTSTRAP] Computing 95% CI (stratified by user)...")
        for method in ["behaviorguard"]:
            for ds_name in run_datasets:
                data = results.get("methods", {}).get(method, {}).get(ds_name)
                if not data or "predictions" not in data:
                    continue
                preds = data["predictions"]
                if not preds or "user_id" not in preds[0]:
                    continue
                cis = compute_bootstrap_ci(preds, n_bootstrap=args.bootstrap, seed=SEED)
                m = data["metrics"]
                print(f"\n  {method} on {ds_name}:")
                print(f"    Precision = {m['precision']:.3f} [{cis['precision'][0]:.3f}, {cis['precision'][1]:.3f}]")
                print(f"    Recall    = {m['recall']:.3f} [{cis['recall'][0]:.3f}, {cis['recall'][1]:.3f}]")
                print(f"    F1        = {m['f1']:.3f} [{cis['f1'][0]:.3f}, {cis['f1'][1]:.3f}]")
                print(f"    FPR       = {m['fpr']:.3f} [{cis['fpr'][0]:.3f}, {cis['fpr'][1]:.3f}]")
                results.setdefault("bootstrap_ci", {})[f"{method}_{ds_name}"] = {
                    k: list(v) for k, v in cis.items()
                }

    # Save results
    results["metadata"]["evaluate_cli"] = {
        "overrides": args.overrides,
        "datasets": list(run_datasets.keys()),
        "bootstrap": args.bootstrap,
        "max_users": args.max_users,
    }
    out = convert_to_json_serializable(results)
    with open(args.output, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\n[OK] Results saved to {args.output}")


if __name__ == "__main__":
    main()
