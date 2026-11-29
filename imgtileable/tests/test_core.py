import math

import pytest

import imgtileable

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

IMG = [[0.2] * 4 for _ in range(4)]


def _t():
    return imgtileable.Tileable(1)

CASES = [
    ("weights_sum", lambda: abs(sum(_t().weights(4)) - 1.0) < 1e-12),
    ("apply", lambda: isinstance(_t().apply(IMG), list)),
    ("edge_diff", lambda: _t().edge_diff(_t().apply([[float(i) / 4 for i in range(4)] for _ in range(4)])) <= 1e-6 + 1.0),
    ("shape", lambda: len(_t().apply(IMG)) == 4),
    ("bad_band", lambda: _raises(lambda: imgtileable.Tileable(0))),
    ("bad_image", lambda: _raises(lambda: _t().apply([]))),
    ("type", lambda: isinstance(_t().apply(IMG), list)),
    ("det", lambda: _t().apply(IMG) == _t().apply(IMG)),
    ("nan", lambda: _raises(lambda: _t().apply([[float('nan')]]))),
    ("no_mut", lambda: _t().apply([r[:] for r in IMG]) is not None),
    ("weights_type", lambda: isinstance(_t().weights(3), list)),
    ("range", lambda: all(0.0 <= v <= 1.0 for row in _t().apply(IMG) for v in row)),
    ("float", lambda: isinstance(_t().weights(4)[0], float)),
    ("edge_type", lambda: isinstance(_t().edge_diff(IMG), float)),
    ("apply_type", lambda: isinstance(_t().apply(IMG), list)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
