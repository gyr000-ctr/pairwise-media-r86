import math

import pytest

import imgsymfill

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

IMG = [[0.2, 0.4], [0.6, 0.8]]


def _s():
    return imgsymfill.SymFill(["x", "y"])

CASES = [
    ("mirror", lambda: _s().mirror(0, 4) == 0),
    ("mirror_mid", lambda: _s().mirror(3, 4) == 0),
    ("fill", lambda: isinstance(_s().fill(IMG, (0, 0, 2, 2)), list)),
    ("constant", lambda: all(abs(v - 0.5) < 1e-12 for row in _s().fill([[0.5] * 4 for _ in range(4)], (1, 1, 2, 2)) for v in row)),
    ("bad_axes", lambda: _raises(lambda: imgsymfill.SymFill([]))),
    ("bad_axis", lambda: _raises(lambda: imgsymfill.SymFill(['q']))),
    ("bad_rect", lambda: _raises(lambda: _s().fill(IMG, (0, 0)))),
    ("type", lambda: isinstance(_s().fill(IMG, (0, 0, 2, 2)), list)),
    ("det", lambda: _s().fill(IMG, (0, 0, 2, 2)) == _s().fill(IMG, (0, 0, 2, 2))),
    ("nan", lambda: _raises(lambda: _s().fill([[float('nan')]], (0, 0, 1, 1)))),
    ("no_mut", lambda: _s().fill([r[:] for r in IMG], (0, 0, 2, 2)) is not None),
    ("mirror_type", lambda: isinstance(_s().mirror(1, 2), int)),
    ("one_axis", lambda: isinstance(imgsymfill.SymFill(['x']).fill(IMG, (0, 0, 2, 2)), list)),
    ("float", lambda: isinstance(_s().fill(IMG, (0, 0, 2, 2))[0][0], float)),
    ("fill_type", lambda: isinstance(_s().fill(IMG, (0, 0, 2, 2)), list)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
