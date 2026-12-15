"""Classical elliptic-curve arithmetic over prime fields (short Weierstrass form)."""

from __future__ import annotations

import random
from dataclasses import dataclass

from sympy import isprime

Point = tuple[int, int] | None  # None is the point at infinity


@dataclass(frozen=True)
class Curve:
    p: int
    a: int
    b: int
    G: tuple[int, int]
    order: int  # prime order of G

    @property
    def bits(self) -> int:
        return self.p.bit_length()

    def on_curve(self, P: Point) -> bool:
        if P is None:
            return True
        x, y = P
        return (y * y - (x * x * x + self.a * x + self.b)) % self.p == 0

    def neg(self, P: Point) -> Point:
        return None if P is None else (P[0], (-P[1]) % self.p)

    def add(self, P: Point, Q: Point) -> Point:
        if P is None:
            return Q
        if Q is None:
            return P
        p = self.p
        (x1, y1), (x2, y2) = P, Q
        if x1 == x2:
            if (y1 + y2) % p == 0:
                return None
            lam = (3 * x1 * x1 + self.a) * pow(2 * y1, -1, p) % p
        else:
            lam = (y2 - y1) * pow(x2 - x1, -1, p) % p
        x3 = (lam * lam - x1 - x2) % p
        return (x3, (lam * (x1 - x3) - y1) % p)

    def mul(self, k: int, P: Point) -> Point:
        k %= self.order
        R: Point = None
        while k:
            if k & 1:
                R = self.add(R, P)
            P = self.add(P, P)
            k >>= 1
        return R


# secp256k1: y² = x³ + 7 over F_p
SECP256K1 = Curve(
    p=2**256 - 2**32 - 977,
    a=0,
    b=7,
    G=(
        0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
        0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
    ),
    order=0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141,
)


def _sqrt_mod(n: int, p: int) -> int | None:
    n %= p
    if n == 0:
        return 0
    if pow(n, (p - 1) // 2, p) != 1:
        return None
    return next(y for y in range(p) if y * y % p == n)


def _count_points(p: int, a: int, b: int) -> int:
    count = 1  # point at infinity
    for x in range(p):
        rhs = (x * x * x + a * x + b) % p
        if rhs == 0:
            count += 1
        elif pow(rhs, (p - 1) // 2, p) == 1:
            count += 2
    return count


def toy_curve(bits: int, seed: int = 7) -> Curve:
    """A random curve over a `bits`-bit prime field whose group has prime order."""
    rng = random.Random(seed)
    primes = [q for q in range(2 ** (bits - 1) + 1, 2**bits, 2) if isprime(q)]
    while True:
        p = rng.choice(primes)
        a, b = rng.randrange(p), rng.randrange(1, p)
        if (4 * a**3 + 27 * b**2) % p == 0:
            continue
        order = _count_points(p, a, b)
        if not isprime(order) or order < 5:
            continue
        while True:
            x = rng.randrange(p)
            y = _sqrt_mod(x**3 + a * x + b, p)
            if y:
                return Curve(p, a, b, (x, y), order)
