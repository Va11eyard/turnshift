# -*- coding: utf-8 -*-
"""Ren Zu redo: disentangle stylo α vs corrected Shewhart barrier. LOCAL ONLY."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np

SEED = 42
np.random.seed(SEED)

OUT_CSV = ROOT / "results" / "adaptive_stylo_upgrade.csv"
OUT_JSON = ROOT / "results" / "adaptive_stylo_upgrade_slice.json"
PRIMARY = ["anthropic_hh", "blended_skill_talk"]
BARRIER_FORMULA = "shewhart"  # τ = μ0 + z·σ0 (frozen after W); NO /√t


def _recall_at_fpr(y_true, y_scores, target_fpr: float) -> float:
    from sklearn.metrics import roc_curve

    y_true = np.asarray(y_true, dtype=int)
    y_scores = np.asarray(y_scores, dtype=float)
    if len(np.unique(y_true)) < 2:
        return 0.0
    fpr, tpr, _ = roc_curve(y_true, y_scores)
    mask = fpr <= target_fpr
    if not np.any(mask):
        return 0.0
    return float(np.max(tpr[mask]))


def _safe_auroc(y_true, y_scores) -> float:
    from sklearn.metrics import roc_auc_score

    y_true = np.asarray(y_true, dtype=int)
    y_scores = np.asarray(y_scores, dtype=float)
    if len(np.unique(y_true)) < 2:
        return float("nan")
    return float(roc_auc_score(y_true, y_scores))


def _safe_pr(y_true, y_scores) -> float:
    from sklearn.metrics import average_precision_score

    y_true = np.asarray(y_true, dtype=int)
    y_scores = np.asarray(y_scores, dtype=float)
    if not np.any(y_true == 1):
        return float("nan")
    return float(average_precision_score(y_true, y_scores))


def summarize(preds, compute_metrics):
    metric_preds = [p for p in preds if not p.get("in_warmup")]
    if not metric_preds:
        metric_preds = preds
    y_true = [p["true_label"] for p in metric_preds]
    y_pred = [p["predicted_label"] for p in metric_preds]
    y_scores = [p["predicted_score"] for p in metric_preds]
    m = compute_metrics(y_true, y_pred, y_scores)
    es = [float(p["predicted_score"]) for p in metric_preds]
    barriers = [float(p.get("barrier", 0.60) or 0.60) for p in metric_preds]
    kts = [float(p["k_t"]) for p in metric_preds if p.get("k_t") is not None]
    alarms = [1.0 if p["predicted_label"] else 0.0 for p in metric_preds]
    return {
        "auroc": _safe_auroc(y_true, y_scores),
        "pr_auc": _safe_pr(y_true, y_scores),
        "recall_at_fpr_1": _recall_at_fpr(y_true, y_scores, 0.01),
        "recall_at_fpr_5": _recall_at_fpr(y_true, y_scores, 0.05),
        "recall_at_fpr_10": _recall_at_fpr(y_true, y_scores, 0.10),
        "precision": m["precision"],
        "recall": m["recall"],
        "f1": m["f1"],
        "fpr": m["fpr"],
        "n_pos": int(sum(1 for y in y_true if y)),
        "n_scores": len(metric_preds),
        "mean_e": float(np.mean(es)) if es else float("nan"),
        "mean_barrier": float(np.mean(barriers)) if barriers else float("nan"),
        "mean_k_t": float(np.mean(kts)) if kts else float("nan"),
        "post_w_alarm_rate": float(np.mean(alarms)) if alarms else float("nan"),
    }


def regresses(row, base) -> bool:
    """True if row is worse than baseline A on AUROC or PR-AUC (primary gates)."""
    if not np.isfinite(row["auroc"]) or not np.isfinite(base["auroc"]):
        return True
    if row["auroc"] < base["auroc"] - 1e-6:
        return True
    if row["pr_auc"] < base["pr_auc"] - 1e-6:
        return True
    # also treat large FPR explosion as regression
    if row["fpr"] > base["fpr"] + 0.05:
        return True
    return False


def main():
    import evaluation
    from evaluation import (
        CANONICAL_LAMBDA,
        _build_profile_with_pm,
        compute_metrics,
        datasets,
        evaluate_method,
    )

    print("=" * 80)
    print("REDO: disentangle α vs corrected Shewhart barrier")
    print(f"formula: τ = μ0 + z·σ0  (FREEZE after W; NO /√t)  [{BARRIER_FORMULA}]")
    print("overrides: FORCED OFF | primary: HH+BST | PersonaChat excluded")
    print("=" * 80)

    pm = _build_profile_with_pm(CANONICAL_LAMBDA)
    # Modes: A fixed α=0; B fixed α=0.25; C barrier α=0
    # For C use adaptive_threshold='tau_t' which now means frozen Shewhart.
    mode_specs = [
        ("fixed_a0", dict(adaptive_threshold="off", stylo_alpha=0.0), "A baseline fixed τ=0.60 α=0"),
        ("fixed_a025", dict(adaptive_threshold="off", stylo_alpha=0.25), "B isolate stylo α=0.25 fixed τ"),
        ("barrier_a0", dict(adaptive_threshold="tau_t", stylo_alpha=0.0), "C corrected Shewhart barrier α=0"),
    ]

    rows = []
    by_key = {}
    for ds in PRIMARY:
        if ds not in datasets:
            print(f"[SKIP] {ds}")
            continue
        for mode_name, kw, note in mode_specs:
            print(f"\n[{mode_name}] {ds} ...", flush=True)
            # Force stylo path even for α=0+barrier so warmup/barrier diagnostics attach.
            # For fixed_a0 use classic path (use_upgrade false) — bit-identical.
            _m, preds = evaluate_method(
                "behaviorguard",
                ds,
                datasets[ds],
                overrides_enabled=False,
                profile_builder=pm,
                **kw,
            )
            # For barrier_a0 with α=0, use_upgrade is True because adaptive!=off —
            # good. For fixed_a0, predictions lack barrier fields; synthesize.
            if mode_name == "fixed_a0":
                for p in preds:
                    p.setdefault("in_warmup", False)
                    p.setdefault("barrier", 0.60)
                    p.setdefault("k_t", None)
            summary = summarize(preds, compute_metrics)
            summary.update(
                {
                    "dataset": ds,
                    "mode": mode_name,
                    "notes": note + f" | formula={BARRIER_FORMULA} τ=μ0+z·σ0 freeze(W)",
                }
            )
            rows.append(summary)
            by_key[(ds, mode_name)] = summary
            print(
                f"  AUROC={summary['auroc']:.4f} PR={summary['pr_auc']:.4f} "
                f"F1={summary['f1']:.4f} FPR={summary['fpr']:.4f} "
                f"mean_e={summary['mean_e']:.4f} mean_bar={summary['mean_barrier']:.4f} "
                f"alarm_rate={summary['post_w_alarm_rate']:.4f}",
                flush=True,
            )

    # Decide D per dataset only if B and C individually non-regress vs A
    run_d = True
    for ds in PRIMARY:
        if ds not in datasets:
            continue
        a = by_key[(ds, "fixed_a0")]
        b = by_key[(ds, "fixed_a025")]
        c = by_key[(ds, "barrier_a0")]
        b_bad = regresses(b, a)
        c_bad = regresses(c, a)
        print(f"\n[{ds}] B regresses vs A? {b_bad} | C regresses vs A? {c_bad}")
        if b_bad or c_bad:
            run_d = False

    if run_d:
        print("\n[D] B and C non-regress on all primary datasets — running barrier_a025")
        for ds in PRIMARY:
            if ds not in datasets:
                continue
            print(f"\n[barrier_a025] {ds} ...", flush=True)
            _m, preds = evaluate_method(
                "behaviorguard",
                ds,
                datasets[ds],
                overrides_enabled=False,
                profile_builder=pm,
                adaptive_threshold="tau_t",
                stylo_alpha=0.25,
            )
            summary = summarize(preds, compute_metrics)
            summary.update(
                {
                    "dataset": ds,
                    "mode": "barrier_a025",
                    "notes": "D barrier+α=0.25 only because B and C non-regress",
                }
            )
            rows.append(summary)
            by_key[(ds, "barrier_a025")] = summary
    else:
        print("\n[D] SKIPPED — B and/or C regress vs A on at least one primary dataset")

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
        "mean_e",
        "mean_barrier",
        "mean_k_t",
        "post_w_alarm_rate",
        "notes",
    ]
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})

    # Delta table vs A
    print("\n" + "=" * 80)
    print("DELTA vs fixed_a0 (A)")
    print("=" * 80)
    for ds in PRIMARY:
        if (ds, "fixed_a0") not in by_key:
            continue
        a = by_key[(ds, "fixed_a0")]
        print(f"\n{ds} (A: AUROC={a['auroc']:.4f} PR={a['pr_auc']:.4f} FPR={a['fpr']:.4f})")
        for mode in ("fixed_a025", "barrier_a0", "barrier_a025"):
            if (ds, mode) not in by_key:
                continue
            r = by_key[(ds, mode)]
            print(
                f"  {mode}: ΔAUROC={r['auroc']-a['auroc']:+.4f} "
                f"ΔPR={r['pr_auc']-a['pr_auc']:+.4f} "
                f"ΔF1={r['f1']-a['f1']:+.4f} "
                f"ΔFPR={r['fpr']-a['fpr']:+.4f}"
            )

    slice_doc = {
        "slice": "B",
        "primary_datasets": PRIMARY,
        "personachat_status": "excluded_from_redo",
        "barrier_formula": "tau = mu0 + z * sigma0 (Shewhart; FREEZE after W; NO SEM /sqrt(t))",
        "sigma0_zero_fallback": "fixed_tau=0.60 logged via used_sigma0_fallback",
        "warmup": "first W messages excluded from metric pool",
        "W_default": 5,
        "D_ran": run_d,
        "csv": str(OUT_CSV),
        "n_rows": len(rows),
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(slice_doc, f, indent=2)
    print(f"\n[OK] wrote {len(rows)} rows -> {OUT_CSV}")
    print(f"[OK] slice -> {OUT_JSON}")
    print(f"D_ran={run_d}")


if __name__ == "__main__":
    main()
