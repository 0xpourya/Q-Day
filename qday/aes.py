"""Reference AES-128 (FIPS-197) used to produce and check Grover targets."""

from __future__ import annotations


def _gf_mul(a: int, b: int) -> int:
    product = 0
    for _ in range(8):
        if b & 1:
            product ^= a
        carry = a & 0x80
        a = (a << 1) & 0xFF
        if carry:
            a ^= 0x1B
        b >>= 1
    return product


def _sbox_value(a: int) -> int:
    inv = 0 if a == 0 else next(x for x in range(1, 256) if _gf_mul(a, x) == 1)
    s = inv
    for shift in range(1, 5):
        s ^= ((inv << shift) | (inv >> (8 - shift))) & 0xFF
    return s ^ 0x63


SBOX = [_sbox_value(a) for a in range(256)]
RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36]


def _expand_key(key: bytes, rounds: int) -> list[list[int]]:
    words = [list(key[4 * i : 4 * i + 4]) for i in range(4)]
    for i in range(4, 4 * (rounds + 1)):
        temp = list(words[i - 1])
        if i % 4 == 0:
            temp = [SBOX[b] for b in temp[1:] + temp[:1]]
            temp[0] ^= RCON[i // 4 - 1]
        words.append([a ^ b for a, b in zip(words[i - 4], temp)])
    return [sum(words[4 * r : 4 * r + 4], []) for r in range(rounds + 1)]


def encrypt(key: bytes, plaintext: bytes, rounds: int = 10) -> bytes:
    round_keys = _expand_key(key, rounds)
    s = [p ^ k for p, k in zip(plaintext, round_keys[0])]
    for rnd in range(1, rounds + 1):
        s = [SBOX[b] for b in s]
        s = [s[r + 4 * ((c + r) % 4)] for c in range(4) for r in range(4)]
        if rnd < rounds:
            mixed = []
            for c in range(4):
                col = s[4 * c : 4 * c + 4]
                for row in ([2, 3, 1, 1], [1, 2, 3, 1], [1, 1, 2, 3], [3, 1, 1, 2]):
                    v = 0
                    for coef, b in zip(row, col):
                        v ^= _gf_mul(coef, b)
                    mixed.append(v)
            s = mixed
        s = [b ^ k for b, k in zip(s, round_keys[rnd])]
    return bytes(s)


def to_bits(data: bytes) -> list[bool]:
    """Little-endian bits per byte, matching the Q# register layout."""
    return [bool((byte >> i) & 1) for byte in data for i in range(8)]


def from_bits(bits) -> bytes:
    return bytes(sum(int(bool(b)) << i for i, b in enumerate(bits[j : j + 8])) for j in range(0, len(bits), 8))
