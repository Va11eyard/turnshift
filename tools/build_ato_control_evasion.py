#!/usr/bin/env python3
"""Build a surface-paraphrase evasion variant of the ATO episode study.

Attacker model: the donor's messages are paraphrased with a deterministic
lexical table (synonym swaps on word boundaries, seeded per message) before
injection. Semantics stay identical; surface form changes. Detection drop
under this variant quantifies how much the headline detector relies on
shallow lexical channel rather than semantics-plus-behavior.

Geometry is identical to the source episode dataset; only episode message
texts change.

Output: datasets/<name>_ato_episodes_evasion_paraphrase.json
"""

from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parents[1]

CONFIGS = {
    "personachat": {
        "episodes": ROOT / "datasets" / "personachat_ato_episodes.json",
        "output": ROOT / "datasets" / "personachat_ato_episodes_evasion_paraphrase.json",
    },
    "bst": {
        "episodes": ROOT / "datasets" / "blended_skill_talk_ato_episodes.json",
        "output": ROOT / "datasets" / "blended_skill_talk_ato_episodes_evasion_paraphrase.json",
    },
}

SEED = 43
SWAP_P = 0.5

SYNONYMS = [
    ("hello", "hi"), ("hi", "hello"), ("yes", "yeah"), ("yeah", "yes"),
    ("no", "nope"), ("good", "great"), ("great", "good"), ("bad", "terrible"),
    ("big", "large"), ("small", "tiny"), ("very", "really"),
    ("i'm", "i am"), ("don't", "do not"), ("can't", "cannot"),
    ("isn't", "is not"), ("it's", "it is"), ("that's", "that is"),
    ("what's", "what is"), ("let's", "let us"), ("gonna", "going to"),
    ("wanna", "want to"), ("kind of", "sort of"), ("a lot", "lots"),
    ("friend", "buddy"), ("movie", "film"), ("food", "meal"),
    ("dog", "puppy"), ("cat", "kitten"), ("house", "home"),
    ("car", "vehicle"), ("kids", "children"), ("mom", "mother"),
    ("dad", "father"), ("really", "genuinely"), ("nice", "lovely"),
    ("love", "adore"), ("like", "enjoy"), ("think", "believe"),
    ("know", "understand"), ("got", "have"), ("also", "too"),
    ("just", "simply"), ("well", "alright"), ("okay", "ok"), ("ok", "okay"),
]

_TABLE = sorted(SYNONYMS, key=lambda p: -len(p[0]))


def paraphrase(text: str, rng: random.Random) -> str:
    out = text
    for src, dst in _TABLE:
        if rng.random() > SWAP_P:
            continue
        out = re.sub(rf"\b{re.escape(src)}\b", dst, out, flags=re.IGNORECASE)
    return out


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", choices=sorted(CONFIGS), required=True)
    args = parser.parse_args()
    cfg = CONFIGS[args.dataset]

    rng = random.Random(SEED)
    data = json.loads(cfg["episodes"].read_text(encoding="utf-8"))

    n_msgs = 0
    for st in data["streams"]:
        if st["episode"] is None:
            continue
        start = st["episode"]["start_idx"]
        k = st["episode"]["length"]
        for msg in st["stream"][start : start + k]:
            msg["message_text"] = paraphrase(msg["message_text"], rng)
            n_msgs += 1
        st["episode"]["donor_mode"] = "evasion_paraphrase"

    out = dict(data)
    out["config"] = dict(data["config"])
    out["config"]["donor_mode"] = "evasion_paraphrase"
    out["config"]["built_by"] = "tools/build_ato_control_evasion.py"
    out["config"]["paraphrase_seed"] = SEED
    out["audit"] = dict(data["audit"])
    out["audit"]["evasion_paraphrase_messages"] = n_msgs

    cfg["output"].write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"paraphrased {n_msgs} episode messages")
    print(f"Saved to {cfg['output']}")


if __name__ == "__main__":
    main()
