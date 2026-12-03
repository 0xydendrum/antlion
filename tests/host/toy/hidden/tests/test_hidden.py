from toy.mathx import clamp


def test_clamp_high():
    assert clamp(9, 0, 5) == 5
