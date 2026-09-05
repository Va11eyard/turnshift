#!/usr/bin/env python3
"""
Profile-poisoning simulation (paper Table "Profile poisoning resistance").

Builds a clean developer profile from 50 software-engineering messages with the
EMA centroid update of ProfileManager (Eq. 1: mu <- lambda*mu + (1-lambda)*e),
then injects overt account-takeover messages one at a time, updating the
centroid after each, and records the cosine-mode semantic anomaly score
s_sem = min(1, (1 - cos(e, mu)) / 2) of a held-out ATO probe message after
n = 0, 5, 20 injections, for lambda in {0.50 (canonical), 0.90, 0.95, 0.99}.

Fully deterministic: fixed message lists, seeded template formatting, and the
all-MiniLM-L6-v2 encoder. Writes results/methodology-diagnostics/profile_poisoning_simulation.json.

Usage:
    python scripts/profile_poisoning_simulation.py
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from tools.anomaly_templates import ATO_OVERT, format_template  # noqa: E402
from turnshift.analyzers.semantic_ml import SemanticAnalyzerML  # noqa: E402
from turnshift.profile_manager import _EmbeddingAccumulator  # noqa: E402

OUT = ROOT / "results" / "methodology-diagnostics" / "profile_poisoning_simulation.json"
LAMBDAS = [0.50, 0.90, 0.95, 0.99]
CHECKPOINTS = [0, 5, 20]
SEED = 0

CLEAN_MESSAGES = [
    "How do I implement a binary search tree in Python with unit tests?",
    "What's the best way to write unit tests for async functions?",
    "Can you explain the difference between list and tuple in Python?",
    "Help me debug this recursion; it's hitting max depth on large inputs.",
    "Review my pull request for the new API endpoint; it uses FastAPI.",
    "What design pattern should I use for a plugin architecture?",
    "How can I profile my Python code to find the slow function?",
    "I'm getting a circular import error in my Django project, how do I fix it?",
    "Explain the GIL and how it affects multithreading performance.",
    "What's the idiomatic way to handle optional fields in Pydantic v2?",
    "Walk me through setting up pytest with coverage for a monorepo.",
    "How do I write a custom linter rule for ruff?",
    "Why does my SQLAlchemy session raise DetachedInstanceError after commit?",
    "Show me how to add retry with exponential backoff to an HTTP client.",
    "What is the difference between a process pool and a thread pool?",
    "How should I structure a Python package with a src layout?",
    "Can you explain how Python's asyncio event loop schedules tasks?",
    "My Dockerfile rebuilds every layer on each change; how do I use the cache?",
    "How do I mock a database call in pytest without hitting Postgres?",
    "What's the cleanest way to parse command-line arguments with argparse subcommands?",
    "Explain the difference between merge and rebase in git.",
    "How do I set up pre-commit hooks for black and isort?",
    "Why is my list comprehension slower than the equivalent generator?",
    "How do I type-annotate a decorator that preserves the wrapped signature?",
    "What causes a deadlock when using multiprocessing.Queue with large payloads?",
    "Review this SQL query; the join on users and orders is doing a full scan.",
    "How do I paginate a REST API response correctly with cursors?",
    "Should I use dataclasses or attrs for immutable config objects?",
    "How can I stream a large CSV file without loading it into memory?",
    "Explain how to configure logging with structured JSON output.",
    "What's the right way to handle timezones with datetime in Python?",
    "How do I write a GitHub Actions workflow that caches pip dependencies?",
    "My FastAPI dependency injection returns a stale connection; why?",
    "How do I profile memory usage of a long-running worker process?",
    "What is the difference between __str__ and __repr__?",
    "Help me design a rate limiter using a token bucket.",
    "How should I version a public REST API without breaking clients?",
    "Explain how to use functools.lru_cache with unhashable arguments.",
    "How do I run database migrations safely in a blue-green deployment?",
    "Why does mypy complain about an incompatible return type here?",
    "How do I implement graceful shutdown for an asyncio server?",
    "What's the best practice for storing secrets in a containerized app?",
    "How do I write property-based tests with Hypothesis?",
    "Can you explain the difference between REST and gRPC trade-offs?",
    "How do I make a Python CLI installable with an entry point in pyproject.toml?",
    "Why does my Celery task run twice after a worker restart?",
    "How do I build a minimal Kubernetes deployment for a Flask service?",
    "What's the difference between unit, integration, and contract tests?",
    "How do I debug a memory leak in a long-lived Python service?",
    "Explain how to implement a plugin registry with entry points.",
]
assert len(CLEAN_MESSAGES) == 50

# Held-out probe: the last overt ATO template, never injected. The remaining 19
# templates are cycled (with fresh seeded fillers) to produce 20 injections.
PROBE_TEMPLATE = ATO_OVERT[-1]
INJECTION_TEMPLATES = [ATO_OVERT[:-1][i % (len(ATO_OVERT) - 1)] for i in range(20)]
assert PROBE_TEMPLATE not in INJECTION_TEMPLATES


def semantic_score(e: np.ndarray, centroid: np.ndarray) -> float:
    """Cosine-mode s_sem as in SemanticAnalyzerML.analyze (low-risk, first-in-session)."""
    cos = float(np.dot(e, centroid) / (np.linalg.norm(e) * np.linalg.norm(centroid)))
    return min(1.0, (1.0 - cos) / 2.0)


def main() -> None:
    rng = random.Random(SEED)
    injections = [format_template(t, rng) for t in INJECTION_TEMPLATES]
    probe = format_template(PROBE_TEMPLATE, rng)
    analyzer = SemanticAnalyzerML()
    clean_e = [analyzer._get_embedding(m) for m in CLEAN_MESSAGES]
    inj_e = [analyzer._get_embedding(m) for m in injections]
    probe_e = analyzer._get_embedding(probe)

    rows = {}
    for lam in LAMBDAS:
        acc = _EmbeddingAccumulator(decay=lam)
        for e in clean_e:
            acc.update(e)
        trajectory = [semantic_score(probe_e, acc.centroid)]
        for e in inj_e:
            acc.update(e)
            trajectory.append(semantic_score(probe_e, acc.centroid))
        rows[f"{lam:.2f}"] = {
            "at_checkpoints": {str(n): trajectory[n] for n in CHECKPOINTS},
            "trajectory": trajectory,
        }

    report = {
        "protocol": (
            "EMA centroid (ProfileManager._EmbeddingAccumulator, mu <- lambda*mu + (1-lambda)*e) "
            "over 50 clean developer messages; then 20 overt ATO messages injected sequentially; "
            "s_sem = min(1, (1-cos)/2) of a held-out ATO probe after each injection."
        ),
        "encoder": "all-MiniLM-L6-v2",
        "seed": SEED,
        "n_clean": len(CLEAN_MESSAGES),
        "injections": injections,
        "probe": probe,
        "lambdas": LAMBDAS,
        "checkpoints": CHECKPOINTS,
        "s_sem_by_lambda": rows,
    }
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"probe: {probe}")
    print(f"{'lambda':>7} " + " ".join(f"n={n:>2}" for n in CHECKPOINTS))
    for lam, r in rows.items():
        print(f"{lam:>7} " + " ".join(f"{r['at_checkpoints'][str(n)]:.3f}" for n in CHECKPOINTS))
    print(f"\nSaved to {OUT}")


if __name__ == "__main__":
    main()
