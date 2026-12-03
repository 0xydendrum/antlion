from toy.core import clamp, total


def test_clamp_inside():
    assert clamp(5, 0, 10) == 5


def test_clamp_low():
    assert clamp(-3, 0, 10) == 0


def test_clamp_high():
    assert clamp(15, 0, 10) == 10


def test_total_basic():
    assert total([1, 2, 3], 10) == 6


def test_total_clipped():
    assert total([-5, 20, 3], 10) == 13


def test_total_empty():
    assert total([], 10) == 0
