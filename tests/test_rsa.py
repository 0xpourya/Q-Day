from fractions import Fraction

import pytest

from qday.rsa import convergent_denominators, factor


def test_convergents_match_fraction_module():
    num, den = 1234567, 2**24
    dens = list(convergent_denominators(num, den))
    assert dens[-1] == Fraction(num, den).denominator
    assert dens[0] == 1


@pytest.mark.parametrize("N", [15, 21, 35, 143])
def test_shor_factors(qs, N):
    result = factor(N, exp_width=3, mul_width=2, max_shots=12)
    assert result.factors is not None
    p, q = result.factors
    assert p * q == N and 1 < p < N
