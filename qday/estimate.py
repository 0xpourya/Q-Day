"""Physical resource estimates for full-size attacks with the QDK estimator (qdk.qre).

Two kinds of workloads go through the same hardware models:
  * circuits from this repository, traced from Q# into logical counts, and
  * logical counts published in the 2019–2026 literature.
"""

from __future__ import annotations

import json
import math
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from qdk import qsharp
from qdk.estimator import LogicalCounts
from qdk.qre import estimate
from qdk.qre.application import QSharpApplication
from qdk.qre.models import (
    GateBased,
    GSJ24CCXFactory,
    GSJ24Factory,
    Majorana,
    NeutralAtom,
    RoundBasedFactory,
    SurfaceCode,
    ThreeAux,
)

from .ec import SECP256K1
from .ecdlp import plan_windows
from .quantum import PROJECT_ROOT, init
from .rsa import exponent_windows

RESULTS = PROJECT_ROOT / "results"
DISTANCES = list(range(3, 75, 2))


@dataclass
class Workload:
    key: str
    title: str
    source: str
    counts: dict
    shots: float = 1.0  # expected repetitions until success
    note: str = ""


# Logical counts reported by the papers themselves.
PUBLISHED = [
    Workload("rsa2048-gidney-ekera-2019", "RSA-2048 · Gidney–Ekerå 2019", "arXiv:1905.09749",
             {"numQubits": 6190, "cczCount": 2_600_000_000}, note="20M physical qubits, 8 h in the paper"),
    Workload("rsa2048-gidney-2025", "RSA-2048 · Gidney 2025", "arXiv:2505.15917",
             {"numQubits": 1409, "cczCount": 6_500_000_000}, shots=9.2,
             note="897,864 physical qubits, 4.96 days in the paper"),
    Workload("rsa2048-cat-2026", "RSA-2048 · cat qubits 2026", "arXiv:2610.37839",
             {"numQubits": 1433, "cczCount": round(2**29.5)}, shots=9.6,
             note="22,593 cat qubits, 3.14 days in the paper"),
    Workload("ecdlp256-google-2026-a", "secp256k1 · Google 2026 (low width)", "arXiv:2603.28846",
             {"numQubits": 1200, "cczCount": 90_000_000}, note="< 500k physical qubits, minutes in the paper"),
    Workload("ecdlp256-google-2026-b", "secp256k1 · Google 2026 (low gates)", "arXiv:2603.28846",
             {"numQubits": 1450, "cczCount": 70_000_000}, note="< 500k physical qubits, minutes in the paper"),
    Workload("ecdlp256-ions-2026", "secp256k1 · trapped-ion 2026", "IACR ePrint 2026/1916",
             {"numQubits": 1450, "cczCount": 40_000_000}, note="19,397 physical qubits, 25.7 days in the paper"),
    Workload("curve25519-luo-costello", "Curve25519 · Luo–Costello", "PQCSmith summary, Dec 2026",
             {"numQubits": 1189, "cczCount": 47_199_530}),
]


def _profiles():
    sc = SurfaceCode.q(distance=DISTANCES)
    cultivation = GSJ24CCXFactory.q(source=sc * GSJ24Factory.q())
    return {
        "Superconducting, p=10⁻³ (Google-class)": (
            GateBased(error_rate=1e-3, gate_time=100, measurement_time=500), sc * cultivation),
        "Superconducting, p=10⁻⁴ (optimistic)": (
            GateBased(error_rate=1e-4, gate_time=100, measurement_time=500), sc * RoundBasedFactory.q()),
        "Neutral atoms": (NeutralAtom(), sc * RoundBasedFactory.q()),
        "Trapped ions": (
            GateBased(error_rate=1e-4, gate_time=10_000, two_qubit_gate_time=100_000, measurement_time=100_000),
            sc * RoundBasedFactory.q()),
        "Majorana, p=10⁻⁶ (Microsoft roadmap)": (
            Majorana(error_rate=1e-6),
            ThreeAux.q(distance=DISTANCES) * RoundBasedFactory.q(code_query=ThreeAux.q(distance=DISTANCES))),
    }


# ---------------------------------------------------------------------------
# Logical counts of this repository's circuits


def _trace(callable_, *args) -> dict:
    counts = qsharp.logical_counts(callable_, *args)
    return {k: int(v) for k, v in counts.items()}


def trace_ecdlp(curve_bits: int = 256, window: int = 16) -> dict:
    code = init()
    p = SECP256K1.p if curve_bits == 256 else (1 << curve_bits) - 5
    num_bits = curve_bits + 1
    return _trace(code.QDay.ECC.ShorECDLP, p, curve_bits, (1, 2), num_bits,
                  plan_windows(num_bits, window), [], True)


