/// # Summary
/// Grover search for the secret of a small binary-secret LWE instance.
///
/// # Description
/// For samples b_i = ⟨a_i, s⟩ + e_i (mod q) the oracle computes every residual
/// b_i − ⟨a_i, s⟩ and marks secrets whose residuals all lie in [−η, η]. This is
/// exhaustive search, not a lattice-reduction attack: it shows how the
/// quantum oracle for LWE looks and why √(search space) is hopeless at
/// ML-KEM dimensions (see `qday.lattice` for the core-SVP numbers).
namespace QDay.Lattice {
    import QDay.Arithmetic.ModAddConstL;
    import QDay.Grover.Diffusion;
    import Std.Arithmetic.*;
    import Std.Arrays.*;
    import Std.Canon.*;
    import Std.Convert.ResultArrayAsBoolArray;
    import Std.Math.BitSizeL;
    import Std.Measurement.*;

    /// residuals[i] := b_i − ⟨A_i, secret⟩ (mod q).
    operation ComputeResiduals(q : BigInt, A : BigInt[][], b : BigInt[], secret : Qubit[], residuals : Qubit[][]) : Unit is Adj {
        for i in IndexRange(b) {
            ApplyXorInPlaceL(b[i], residuals[i]);
            for j in IndexRange(secret) {
                let minusA = (q - A[i][j] % q) % q;
                if minusA != 0L {
                    Controlled ModAddConstL([secret[j]], (minusA, q, residuals[i]));
                }
            }
        }
    }

    /// flag ⊕= (residual ≤ η or residual ≥ q − η).
    operation MarkSmall(q : BigInt, eta : BigInt, residual : Qubit[], flag : Qubit) : Unit is Adj {
        ApplyIfGreaterOrEqualL(X, eta, residual, flag);
        ApplyIfLessOrEqualL(X, q - eta, residual, flag);
    }

    operation LweOracle(q : BigInt, eta : BigInt, A : BigInt[][], b : BigInt[], secret : Qubit[]) : Unit {
        let m = Length(b);
        let width = BitSizeL(q);
        use scratch = Qubit[m * width];
        use flags = Qubit[m];
        let residuals = Chunks(width, scratch);
        within {
            ComputeResiduals(q, A, b, secret, residuals);
            for i in 0..m - 1 {
                MarkSmall(q, eta, residuals[i], flags[i]);
            }
        } apply {
            Controlled Z(Most(flags), Tail(flags));
        }
    }

    operation SearchLweSecret(q : BigInt, eta : BigInt, A : BigInt[][], b : BigInt[], iterations : Int) : Bool[] {
        use secret = Qubit[Length(A[0])];
        ApplyToEach(H, secret);
        for _ in 1..iterations {
            LweOracle(q, eta, A, b, secret);
            Diffusion(secret);
        }
        ResultArrayAsBoolArray(MResetEachZ(secret))
    }
}
