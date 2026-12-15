"""Q-Day Lab command line.

    python -m qday demo                 # all four toy attacks, saved to results/runs.json
    python -m qday rsa 3233             # Shor factoring
    python -m qday ecdlp --bits 8       # Shor ECDLP on a toy curve
    python -m qday grover --bits 6      # Grover on AES-128 with 6 unknown key bits
    python -m qday lwe --n 8            # Grover on binary-secret LWE (q = 3329)
    python -m qday estimate [--refresh] # full-size resource estimates
    python -m qday report               # results/report.html

Every command re-runs itself inside a cgroup with a RAM cap (QDAY_MEMORY_MAX,
default 6G), so a runaway simulation is killed instead of freezing the machine.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time

from .quantum import PROJECT_ROOT

RUNS = PROJECT_ROOT / "results" / "runs.json"


def _ensure_memory_cap() -> None:
    if os.environ.get("QDAY_CAPPED") == "1" or not shutil.which("systemd-run"):
        return
    os.environ["QDAY_CAPPED"] = "1"
    limit = os.environ.get("QDAY_MEMORY_MAX", "6G")
    cmd = ["systemd-run", "--user", "--scope", "--quiet", "-p", f"MemoryMax={limit}",
           "-p", "MemorySwapMax=0", sys.executable, "-m", "qday", *sys.argv[1:]]
    os.execvp(cmd[0], cmd)


def _save_run(name: str, data: dict) -> None:
    runs = json.loads(RUNS.read_text()) if RUNS.exists() else {}
    runs[name] = data
    RUNS.parent.mkdir(exist_ok=True)
    RUNS.write_text(json.dumps(runs, indent=2))


def cmd_rsa(N: int) -> dict:
    from .rsa import factor

    start = time.time()
    result = factor(N)
    for line in result.log:
        print(line)
    print(f"N = {N} = {result.factors[0]} × {result.factors[1]}" if result.factors else "no factors found")
    return {"N": N, "factors": result.factors, "shots": result.shots, "log": result.log,
            "seconds": round(time.time() - start, 1)}


def cmd_ecdlp(bits: int, secret: int | None) -> dict:
    from .ec import toy_curve
    from .ecdlp import attack

    start = time.time()
    curve = toy_curve(bits, seed=11)
    d = (secret if secret is not None else curve.order // 3) % curve.order or 1
    result = attack(curve, d, width=3 if bits > 6 else 2)
    print(f"curve y² = x³ + {curve.a}x + {curve.b} over F_{curve.p}, G = {curve.G}, order {curve.order}")
    print(f"public key Q = {result.Q}; recovered d = {result.recovered} (true {d}) after {result.shots} shot(s)")
    return {"curve": {"p": curve.p, "a": curve.a, "b": curve.b, "G": curve.G, "order": curve.order},
            "Q": result.Q, "secret": d, "recovered": result.recovered, "shots": result.shots,
            "exceptional_additions": result.exceptional, "seconds": round(time.time() - start, 1)}


def cmd_grover(bits: int) -> dict:
    from .grover import search_key

    start = time.time()
    r = search_key(unknown_bits=bits)
    print(f"AES-128, {bits} unknown key bits, {r.iterations} Grover iterations "
          f"(predicted success {r.predicted_success:.3f})")
    print(f"true key  {r.true_key.hex()}\nfound key {r.found_key.hex()}  -> {'SUCCESS' if r.success else 'miss'}")
    return {"unknown_bits": bits, "iterations": r.iterations, "predicted_success": r.predicted_success,
            "true_key": r.true_key.hex(), "found_key": r.found_key.hex(), "success": r.success,
            "seconds": round(time.time() - start, 1)}


def cmd_lwe(n: int, m: int) -> dict:
    from .lattice import search_secret

    start = time.time()
    r = search_secret(n, m)
    print(f"binary LWE n={n}, m={m}, q=3329: {r.iterations} iterations, found {r.found}, "
          f"secret {r.instance.secret} -> {'SUCCESS' if r.success else 'miss'}")
    return {"n": n, "m": m, "q": 3329, "iterations": r.iterations, "found": r.found,
            "secret": r.instance.secret, "success": r.success, "seconds": round(time.time() - start, 1)}


def main() -> None:
    parser = argparse.ArgumentParser(prog="qday", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo")
    p = sub.add_parser("rsa")
    p.add_argument("N", type=int, nargs="?", default=3233)
    p = sub.add_parser("ecdlp")
    p.add_argument("--bits", type=int, default=8)
    p.add_argument("--secret", type=int)
    p = sub.add_parser("grover")
    p.add_argument("--bits", type=int, default=6)
    p = sub.add_parser("lwe")
    p.add_argument("--n", type=int, default=8)
    p.add_argument("--m", type=int, default=10)
    p = sub.add_parser("estimate")
    p.add_argument("--refresh", action="store_true", help="re-trace the Q# circuits")
    p = sub.add_parser("report")
    p.add_argument("--shelf-life", type=float, default=10, help="years data must stay secret")
    p.add_argument("--migration", type=float, default=5, help="years needed to migrate to PQC")
    args = parser.parse_args()

    _ensure_memory_cap()

    if args.command == "demo":
        _save_run("rsa", cmd_rsa(3233))
        _save_run("ecdlp", cmd_ecdlp(8, None))
        _save_run("grover", cmd_grover(6))
        _save_run("lwe", cmd_lwe(8, 10))
    elif args.command == "rsa":
        _save_run("rsa", cmd_rsa(args.N))
    elif args.command == "ecdlp":
        _save_run("ecdlp", cmd_ecdlp(args.bits, args.secret))
    elif args.command == "grover":
        _save_run("grover", cmd_grover(args.bits))
    elif args.command == "lwe":
        _save_run("lwe", cmd_lwe(args.n, args.m))
    elif args.command == "estimate":
        from .estimate import run_all

        run_all(refresh=args.refresh)
        print(f"wrote {PROJECT_ROOT / 'results' / 'estimates.json'}")
    elif args.command == "report":
        from .report import build

        print(f"wrote {build(args.shelf_life, args.migration)}")


if __name__ == "__main__":
    main()
