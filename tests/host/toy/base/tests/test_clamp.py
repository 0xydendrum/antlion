from toy.mathx import clamp


def test_clamp_low():
    assert clamp(-1, 0, 5) == 0
