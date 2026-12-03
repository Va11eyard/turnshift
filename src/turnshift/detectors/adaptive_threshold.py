"""Adaptive barriers for TurnShift residual streams (Ren Zu redo).

FATAL fix: do NOT use SEM decay τ_t = μ0 + z·σ0/√t as a per-observation barrier.

Corrected Shewhart-style barrier (PRIMARY, this sprint):
    τ = μ0 + z · σ0
where μ0, σ0 are FREEZEDs after the first W in-control scores of the conversation.
σ0==0 → explicit fallback to fixed_tau (default 0.60), logged in diagnostics.

Optional variant (documented, not default):
    τ = μ0 + z · σ0 · √(1 + 1/W)

Warmup: first W messages calibrate only; they are excluded from the metric pool
by callers (see ``in_warmup`` on diagnostics).

k_t (Sparks-inspired) remains available but parked for redo until retuned.
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

import numpy as np

FIXED_TAU_FALLBACK = 0.60
DEFAULT_Z = 2.0
DEFAULT_W = 5

# "shewhart" | "prediction"  (prediction = μ0 + z σ0 √(1+1/W))
DEFAULT_BARRIER_FORMULA = "shewhart"


def barrier_frozen(
    mu0: float,
    sigma0: float,
    *,
    z: float = DEFAULT_Z,
    W: int = DEFAULT_W,
    formula: str = DEFAULT_BARRIER_FORMULA,
    fixed_tau_fallback: float = FIXED_TAU_FALLBACK,
) -> tuple[float, bool]:
    """Return (barrier, used_fallback).

    No √t decay. μ0/σ0 must already be frozen by the caller after W.
    """
    if sigma0 is None or (isinstance(sigma0, float) and math.isnan(sigma0)) or float(sigma0) == 0.0:
        return float(fixed_tau_fallback), True
    if formula == "prediction":
        scale = math.sqrt(1.0 + 1.0 / max(int(W), 1))
        return float(mu0) + float(z) * float(sigma0) * scale, False
    # shewhart
    return float(mu0) + float(z) * float(sigma0), False


# Back-compat alias used by older tests — now Shewhart (NO /√t).
def tau_t(
    mu0: float,
    sigma0: float,
    t: int | float = 1,
    z: float = DEFAULT_Z,
    fixed_tau_fallback: float = FIXED_TAU_FALLBACK,
    W: int = DEFAULT_W,
    formula: str = DEFAULT_BARRIER_FORMULA,
) -> float:
    """Deprecated name: constant frozen barrier (ignores t for the decision level)."""
    b, _ = barrier_frozen(
        mu0, sigma0, z=z, W=W, formula=formula, fixed_tau_fallback=fixed_tau_fallback
    )
    return b


def kt_adaptive(
    k_base: float,
    sigma_hat: float,
    sigma_ref: float,
    k_min_ratio: float = 0.25,
    k_max_ratio: float = 2.0,
) -> float:
    if (
        sigma_ref is None
        or sigma_hat is None
        or (isinstance(sigma_ref, float) and math.isnan(sigma_ref))
        or (isinstance(sigma_hat, float) and math.isnan(sigma_hat))
        or float(sigma_ref) == 0.0
    ):
        return float(k_base)
    ratio = float(sigma_hat) / float(sigma_ref)
    ratio = max(float(k_min_ratio), min(float(k_max_ratio), ratio))
    return float(k_base) * ratio


def calibrate_mu_sigma(
    scores: Sequence[float] | Iterable[float],
    W: int = DEFAULT_W,
) -> tuple[float, float]:
    arr = np.asarray(list(scores)[: max(int(W), 0)], dtype=float)
    if arr.size == 0:
        return 0.0, 0.0
    mu0 = float(np.mean(arr))
    if arr.size < 2:
        return mu0, 0.0
    sigma0 = float(np.std(arr, ddof=1))
    if math.isnan(sigma0):
        sigma0 = 0.0
    return mu0, sigma0


class ConversationAdaptiveState:
    """Per-conversation running state for frozen Shewhart barrier / k_t."""

    def __init__(
        self,
        *,
        mode: str = "off",
        z: float = DEFAULT_Z,
        W: int = DEFAULT_W,
        fixed_tau: float = FIXED_TAU_FALLBACK,
        k_base: float = 0.5,
        k_min_ratio: float = 0.25,
        k_max_ratio: float = 2.0,
        cusum_h: float = FIXED_TAU_FALLBACK,
        barrier_formula: str = DEFAULT_BARRIER_FORMULA,
    ) -> None:
        self.mode = mode
        self.z = float(z)
        self.W = int(W)
        self.fixed_tau = float(fixed_tau)
        self.k_base = float(k_base)
        self.k_min_ratio = float(k_min_ratio)
        self.k_max_ratio = float(k_max_ratio)
        self.cusum_h = float(cusum_h)
        self.barrier_formula = barrier_formula
        self._warmup: list[float] = []
        self.mu0: float | None = None
        self.sigma0: float | None = None
        self.frozen_barrier: float | None = None
        self.used_sigma0_fallback: bool = False
        self.t: int = 0
        self.s_cusum: float = 0.0
        self._recent: list[float] = []
        self._k_t_values: list[float] = []

    def barrier_and_alarm(self, score: float) -> tuple[float, bool, dict]:
        e = float(score)
        self.t += 1
        self._recent.append(e)

        # Fixed-τ path: never treat messages as warmup (warmup is barrier-calibration only).
        if self.mode in ("off", None):
            barrier = self.fixed_tau
            alarm = e > barrier
            diag = {
                "t": self.t,
                "mode": self.mode,
                "e": e,
                "in_warmup": False,
                "barrier": barrier,
                "alarm": alarm,
                "k_t": None,
                "used_sigma0_fallback": False,
            }
            return barrier, alarm, diag

        in_warmup = self.t <= self.W

        if in_warmup:
            self._warmup.append(e)
            if self.t == self.W:
                self.mu0, self.sigma0 = calibrate_mu_sigma(self._warmup, W=self.W)
                self.frozen_barrier, self.used_sigma0_fallback = barrier_frozen(
                    self.mu0,
                    self.sigma0,
                    z=self.z,
                    W=self.W,
                    formula=self.barrier_formula,
                    fixed_tau_fallback=self.fixed_tau,
                )
            # Warmup: no alarm counted; barrier not yet active for metrics.
            barrier = self.frozen_barrier if self.frozen_barrier is not None else self.fixed_tau
            diag = {
                "t": self.t,
                "mode": self.mode,
                "e": e,
                "in_warmup": True,
                "barrier": barrier,
                "alarm": False,
                "k_t": None,
                "used_sigma0_fallback": self.used_sigma0_fallback,
                "mu0": self.mu0,
                "sigma0": self.sigma0,
            }
            return barrier, False, diag

        # Post-warmup: require frozen calibration
        if self.mu0 is None or self.frozen_barrier is None:
            self.mu0, self.sigma0 = calibrate_mu_sigma(self._warmup or self._recent[: self.W], W=self.W)
            self.frozen_barrier, self.used_sigma0_fallback = barrier_frozen(
                self.mu0,
                self.sigma0,
                z=self.z,
                W=self.W,
                formula=self.barrier_formula,
                fixed_tau_fallback=self.fixed_tau,
            )

        diag: dict = {
            "t": self.t,
            "mode": self.mode,
            "e": e,
            "in_warmup": False,
            "mu0": self.mu0,
            "sigma0": self.sigma0,
            "used_sigma0_fallback": self.used_sigma0_fallback,
        }

        if self.mode == "off" or self.mode is None:
            barrier = self.fixed_tau
            alarm = e > barrier
            diag.update({"barrier": barrier, "alarm": alarm, "k_t": None})
            return barrier, alarm, diag

        if self.mode in ("tau_t", "barrier", "shewhart"):
            barrier = float(self.frozen_barrier)
            alarm = e > barrier
            diag.update({"barrier": barrier, "alarm": alarm, "k_t": None, "formula": self.barrier_formula})
            return barrier, alarm, diag

        if self.mode == "k_t":
            if len(self._recent) >= 2:
                sigma_hat = float(np.std(self._recent[-max(self.W, 2) :], ddof=1))
            else:
                sigma_hat = float(self.sigma0 or 0.0)
            if math.isnan(sigma_hat):
                sigma_hat = 0.0
            sigma_ref = float(self.sigma0) if self.sigma0 not in (0.0, None) else (sigma_hat or 1.0)
            k_t = kt_adaptive(
                self.k_base,
                sigma_hat,
                sigma_ref,
                k_min_ratio=self.k_min_ratio,
                k_max_ratio=self.k_max_ratio,
            )
            self._k_t_values.append(k_t)
            self.s_cusum = max(0.0, self.s_cusum + e - k_t)
            alarm = self.s_cusum > self.cusum_h
            diag.update(
                {
                    "k_t": k_t,
                    "sigma_hat": sigma_hat,
                    "sigma_ref": sigma_ref,
                    "s_cusum": self.s_cusum,
                    "barrier": self.cusum_h,
                    "alarm": alarm,
                }
            )
            return self.s_cusum, alarm, diag

        raise ValueError(f"Unknown adaptive mode: {self.mode!r}")
