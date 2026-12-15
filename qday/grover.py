"""Grover key search against AES with part of the key unknown."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from .aes import encrypt, from_bits, to_bits
from .quantum import init


def optimal_iterations(search_bits: int, solutions: int = 1) -> int:
    return max(1, math.floor(math.pi / 4 * math.sqrt(2**search_bits / solutions)))


def success_probability(search_bits: int, iterations: int) -> float:
    theta = math.asin(math.sqrt(1 / 2**search_bits))
    return math.sin((2 * iterations + 1) * theta) ** 2


@dataclass
class GroverResult:
    unknown_bits: int
    rounds: int
    iterations: int
    predicted_success: float
    true_key: bytes
    found_key: bytes
    plaintext: bytes
    ciphertext: bytes

    @property
    def success(self) -> bool:
        return encrypt(self.found_key, self.plaintext, self.rounds) == self.ciphertext


def search_key(unknown_bits: int = 6, rounds: int = 10, seed: int = 2026) -> GroverResult:
    code = init()
    rng = random.Random(seed)
    key = bytes(rng.randrange(256) for _ in range(16))
    plaintext = b"Q-Day Lab 2026!!"
    ciphertext = encrypt(key, plaintext, rounds)
    unknown = sorted(rng.sample(range(128), unknown_bits))
    known = to_bits(key)
    for i in unknown:
        known[i] = False
    iterations = optimal_iterations(unknown_bits)
    found_bits = code.QDay.Grover.SearchAesKey(
        known, unknown, [to_bits(plaintext)], [to_bits(ciphertext)], rounds, iterations
    )
    candidate = list(known)
    for i, bit in zip(unknown, found_bits):
        candidate[i] = bool(bit)
    return GroverResult(
        unknown_bits, rounds, iterations, success_probability(unknown_bits, iterations),
        key, from_bits(candidate), plaintext, ciphertext,
    )
