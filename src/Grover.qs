/// # Summary
/// Grover key search against AES.
namespace QDay.Grover {
    import QDay.AES.*;
    import Std.Arrays.*;
    import Std.Canon.*;
    import Std.Convert.ResultArrayAsBoolArray;
    import Std.Measurement.*;

    /// Flips the phase iff `register` equals `bits`.
    operation PhaseFlipIfEqual(bits : Bool[], register : Qubit[]) : Unit is Adj + Ctl {
        within {
            ApplyPauliFromBitString(PauliX, false, bits, register);
        } apply {
            Controlled Z(Most(register), Tail(register));
        }
    }

    /// Reflection about the uniform superposition over `register`.
    operation Diffusion(register : Qubit[]) : Unit {
        within {
            ApplyToEachA(H, register);
        } apply {
            PhaseFlipIfEqual(Repeated(false, Length(register)), register);
        }
    }

    /// Phase oracle: flips keys that encrypt each plaintext to its ciphertext.
    /// Uses one copy of the key per plaintext/ciphertext pair.
    operation AesOracle(key : Qubit[], plaintexts : Bool[][], ciphertexts : Bool[][], rounds : Int) : Unit {
        let pairs = Length(plaintexts);
        use copies = Qubit[128 * (pairs - 1)];
        use states = Qubit[128 * pairs];
        let keys = [key] + Chunks(128, copies);
        let blocks = Chunks(128, states);
        within {
            for i in 1..pairs - 1 {
                ApplyToEachA(CNOT, Zipped(key, keys[i]));
            }
            for i in 0..pairs - 1 {
                ApplyPauliFromBitString(PauliX, true, plaintexts[i], blocks[i]);
                Encrypt(keys[i], blocks[i], rounds);
            }
        } apply {
            let outputs = Flattened(Mapped(b -> Flattened(CiphertextBytes(b, rounds)), blocks));
            PhaseFlipIfEqual(Flattened(ciphertexts), outputs);
        }
    }

    /// Searches the key bits at `unknown` (the rest are fixed to `knownKey`).
    operation SearchAesKey(knownKey : Bool[], unknown : Int[], plaintexts : Bool[][], ciphertexts : Bool[][], rounds : Int, iterations : Int) : Bool[] {
        use key = Qubit[128];
        ApplyPauliFromBitString(PauliX, true, knownKey, key);
        let search = Subarray(unknown, key);
        ApplyToEach(H, search);
        for _ in 1..iterations {
            AesOracle(key, plaintexts, ciphertexts, rounds);
            Diffusion(search);
        }
        let found = ResultArrayAsBoolArray(MResetEachZ(search));
        ResetAll(key);
        found
    }

    /// One Grover iteration over a full key, for resource estimation.
    operation AesGroverIteration(keyBits : Int, pairs : Int, rounds : Int) : Unit {
        use key = Qubit[128];
        let zeros = Repeated(Repeated(false, 128), pairs);
        AesOracle(key, zeros, zeros, rounds);
        Diffusion(key[...keyBits - 1]);
    }
}
