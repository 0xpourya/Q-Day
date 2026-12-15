from qday.ec import toy_curve
from qday.ecdlp import attack


def test_point_add_all_pairs(qs):
    curve = toy_curve(5, seed=3)
    points = [curve.mul(k, curve.G) for k in range(1, curve.order)]
    for P in points:
        for T in points:
            x, y, exceptional = qs.QDay.Tests.RunPointAdd(curve.bits, curve.p, P, T)
            if P[0] == T[0]:
                assert exceptional
            if not exceptional:
                assert (x, y) == curve.add(P, T)


def test_shor_ecdlp_recovers_key(qs):
    curve = toy_curve(5, seed=3)
    secret = 7
    result = attack(curve, secret, width=2, max_shots=10)
    assert result.recovered == secret
