from run_buddy.jobs.sync_library.lookup_tempo.fetch_bpm import fetch_bpm
from run_buddy.shared.tempo import parse_estimate


class Stub:
    def __init__(self, value=None, boom=False):
        self.value, self.boom = value, boom

    def lookup_bpm(self, title, artist):
        if self.boom:
            raise RuntimeError("down")
        return self.value


def test_first_provider_with_answer_wins():
    assert fetch_bpm([("a", Stub(170.0)), ("b", Stub(90.0))], "t", "x") == (170.0, "a")


def test_failing_or_empty_provider_falls_through():
    chain = [("a", Stub(boom=True)), ("b", Stub(None)), ("c", Stub(160.0))]
    assert fetch_bpm(chain, "t", "x") == (160.0, "c")


def test_no_providers_or_no_answer():
    assert fetch_bpm([], "t", "x") == (None, None)
    assert fetch_bpm([("a", Stub(None))], "t", "x") == (None, None)


def test_parse_estimate_accepts_confident_in_range():
    assert parse_estimate('{"bpm": 128, "confidence": "high"}') == 128.0


def test_parse_estimate_rejects_low_confidence_null_garbage_and_range():
    assert parse_estimate('{"bpm": 128, "confidence": "low"}') is None
    assert parse_estimate('{"bpm": null, "confidence": "high"}') is None
    assert parse_estimate("no idea") is None
    assert parse_estimate('{"bpm": 999, "confidence": "high"}') is None
    assert parse_estimate('{"bpm": "fast", "confidence": "high"}') is None
