#!/usr/bin/env python3
"""Export a few real CUSUM traces for the website demo.

The demo replays the paper's cached Blended Skill Talk scores in the browser; it
runs no model and no server. This script joins the committed episode file with
the committed score cache and writes a small JSON file:

    python scripts/export_demo_traces.py            # write the file
    python scripts/export_demo_traces.py --check    # verify the file on disk

Selection is rule-based, not hand-picked: streams are taken in user-id order
among those with enough benign turns before the substitution to make the change
visible. Detected, missed and benign streams are all included, and the corpus
detection rate is exported with them, so the demo does not show hits only.

BST is used because its licence (CC BY 4.0) allows redistribution with
attribution. The alarm line is the paper's threshold for one false alarm per
1,000 benign messages on BST; it is corpus-specific and calibrated in-sample.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from turnshift.detectors.cusum import CUSUM_KAPPA, evaluate_detector  # noqa: E402

EPISODES = ROOT / "datasets" / "blended_skill_talk_ato_episodes.json"
SCORES = ROOT / "results" / "primary" / "sequential_ato_scores_bst.npz"
STUDY = ROOT / "results" / "primary" / "sequential_ato_study_bst.json"
OUT = ROOT / "website" / "src" / "data" / "demo-traces.json"

DETECTOR = "cusum_embed"
FA_PER_1000 = 1.0
MIN_BENIGN_TURNS = 6   # benign stream turns shown before the substitution
MIN_BENIGN_STREAM = 8  # length of the all-benign example
N_DETECTED, N_MISSED, N_BENIGN = 3, 1, 1


def build() -> dict:
    streams = json.loads(EPISODES.read_text(encoding="utf-8"))["streams"]
    cache = np.load(SCORES, allow_pickle=True)
    lengths = cache["lengths"].astype(int)
    episode_start = cache["episode_start"].astype(int)
    episode_len = cache["episode_len"].astype(int)
    user_ids = [str(u) for u in cache["user_ids"]]
    flat = cache[DETECTOR].astype(float)

    if user_ids != [s["user_id"] for s in streams]:
        raise SystemExit("score cache and episode file are not aligned by user_id")
    if [len(s["stream"]) for s in streams] != lengths.tolist():
        raise SystemExit("score cache and episode file disagree on stream lengths")
    trajs = np.split(flat, np.cumsum(lengths)[:-1])

    # Same threshold rule and detection count as the paper (no bootstrap needed here).
    report = evaluate_detector(trajs, episode_start, episode_len, n_bootstrap=1,
                               target_fa_per_1000=[FA_PER_1000])
    point = report["operating_points"][0]
    stored = json.loads(STUDY.read_text(encoding="utf-8"))["detectors"][DETECTOR]
    stored_point = next(p for p in stored["operating_points"]
                        if p["target_fa_per_1000"] == FA_PER_1000)
    for key in ("threshold", "detection_rate", "n_detected", "n_false_alarms"):
        if point[key] != stored_point[key]:
            raise SystemExit(f"{key}: recomputed {point[key]} != published {stored_point[key]}")
    h = point["threshold"]

    picked: dict[str, list[dict]] = {"detected": [], "missed": [], "benign": []}
    wanted = {"detected": N_DETECTED, "missed": N_MISSED, "benign": N_BENIGN}
    for stream, traj, es, el in zip(streams, trajs, episode_start, episode_len):
        if all(len(picked[k]) >= wanted[k] for k in wanted):
            break
        alarms = np.nonzero(traj > h)[0]
        if es < 0:
            kind = "benign" if len(traj) >= MIN_BENIGN_STREAM and not len(alarms) else None
        elif es >= MIN_BENIGN_TURNS and not (traj[:es] > h).any():
            kind = "detected" if (traj[es:es + el] > h).any() else "missed"
        else:
            kind = None
        if kind is None or len(picked[kind]) >= wanted[kind]:
            continue
        picked[kind].append({
            "id": stream["user_id"],
            "kind": kind,
            "profile_messages": len(stream["train"]),
            "episode_start": int(es) if es >= 0 else None,
            "episode_length": int(el) if es >= 0 else None,
            "alarm_turn": int(alarms[0]) + 1 if len(alarms) else None,
            "turns": [
                {"text": m["message_text"],
                 "score": round(float(score), 3),
                 "substituted": bool(m.get("is_episode", False))}
                for m, score in zip(stream["stream"], traj)
            ],
        })
    for kind, n in wanted.items():
        if len(picked[kind]) != n:
            raise SystemExit(f"found {len(picked[kind])} {kind} streams, wanted {n}")

    return {
        "meta": {
            "corpus": "Blended Skill Talk",
            "corpus_licence": "CC BY 4.0",
            "corpus_attribution": (
                "Smith et al., Blended Skill Talk (ParlAI); messages shown unmodified"
            ),
            "detector": DETECTOR,
            "kappa": CUSUM_KAPPA,
            "false_alarms_per_1000_benign_messages": FA_PER_1000,
            "threshold": h,
            "threshold_note": "BST operating point; corpus-specific and calibrated in-sample",
            "n_streams": len(streams),
            "n_episodes": int((episode_start >= 0).sum()),
            "n_detected": point["n_detected"],
            "detection_rate": point["detection_rate"],
            "episode_auc": report["episode_auc"],
            "selection_rule": (
                f"first {N_DETECTED} detected and {N_MISSED} missed substitution streams "
                f"in user-id order with at least {MIN_BENIGN_TURNS} benign turns before the "
                f"substitution and no earlier alarm; first {N_BENIGN} benign stream of at "
                f"least {MIN_BENIGN_STREAM} turns with no alarm"
            ),
            "source_files": [
                p.relative_to(ROOT).as_posix() for p in (EPISODES, SCORES, STUDY)
            ],
        },
        "conversations": picked["detected"] + picked["missed"] + picked["benign"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--check", action="store_true",
                        help="verify that the file on disk equals a fresh export")
    args = parser.parse_args()

    payload = build()
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not args.out.exists():
            raise SystemExit(f"{args.out} does not exist; run without --check first")
        if args.out.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{args.out} is stale; re-run without --check")
        meta = payload["meta"]
        print(f"OK: {args.out} matches the cached scores "
              f"(threshold {meta['threshold']}, detection {meta['detection_rate']:.0%})")
        return
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8", newline="\n")
    n = len(payload["conversations"])
    print(f"Wrote {args.out} ({len(text) / 1024:.1f} KB, {n} conversations)")


if __name__ == "__main__":
    main()
