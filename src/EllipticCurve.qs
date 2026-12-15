/// # Summary
/// Shor's algorithm for the elliptic-curve discrete logarithm problem.
///
/// # Description
/// The circuit computes |α⟩|β⟩|P₀ + αG + βQ⟩ one window of control qubits at a
/// time. Each window looks up a precomputed point T[e] (the classical driver
/// folds in a random offset so T[e] is never the point at infinity) and adds
/// it to the accumulator with an uncontrolled affine point addition. The
/// controls are then measured with a semiclassical inverse QFT.
///
/// # References
/// - J. Proos, C. Zalka, "Shor's discrete logarithm quantum algorithm for
///   elliptic curves", quant-ph/0301141.
/// - M. Roetteler et al., arXiv:1706.06752 (in-place point addition).
/// - D. Litinski, "How to compute a 256-bit elliptic curve private key with
///   only 50 million Toffoli gates", arXiv:2306.08585 (windowed lookups).
namespace QDay.ECC {
    import QDay.Arithmetic.*;
    import QDay.PhaseEstimation.*;
    import Std.Arithmetic.ApplyIfEqualL;
    import Std.Arrays.*;
    import Std.Canon.*;
    import Std.Measurement.*;
    import Std.ResourceEstimation.*;
    import Std.TableLookup.Select;

    /// (x, y) := (x, y) + (tx, ty) in affine coordinates over F_p.
    /// `lam` and `degenerate` start at |0⟩. The result is only valid when both
    /// are measured as zero: `degenerate` flags P = ±T, and `lam` stays
    /// non-zero when P + T = ±T.
    operation PointAddInPlace(p : BigInt, x : Qubit[], y : Qubit[], tx : Qubit[], ty : Qubit[], lam : Qubit[], degenerate : Qubit) : Unit is Adj {
        // x = x1 - x2, y = y1 - y2
        Adjoint ModAddLE(p, tx, x);
        ApplyIfEqualL(X, 0L, x, degenerate);
        Adjoint ModAddLE(p, ty, y);
        // λ = (y1 - y2) / (x1 - x2)
        WithModInverse(p, x, ModMulAddLE(p, y, _, lam));
        // y = 0
        Adjoint ModMulAddLE(p, lam, x, y);
        // x = λ² - x1 - 2·x2 - x2 = x3 - x2
        ModNegL(p, x);
        ModSquareAddLE(p, lam, x);
        for _ in 1..3 {
            Adjoint ModAddLE(p, tx, x);
        }
        // y = λ·(x3 - x2) = -y3 - y2
        ModMulAddLE(p, lam, x, y);
        // λ = 0
        WithModInverse(p, x, Adjoint ModMulAddLE(p, y, _, lam));
        ModNegL(p, y);
        Adjoint ModAddLE(p, ty, y);
        ModAddLE(p, tx, x);
    }

    internal operation PointAddMaybeCached(p : BigInt, x : Qubit[], y : Qubit[], tx : Qubit[], ty : Qubit[], lam : Qubit[], degenerate : Qubit, estimate : Bool) : Unit {
        if not estimate {
            PointAddInPlace(p, x, y, tx, ty, lam, degenerate);
        } elif BeginEstimateCaching("QDay.ECC.PointAddInPlace", Length(x)) {
            PointAddInPlace(p, x, y, tx, ty, lam, degenerate);
            EndEstimateCaching();
        }
    }

    /// Adds table[ctrl] to (x, y). Returns true if the addition was exceptional.
    operation WindowedPointAdd(p : BigInt, x : Qubit[], y : Qubit[], ctrl : Qubit[], table : (BigInt, BigInt)[], estimate : Bool) : Bool {
        let n = Length(x);
        let entries = 2^Length(ctrl);
        use t = Qubit[2 * n];
        use lam = Qubit[n];
        use degenerate = Qubit();
        if estimate {
            EstimateLookup(entries, ctrl, t);
        } else {
            Select(PointTableAsBits(table, n), ctrl, t);
        }
        PointAddMaybeCached(p, x, y, t[...n - 1], t[n...], lam, degenerate, estimate);
        let lamValue = MeasureBigInt(lam);
        let flag = MResetZ(degenerate);
        let exceptional = lamValue != 0L or flag == One;
        if estimate {
            EstimateUnlookup(entries, ctrl, t);
        } else {
            Adjoint Select(PointTableAsBits(table, n), ctrl, t);
        }
        exceptional
    }

    /// Runs Shor's ECDLP circuit and returns the measured phase estimates for
    /// both exponent registers plus the number of exceptional additions.
    /// `windows[i] = (register, firstBit, width)` with register 0 = α, 1 = β.
    operation ShorECDLP(
        p : BigInt,
        n : Int,
        start : (BigInt, BigInt),
        numBits : Int,
        windows : (Int, Int, Int)[],
        tables : (BigInt, BigInt)[][],
        estimate : Bool
    ) : (BigInt, BigInt, Int) {
        use x = Qubit[n];
        use y = Qubit[n];
        let (sx, sy) = start;
        ApplyXorInPlaceL(sx, x);
        ApplyXorInPlaceL(sy, y);
        mutable phases = [0L, 0L];
        mutable exceptional = 0;
        if estimate {
            // One traced window per distinct width, scaled by its multiplicity.
            for (width, count) in WidthHistogram(Mapped((_, _, w) -> w, windows)) {
                within {
                    RepeatEstimates(count);
                } apply {
                    use ctrl = Qubit[width];
                    ApplyToEach(H, ctrl);
                    let _ = WindowedPointAdd(p, x, y, ctrl, [], true);
                    set phases w/= 0 <- MeasureWindowSemiclassically(ctrl, 0, numBits, phases[0]);
                }
            }
        } else {
            for i in IndexRange(windows) {
                let (register, k0, width) = windows[i];
                use ctrl = Qubit[width];
                ApplyToEach(H, ctrl);
                if WindowedPointAdd(p, x, y, ctrl, tables[i], false) {
                    set exceptional += 1;
                }
                set phases w/= register <- MeasureWindowSemiclassically(ctrl, k0, numBits, phases[register]);
            }
        }
        ResetAll(x + y);
        (phases[0], phases[1], exceptional)
    }
}
