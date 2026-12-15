/// # Summary
/// Table lookups for windowed arithmetic, plus data-free stand-ins used by
/// resource estimation. The non-Clifford cost of a SELECT network depends
/// only on the number of entries and the target width, never on the data, so
/// estimation can skip building multi-megabit classical tables.
namespace QDay.Arithmetic {
    import Std.Arrays.*;
    import Std.Convert.*;
    import Std.ResourceEstimation.*;
    import Std.TableLookup.Select;

    operation EstimateLookup(numEntries : Int, address : Qubit[], target : Qubit[]) : Unit {
        if BeginEstimateCaching("QDay.EstimateLookup", numEntries * 1000003 + Length(target)) {
            Select(Repeated(Repeated(false, Length(target)), numEntries), address, target);
            EndEstimateCaching();
        }
    }

    operation EstimateUnlookup(numEntries : Int, address : Qubit[], target : Qubit[]) : Unit {
        if BeginEstimateCaching("QDay.EstimateUnlookup", numEntries * 1000003 + Length(target)) {
            Adjoint Select(Repeated(Repeated(false, Length(target)), numEntries), address, target);
            EndEstimateCaching();
        }
    }

    function PointTableAsBits(table : (BigInt, BigInt)[], n : Int) : Bool[][] {
        Mapped((px, py) -> BigIntAsBoolArray(px, n) + BigIntAsBoolArray(py, n), table)
    }
}
