"""The full-versus-subset check (TASK-39 AC #3): how far a detector's subset rows sit from its
full-split rows, and why, one change at a time (docs/evaluation-subset.md).

Step 1 (``CHECK_SAMPLE``) tests the sampling and the prevalence correction alone, against the
committed full split (``sample_check``, decision-124). It runs before d1's test-read gate
(decision-128), and the gate file attests its report (decision-118). Steps 2 (``CHECK_CAP``) and 3
(``COMPARISON``) give what the cap with the exclusion, and then the subset threshold, change
(``subset_check``).

Reads ``SweepFile``s only, so it serves any detector and the results page can import it without
the detectors. Everything is counts per cell and digests of files: no id, no text. Derived
fields are properties, so a document read back cannot contradict itself.

The Wilson interval is ``report.Rate.wilson``, the interval the results page already uses, so a
core module imports a display module here: ``Rate`` has no dependency beyond ``evaluation``.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from grooming_eval.data.eval_subset import Group
from grooming_eval.evaluation import Configuration, Slice, SweepFile
from grooming_eval.report import Z_95

CHECK_KIND = "subset-check"
CHECK_SCHEMA = 1
INTERVAL = "wilson"  # report.Rate.wilson
Z = Z_95  # 95% intervals (decision-124)

# --- Step 1: the sample check (decision-124) ---------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class PointCheck:
    """One cell of step 1 against the full split: a configuration, ``max_fpr`` and slice, at
    ``EARLY_ANCHOR`` (``sample_check`` refuses files whose counts differ across anchors, which
    they never should: the threshold does not depend on the anchor). Counts only.

    ``all_positives_reached`` comes from the sampling. ``reported`` marks the full file's
    ``meta.reported`` points (for Sentinel, decision-76's), which alone gate the check.
    ``full_precision`` and ``sample_precision`` (a population estimate, decision-115) are reported,
    never gating.
    """

    configuration: Configuration
    max_fpr: float
    slice: Slice
    reported: bool
    all_positives_reached: bool
    full_tp: int
    full_n_positives: int
    full_fp: int
    full_n_negatives: int
    sample_tp: int
    sample_n_positives: int
    sample_fp: int
    sample_n_negatives: int
    full_precision: float
    sample_precision: float

    @property
    def tp_equal(self) -> bool | None:
        """Whether the true positives are equal; ``None`` unless every positive was reached."""
        raise NotImplementedError

    @property
    def recall_in_interval(self) -> bool:
        """Whether the full split's recall lies in the sample's Wilson interval at ``Z``."""
        raise NotImplementedError

    @property
    def fpr_in_interval(self) -> bool:
        """Whether the full split's false-positive rate lies in the sample's Wilson interval."""
        raise NotImplementedError

    @property
    def passed(self) -> bool:
        """``tp_equal`` when every positive was reached, else ``recall_in_interval``; and
        ``fpr_in_interval`` either way (decision-124)."""
        raise NotImplementedError


@dataclass(frozen=True, slots=True, kw_only=True)
class SettingDifference:
    """A setting on which step 1 differs from the full split, which a correct run never does:
    ``setting`` is one of ``threshold``, ``selection_n_flagged``, ``selection_n_negatives``,
    ``near_tolerance`` or ``near_rule``. Names and numbers only."""

    configuration: Configuration
    max_fpr: float
    setting: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Inputs:
    """What a check was computed from, so a check from a rehearsal or a stale cache cannot pass
    for the real one (decision-118's gate file attests a check document). ``*_sha256`` are each
    sweep file's digest (``sweep_digest``: of the bytes ``write_sweep`` writes); ``realized`` and
    ``realized_ids_sha256`` are the sample's per group, from its sampling. No id."""

    full_sha256: str
    sample_sha256: str
    capped_sha256: str | None
    comparison_sha256: str | None
    realized: Mapping[Group, int]
    realized_ids_sha256: Mapping[Group, str]


@dataclass(frozen=True, slots=True, kw_only=True)
class SampleCheck:
    """Step 1's verdict. ``below_floor`` is the sample's (decision-106)."""

    inputs: Inputs
    differences: tuple[SettingDifference, ...]
    points: tuple[PointCheck, ...]
    below_floor: bool

    @property
    def passed(self) -> bool:
        """No setting differs and every reported point passed (decision-124)."""
        raise NotImplementedError


def sweep_digest(sweep: SweepFile) -> str:
    """SHA-256 of ``sweep`` as ``write_sweep`` writes it, so the digest of a file read back equals
    the digest of the file computed."""
    raise NotImplementedError


def sample_check(full: SweepFile, sample: SweepFile) -> SampleCheck:
    """Compare step 1 (a ``CHECK_SAMPLE`` file) with the full split (a ``FULL_SPLIT`` file) at
    every configuration, ``max_fpr`` and slice. ``n_validation_records`` differs by design and is
    not compared. Raises ``ValueError`` if a file is not the evaluation named, the configurations
    or rates differ, or a file's counts differ across anchors."""
    raise NotImplementedError


# --- Steps 2 and 3: what each change costs ------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class StepChange:
    """From one step to the next, for one configuration, ``max_fpr`` and slice, at
    ``EARLY_ANCHOR``: the counts and the threshold before and after. Counts only."""

    configuration: Configuration
    max_fpr: float
    slice: Slice
    threshold_before: float
    threshold_after: float
    tp_before: int
    tp_after: int
    n_positives_before: int
    n_positives_after: int
    fp_before: int
    fp_after: int
    n_negatives_before: int
    n_negatives_after: int


@dataclass(frozen=True, slots=True, kw_only=True)
class SubsetCheck:
    """The whole check: step 1, the change from step 1 to 2 (the cap and the exclusion together)
    and from step 2 to 3 (the threshold), and the exclusion's size per group: ``(unreadable,
    failed)``, from the capped file's sampling."""

    sample: SampleCheck
    cap_change: tuple[StepChange, ...]
    threshold_change: tuple[StepChange, ...]
    excluded: Mapping[Group, tuple[int, int]]


def subset_check(
    full: SweepFile, sample: SweepFile, capped: SweepFile, comparison: SweepFile
) -> SubsetCheck:
    """``sample_check(full, sample)`` with steps 2 and 3's changes. Raises ``ValueError`` if a
    file is not the evaluation its position names; if ``capped`` and ``comparison`` have different
    samplings; or if the three subset files differ in any group's ``realized`` or
    ``realized_ids_sha256``. That the two capped files left out the same ids is not checkable
    here (files keep no ids, decision-122): it holds because both are built from one ``Sampling``
    (``sentinel_subset.subset_sweep``)."""
    raise NotImplementedError


def check_document(check: SampleCheck | SubsetCheck) -> dict[str, object]:
    """The check as the JSON document committed beside the sweeps: ``CHECK_KIND``,
    ``CHECK_SCHEMA``, ``INTERVAL`` and ``Z``, the reported points it gated on, its inputs, every
    field above and every property's value. No id."""
    raise NotImplementedError


def check_from_document(document: Mapping[str, object]) -> SampleCheck | SubsetCheck:
    """Read ``check_document``'s output back. Raises ``ValueError`` on another kind or schema, and
    if a stored property value differs from the one recomputed from the fields."""
    raise NotImplementedError
