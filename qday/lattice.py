"""Toy LWE key search with Grover, and core-SVP hardness of ML-KEM.

The core-SVP estimate follows the primal uSVP analysis of Alkim, Ducas,
Pöppelmann and Schwabe (NewHope, 2016), the methodology used by the
Kyber/ML-KEM specification: the attack succeeds with block size β when
σ·√β ≤ δ_β^(2β−d−1)·q^(k/d) for a lattice of dimension d = n + m + 1 built
from m samples. Cost exponents: classical sieving 0.292β (Becker et al.
2016), quantum sieving 0.257β (Chailloux–Loyer 2021) and the older
0.265β (Laarhoven 2015).
"""

from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass

from .grover import optimal_iterations
from .quantum import init

KYBER_Q = 3329


@dataclass
class LweInstance:
    q: int
    eta: int
    A: list[list[int]]
    b: list[int]
    secret: list[int]

    def residuals_small(self, s) -> bool:
        for row, bi in zip(self.A, self.b):
            e = (bi - sum(a * x for a, x in zip(row, s))) % self.q
            if min(e, self.q - e) > self.eta:
                return False
        return True

    def solutions(self) -> int:
        n = len(self.secret)
        return sum(self.residuals_small(s) for s in itertools.product((0, 1), repeat=n))


def centered_binomial(eta: int, rng: random.Random) -> int:
    return sum(rng.getrandbits(1) for _ in range(eta)) - sum(rng.getrandbits(1) for _ in range(eta))


def make_instance(n: int, m: int, q: int = KYBER_Q, eta: int = 2, seed: int = 1) -> LweInstance:
    rng = random.Random(seed)
    secret = [rng.getrandbits(1) for _ in range(n)]
    A = [[rng.randrange(q) for _ in range(n)] for _ in range(m)]
    b = [(sum(a * s for a, s in zip(row, secret)) + centered_binomial(eta, rng)) % q for row in A]
    return LweInstance(q, eta, A, b, secret)


@dataclass
class LweSearchResult:
    instance: LweInstance
    iterations: int
    found: list[int]

    @property
    def success(self) -> bool:
        return self.instance.residuals_small(self.found)


def search_secret(n: int = 8, m: int = 10, seed: int = 1) -> LweSearchResult:
    code = init()
    inst = make_instance(n, m, seed=seed)
    iterations = optimal_iterations(n, inst.solutions())
    bits = code.QDay.Lattice.SearchLweSecret(inst.q, inst.eta, inst.A, inst.b, iterations)
    return LweSearchResult(inst, iterations, [int(bool(x)) for x in bits])


# ---------------------------------------------------------------------------
# Core-SVP estimate for ML-KEM


def _delta(beta: int) -> float:
    return ((math.pi * beta) ** (1 / beta) * beta / (2 * math.pi * math.e)) ** (1 / (2 * (beta - 1)))


def primal_usvp_beta(n: int, q: int, sigma: float, max_samples: int) -> tuple[int, int]:
    """Smallest block size β (and the sample count m achieving it)."""
    best = (10**9, 0)
    for m in range(max(1, n // 4), max_samples + 1, 8):
        d = n + m + 1
        for beta in range(50, d):
            lhs = sigma * math.sqrt(beta)
            rhs = _delta(beta) ** (2 * beta - d - 1) * q ** (m / d)
            if lhs <= rhs:
                if beta < best[0]:
                    best = (beta, m)
                break
    return best


@dataclass
class MlKemSecurity:
    name: str
    nist_level: int
    beta: int
    samples: int
    classical_bits: float
    quantum_bits: float
    quantum_bits_laarhoven: float
    spec_classical_core_svp: int


ML_KEM = [
    # name, module rank k, eta1, NIST level, core-SVP reported in the Kyber round-3 spec
    ("ML-KEM-512", 2, 3, 1, 118),
    ("ML-KEM-768", 3, 2, 3, 183),
    ("ML-KEM-1024", 4, 2, 5, 256),
]


def ml_kem_security() -> list[MlKemSecurity]:
    out = []
    for name, k, eta1, level, spec in ML_KEM:
        n = 256 * k
        beta, m = primal_usvp_beta(n, KYBER_Q, math.sqrt(eta1 / 2), max_samples=n)
        out.append(MlKemSecurity(name, level, beta, m, 0.292 * beta, 0.257 * beta, 0.265 * beta, spec))
    return out
