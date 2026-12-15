/// # Summary
/// Semiclassical (Griffiths–Niu) inverse QFT for windowed phase estimation.
///
/// # Description
/// Control qubits are consumed one window at a time, highest power of two
/// first, so only a window's worth of control qubits ever exists at once.
/// Qubit k (weight 2^k) reveals bit `pos = numBits - k - 1` of the integer
/// phase estimate y ≈ 2^numBits · φ after removing the contribution of the
/// already-known lower bits.
namespace QDay.PhaseEstimation {
    import Std.Arrays.IndexOf;
    import Std.Convert.*;
    import Std.Math.*;

    /// Measures `ctrl` (powers 2^k0 … 2^(k0+w-1)) and returns `known` with the
    /// newly revealed phase bits set.
    operation MeasureWindowSemiclassically(ctrl : Qubit[], k0 : Int, numBits : Int, known : BigInt) : BigInt {
        mutable bits = known;
        for t in Length(ctrl) - 1..-1..0 {
            let pos = numBits - (k0 + t) - 1;
            R1(SemiclassicalAngle(bits, pos), ctrl[t]);
            H(ctrl[t]);
            if MResetZ(ctrl[t]) == One {
                set bits += 2L^pos;
            }
        }
        bits
    }

    /// Distinct window widths with their multiplicities.
    function WidthHistogram(widths : Int[]) : (Int, Int)[] {
        mutable out = [];
        for w in widths {
            let i = IndexOf(entry -> Fst(entry) == w, out);
            if i < 0 {
                set out += [(w, 1)];
            } else {
                set out w/= i <- (w, Snd(out[i]) + 1);
            }
        }
        out
    }

    /// -2π·L / 2^(pos+1) where L = known mod 2^pos, keeping 52 bits of precision.
    function SemiclassicalAngle(known : BigInt, pos : Int) : Double {
        if pos == 0 {
            return 0.0;
        }
        let keep = MinI(pos, 52);
        let top = (known % 2L^pos) >>> (pos - keep);
        let value = BoolArrayAsInt(BigIntAsBoolArray(top, keep));
        -PI() * IntAsDouble(value) / 2.0^IntAsDouble(keep)
    }
}
