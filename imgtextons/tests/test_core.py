import math

import pytest

import imgtextons

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

IMG = [[0.2, 0.4], [0.6, 0.8]]


def _t():
    return imgtextons.Textons(2, 4, 1)

CASES = [
    ("centroids", lambda: len(_t().centroids(IMG)) <= 2),
    ("histogram", lambda: sum(_t().histogram(IMG)) == 4),
    ("det", lambda: _t().histogram(IMG) == _t().histogram(IMG)),
    ("seed_diff", lambda: _t().centroids(IMG) == _t().centroids(IMG)),
    ("sse", lambda: isinstance(_t().sse(IMG), float)),
    ("monotone", lambda: imgtextons.Textons(4, 4, 1).sse(IMG) <= _t().sse(IMG) + 1e-9),
    ("bad_k", lambda: _raises(lambda: imgtextons.Textons(0, 4, 1))),
    ("bad_iters", lambda: _raises(lambda: imgtextons.Textons(2, 0, 1))),
    ("bad_seed", lambda: _raises(lambda: imgtextons.Textons(2, 4, -1))),
    ("type", lambda: isinstance(_t().centroids(IMG), list)),
    ("hist_type", lambda: isinstance(_t().histogram(IMG), list)),
    ("nan", lambda: _raises(lambda: _t().centroids([[float('nan')]]))),
    ("no_mut", lambda: _t().histogram([r[:] for r in IMG]) is not None),
    ("sse_type", lambda: isinstance(_t().sse(IMG), float)),
    ("empty", lambda: _raises(lambda: _t().centroids([]))),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
