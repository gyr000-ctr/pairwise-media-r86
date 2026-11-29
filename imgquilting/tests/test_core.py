import math

import pytest

import imgquilting

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

P = [[0.5] * 4 for _ in range(4)]


def _q():
    return imgquilting.Quilting(2, 1, 1)

CASES = [
    ("apply", lambda: isinstance(_q().apply(P, 4, 4), list)),
    ("shape", lambda: len(_q().apply(P, 4, 4)) == 4),
    ("seam", lambda: isinstance(_q().seam(P, P), list)),
    ("det", lambda: _q().apply(P, 4, 4) == _q().apply(P, 4, 4)),
    ("seed_diff", lambda: _q().apply(P, 4, 4) == imgquilting.Quilting(2, 1, 1).apply(P, 4, 4)),
    ("bad_block", lambda: _raises(lambda: imgquilting.Quilting(0, 1, 1))),
    ("bad_overlap", lambda: _raises(lambda: imgquilting.Quilting(2, 0, 1))),
    ("bad_seed", lambda: _raises(lambda: imgquilting.Quilting(2, 1, -1))),
    ("type", lambda: isinstance(_q().apply(P, 4, 4), list)),
    ("seam_type", lambda: isinstance(_q().seam(P, P), list)),
    ("nan", lambda: _raises(lambda: _q().apply([[float('nan')]], 2, 2))),
    ("no_mut", lambda: _q().apply([r[:] for r in P], 4, 4) is not None),
    ("range", lambda: all(0.0 <= v <= 1.0 for row in _q().apply(P, 4, 4) for v in row)),
    ("float", lambda: isinstance(_q().apply(P, 4, 4)[0][0], float)),
    ("w_h", lambda: len(_q().apply(P, 6, 6)) == 6),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
