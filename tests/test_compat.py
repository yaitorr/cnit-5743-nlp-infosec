"""The environment A/B shims in ``grooming_eval.compat``, on fake encoders (no Sentinel needed).

The real encoders are exercised in each environment by tests/test_spike_b_compare.py; these pin the
choice itself, so a shim that picked the wrong method would fail here, in CI.
"""

import pytest

from grooming_eval.compat import MISSING_ENCODER_PATH_ERRORS, encoder_inputs


class EncoderV3:
    """sentence-transformers 3: ``tokenize`` only."""

    def tokenize(self, texts):
        return {"via": "tokenize", "texts": texts}


class EncoderV6(EncoderV3):
    """sentence-transformers 6: ``preprocess``, with ``tokenize`` kept as a deprecated alias."""

    def preprocess(self, texts):
        return {"via": "preprocess", "texts": texts}

    def tokenize(self, texts):
        raise AssertionError("deprecated in sentence-transformers 6; encode uses preprocess")


@pytest.mark.parametrize(
    ("encoder", "via"), [(EncoderV3(), "tokenize"), (EncoderV6(), "preprocess")]
)
def test_encoder_inputs_uses_the_method_encode_uses(encoder, via):
    assert encoder_inputs(encoder, ["a", "b"]) == {"via": via, "texts": ["a", "b"]}


def test_a_preprocess_attribute_that_is_not_set_falls_back_to_tokenize():
    encoder = EncoderV3()
    encoder.preprocess = None
    assert encoder_inputs(encoder, ["a"])["via"] == "tokenize"


def test_an_object_that_is_no_encoder_is_refused_loudly():
    with pytest.raises(AttributeError, match="tokenize"):
        encoder_inputs(object(), ["a"])


@pytest.mark.parametrize("error", [ValueError, FileNotFoundError])
def test_both_versions_missing_path_errors_are_covered(error):
    with pytest.raises(MISSING_ENCODER_PATH_ERRORS):
        raise error("Path artifacts/models/x not found")


def test_an_unrelated_error_is_not_swallowed():
    with pytest.raises(PermissionError):
        with pytest.raises(MISSING_ENCODER_PATH_ERRORS):
            raise PermissionError("denied")
