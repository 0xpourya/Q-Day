"""Shor's ECDLP attack: classical pre- and post-processing around the Q# circuit."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .ec import Curve, Point
from .quantum import init


@dataclass
class WindowPlan:
    num_bits: int  # phase bits per exponent register
    windows: list[tuple[int, int, int]]  # (register, first bit, width)
    tables: list[list[tuple[int, int]]] = field(default_factory=list)
    start: tuple[int, int] = (0, 0)


def plan_windows(num_bits: int, width: int) -> list[tuple[int, int, int]]:
    """Windows ordered from the highest power down, per register."""
    windows = []
    for register in (0, 1):
        k = num_bits
        while k > 0:
            w = min(width, k)
            k -= w
            windows.append((register, k, w))
    return windows


def build_plan(curve: Curve, Q: Point, width: int, extra_bits: int = 2, seed: int = 1) -> WindowPlan:
    """Precomputes T[e] = e·2^k·P_reg + c·G with offsets c keeping T[e] ≠ O."""
    rng = random.Random(seed)
    num_bits = curve.order.bit_length() + extra_bits
    plan = WindowPlan(num_bits, plan_windows(num_bits, width))
    for register, k0, w in plan.windows:
        base = curve.G if register == 0 else Q
        step = curve.mul(2**k0, base)
        while True:
            c = rng.randrange(1, curve.order)
            offset = curve.mul(c, curve.G)
            table = []
            acc: Point = offset
            for _ in range(2**w):
                table.append(acc)
                acc = curve.add(acc, step)
            if all(t is not None for t in table):
                break
        plan.tables.append(table)
    # Offsets and the start point only relabel the final point, which leaves
    # the period structure of αG + βQ intact.
    plan.start = curve.mul(rng.randrange(1, curve.order), curve.G)
    return plan


def recover_key(curve: Curve, Q: Point, num_bits: int, ya: int, yb: int) -> int | None:
    """Turns measured phases (ya ≈ 2^m·j/r, yb ≈ 2^m·j·d/r) into the private key d."""
    r, scale = curve.order, 2**num_bits
    j0 = round(ya * r / scale)
    t0 = round(yb * r / scale)
    for dj in (0, -1, 1):
        j = (j0 + dj) % r
        if j == 0:
            continue
        for dt in (0, -1, 1, -2, 2):
            d = (t0 + dt) * pow(j, -1, r) % r
            if curve.mul(d, curve.G) == Q:
                return d
    return None


@dataclass
class ECDLPResult:
    curve: Curve
    Q: Point
    secret: int
    recovered: int | None
    shots: int
    exceptional: int


def attack(curve: Curve, secret: int, width: int = 2, max_shots: int = 8, seed: int = 1) -> ECDLPResult:
    code = init()
    Q = curve.mul(secret, curve.G)
    plan = build_plan(curve, Q, width, seed=seed)
    n = curve.bits
    exceptional = 0
    recovered = None
    shots = 0
    while shots < max_shots and recovered is None:
        shots += 1
        ya, yb, exc = code.QDay.ECC.ShorECDLP(
            curve.p, n, plan.start, plan.num_bits, plan.windows, plan.tables, False
        )
        exceptional += exc
        recovered = recover_key(curve, Q, plan.num_bits, int(ya), int(yb))
    return ECDLPResult(curve, Q, secret, recovered, shots, exceptional)
