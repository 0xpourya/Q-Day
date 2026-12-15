import os

import pytest

from qday.aes import encrypt, from_bits, to_bits

FIPS_KEY = bytes(range(16))
FIPS_PT = bytes.fromhex("00112233445566778899aabbccddeeff")
FIPS_CT = "69c4e0d86a7b0430d8cdb78070b4c55a"


def test_reference_matches_fips197():
    assert encrypt(FIPS_KEY, FIPS_PT).hex() == FIPS_CT


def test_quantum_aes_matches_fips197(qs):
    ct, restored = qs.QDay.Tests.RunAes(to_bits(FIPS_KEY), to_bits(FIPS_PT), 10)
    assert from_bits(ct).hex() == FIPS_CT
    assert from_bits(restored) == FIPS_KEY


@pytest.mark.parametrize("rounds", [1, 2, 3])
def test_quantum_aes_reduced_rounds(qs, rounds):
    key, pt = os.urandom(16), os.urandom(16)
    ct, _ = qs.QDay.Tests.RunAes(to_bits(key), to_bits(pt), rounds)
    assert from_bits(ct) == encrypt(key, pt, rounds)
