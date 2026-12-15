"""Exhaustive checks of the modular arithmetic on small moduli."""

import random

import pytest

PRIMES = [(4, 11), (5, 23), (5, 31)]


def bits(p):
    return p.bit_length()


@pytest.mark.parametrize("n,p", PRIMES)
def test_mod_add_const(qs, n, p):
    t = qs.QDay.Tests
    for c in range(p):
        for x in range(p):
            assert t.RunModAddConst(n, p, c, x, True) == (x + c) % p
            assert t.RunModAddConst(n, p, c, x, False) == x


@pytest.mark.parametrize("n,p", PRIMES)
def test_mod_add(qs, n, p):
    t = qs.QDay.Tests
    for x in range(p):
        for y in range(p):
            assert t.RunModAdd(n, p, x, y) == (x, (x + y) % p)


@pytest.mark.parametrize("n,p", PRIMES)
def test_neg_double_halve(qs, n, p):
    t = qs.QDay.Tests
    half = pow(2, -1, p)
    for x in range(p):
        assert t.RunModNeg(n, p, x) == (-x) % p
        assert t.RunModDouble(n, p, x, False) == (2 * x) % p
        assert t.RunModDouble(n, p, x, True) == (x * half) % p
        assert t.RunControlledHalve(n, p, x, True) == (x * half) % p
        assert t.RunControlledHalve(n, p, x, False) == x


@pytest.mark.parametrize("n,p", PRIMES)
def test_mod_mul_add(qs, n, p):
    t = qs.QDay.Tests
    rng = random.Random(p)
    for _ in range(60):
        x, y, a = (rng.randrange(p) for _ in range(3))
        assert t.RunModMulAdd(n, p, x, y, a) == (x, y, (a + x * y) % p)


@pytest.mark.parametrize("n,p", PRIMES + [(7, 127), (8, 251)])
def test_mod_inverse(qs, n, p):
    t = qs.QDay.Tests
    xs = range(1, p) if p < 64 else random.Random(p).sample(range(1, p), 25)
    for x in xs:
        assert t.RunModInverse(n, p, x) == (x, pow(x, -1, p))
    # x = 0 is the exceptional input; helpers must still come back clean
    assert t.RunModInverse(n, p, 0) == (0, p)
