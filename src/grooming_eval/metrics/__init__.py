"""Evaluation metrics: latency-weighted F1, detection-rate curves and their threshold (TASK-10), and
where first flags land against chance (TASK-28)."""

from grooming_eval.metrics.latency import (
    DEFAULT_P,
    DetectionCurve,
    FlagRates,
    LatencyF1,
    OperatingPoint,
    PopulationEstimate,
    detection_curve,
    flag_rate_by_k,
    latency_f1,
    latency_penalty,
    p_from_anchor,
    population_estimate,
    population_estimate_from_counts,
    reviews_per_thousand,
    speed,
    speed_from_counts,
    threshold_at_fpr,
    threshold_from_maxima,
)
from grooming_eval.metrics.placement import FlagPlacement, flag_placement

__all__ = [
    "DEFAULT_P",
    "DetectionCurve",
    "FlagPlacement",
    "FlagRates",
    "LatencyF1",
    "OperatingPoint",
    "PopulationEstimate",
    "detection_curve",
    "flag_placement",
    "flag_rate_by_k",
    "latency_f1",
    "latency_penalty",
    "p_from_anchor",
    "population_estimate",
    "population_estimate_from_counts",
    "reviews_per_thousand",
    "speed",
    "speed_from_counts",
    "threshold_at_fpr",
    "threshold_from_maxima",
]
