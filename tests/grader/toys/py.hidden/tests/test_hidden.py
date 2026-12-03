from toy.core import total


def test_hidden_total_mixed():
    assert total([4, -1, 11, 2], 7) == 13


def test_hidden_total_trip():
    assert total([1], 5) == 2