def trace_rsa(bits: int = 2048, exp_window: int = 5, mul_window: int = 5) -> dict:
    code = init()
    # Toffoli counts do not depend on the modulus value, only on its width
    N = random.Random(2048).getrandbits(bits) | (1 << (bits - 1)) | 1
    return _trace(code.QDay.RSA.ShorOrderFinding, N, bits, 2 * bits,
                  exponent_windows(2 * bits, exp_window), [], [], mul_window, True)


def trace_aes_grover(pairs: int = 2) -> dict:
    code = init()
    return _trace(code.QDay.Grover.AesGroverIteration, 128, pairs, 10)


def own_workloads(cache: Path = RESULTS / "logical_counts.json", refresh: bool = False) -> tuple[list[Workload], dict]:
    """This repo's Shor workloads, plus the logical counts of one AES Grover iteration."""
    cached = json.loads(cache.read_text()) if cache.exists() and not refresh else {}
    tracers = {
        "rsa2048-qday": lambda: trace_rsa(2048),
        "ecdlp256-qday": lambda: trace_ecdlp(256),
        "aes128-grover-iteration-qday": lambda: trace_aes_grover(2),
    }
    for key, tracer in tracers.items():
        if key not in cached:
            start = time.time()
            cached[key] = tracer()
            print(f"  traced {key} in {time.time() - start:.0f}s")
    cache.parent.mkdir(exist_ok=True)
    cache.write_text(json.dumps(cached, indent=2))
    return [
        Workload("rsa2048-qday", "RSA-2048 · this repo", "src/RSA.qs", cached["rsa2048-qday"],
                 note="windowed exponentiation, 2n exponent bits, windows 5/5"),
        Workload("ecdlp256-qday", "secp256k1 · this repo", "src/EllipticCurve.qs", cached["ecdlp256-qday"],
                 note="Kaliski inversion, 16-bit lookup windows"),
    ], cached["aes128-grover-iteration-qday"]


# ---------------------------------------------------------------------------
# Physical estimates


@dataclass
class PhysicalEstimate:
    workload: str
    profile: str
    physical_qubits: int | None
    runtime_seconds: float | None
    expected_seconds: float | None
    frontier: list[tuple[int, float]]


def physical_estimates(workloads: list[Workload], max_error: float = 0.01) -> list[PhysicalEstimate]:
    out = []
    for w in workloads:
        app = QSharpApplication(LogicalCounts(w.counts))
        for name, (arch, query) in _profiles().items():
            try:
                table = estimate(app, arch, isa_query=query, max_error=max_error)
                frontier = sorted((int(e.qubits), float(e.runtime) / 1e9) for e in table)
            except Exception:
                frontier = []
            if frontier:
                qubits, seconds = min(frontier)
                out.append(PhysicalEstimate(w.key, name, qubits, seconds, seconds * w.shots, frontier))
            else:
                out.append(PhysicalEstimate(w.key, name, None, None, None, []))
    return out


# ---------------------------------------------------------------------------
# Grover against AES under NIST's MAXDEPTH constraint


@dataclass
class GroverCost:
    key_bits: int
    toffolis_per_iteration: int
    logical_qubits: int
    iterations: float
    serial_toffolis_log2: float
    maxdepth_log2: int
    parallel_machines_log2: float
    total_with_maxdepth_log2: float


def grover_costs(iteration_counts: dict, key_bits: int = 128) -> list[GroverCost]:
    """NIST-style analysis. Toffolis are assumed to run one after another, so
    the depth of one iteration equals its Toffoli count."""
    per_iter = iteration_counts["cczCount"]
    iterations = math.pi / 4 * 2 ** (key_bits / 2)
    out = []
    for maxdepth in (40, 64, 96):
        serial_depth = math.log2(iterations * per_iter)
        # S machines each search 2^k/S keys: (π/4)·√(2^k/S)·D ≤ 2^maxdepth
        machines = max(0.0, 2 * (serial_depth - maxdepth))
        total = math.log2(per_iter) + machines + math.log2(math.pi / 4 * 2 ** ((key_bits - machines) / 2))
        out.append(GroverCost(key_bits, per_iter, iteration_counts["numQubits"], iterations,
                              serial_depth, maxdepth, machines, total))
    return out


def run_all(refresh: bool = False) -> dict:
    own, aes_counts = own_workloads(refresh=refresh)
    workloads = own + PUBLISHED
    report = {
        "workloads": [asdict(w) for w in workloads],
        "physical": [asdict(e) for e in physical_estimates(workloads)],
        "grover_aes128": [asdict(g) for g in grover_costs(aes_counts)],
        "aes128_iteration_counts": aes_counts,
    }
    (RESULTS / "estimates.json").write_text(json.dumps(report, indent=2))
    return report
