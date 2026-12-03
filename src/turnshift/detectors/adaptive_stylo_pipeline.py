"""Minimal-invasive adaptive + stylometric scoring path.

Call from ``evaluate_method`` / upgrade-eval when SystemConfig (or CLI) enables
adaptive thresholds or stylo fusion. Keeps CompositeScorer untouched.

Contract
--------
Inputs per message: ``message_text``, embedding-residual ``score`` (as today),
optional conversation id for state isolation.

When ``adaptive_threshold='off'`` and ``stylo_alpha=0``:
  e_t == residual score (clipped to [0,1] as r_tilde), alarm == (e_t > 0.60)
  → bit-identical decision bit vs legacy ``predicted_label = score > 0.60``
  for scores already in [0,1] (BehaviorGuard anomaly_score).

Upgrade experiment path MUST pass ``overrides_enabled=False`` at SystemConfig /
evaluate_method (this module does not apply overrides).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from turnshift.detectors.adaptive_threshold import (
    FIXED_TAU_FALLBACK,
    ConversationAdaptiveState,
)
from turnshift.stylometrics import StyloBaseline, fuse_scores

AdaptiveMode = Literal["off", "tau_t", "k_t"]


@dataclass
class AdaptiveStyloConfig:
    adaptive_threshold: AdaptiveMode = "off"
    cusum_z: float = 2.0
    stylo_alpha: float = 0.25
    adaptive_W: int = 5
    fixed_tau: float = FIXED_TAU_FALLBACK
    k_base: float = 0.5
    d_max: float = 5.0


@dataclass
class AdaptiveStyloPipeline:
    """Per-scorer state: stylo baseline + adaptive barrier, keyed by conversation."""

    config: AdaptiveStyloConfig = field(default_factory=AdaptiveStyloConfig)
    _stylo: dict[str, StyloBaseline] = field(default_factory=dict)
    _adapt: dict[str, ConversationAdaptiveState] = field(default_factory=dict)

    def reset(self) -> None:
        self._stylo.clear()
        self._adapt.clear()

    def _stylo_for(self, key: str) -> StyloBaseline:
        if key not in self._stylo:
            self._stylo[key] = StyloBaseline(d_max=self.config.d_max)
        return self._stylo[key]

    def _adapt_for(self, key: str) -> ConversationAdaptiveState:
        if key not in self._adapt:
            self._adapt[key] = ConversationAdaptiveState(
                mode=self.config.adaptive_threshold,
                z=self.config.cusum_z,
                W=self.config.adaptive_W,
                fixed_tau=self.config.fixed_tau,
                k_base=self.config.k_base,
                cusum_h=self.config.fixed_tau,
            )
        return self._adapt[key]

    def step(
        self,
        message_text: str,
        residual_score: float,
        *,
        conversation_id: str = "default",
    ) -> dict[str, Any]:
        """Fuse residual + stylo; apply adaptive barrier; return e_t + alarm."""
        cfg = self.config
        alpha = float(cfg.stylo_alpha)

        if alpha == 0.0 and cfg.adaptive_threshold == "off":
            # Fast path: no stylo state mutation required for bit-identical off mode
            # when alpha=0 — still OK to skip baseline updates.
            e, r_tilde, d_tilde = fuse_scores(residual_score, 0.0, alpha=0.0, d_max=cfg.d_max)
            alarm = e > cfg.fixed_tau
            return {
                "e": e,
                "r_tilde": r_tilde,
                "d_tilde": d_tilde,
                "d_t": 0.0,
                "alarm": alarm,
                "barrier": cfg.fixed_tau,
                "mode": "off",
                "in_warmup": False,
                "diagnostics": {"fast_path": True, "in_warmup": False, "k_t": None},
            }

        stylo = self._stylo_for(conversation_id)
        fused = stylo.fuse(message_text or "", float(residual_score), alpha=alpha)
        e = fused["e"]
        adapt = self._adapt_for(conversation_id)
        barrier, alarm, diag = adapt.barrier_and_alarm(e)
        return {
            "e": e,
            "r_tilde": fused["r_tilde"],
            "d_tilde": fused["d_tilde"],
            "d_t": fused["d_t"],
            "alarm": alarm,
            "barrier": barrier,
            "mode": cfg.adaptive_threshold,
            "in_warmup": bool(diag.get("in_warmup", False)),
            "diagnostics": diag,
        }


def pipeline_from_system_config(system_config: Any) -> AdaptiveStyloPipeline:
    """Build pipeline from SystemConfig (new fields) or a namespace/CLI args object."""
    mode = getattr(system_config, "adaptive_threshold", "off") or "off"
    return AdaptiveStyloPipeline(
        config=AdaptiveStyloConfig(
            adaptive_threshold=mode,
            cusum_z=float(getattr(system_config, "cusum_z", 2.0)),
            stylo_alpha=float(getattr(system_config, "stylo_alpha", 0.25)),
            adaptive_W=int(getattr(system_config, "adaptive_W", 5)),
        )
    )
