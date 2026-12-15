/// # Summary
/// Shor's factoring algorithm with windowed modular exponentiation.
///
/// # Description
/// Each window of `w` exponent qubits multiplies the work register by
/// g^(e·2^k) mod N, where e is the window's value. The product is formed out
/// of place with lookups addressed jointly by the exponent window and a
/// window of the multiplicand, then the input register is cleared with the
/// inverse constant, so every step uses only uncontrolled modular additions.
///
/// # References
/// - C. Gidney, "Windowed quantum arithmetic", arXiv:1905.07682.
/// - C. Gidney, M. Ekerå, "How to factor 2048 bit RSA integers in 8 hours
///   using 20 million noisy qubits", arXiv:1905.09749.
namespace QDay.RSA {
    import QDay.Arithmetic.*;
    import QDay.PhaseEstimation.*;
    import Std.Arrays.*;
    import Std.Canon.*;
    import Std.ResourceEstimation.*;

    /// acc += c_e · xs (mod N), with tables[i][v + 2^|chunk_i|·e] = c_e·v·2^(i·wm) mod N.
    operation WindowedModMulAdd(N : BigInt, tables : BigInt[][], xs : Qubit[], ctrl : Qubit[], acc : Qubit[], wm : Int, estimate : Bool) : Unit {
        let n = Length(acc);
        for (i, chunk) in Enumerated(Chunks(wm, xs)) {
            let address = chunk + ctrl;
            use t = Qubit[n];
            if estimate {
                EstimateLookup(2^Length(address), address, t);
            } else {
                LookupL(tables[i], address, t);
            }
            ModAddLE(N, t, acc);
            if estimate {
                EstimateUnlookup(2^Length(address), address, t);
            } else {
                Adjoint LookupL(tables[i], address, t);
            }
        }
    }

    /// dst := c_e · src and src := 0, for dst initially |0⟩.
    operation WindowedModMul(N : BigInt, mulTables : BigInt[][], invTables : BigInt[][], src : Qubit[], dst : Qubit[], ctrl : Qubit[], wm : Int, estimate : Bool) : Unit {
        if not estimate {
            WindowedModMulAdd(N, mulTables, src, ctrl, dst, wm, false);
            WindowedModMulAdd(N, invTables, dst, ctrl, src, wm, false);
        } elif BeginEstimateCaching("QDay.RSA.WindowedModMul", Length(src) * 1000 + Length(ctrl) * 10 + wm) {
            WindowedModMulAdd(N, [], src, ctrl, dst, wm, true);
            WindowedModMulAdd(N, [], dst, ctrl, src, wm, true);
            EndEstimateCaching();
        }
    }

    /// Order finding for g modulo N. Returns the numBits-bit phase estimate y ≈ 2^numBits·s/r.
    /// `windows[i] = (firstBit, width)` lists exponent windows from the highest power down.
    operation ShorOrderFinding(
        N : BigInt,
        n : Int,
        numBits : Int,
        windows : (Int, Int)[],
        mulTables : BigInt[][][],
        invTables : BigInt[][][],
        wm : Int,
        estimate : Bool
    ) : BigInt {
        use a = Qubit[n];
        use b = Qubit[n];
        X(a[0]);
        mutable phase = 0L;
        if estimate {
            // Trace one window per distinct width and scale its cost; replaying
            // every window makes the estimator's bookkeeping grow without bound.
            for (w, count) in WidthHistogram(Mapped(Snd, windows)) {
                within {
                    RepeatEstimates(count);
                } apply {
                    use ctrl = Qubit[w];
                    ApplyToEach(H, ctrl);
                    WindowedModMul(N, [], [], a, b, ctrl, wm, true);
                    set phase = MeasureWindowSemiclassically(ctrl, 0, numBits, phase);
                }
            }
        } else {
            for i in IndexRange(windows) {
                let (k0, w) = windows[i];
                use ctrl = Qubit[w];
                ApplyToEach(H, ctrl);
                let (src, dst) = if i % 2 == 0 { (a, b) } else { (b, a) };
                WindowedModMul(N, mulTables[i], invTables[i], src, dst, ctrl, wm, false);
                set phase = MeasureWindowSemiclassically(ctrl, k0, numBits, phase);
            }
        }
        ResetAll(a + b);
        phase
    }
}
