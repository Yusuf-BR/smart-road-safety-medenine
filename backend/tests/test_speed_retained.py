"""Retained speed = max(speed limit, V85) (CR-05)."""

from app.services.speed import retained_speed


def test_limit_above_v85_uses_limit():
    assert retained_speed(90, 75) == 90


def test_v85_above_limit_uses_v85():
    assert retained_speed(50, 70) == 70


def test_equal_values_return_that_value():
    assert retained_speed(80, 80) == 80


def test_missing_v85_returns_the_limit():
    assert retained_speed(90, None) == 90


def test_missing_limit_returns_the_v85():
    assert retained_speed(None, 75) == 75


def test_both_missing_returns_none():
    """No retained speed: the score redistributes the speed weight."""
    assert retained_speed(None, None) is None
