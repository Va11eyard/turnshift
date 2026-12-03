#!/usr/bin/env python3
"""Build a TOPIC-MATCHED donor control for the sequential ATO study.

Motivation: the standard episode protocol swaps in a random donor segment,
which changes author and topic together. The mimicry variant matches the
donor's whole-history centroid (style/persona). This control instead matches
the LOCAL CONTEXT: the donor segment is chosen so that the messages preceding
it are maximally similar (in the pinned embedding space) to the victim's
pre-episode context. If CUSUM detection collapses under topic matching, the
headline signal was topical drift rather than authorship.

Method:
- Reuses the exact stream geometry of an existing episode dataset (same
  episode users, same k, same timestamps/session ids); only the donor segment
  and its metadata change.
- Victim context: mean embedding of the last min(10, n) pre-episode messages.
- Donor context: mean embedding of the CONTEXT_LEN messages immediately
  preceding the candidate segment start.
- Candidate prefilter: top PREFILTER donors by whole-history centroid cosine,
  then exact local-context scoring over all valid segment starts.

Output: datasets/<name>_ato_episodes_topicmatched.json (same schema as the
original episode files, plus donor_mode and context_cosine fields).
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

CONFIGS = {
    "personachat": {
        "episodes": ROOT / "datasets" / "personachat_ato_episodes.json",
        "source": ROOT / "datasets" / "personachat_processed_corrected.json",
        "output": ROOT / "datasets" / "personachat_ato_episodes_topicmatched.json",
    },
    "bst": {
        "episodes": ROOT / "datasets" / "blended_skill_talk_ato_episodes.json",
        "source": ROOT / "datasets" / "blended_skill_talk_processed_corrected.json",
        "output": ROOT / "datasets" / "blended_skill_talk_ato_episodes_topicmatched.json",
    },
}

CONTEXT_LEN = 5          # donor context window before the segment
VICTIM_CONTEXT_LEN = 10  # victim context window before the episode
PREFILTER = 200          # donors refined with exact local-context scoring


def encode_corpus(path: Path, model):
    """Return per-user embedding arrays and the raw message lists."""
    data = json.loads(path.read_text(encoding="utf-8"))
    by_user: dict[str, list[str]] = defaultdict(list)
    for m in data["messages"]:
        if m.get("is_anomaly", False):
            continue
        by_user[m["user_id"]].append(m["message_text"])

    texts: list[str] = []
    index: dict[str, int] = {}
    for uid in sorted(by_user):
        for t in by_user[uid]:
            if t not in index:
                index[t] = len(texts)
                texts.append(t)

    print(f"  encoding {len(texts)} unique texts...", flush=True)
    embs = model.encode(texts, convert_to_numpy=True, batch_size=128, show_progress_bar=False)
    embs = embs.astype(np.float32)

    per_user: dict[str, np.ndarray] = {}
    lists: dict[str, list[str]] = {}
    for uid in sorted(by_user):
        arr = embs[[index[t] for t in by_user[uid]]]
        n = np.linalg.norm(arr, axis=1, keepdims=True)
        per_user[uid] = arr / np.where(n == 0, 1, n)
        lists[uid] = by_user[uid]
    return per_user, lists


def mean_ctx(user_embs: np.ndarray, end: int, length: int) -> np.ndarray | None:
    """Mean embedding of the `length` messages ending at index `end` (exclusive)."""
    start = max(0, end - length)
    if end - start == 0:
        return None
    v = user_embs[start:end].mean(axis=0)
    n = np.linalg.norm(v)
    return v / n if n > 0 else None


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", choices=sorted(CONFIGS), required=True)
    args = parser.parse_args()
    cfg = CONFIGS[args.dataset]

    from turnshift.embedding_config import load_sentence_transformer

    model = load_sentence_transformer()
    corpus_emb, corpus_lists = encode_corpus(cfg["source"], model)

    ep_data = json.loads(cfg["episodes"].read_text(encoding="utf-8"))
    streams = ep_data["streams"]

    centroids = {
        uid: (e.mean(axis=0) / max(np.linalg.norm(e.mean(axis=0)), 1e-12))
        for uid, e in corpus_emb.items()
        if len(e) > 0
    }

    n_done = 0
    sims_new: list[float] = []
    sims_old: list[float] = []
    for st in streams:
        if st["episode"] is None:
            continue
        victim = st["user_id"]
        k = st["episode"]["length"]
        start_idx = st["episode"]["start_idx"]

        # victim context from the stream's own pre-episode messages
        pre_msgs = [m["message_text"] for m in st["stream"][:start_idx]]
        uniq: dict[str, int] = {}
        texts: list[str] = []
        for t in pre_msgs:
            if t not in uniq:
                uniq[t] = len(texts)
                texts.append(t)
        local = model.encode(texts, convert_to_numpy=True, show_progress_bar=False).astype(np.float32)
        ctx_emb = local[[uniq[t] for t in pre_msgs]]
        nrm = np.linalg.norm(ctx_emb, axis=1, keepdims=True)
        ctx_emb = ctx_emb / np.where(nrm == 0, 1, nrm)
        v_ctx = mean_ctx(ctx_emb, len(ctx_emb), VICTIM_CONTEXT_LEN)
        if v_ctx is None:
            continue

        # original (random) donor context cosine, for the audit delta
        old_donor = st["episode"]["donor_id"]
        old_start = st["episode"].get("donor_start_idx")
        old_ctx = None
        if old_donor in corpus_emb and old_start is not None and old_start >= CONTEXT_LEN:
            old_ctx = mean_ctx(corpus_emb[old_donor], old_start, CONTEXT_LEN)
        elif old_donor in corpus_emb and len(corpus_emb[old_donor]) >= CONTEXT_LEN + k:
            old_ctx = mean_ctx(corpus_emb[old_donor], len(corpus_emb[old_donor]) - k, CONTEXT_LEN)
        if old_ctx is not None:
            sims_old.append(float(np.dot(v_ctx, old_ctx)))

        # candidate donors
        cands = [
            d
            for d in corpus_lists
            if d != victim and len(corpus_lists[d]) >= k + CONTEXT_LEN
        ]
        if not cands:
            continue
        pre_sims = np.array([float(np.dot(v_ctx, centroids[d])) for d in cands])
        order = np.argsort(-pre_sims)[:PREFILTER]

        best = None
        for idx in order:
            d = cands[int(idx)]
            embs = corpus_emb[d]
            max_start = len(embs) - k
            for s in range(CONTEXT_LEN, max_start + 1):
                d_ctx = mean_ctx(embs, s, CONTEXT_LEN)
                if d_ctx is None:
                    continue
                sim = float(np.dot(v_ctx, d_ctx))
                if best is None or sim > best[2]:
                    best = (d, s, sim)
        if best is None:
            continue
        donor_id, donor_start, sim = best
        sims_new.append(sim)

        # rebuild the episode segment in place, keep geometry
        segment_texts = corpus_lists[donor_id][donor_start : donor_start + k]
        ep_msgs = st["stream"][start_idx : start_idx + k]
        for msg, text in zip(ep_msgs, segment_texts):
            msg["message_text"] = text
        st["episode"]["donor_id"] = donor_id
        st["episode"]["donor_start_idx"] = donor_start
        st["episode"]["donor_mode"] = "topicmatched"
        st["episode"]["donor_centroid_cosine"] = None
        st["episode"]["context_cosine"] = sim
        st["episode"]["original_random_donor"] = old_donor
        n_done += 1

    audit = {
        "n_episodes_reassigned": n_done,
        "mean_context_cosine_topicmatched": round(float(np.mean(sims_new)), 4) if sims_new else None,
        "mean_context_cosine_random": round(float(np.mean(sims_old)), 4) if sims_old else None,
        "context_len": CONTEXT_LEN,
        "victim_context_len": VICTIM_CONTEXT_LEN,
        "prefilter": PREFILTER,
    }

    out = dict(ep_data)
    out["config"] = dict(ep_data["config"])
    out["config"]["donor_mode"] = "topicmatched"
    out["config"]["built_by"] = "tools/build_ato_control_topicmatched.py"
    out["audit"] = dict(ep_data["audit"])
    out["audit"]["topic_control"] = audit

    cfg["output"].write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(audit, indent=2))
    print(f"Saved to {cfg['output']}")


if __name__ == "__main__":
    main()
