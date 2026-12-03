#!/usr/bin/env python3
"""
Realistic-prevalence operating point of the archived per-message composite.

Evaluates the configuration behind the archived per-message table rows (paper tab:main) — legacy composite
weights 0.4/0.35/0.25, linguistic component enabled, overrides off, cosine
semantic scoring, EMA ProfileManager at lambda=0.50 — on the full corrected
PersonaChat holdout (every user's 20% per-user tail: 10,165 messages, 29
positives) and reports the confusion matrix at the canonical tau=0.60 together
with a tau sweep. The linguistic-excluded arm at the same legacy weights is run
alongside as a self-check against the committed
sling_exclusion_holdout_eval.json / kimi_recall_diagnostics.json values.

This is the generating artifact for the paper's "collapse at realistic
prevalence" figure (Sec. VII). The with-linguistic arm depends on the current
linguistic proxies (post 2026-07-22), so it does not reproduce the 2026-07-03
audit's F1 0.0036 / FPR 10.6%; see results/methodology-diagnostics/README.md.

Usage:
    python scripts/legacy_composite_realistic_prevalence.py
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

import evaluation as ev  # noqa: E402
from turnshift import TurnShiftEvaluatorML  # noqa: E402
from turnshift.models import EvaluationInput, SystemConfig  # noqa: E402
from turnshift.scorers.composite import LEGACY_MEDIUM_WEIGHTS  # noqa: E402

DATASET = ROOT / "datasets" / "personachat_processed_corrected.json"
OUT = ROOT / "results" / "methodology-diagnostics" / "legacy_composite_realistic_prevalence.json"
LAMBDA_DECAY = 0.50
THRESHOLD = 0.60
TAU_GRID = [round(0.40 + 0.01 * i, 2) for i in range(31)]


def _config(enable_linguistic: bool) -> SystemConfig:
    return SystemConfig(
        sensitivity_level="medium",
        deployment_context="enterprise",
        enable_semantic_scoring=True,
        enable_linguistic_scoring=enable_linguistic,
        linguistic_component_enabled=True,
        enable_temporal_scoring=True,
        overrides_enabled=False,
        semantic_scoring_mode="cosine",
        composite_weights=LEGACY_MEDIUM_WEIGHTS,
    )


def _confusion(y: np.ndarray, s: np.ndarray, tau: float) -> dict:
    pred = s > tau
    tp = int((pred & (y == 1)).sum())
    fp = int((pred & (y == 0)).sum())
    fn = int((~pred & (y == 1)).sum())
    tn = int((~pred & (y == 0)).sum())
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return {
        "tau": tau, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": prec, "recall": rec,
        "f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0,
        "fpr": fp / (fp + tn) if fp + tn else 0.0,
    }


def main() -> None:
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    evaluator = TurnShiftEvaluatorML()
    builder = ev._build_profile_with_pm(LAMBDA_DECAY)
    configs = {"with_linguistic": _config(True), "linguistic_excluded": _config(False)}
    by_user: dict[str, list] = defaultdict(list)
    for m in data["messages"]:
        by_user[m["user_id"]].append(m)
    for uid in by_user:
        by_user[uid].sort(key=lambda x: x["timestamp"])
    users = {u["user_id"]: u for u in data["users"]}

    y: list[int] = []
    scores: dict[str, list[float]] = {k: [] for k in configs}
    s_ling: list[float] = []
    for uid, msgs in sorted(by_user.items()):
        split = int(len(msgs) * 0.8)
        profile = builder(users[uid], msgs[:split])
        if profile is None:
            continue
        test = msgs[split:]
        for i, msg in enumerate(test):
            prev = None
            sid = msg.get("session_id", "session_0")
            if i and test[i - 1].get("session_id", "session_0") == sid:
                prev = test[i - 1]
            cur = ev.message_to_current_message(msg, prev, user_profile=profile)
            y.append(int(bool(msg.get("should_flag", False))))
            for name, cfg in configs.items():
                r = evaluator.evaluate(
                    EvaluationInput(user_profile=profile, current_message=cur, system_config=cfg))
                scores[name].append(float(r.anomaly_score))
                if name == "with_linguistic":
                    s_ling.append(float(r.component_scores.linguistic))

    from sklearn.metrics import average_precision_score, roc_auc_score

    yv = np.array(y)
    sl = np.array(s_ling)
    benign_ling = sl[yv == 0]
    report = {
        "dataset": DATASET.name,
        "protocol": ("all users' 20% per-user tails; ProfileManager EMA lambda=0.50; "
                     "seed-free (deterministic)"),
        "weights": dict(LEGACY_MEDIUM_WEIGHTS),
        "overrides_enabled": False,
        "semantic_scoring_mode": "cosine",
        "threshold": THRESHOLD,
        "n_messages": int(len(yv)),
        "n_positives": int(yv.sum()),
        "prevalence": float(yv.mean()),
        "s_ling_benign": {
            "mean": float(benign_ling.mean()),
            "median": float(np.median(benign_ling)),
            "frac_ge_0.9": float((benign_ling >= 0.9).mean()),
            "frac_ge_0.99": float((benign_ling >= 0.99).mean()),
        },
        "arms": {},
    }
    for name in configs:
        sv = np.array(scores[name])
        report["arms"][name] = {
            "auc_roc": float(roc_auc_score(yv, sv)),
            "auc_pr": float(average_precision_score(yv, sv)),
            "at_threshold": _confusion(yv, sv, THRESHOLD),
            "tau_sweep": [_confusion(yv, sv, t) for t in TAU_GRID],
        }

    print(f"holdout: {report['n_messages']} messages, {report['n_positives']} positives, "
          f"prevalence {report['prevalence']:.4%}")
    print(f"benign s_ling: mean {report['s_ling_benign']['mean']:.3f}, "
          f"frac>=0.99 {report['s_ling_benign']['frac_ge_0.99']:.2%}")
    for name, arm in report["arms"].items():
        a = arm["at_threshold"]
        print(f"\n{name}: AUC-ROC {arm['auc_roc']:.4f}  AUC-PR {arm['auc_pr']:.4f}")
        print(f"  tau={THRESHOLD}: tp={a['tp']} fp={a['fp']} fn={a['fn']} tn={a['tn']}  "
              f"P={a['precision']:.4f} R={a['recall']:.4f} F1={a['f1']:.4f} FPR={a['fpr']:.4%}")
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nSaved to {OUT}")


if __name__ == "__main__":
    main()
