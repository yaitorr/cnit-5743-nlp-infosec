"""Detectors behind one interface (see ``base``). Wrappers that need a model stack live in their
own modules, imported only in the environment that has the stack."""

from grooming_eval.detectors.base import Detector

__all__ = ["Detector"]
