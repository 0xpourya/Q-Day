"""Shor's factoring attack: classical pre- and post-processing around the Q# circuit."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from .quantum import init


def exponent_windows(num_bits: int, width: int) -> list[tuple[int, int]]:
    windows, k = [], num_bits
    while k > 0:
        w = min(width, k)
        k -= w
        windows.append((k, w))
    return windows


def chunk_widths(n: int, wm: int) -> list[int]:
    return [min(wm, n - i) for i in range(0, n, wm)]


def build_tables(N: int, g: int, windows, wm: int):
    """Lookup tables for each exponent window: multiply by c_e and clear with -c_e⁻¹."""
    n = N.bit_length()
    mul_tables, inv_tables = [], []
    for k0, w in windows:
        consts = [pow(g, e << k0, N) for e in range(2**w)]
        inverses = [pow(c, -1, N) for c in consts]
        mul_w, inv_w = [], []
        shift = 0
        for width in chunk_widths(n, wm):
            mul_w.append([c * v * 2**shift % N for c in consts for v in range(2**width)])
            inv_w.append([-ci * v * 2**shift % N for ci in inverses for v in range(2**width)])
            shift += width
        mul_tables.append(mul_w)
        inv_tables.append(inv_w)
    return mul_tables, inv_tables


def convergent_denominators(num: int, den: int):
    """Denominators of the continued-fraction convergents of num / den."""
    q_prev, q = 1, 0
    while den:
        a, (num, den) = num // den, (den, num % den)
        q_prev, q = q, a * q + q_prev
        yield q


def minimal_order(g: int, N: int, r: int) -> int:
    for q in (2, 3, 5, 7, 11, 13):
        while r % q == 0 and pow(g, r // q, N) == 1:
            r //= q
    return r


def find_order(g: int, N: int, y: int, num_bits: int) -> int | None:
    for den in convergent_denominators(y, 2**num_bits):
        if den >= N:
            break
        for mult in range(1, 8):
            r = den * mult
            if r < N and pow(g, r, N) == 1:
                return minimal_order(g, N, r)
    return None


@dataclass
class FactoringResult:
    N: int
    factors: tuple[int, int] | None
    shots: int
    log: list[str]


def factor(N: int, exp_width: int = 3, mul_width: int = 3, max_shots: int = 12, seed: int = 5) -> FactoringResult:
    code = init()
    rng = random.Random(seed)
    n = N.bit_length()
    num_bits = 2 * n
    windows = exponent_windows(num_bits, exp_width)
    log: list[str] = []
    for shot in range(1, max_shots + 1):
        # g sharing a factor with N would factor it classically; skip those
        g = rng.randrange(2, N - 1)
        while math.gcd(g, N) != 1:
            g = rng.randrange(2, N - 1)
        mul_tables, inv_tables = build_tables(N, g, windows, mul_width)
        y = int(code.QDay.RSA.ShorOrderFinding(N, n, num_bits, windows, mul_tables, inv_tables, mul_width, False))
        r = find_order(g, N, y, num_bits)
        log.append(f"shot {shot}: g={g}, measured y={y}/2^{num_bits}, order r={r}")
        if r is None or r % 2:
            continue
        h = pow(g, r // 2, N)
        if h == N - 1:
            log.append("         g^(r/2) = -1 mod N, retrying")
            continue
        p = math.gcd(h - 1, N)
        if 1 < p < N:
            log.append(f"         gcd(g^(r/2) - 1, N) = {p}")
            return FactoringResult(N, (min(p, N // p), max(p, N // p)), shot, log)
    return FactoringResult(N, None, max_shots, log)
