/// # Summary
/// Modular arithmetic for Shor-type cryptanalysis.
///
/// # Conventions
/// All registers are little-endian. Every modular operation assumes that its
/// quantum inputs hold values in [0, p) for an odd modulus p < 2^n, where n is
/// the register width. Helper qubits are always returned to |0⟩, which the
/// simulator enforces at release time.
namespace QDay.Arithmetic {
    import Std.Arithmetic.*;
    import Std.Arrays.*;
    import Std.Canon.*;
    import Std.Convert.*;
    import Std.Diagnostics.Fact;
    import Std.Math.*;
    import Std.TableLookup.Select;

    /// ys += c (mod 2^Length(ys)).
    operation IncByConstL(c : BigInt, ys : Qubit[]) : Unit is Adj + Ctl {
        body (...) {
            Controlled IncByConstL([], (c, ys));
        }
        controlled (ctls, ...) {
            let n = Length(ys);
            let cr = ModulusL(c, 2L^n);
            if cr != 0L {
                let j = TrailingZeroCountL(cr);
                use xs = Qubit[n - j];
                within {
                    Controlled ApplyXorInPlaceL(ctls, (cr >>> j, xs));
                } apply {
                    RippleCarryCGIncByLE(xs, ys[j...]);
                }
            }
        }
    }

    /// xs := xs + c (mod p), for 0 ≤ c < p.
    operation ModAddConstL(c : BigInt, p : BigInt, xs : Qubit[]) : Unit is Adj + Ctl {
        body (...) {
            Controlled ModAddConstL([], (c, p, xs));
        }
        controlled (ctls, ...) {
            let n = Length(xs);
            use carry = Qubit();
            let ext = xs + [carry];
            Controlled IncByConstL(ctls, (c, ext));
            IncByConstL(2L^(n + 1) - p, ext);
            // carry is set iff the subtraction of p went negative
            Controlled IncByConstL([carry], (p, xs));
            // carry == 1 iff (no control) or (result >= c)
            X(carry);
            Controlled ApplyIfGreaterL(ctls, (X, c, xs, carry));
        }
    }

    /// ys := ys + xs (mod p).
    operation ModAddLE(p : BigInt, xs : Qubit[], ys : Qubit[]) : Unit is Adj {
        let n = Length(ys);
        Fact(Length(xs) == n, "ModAddLE: registers must have equal width");
        use carry = Qubit();
        let ext = ys + [carry];
        RippleCarryCGIncByLE(xs, ext);
        IncByConstL(2L^(n + 1) - p, ext);
        Controlled IncByConstL([carry], (p, ys));
        // carry == 1 iff no reduction happened iff result >= xs
        ApplyIfLessOrEqualLE(X, xs, ys, carry);
    }

    /// acc := acc + ctl·xs (mod p).
    operation ControlledModAddLE(ctl : Qubit, p : BigInt, xs : Qubit[], acc : Qubit[]) : Unit is Adj {
        use t = Qubit[Length(xs)];
        within {
            for i in IndexRange(xs) {
                AND(ctl, xs[i], t[i]);
            }
        } apply {
            ModAddLE(p, t, acc);
        }
    }

    /// ys := ys + ctl·xs (mod 2^Length(ys)).
    operation ControlledIncByLE(ctl : Qubit, xs : Qubit[], ys : Qubit[]) : Unit is Adj {
        use t = Qubit[Length(xs)];
        within {
            for i in IndexRange(xs) {
                AND(ctl, xs[i], t[i]);
            }
        } apply {
            RippleCarryCGIncByLE(t, ys);
        }
    }

    /// xs := -xs (mod p).
    operation ModNegL(p : BigInt, xs : Qubit[]) : Unit is Adj + Ctl {
        use nonZero = Qubit();
        within {
            ApplyIfLessL(X, 0L, xs, nonZero);
        } apply {
            Controlled NegateNonZeroL([nonZero], (p, xs));
        }
    }

    /// xs := p - xs, valid for xs in [1, p).
    internal operation NegateNonZeroL(p : BigInt, xs : Qubit[]) : Unit is Adj + Ctl {
        ApplyToEachCA(X, xs);
        IncByConstL(p + 1L, xs);
    }

    /// xs := 2·xs (mod p).
    operation ModDoubleL(p : BigInt, xs : Qubit[]) : Unit is Adj {
        let n = Length(xs);
        use lo = Qubit();
        // [lo] + xs reads as 2·xs on n + 1 qubits
        let dbl = [lo] + xs;
        IncByConstL(2L^(n + 1) - p, dbl);
        let flag = dbl[n];
        Controlled IncByConstL([flag], (p, Most(dbl)));
        // flag == 1 iff no reduction happened iff the result is even
        CNOT(dbl[0], flag);
        X(flag);
        for i in n - 1..-1..0 {
            SWAP(dbl[i], dbl[i + 1]);
        }
    }

    /// If ctl is set: xs := xs / 2 (mod p).
    operation ControlledModHalveL(ctl : Qubit, p : BigInt, xs : Qubit[]) : Unit is Adj {
        let n = Length(xs);
        use hi = Qubit();
        use odd = Qubit();
        let ext = xs + [hi];
        AND(ctl, xs[0], odd);
        Controlled IncByConstL([odd], (p, ext));
        for i in 0..n - 1 {
            Controlled SWAP([ctl], (ext[i], ext[i + 1]));
        }
        // the input was odd iff the halved value is >= (p + 1) / 2
        ApplyIfLessOrEqualL(CNOT(ctl, _), (p + 1L) / 2L, xs, odd);
    }

    /// acc := acc + xs·ys (mod p). `ys` is used as scratch and restored.
    operation ModMulAddLE(p : BigInt, xs : Qubit[], ys : Qubit[], acc : Qubit[]) : Unit is Adj {
        let n = Length(xs);
        for i in 0..n - 1 {
            ControlledModAddLE(xs[i], p, ys, acc);
            if i < n - 1 {
                ModDoubleL(p, ys);
            }
        }
        for _ in 1..n - 1 {
            Adjoint ModDoubleL(p, ys);
        }
    }

    /// acc := acc + xs² (mod p).
    operation ModSquareAddLE(p : BigInt, xs : Qubit[], acc : Qubit[]) : Unit is Adj {
        use copy = Qubit[Length(xs)];
        within {
            ApplyToEachA(CNOT, Zipped(xs, copy));
        } apply {
            ModMulAddLE(p, xs, copy, acc);
        }
    }

    /// XORs table[address] into target.
    operation LookupL(table : BigInt[], address : Qubit[], target : Qubit[]) : Unit is Adj {
        let width = Length(target);
        Select(Mapped(v -> BigIntAsBoolArray(v, width), table), address, target);
    }

    /// Lookup whose adjoint is itself; valid when target is not zero-initialized.
    operation XorLookup(data : Bool[][], address : Qubit[], target : Qubit[]) : Unit is Adj {
        body (...) {
            Select(data, address, target);
        }
        adjoint self;
    }
}
