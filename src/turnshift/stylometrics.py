"""Lightweight stylometric features for TurnShift residual fusion.

English clitics / contraction list used by ``contraction_frequency``
(case-insensitive whole-token match after light punctuation strip):

    'll, 've, 're, 'd, 'm, 's, n't,
    i'm, i've, i'll, i'd,
    you're, you've, you'll, you'd,
    he's, she's, it's, that's, what's, who's, where's, there's, here's,
    we're, we've, we'll, we'd,
    they're, they've, they'll, they'd,
    isn't, aren't, wasn't, weren't, haven't, hasn't, hadn't,
    don't, doesn't, didn't, can't, couldn't, wouldn't, shouldn't,
    won't, mustn't, ain't, let's, y'all, o'clock

Features (deterministic extractors):
  - sentence_length: mean tokens per sentence
  - punctuation_entropy: Shannon entropy over punctuation-character counts
  - casing_ratio: uppercase letters / max(letters, 1)
  - contraction_frequency: contraction tokens / max(tokens, 1)

Fusion:
  Maintain a running mean/std baseline over feature vectors.
  d_t = L2 norm of per-dim z-scores; clip to d_max (default 5).
  d_tilde = d_t / d_max
  r_tilde = clip(residual_score, 0, 1)
  e = (1 - α) * r_tilde + α * d_tilde
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Sequence

import numpy as np

FEATURE_NAMES: tuple[str, ...] = (
    "sentence_length",
    "punctuation_entropy",
    "casing_ratio",
    "contraction_frequency",
)

D_MAX_DEFAULT = 5.0

# English clitics / contracted forms (lowercase). Documented in module docstring.
CONTRACTIONS: frozenset[str] = frozenset(
    {
        "'ll",
        "'ve",
        "'re",
        "'d",
        "'m",
        "'s",
        "n't",
        "i'm",
        "i've",
        "i'll",
        "i'd",
        "you're",
        "you've",
        "you'll",
        "you'd",
        "he's",
        "she's",
        "it's",
        "that's",
        "what's",
        "who's",
        "where's",
        "there's",
        "here's",
        "we're",
        "we've",
        "we'll",
        "we'd",
        "they're",
        "they've",
        "they'll",
        "they'd",
        "isn't",
        "aren't",
        "wasn't",
        "weren't",
        "haven't",
        "hasn't",
        "hadn't",
        "don't",
        "doesn't",
        "didn't",
        "can't",
        "couldn't",
        "wouldn't",
        "shouldn't",
        "won't",
        "mustn't",
        "ain't",
        "let's",
        "y'all",
        "o'clock",
    }
)

_SENT_SPLIT = re.compile(r"[.!?]+")
_WORD = re.compile(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?|'[A-Za-z]+|n't")
_PUNCT = re.compile(r"[^\w\s]", re.UNICODE)


def _tokenize(text: str) -> list[str]:
    return [m.group(0).lower() for m in _WORD.finditer(text or "")]


def sentence_length(text: str) -> float:
    """Mean tokens per sentence (deterministic). Empty → 0.0."""
    text = text or ""
    parts = [p.strip() for p in _SENT_SPLIT.split(text) if p.strip()]
    if not parts:
        toks = _tokenize(text)
        return float(len(toks)) if toks else 0.0
    lengths = [len(_tokenize(p)) for p in parts]
    return float(sum(lengths) / len(lengths))


def punctuation_entropy(text: str) -> float:
    """Shannon entropy (bits) over punctuation character multiset."""
    text = text or ""
    chars = _PUNCT.findall(text)
    if not chars:
        return 0.0
    # Count unique punctuation glyphs
    counts: dict[str, int] = {}
    for c in chars:
        counts[c] = counts.get(c, 0) + 1
    total = float(sum(counts.values()))
    ent = 0.0
    for n in counts.values():
        p = n / total
        ent -= p * math.log(p, 2)
    return float(ent)


def casing_ratio(text: str) -> float:
    """Uppercase letters / max(total letters, 1)."""
    text = text or ""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    upper = sum(1 for c in letters if c.isupper())
    return float(upper) / float(len(letters))


def contraction_frequency(text: str) -> float:
    """Fraction of tokens that are English clitics / contractions."""
    toks = _tokenize(text or "")
    if not toks:
        return 0.0
    hits = sum(1 for t in toks if t in CONTRACTIONS)
    return float(hits) / float(len(toks))


def extract_features(text: str) -> np.ndarray:
    """Deterministic 4-D feature vector in FEATURE_NAMES order."""
    return np.asarray(
        [
            sentence_length(text),
            punctuation_entropy(text),
            casing_ratio(text),
            contraction_frequency(text),
        ],
        dtype=float,
    )


def fuse_scores(
    r: float,
    d_t: float,
    alpha: float,
    d_max: float = D_MAX_DEFAULT,
) -> tuple[float, float, float]:
    """Return (e, r_tilde, d_tilde) with e = (1-α) r_tilde + α d_tilde."""
    r_tilde = float(min(1.0, max(0.0, float(r))))
    d_max = float(d_max) if float(d_max) > 0 else D_MAX_DEFAULT
    d_clip = min(float(d_t), d_max)
    d_tilde = d_clip / d_max
    alpha = float(alpha)
    e = (1.0 - alpha) * r_tilde + alpha * d_tilde
    return float(e), r_tilde, float(d_tilde)


@dataclass
class StyloBaseline:
    """Running mean/std baseline; d_t = L2 z-distance, clipped to d_max."""

    d_max: float = D_MAX_DEFAULT
    _n: int = 0
    _mean: np.ndarray = field(default_factory=lambda: np.zeros(len(FEATURE_NAMES), dtype=float))
    _m2: np.ndarray = field(default_factory=lambda: np.zeros(len(FEATURE_NAMES), dtype=float))

    def update_and_distance(self, feats: np.ndarray) -> float:
        """Welford update then L2 z-distance of *current* feats vs prior baseline.

        For the first observation, std is undefined → d_t = 0 (no false alarm from cold start).
        Distance uses statistics *before* incorporating the current point when n>=1
        after previous updates; on the very first point returns 0 and seeds baseline.
        """
        x = np.asarray(feats, dtype=float).reshape(-1)
        if x.size != len(FEATURE_NAMES):
            raise ValueError(f"expected {len(FEATURE_NAMES)} features, got {x.size}")

        if self._n == 0:
            self._n = 1
            self._mean = x.copy()
            self._m2 = np.zeros_like(x)
            return 0.0

        # Distance vs current baseline (pre-update)
        d_t = self.distance(x)

        # Welford update
        self._n += 1
        delta = x - self._mean
        self._mean = self._mean + delta / self._n
        delta2 = x - self._mean
        self._m2 = self._m2 + delta * delta2
        return d_t

    def distance(self, feats: np.ndarray) -> float:
        x = np.asarray(feats, dtype=float).reshape(-1)
        if self._n < 2:
            return 0.0
        var = self._m2 / (self._n - 1)
        std = np.sqrt(np.maximum(var, 0.0))
        # Avoid div-by-zero: dims with std==0 contribute 0
        z = np.zeros_like(x)
        mask = std > 0
        z[mask] = (x[mask] - self._mean[mask]) / std[mask]
        d = float(np.linalg.norm(z))
        if math.isnan(d):
            return 0.0
        return min(d, float(self.d_max))

    def fuse(self, text: str, residual_score: float, alpha: float) -> dict:
        feats = extract_features(text)
        d_t = self.update_and_distance(feats)
        e, r_tilde, d_tilde = fuse_scores(residual_score, d_t, alpha, d_max=self.d_max)
        return {
            "features": feats,
            "d_t": d_t,
            "d_tilde": d_tilde,
            "r_tilde": r_tilde,
            "e": e,
            "alpha": float(alpha),
        }
