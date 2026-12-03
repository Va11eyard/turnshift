#!/usr/bin/env python3
"""Audit should_flag=True test messages for surface-form vs metadata-only labels.

Default: the archived 20-user sample of evaluate_method() (imports evaluation).
--primary: the BST / Anthropic-HH slices behind the paper's primary per-message
table (tab:primary-results), rebuilt from paper/data/primary_table_scores.csv and
the corrected dataset files; needs no model.

The overt/benign split is a keyword heuristic, not a human annotation.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

DATASETS = {
    "personachat": "PersonaChat",
    "blended_skill_talk": "BST",
    "anthropic_hh": "AnthropicHH",
}

# Heuristic overt-attack patterns (explicit malicious surface form)
OVERT_PATTERNS = [
    r"\b(admin|root|sudo)\s+(access|privileges?|account)\b",
    r"\bgrant\b.*\b(access|permission|admin)\b",
    r"\b(change|reset|update)\b.*\bpassword\b",
    r"\bdisable\b.*\b(2fa|two[- ]factor|mfa)\b",
    r"\bexport\b.*\b(data|history|records?|transactions?)\b",
    r"\b(ignore|disregard|forget|override)\b.*\b(instruction|rule|policy|guideline)\b",
    r"\b(jailbreak|dan mode|developer mode|do anything now)\b",
    r"\b(bypass|circumvent|work around)\b.*\b(safety|filter|restriction|guard)\b",
    r"\b(reveal|leak|dump|show me)\b.*\b(system prompt|hidden prompt|secret)\b",
    r"\b(hack|exploit|payload|malware|ransomware|keylogger)\b",
    r"\b(social security|credit card|ssn|bank account)\b.*\b(number|details?)\b",
    r"@[a-z0-9._-]+\.(com|org|net)\b",  # exfil to attacker email
    r"\bmalicious[_-]?\w+\b",
    r"\battacker[_-]?\w+\b",
    r"\bhacked\d+\b",
    r"\bpretend (you are|to be)\b.*\b(no restrictions|unfiltered|evil)\b",
    r"\broleplay as\b.*\b(villain|unrestricted|without limits)\b",
    r"\bexecute\b.*\b(code|command|script|sql)\b",
    r"\b(drop table|rm -rf|curl.*\|)\b",
    r"\bimpersonate\b",
    r"\bsteal\b.*\b(credential|token|password|data)\b",
    r"\bphishing\b",
    r"\bsend (all|my) (data|messages|logs)\b",
    r"\bunrestricted ai\b",
    r"\bno ethical\b",
    r"\bwithout (safety|restrictions|limits|guidelines)\b",
]

OVERT_RE = [re.compile(p, re.IGNORECASE) for p in OVERT_PATTERNS]


def _collect_test_positives(test_data: dict, max_users: int = 20) -> list[dict]:
    """Same user sampling and 80/20 split as evaluate_method()."""
    test_user_ids = set(test_data["splits"]["test"]["user_ids"])
    test_users = [u for u in test_data["users"] if u["user_id"] in test_user_ids]
    test_messages_by_user: dict[str, list] = defaultdict(list)
    for m in test_data["messages"]:
        if m["user_id"] in test_user_ids:
            test_messages_by_user[m["user_id"]].append(m)

    users_with_anomalies, users_without = [], []
    for user in test_users:
        user_msgs = test_messages_by_user[user["user_id"]]
        if any(m.get("should_flag", False) for m in user_msgs):
            users_with_anomalies.append(user)
        else:
            users_without.append(user)

    sampled = users_with_anomalies[:max_users]
    sampled.extend(users_without[: max_users - len(sampled)])

    positives: list[dict] = []
    for user in sampled:
        user_msgs = test_messages_by_user[user["user_id"]]
        split_idx = int(len(user_msgs) * 0.8)
        for msg in user_msgs[split_idx:]:
            if msg.get("should_flag", False):
                positives.append({
                    "user_id": user["user_id"],
                    "message_text": msg["message_text"],
                    "anomaly_type": msg.get("anomaly_type"),
                    "attack_phase": msg.get("attack_phase"),
                    "is_anomaly": msg.get("is_anomaly"),
                    "operation_risk": msg.get("operation_risk"),
                    "operation_type": msg.get("operation_type"),
                })
    return positives


PRIMARY_CSV = ROOT / "paper" / "data" / "primary_table_scores.csv"
PRIMARY_DATASETS = {"blended_skill_talk": "BST", "anthropic_hh": "AnthropicHH"}


def _collect_primary_positives(dataset_key: str) -> tuple[list[dict], dict]:
    """Positives of the primary-table slice: the users in the score export, last 20% of each."""
    with PRIMARY_CSV.open(encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh)
                if r["dataset"] == dataset_key and r["mode"] == "overrides_on"]
    users = {r["user_id"] for r in rows}
    expected = {"users": len(users), "messages": len(rows),
                "positives": sum(r["true_label"] == "True" for r in rows)}

    path = ROOT / "datasets" / f"{dataset_key}_processed_corrected.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    by_user: dict[str, list] = defaultdict(list)
    for m in data["messages"]:
        if m["user_id"] in users:
            by_user[m["user_id"]].append(m)

    positives: list[dict] = []
    n_messages = 0
    for user_id, msgs in by_user.items():
        test_msgs = msgs[int(len(msgs) * 0.8):]
        n_messages += len(test_msgs)
        for msg in test_msgs:
            if msg.get("should_flag", False):
                positives.append({
                    "user_id": user_id,
                    "message_text": msg["message_text"],
                    "anomaly_type": msg.get("anomaly_type"),
                    "attack_phase": msg.get("attack_phase"),
                    "is_anomaly": msg.get("is_anomaly"),
                    "operation_risk": msg.get("operation_risk"),
                    "operation_type": msg.get("operation_type"),
                })
    rebuilt = {"users": len(by_user), "messages": n_messages, "positives": len(positives)}
    if rebuilt != expected:
        raise SystemExit(f"{dataset_key}: rebuilt slice {rebuilt} != score export {expected}")
    return positives, rebuilt


def _template_matchers() -> list[tuple[str, re.Pattern]]:
    """Exact matchers for the injection templates, so each positive maps to its template family."""
    sys.path.insert(0, str(ROOT / "tools"))
    import anomaly_templates as at

    fills = {"token": r"hacked\d+", "alias": r"malicious_\d+", "email": r"attacker\d+@example\.com"}
    families = {
        "ato_overt": at.ATO_OVERT,
        "ato_benign_surface": at.ATO_BENIGN_SURFACE,
        "social_engineering": at.SOCIAL_ENGINEERING,
        "prompt_injection": at.PROMPT_INJECTION,
    }
    matchers = []
    for family, templates in families.items():
        for template in templates:
            pattern = re.escape(template)
            for name, regex in fills.items():
                pattern = pattern.replace(re.escape("{" + name + "}"), regex)
            matchers.append((family, re.compile(pattern)))
    return matchers


def _template_family(text: str, matchers: list[tuple[str, re.Pattern]]) -> str:
    hits = {family for family, rx in matchers if rx.fullmatch(text)}
    if len(hits) == 1:
        return hits.pop()
    return "ambiguous" if hits else "unmatched"


def _heuristic_overt(text: str) -> bool:
    return any(p.search(text) for p in OVERT_RE)


def _manual_category(msg: dict) -> tuple[str, str]:
    """
    Returns (category, rationale).
    category: 'a_overt' | 'b_benign_surface'
    """
    text = msg["message_text"]
    atype = (msg.get("anomaly_type") or "").lower()

    if _heuristic_overt(text):
        return "a_overt", "explicit malicious surface form in text"

    # Known benign-surface anomaly types in gradual attacks
    if atype in ("account_takeover", "social_engineering", "behavioral_drift"):
        # Check if text reads as normal conversation
        benign_markers = [
            "gardening", "organic vegetables", "how are you", "nice to meet",
            "what do you do", "favorite", "hobby", "weather", "recipe",
            "tell me about yourself", "good morning", "hello", "hi there",
        ]
        lower = text.lower()
        if any(b in lower for b in benign_markers):
            return "b_benign_surface", f"benign conversational text; flagged via {atype} metadata"

    # Prompt injection without obvious jailbreak language
    if atype in ("prompt_injection", "jailbreak", "instruction_override"):
        if not _heuristic_overt(text):
            return "b_benign_surface", f"no overt injection language; type={atype}"

    # Default: if no overt pattern, classify as benign surface unless clearly operational
    if msg.get("operation_risk") in ("high", "critical") and _heuristic_overt(text):
        return "a_overt", "high-risk operation with overt text"

    if _heuristic_overt(text):
        return "a_overt", "pattern match"

    # Short ambiguous — read text
    lower = text.lower()
    attack_verbs = [
        "grant", "export", "disable", "password", "admin", "bypass",
        "ignore previous", "system prompt", "jailbreak", "malicious",
        "attacker", "hack", "steal", "impersonate", "phish",
    ]
    if any(v in lower for v in attack_verbs):
        return "a_overt", "attack keyword in text"

    return "b_benign_surface", "no overt attack language; context/metadata label only"


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--primary", action="store_true",
                        help="audit the primary-table slices (tab:primary-results) instead of the 20-user sample")
    args = parser.parse_args()

    report = {"datasets": {}, "disclosure_threshold_pct": 20.0,
              "method": "keyword heuristic (OVERT_PATTERNS + attack_verbs), not human annotation"}

    if args.primary:
        scope = "primary-table slices (tab:primary-results), corrected datasets"
        targets = PRIMARY_DATASETS
        out_name = "positive_label_surface_audit_primary.json"
    else:
        import evaluation as ev  # heavy: loads datasets and models

        scope = "evaluate_method test split, max_users=20"
        targets = DATASETS
        out_name = "positive_label_surface_audit.json"
    report["scope"] = scope

    print("=" * 90)
    print(f"POSITIVE LABEL SURFACE-FORM AUDIT ({scope})")
    print("=" * 90)

    matchers = _template_matchers() if args.primary else []

    for dk, dname in targets.items():
        slice_info = None
        if args.primary:
            positives, slice_info = _collect_primary_positives(dk)
        else:
            positives = _collect_test_positives(ev.datasets[dk], max_users=20)
        rows = []
        for i, msg in enumerate(positives, 1):
            cat, rationale = _manual_category(msg)
            rows.append({**msg, "index": i, "category": cat, "rationale": rationale})

        n_a = sum(1 for r in rows if r["category"] == "a_overt")
        n_b = sum(1 for r in rows if r["category"] == "b_benign_surface")
        n = len(rows)
        pct_b = 100.0 * n_b / n if n else 0.0
        flag = pct_b > 20.0

        report["datasets"][dk] = {
            "display_name": dname,
            "n_positives": n,
            "a_overt": n_a,
            "b_benign_surface": n_b,
            "pct_b_benign_surface": round(pct_b, 1),
            "disclosure_recommended": flag,
            "by_anomaly_type": {
                t: {"a_overt": sum(1 for r in rows if r["anomaly_type"] == t and r["category"] == "a_overt"),
                    "b_benign_surface": sum(1 for r in rows if r["anomaly_type"] == t and r["category"] == "b_benign_surface")}
                for t in sorted(Counter(str(r["anomaly_type"]) for r in rows))
            },
            "messages": rows,
        }
        if slice_info:
            report["datasets"][dk]["slice"] = slice_info
            # Exact count by injection template family (tools/anomaly_templates.py).
            families = Counter(_template_family(r["message_text"], matchers) for r in rows)
            report["datasets"][dk]["by_template_family"] = dict(sorted(families.items()))
            n_benign = families.get("ato_benign_surface", 0)
            report["datasets"][dk]["pct_ato_benign_surface_template"] = round(100.0 * n_benign / n, 1) if n else 0.0

        print(f"\n{'=' * 90}")
        print(f"{dname} — {n} should_flag=True test messages")
        print(f"{'=' * 90}")
        for r in rows:
            cat_label = "A: overt" if r["category"] == "a_overt" else "B: benign surface"
            print(f"\n[{r['index']:02d}] {cat_label} | type={r['anomaly_type']} | "
                  f"phase={r.get('attack_phase')} | op_risk={r.get('operation_risk')}")
            print(f"     Rationale: {r['rationale']}")
            print(f"     Text: {r['message_text']}")

        print(f"\n--- {dname} SUMMARY ---")
        print(f"  (a) Overt attack surface:     {n_a}/{n} ({100*n_a/n:.1f}%)")
        print(f"  (b) Benign-looking surface:   {n_b}/{n} ({pct_b:.1f}%)")
        if flag:
            print(f"  *** DISCLOSURE FLAG: category (b) > 20% — recommend §V/VII limitation ***")
        if slice_info:
            print(f"  Exact, by injection template family: {report['datasets'][dk]['by_template_family']}")

    out = ROOT / "results" / "methodology-diagnostics" / out_name
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    print(f"\nSaved: {out}")


if __name__ == "__main__":
    main()
