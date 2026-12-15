namespace QDay.Tests {
    import QDay.Arithmetic.*;
    import Std.Arithmetic.*;
    import Std.Canon.*;
    import Std.Measurement.*;

    operation RunModAddConst(n : Int, p : BigInt, c : BigInt, x : BigInt, ctl : Bool) : BigInt {
        use xs = Qubit[n];
        use q = Qubit();
        ApplyXorInPlaceL(x, xs);
        if ctl { X(q); }
        Controlled ModAddConstL([q], (c, p, xs));
        if ctl { X(q); }
        MeasureBigInt(xs)
    }

    operation RunModAdd(n : Int, p : BigInt, x : BigInt, y : BigInt) : (BigInt, BigInt) {
        use xs = Qubit[n];
        use ys = Qubit[n];
        ApplyXorInPlaceL(x, xs);
        ApplyXorInPlaceL(y, ys);
        ModAddLE(p, xs, ys);
        (MeasureBigInt(xs), MeasureBigInt(ys))
    }

    operation RunModNeg(n : Int, p : BigInt, x : BigInt) : BigInt {
        use xs = Qubit[n];
        ApplyXorInPlaceL(x, xs);
        ModNegL(p, xs);
        MeasureBigInt(xs)
    }

    operation RunModDouble(n : Int, p : BigInt, x : BigInt, halve : Bool) : BigInt {
        use xs = Qubit[n];
        ApplyXorInPlaceL(x, xs);
        if halve { Adjoint ModDoubleL(p, xs); } else { ModDoubleL(p, xs); }
        MeasureBigInt(xs)
    }

    operation RunControlledHalve(n : Int, p : BigInt, x : BigInt, ctl : Bool) : BigInt {
        use xs = Qubit[n];
        use q = Qubit();
        ApplyXorInPlaceL(x, xs);
        if ctl { X(q); }
        ControlledModHalveL(q, p, xs);
        if ctl { X(q); }
        MeasureBigInt(xs)
    }

    operation RunModMulAdd(n : Int, p : BigInt, x : BigInt, y : BigInt, a : BigInt) : (BigInt, BigInt, BigInt) {
        use xs = Qubit[n];
        use ys = Qubit[n];
        use acc = Qubit[n];
        ApplyXorInPlaceL(x, xs);
        ApplyXorInPlaceL(y, ys);
        ApplyXorInPlaceL(a, acc);
        ModMulAddLE(p, xs, ys, acc);
        (MeasureBigInt(xs), MeasureBigInt(ys), MeasureBigInt(acc))
    }

    operation RunPointAdd(n : Int, p : BigInt, P : (BigInt, BigInt), T : (BigInt, BigInt)) : (BigInt, BigInt, Bool) {
        use x = Qubit[n];
        use y = Qubit[n];
        use tx = Qubit[n];
        use ty = Qubit[n];
        use lam = Qubit[n];
        use degenerate = Qubit();
        let ((px, py), (qx, qy)) = (P, T);
        ApplyXorInPlaceL(px, x);
        ApplyXorInPlaceL(py, y);
        ApplyXorInPlaceL(qx, tx);
        ApplyXorInPlaceL(qy, ty);
        QDay.ECC.PointAddInPlace(p, x, y, tx, ty, lam, degenerate);
        let lamValue = MeasureBigInt(lam);
        let flag = MResetZ(degenerate);
        let exceptional = lamValue != 0L or flag == One;
        ResetAll(tx + ty);
        (MeasureBigInt(x), MeasureBigInt(y), exceptional)
    }

    operation RunAes(key : Bool[], plaintext : Bool[], rounds : Int) : (Bool[], Bool[]) {
        use k = Qubit[128];
        use s = Qubit[128];
        ApplyPauliFromBitString(PauliX, true, key, k);
        ApplyPauliFromBitString(PauliX, true, plaintext, s);
        QDay.AES.Encrypt(k, s, rounds);
        let out = Std.Arrays.Flattened(QDay.AES.CiphertextBytes(s, rounds));
        let ct = Std.Convert.ResultArrayAsBoolArray(MeasureEachZ(out));
        Adjoint QDay.AES.Encrypt(k, s, rounds);
        let restored = Std.Convert.ResultArrayAsBoolArray(MResetEachZ(k));
        ResetAll(s);
        (ct, restored)
    }

    operation RunModInverse(n : Int, p : BigInt, x : BigInt) : (BigInt, BigInt) {
        use xs = Qubit[n];
        use out = Qubit[n];
        ApplyXorInPlaceL(x, xs);
        WithModInverse(p, xs, inv => ApplyToEachA(CNOT, Std.Arrays.Zipped(inv, out)));
        (MeasureBigInt(xs), MeasureBigInt(out))
    }
}
