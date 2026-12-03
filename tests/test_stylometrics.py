"""Unit tests for stylometric extractors and fusion."""

from __future__ import annotations

import numpy as np
import pytest

from turnshift.stylometrics import (
    StyloBaseline,
    contraction_frequency,
    extract_features,
    fuse_scores,
    sentence_length,
)


def test_extractors_deterministic():
    text = "Hello there! I'm fine — you're great. What's up?"
    a = extract_features(text)
    b = extract_features(text)
    assert np.allclose(a, b)
    assert a.shape == (4,)
    # Contraction frequency should be > 0 for this text
    assert contraction_frequency(text) > 0.0
    assert sentence_length(text) > 0.0


def test_alpha_zero_equals_r_tilde():
    e, r_tilde, d_tilde = fuse_scores(r=0.42, d_t=3.0, alpha=0.0, d_max=5.0)
    assert e == pytest.approx(r_tilde)
    assert e == pytest.approx(0.42)


def test_alpha_one_equals_d_tilde():
    e, r_tilde, d_tilde = fuse_scores(r=0.42, d_t=2.5, alpha=1.0, d_max=5.0)
    assert e == pytest.approx(d_tilde)
    assert e == pytest.approx(2.5 / 5.0)


def test_d_t_clipped_at_d_max():
    e, _, d_tilde = fuse_scores(r=0.0, d_t=99.0, alpha=1.0, d_max=5.0)
    assert d_tilde == pytest.approx(1.0)
    assert e == pytest.approx(1.0)


def test_baseline_fuse_alpha_zero_matches_residual():
    base = StyloBaseline(d_max=5.0)
    # Seed with a few messages
    for t in ["hello world.", "another sentence here!", "third one."]:
        base.fuse(t, residual_score=0.1, alpha=0.0)
    out = base.fuse("totally different STYLE!!!", residual_score=0.77, alpha=0.0)
    assert out["e"] == pytest.approx(0.77)
    assert out["r_tilde"] == pytest.approx(0.77)
