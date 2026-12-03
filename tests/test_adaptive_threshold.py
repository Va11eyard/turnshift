"""Unit tests for corrected Shewhart barrier / k_t helpers."""

from __future__ import annotations

import math

import numpy as np
import pytest

from turnshift.detectors.adaptive_threshold import (
    barrier_frozen,
    calibrate_mu_sigma,
    kt_adaptive,
    tau_t,
)


def test_tau_t_at_t1_equals_mu_plus_z_sigma():
    mu0, sigma0, z = 0.4, 0.2, 2.0
    assert tau_t(mu0, sigma0, t=1, z=z) == pytest.approx(mu0 + z * sigma0)


def test_barrier_independent_of_t_no_sem_decay():
    """FATAL fix: barrier must NOT shrink as 1/sqrt(t)."""
    mu0, sigma0, z = 0.5, 0.3, 2.0
    expected = mu0 + z * sigma0
    for t in [1, 4, 9, 16, 25, 100]:
        assert tau_t(mu0, sigma0, t, z=z) == pytest.approx(expected)
    b, fb = barrier_frozen(mu0, sigma0, z=z, formula="shewhart")
    assert not fb
    assert b == pytest.approx(expected)


def test_prediction_formula_variant():
    mu0, sigma0, z, W = 0.5, 0.3, 2.0, 5
    b, fb = barrier_frozen(mu0, sigma0, z=z, W=W, formula="prediction")
    assert not fb
    assert b == pytest.approx(mu0 + z * sigma0 * math.sqrt(1.0 + 1.0 / W))


def test_tau_t_sigma0_zero_returns_fixed_fallback():
    assert tau_t(0.4, 0.0, t=10, z=2.0, fixed_tau_fallback=0.60) == 0.60
    assert tau_t(0.4, float("nan"), t=10, z=2.0, fixed_tau_fallback=0.60) == 0.60
    b, fb = barrier_frozen(0.4, 0.0, fixed_tau_fallback=0.60)
    assert fb and b == 0.60


def test_tau_t_no_nans():
    for t in range(0, 50):
        v = tau_t(0.3, 0.1, t=t, z=2.0)
        assert not math.isnan(v)
        assert math.isfinite(v)


def test_kt_adaptive_clips_ratio():
    assert kt_adaptive(0.5, sigma_hat=10.0, sigma_ref=1.0, k_max_ratio=2.0) == pytest.approx(1.0)
    assert kt_adaptive(0.5, sigma_hat=0.01, sigma_ref=1.0, k_min_ratio=0.25) == pytest.approx(0.125)
    assert kt_adaptive(0.5, sigma_hat=1.0, sigma_ref=0.0) == pytest.approx(0.5)


def test_calibrate_mu_sigma_first_W():
    scores = [0.1, 0.2, 0.3, 0.4, 0.5, 0.9]
    mu, sig = calibrate_mu_sigma(scores, W=5)
    assert mu == pytest.approx(float(np.mean(scores[:5])))
    assert sig == pytest.approx(float(np.std(scores[:5], ddof=1)))
