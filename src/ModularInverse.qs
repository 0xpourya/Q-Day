/// # Summary
/// Reversible modular inversion via Kaliski's Montgomery-inverse algorithm.
///
/// # Description
/// The forward pass runs a fixed 2n iterations of the binary almost-inverse
/// loop, recording one-hot case bits per iteration, then normalizes the
/// result and removes the 2^k Montgomery factor with k controlled halvings.
/// `WithModInverse` exposes x⁻¹ (mod p) to an action and then runs the
/// forward pass backwards, so every helper qubit is returned to |0⟩.
///
/// # References
/// - B. S. Kaliski, "The Montgomery inverse and its applications", 1995.
/// - M. Roetteler, M. Naehrig, K. Svore, K. Lauter, "Quantum resource
///   estimates for computing elliptic curve discrete logarithms",
///   arXiv:1706.06752.
namespace QDay.Arithmetic {
    import Std.Arithmetic.*;
    import Std.Arrays.*;
    import Std.Canon.*;
    import Std.Math.*;

    /// Runs `action` on a register holding x⁻¹ (mod p); x must be in [1, p).
    /// For x = 0 the register holds p, which every modular operation in this
    /// library treats as 0, so exceptional inputs never leave helpers dirty.
    operation WithModInverse(p : BigInt, x : Qubit[], action : (Qubit[] => Unit is Adj)) : Unit is Adj {
        let n = Length(x);
        use u = Qubit[n];
        use v = Qubit[n];
        use r = Qubit[n + 1];
        use s = Qubit[n + 1];
        use cases = Qubit[4 * 2 * n];
        use wrapped = Qubit();
        within {
            KaliskiForward(p, x, u, v, r, s, cases, wrapped);
        } apply {
            action(r[...n - 1]);
        }
    }

    internal operation KaliskiForward(
        p : BigInt,
        x : Qubit[],
        u : Qubit[],
        v : Qubit[],
        r : Qubit[],
        s : Qubit[],
        cases : Qubit[],
        wrapped : Qubit
    ) : Unit is Adj {
        let n = Length(x);
        let iterations = 2 * n;
        ApplyXorInPlaceL(p, u);
        ApplyToEachA(CNOT, Zipped(x, v));
        X(s[0]);

        for i in 0..iterations - 1 {
            KaliskiStep(u, v, r, s, cases[4 * i..4 * i + 3]);
        }

        // r is in [0, 2p): reduce it, then r := p - r
        ApplyIfLessOrEqualL(X, p, r, wrapped);
        Controlled IncByConstL([wrapped], (2L^(n + 1) - p, r));
        ApplyToEachA(X, r);
        IncByConstL(p + 1L, r);

        // r = x⁻¹·2^k (mod p); halve once per active iteration
        for i in 0..iterations - 1 {
            let rec = cases[4 * i..4 * i + 3];
            use active = Qubit();
            within {
                ApplyToEachA(CNOT(_, active), rec);
            } apply {
                ControlledModHalveL(active, p, r[...n - 1]);
            }
        }
    }

    /// One iteration of the almost-inverse loop. `rec` receives the one-hot
    /// case bits [A, B, C, D]; all zero once v has reached 0.
    ///   A: u even            u /= 2,             s *= 2
    ///   B: u odd, v even     v /= 2,             r *= 2
    ///   C: both odd, u > v   u = (u - v) / 2,    r += s, s *= 2
    ///   D: both odd, u ≤ v   v = (v - u) / 2,    s += r, r *= 2
    internal operation KaliskiStep(u : Qubit[], v : Qubit[], r : Qubit[], s : Qubit[], rec : Qubit[]) : Unit is Adj {
        let (a, b, c, d) = (rec[0], rec[1], rec[2], rec[3]);
        use active = Qubit();
        ApplyIfLessL(X, 0L, v, active);
        within {
            X(u[0]);
        } apply {
            CCNOT(active, u[0], a);
        }
        within {
            X(v[0]);
        } apply {
            Controlled X([active, u[0], v[0]], b);
        }
        use bothOdd = Qubit();
        within {
            Controlled X([active, u[0], v[0]], bothOdd);
        } apply {
            ApplyIfGreaterLE(CNOT(bothOdd, _), u, v, c);
            within {
                X(c);
            } apply {
                CCNOT(bothOdd, c, d);
            }
        }
        // exactly one case bit is set iff active
        ApplyToEachA(CNOT(_, active), rec);

        Adjoint ControlledIncByLE(c, v, u);
        Adjoint ControlledIncByLE(d, u, v);
        ControlledIncByLE(c, s, r);
        ControlledIncByLE(d, r, s);

        use halveU = Qubit();
        within {
            CNOT(a, halveU);
            CNOT(c, halveU);
        } apply {
            ControlledRotateRight(halveU, u);
            ControlledRotateLeft(halveU, s);
        }
        use halveV = Qubit();
        within {
            CNOT(b, halveV);
            CNOT(d, halveV);
        } apply {
            ControlledRotateRight(halveV, v);
            ControlledRotateLeft(halveV, r);
        }
    }

    /// If ctl: cyclic shift towards the least significant bit (÷2 for even values).
    internal operation ControlledRotateRight(ctl : Qubit, xs : Qubit[]) : Unit is Adj {
        for i in 0..Length(xs) - 2 {
            Controlled SWAP([ctl], (xs[i], xs[i + 1]));
        }
    }

    /// If ctl: cyclic shift towards the most significant bit (×2 when the top bit is 0).
    internal operation ControlledRotateLeft(ctl : Qubit, xs : Qubit[]) : Unit is Adj {
        for i in Length(xs) - 2..-1..0 {
            Controlled SWAP([ctl], (xs[i], xs[i + 1]));
        }
    }
}
