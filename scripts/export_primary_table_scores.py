#!/usr/bin/env python3
"""Export the per-message scores behind the primary BST / Anthropic-HH table.

The source JSON is a local evaluation output and is not tracked. This script
writes a compact, committed score export so the table and its bootstrap
intervals can be reproduced without rerunning the detector.

Usage:
    python scripts/export_primary_table_scores.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

SOURCE = Path("full_evaluation_results.json")
OUT = Path("paper/data/primary_table_scores.csv")
DATASETS = ("blended_skill_talk", "anthropic_hh")
MODES = ("overrides_on", "overrides_off")
FIELDS = (
    "dataset",
    "mode",
    "user_id",
    "true_label",
    "predicted_score",
    "predicted_label",
    "anomaly_type",
    "detection_mechanism",
    "maturity_bin",
)


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit(f"missing source: {SOURCE}")
    payload = json.loads(SOURCE.read_text(encoding="utf-8"))
    datasets = payload["override_ablation_test"]["datasets"]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for dataset in DATASETS:
        for mode in MODES:
            predictions = datasets[dataset][mode]["predictions"]
            for record in predictions:
                rows.append({field: record.get(field) for field in FIELDS[:-3]})
                rows[-1].update(
                    {
                        "dataset": dataset,
                        "mode": mode,
                        "anomaly_type": record.get("anomaly_type") or "",
                        "detection_mechanism": record.get("detection_mechanism") or "",
                        "maturity_bin": record.get("maturity_bin") or "",
                    }
                )

    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    for dataset in DATASETS:
        on = datasets[dataset]["overrides_on"]["predictions"]
        positives = sum(1 for record in on if record["true_label"])
        users = len({record["user_id"] for record in on})
        print(
            f"{dataset}: {len(on)} messages, {users} users, "
            f"{positives} positives ({positives / len(on):.3%})"
        )
    print(f"wrote {OUT} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
