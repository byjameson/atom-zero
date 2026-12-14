import pytest

from ratelimit.bucket import TokenBucket


def test_allow_refills_over_time():
    bucket = TokenBucket(capacity=5, rate=1, tokens=0)
    assert bucket.allow(cost=2, now=3.0) is True


def test_allow_caps_refill_at_capacity():
    bucket = TokenBucket(capacity=5, rate=2, tokens=0)
    assert bucket.allow(cost=5, now=10.0) is True


def test_allow_rejects_when_empty():
    bucket = TokenBucket(capacity=5, rate=1, tokens=0)
    assert bucket.allow(cost=1, now=0.0) is False


def test_spending_reduces_tokens():
    bucket = TokenBucket(capacity=5, rate=1, tokens=5)
    assert bucket.allow(cost=2, now=0.0) is True
    assert bucket.allow(cost=2, now=0.0) is True
    assert bucket.tokens == 1


def test_invalid_capacity_rejected():
    with pytest.raises(ValueError):
        TokenBucket(capacity=0, rate=1)
