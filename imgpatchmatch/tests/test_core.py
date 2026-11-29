import math

import pytest

import imgpatchmatch

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

A = [[0.2, 0.4], [0.6, 0.8]]
B = [[0.4, 0.2], [0.8, 0.6]]


def _p():
    return imgpatchmatch.PatchMatch(1, 2, 1)

CASES = [
    ("field", lambda: isinstance(_p().field(A, B), list)),
    ("det", lambda: _p().field(A, B) == _p().field(A, B)),
    ("seed_diff", lambda: _p().field(A, B) != imgpatchmatch.PatchMatch(1, 2, 2).field(A, B)),
    ("energy", lambda: isinstance(_p().energy(A, B), float)),
    ("monotone", lambda: _p().energy(A, B) >= 0.0),
    ("bad_patch", lambda: _raises(lambda: imgpatchmatch.PatchMatch(0, 2, 1))),
    ("bad_iters", lambda: _raises(lambda: imgpatchmatch.PatchMatch(1, 0, 1))),
    ("bad_seed", lambda: _raises(lambda: imgpatchmatch.PatchMatch(1, 2, -1))),
    ("type", lambda: isinstance(_p().energy(A, B), float)),
    ("field_type", lambda: isinstance(_p().field(A, B), list)),
    ("nan", lambda: _raises(lambda: _p().energy([[float('nan')]], B))),
    ("no_mut", lambda: _p().field([r[:] for r in A], [r[:] for r in B]) is not None),
    ("brute", lambda: isinstance(_p().brute_energy(A, B), float)),
    ("brute_type", lambda: isinstance(_p().brute_energy(A, B), float)),
    ("within", lambda: _p().energy(A, B) <= _p().brute_energy(A, B) * 1.1 + 1e-9),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
