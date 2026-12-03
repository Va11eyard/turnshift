#!/usr/bin/env python3
"""Recompute the primary BST / Anthropic-HH table with user-clustered CIs.

Reads the committed score export produced by
``scripts/export_primary_table_scores.py`` and reports point estimates plus
95% percentile-bootstrap intervals. Users, not messages, are resampled, so
repeated messages from the same user do not produce artificially narrow
intervals.

Usage:
    python scripts/primary_table_ci.py
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve

SCORES = Path("paper/data/primary_table_scores.csv")
OUT = Path("paper/data/primary_table_ci.json")
DATASETS = ("blended_skill_talk", "anthropic_hh")
MODES = ("overrides_on", "overrides_off")
TAU_GRID = tuple(round(0.10 + index * 0.05, 2) for index in range(18))
N_BOOTSTRAP = 2000
SEED = 42
INTERVAL = (2.5, 97.5)


def recall_at_fpr(labels: np.ndarray, scores: np.ndarray, target_fpr: float) -> float:
    if len(np.unique(labels)) < 2:
        return float("nan")
    fpr, tpr, _ = roc_curve(labels, scores)
    mask = fpr <= target_fpr
    return float(np.max(tpr[mask])) if np.any(mask) else 0.0


def max_f1(
    labels: np.ndarray, scores: np.ndarray, tau_grid: tuple[float, ...]
) -> tuple[float, float]:
    best_f1, best_tau = float("nan"), float("nan")
    for tau in tau_grid:
        predicted = scores >= tau
        tp = int(np.sum(predicted & labels))
        fp = int(np.sum(predicted & ~labels))
        fn = int(np.sum(~predicted & labels))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        if np.isnan(best_f1) or f1 > best_f1:
            best_f1, best_tau = f1, tau
    return float(best_f1), float(best_tau)


def metrics(labels: np.ndarray, scores: np.ndarray) -> dict[str, float]:
    f1, tau = max_f1(labels, scores, TAU_GRID)
    return {
        "auroc": float(roc_auc_score(labels, scores)),
        "pr_auc": float(average_precision_score(labels, scores)),
        "recall_at_fpr_1pct": recall_at_fpr(labels, scores, 0.01),
        "recall_at_fpr_5pct": recall_at_fpr(labels, scores, 0.05),
        "max_f1": f1,
        "max_f1_tau": tau,
        "positives": int(np.sum(labels)),
        "negatives": int(np.sum(~labels)),
    }


def interval(values: list[float]) -> list[float]:
    clean = np.asarray([value for value in values if np.isfinite(value)], dtype=float)
    if clean.size == 0:
        return [float("nan"), float("nan")]
    return [float(np.percentile(clean, INTERVAL[0])), float(np.percentile(clean, INTERVAL[1]))]


def load_rows(path: Path) -> dict[tuple[str, str], list[dict[str, str]]]:
    grouped: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            grouped[(row["dataset"], row["mode"])].append(row)
    return grouped


def main() -> None:
    grouped = load_rows(SCORES)
    rng = np.random.default_rng(SEED)
    result: dict[str, object] = {
        "source": str(SCORES),
        "bootstrap": {
            "n": N_BOOTSTRAP,
            "seed": SEED,
            "cluster": "user_id",
            "interval": "percentile",
            "confidence": 0.95,
            "tau_grid": list(TAU_GRID),
        },
        "datasets": {},
    }

    for dataset in DATASETS:
        dataset_result: dict[str, object] = {}
        for mode in MODES:
            rows = grouped[(dataset, mode)]
            labels = np.asarray([row["true_label"] == "True" for row in rows], dtype=bool)
            scores = np.asarray([float(row["predicted_score"]) for row in rows], dtype=float)
            users = np.asarray([row["user_id"] for row in rows])
            point = metrics(labels, scores)

            unique_users = np.unique(users)
            user_indices = {user: np.flatnonzero(users == user) for user in unique_users}
            boot: dict[str, list[float]] = defaultdict(list)
            valid = 0
            for _ in range(N_BOOTSTRAP):
                sampled = rng.choice(unique_users, size=unique_users.size, replace=True)
                indices = np.concatenate([user_indices[user] for user in sampled])
                boot_labels = labels[indices]
                if np.unique(boot_labels).size < 2:
                    continue
                boot_scores = scores[indices]
                valid += 1
                boot["auroc"].append(float(roc_auc_score(boot_labels, boot_scores)))
                boot["pr_auc"].append(float(average_precision_score(boot_labels, boot_scores)))
                boot["recall_at_fpr_1pct"].append(recall_at_fpr(boot_labels, boot_scores, 0.01))
                boot["recall_at_fpr_5pct"].append(recall_at_fpr(boot_labels, boot_scores, 0.05))
                boot["max_f1"].append(max_f1(boot_labels, boot_scores, TAU_GRID)[0])

            point.update(
                {
                    "users": int(unique_users.size),
                    "messages": int(len(rows)),
                    "prevalence": float(np.mean(labels)),
                    "ci": {key: interval(values) for key, values in boot.items()},
                    "bootstrap_valid": valid,
                }
            )
            dataset_result[mode] = point
        result["datasets"][dataset] = dataset_result

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    for dataset, modes in result["datasets"].items():
        for mode, values in modes.items():
            print(
                f"{dataset:20s} {mode:14s} "
                f"AUROC {values['auroc']:.3f} {values['ci']['auroc']}  "
                f"PR-AUC {values['pr_auc']:.3f} {values['ci']['pr_auc']}  "
                f"R@1 {values['recall_at_fpr_1pct']:.3f}  "
                f"F1 {values['max_f1']:.3f} @ {values['max_f1_tau']:.2f}"
            )
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
