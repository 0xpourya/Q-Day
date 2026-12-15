"""Builds results/report.html from results/runs.json and results/estimates.json."""

from __future__ import annotations

import base64
import html
import io
import json
import math
from datetime import date

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .lattice import ml_kem_security  # noqa: E402
from .quantum import PROJECT_ROOT  # noqa: E402

RESULTS = PROJECT_ROOT / "results"
MAIN_PROFILE = "Superconducting, p=10⁻³ (Google-class)"

NEWS = [
    ("30 Nov 2026", "Anthropic publishes a quantum algorithm against structured lattices (the basis of ML-KEM/ML-DSA). "
     "Practically 'galactic' and harmless today, but it lowers long-term confidence in structured lattices.",
     "https://www.nature.com/articles/d41586-026-03913-3"),
    ("2 Dec 2026", "NSA advises an immediate transition to CNSA 2.0 and post-quantum cryptography.",
     "https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/"),
    ("3 Dec 2026", "NIST remains confident in its PQC standards and announces a more aggressive RSA/ECC deprecation timeline.",
     "https://www.nist.gov/pqc/nist-statement-implications-recent-research-cryptographic-security"),
    ("3 Dec 2026", "Cloudflare moves its fully post-quantum target from 2029 to 2027.",
     "https://blog.cloudflare.com/pq-is-still-safe/"),
    ("Mar 2026", "Google: secp256k1 with 1,200–1,450 logical qubits and 70–90 million Toffoli gates.",
     "https://arxiv.org/abs/2603.28846"),
    ("Oct 2026", "Cat qubits: RSA-2048 with about 23,000 qubits in 3.14 days; secp256k1 in about one hour.",
     "https://arxiv.org/abs/2610.37839"),
]


def _png(fig, name: str) -> str:
    """Saves the figure as results/<name>.png and returns it inlined as an <img>."""
    fig.savefig(RESULTS / f"{name}.png", dpi=130, bbox_inches="tight")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    return '<img src="data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode() + '">'


def _fmt_seconds(s: float | None) -> str:
    if s is None:
        return "—"
    for unit, size in (("years", 365 * 86400), ("days", 86400), ("hours", 3600), ("minutes", 60)):
        if s >= size:
            return f"{s / size:,.1f} {unit}"
    return f"{s:.0f} seconds"


def _table(headers, rows) -> str:
    head = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def _frontier_chart(est: dict) -> str:
    titles = {w["key"]: (w["title"], w["shots"]) for w in est["workloads"]}
    fig, ax = plt.subplots(figsize=(8, 5))
    points = [e for e in est["physical"] if e["profile"] == MAIN_PROFILE and e["physical_qubits"]]
    for i, e in enumerate(sorted(points, key=lambda e: e["expected_seconds"])):
        title, _ = titles[e["workload"]]
        ours = e["workload"].endswith("qday")
        color = "crimson" if ours else ("tab:blue" if "rsa" in e["workload"] else "tab:green")
        ax.scatter(e["expected_seconds"] / 3600, e["physical_qubits"], s=90 if ours else 50,
                   marker="*" if ours else "o", color=color)
        ax.annotate(title, (e["expected_seconds"] / 3600, e["physical_qubits"]), fontsize=7,
                    xytext=(6, 10 if i % 2 else -12), textcoords="offset points")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("expected runtime incl. repeated shots (hours)")
    ax.set_ylabel("physical qubits")
    ax.set_title(f"{MAIN_PROFILE}: red stars = this repo, blue = RSA-2048, green = 256-bit ECC")
    ax.grid(True, which="both", alpha=0.3)
    return _png(fig, "frontier")


def _profile_chart(est: dict) -> str:
    keys = ["ecdlp256-qday", "ecdlp256-google-2026-b", "rsa2048-qday", "rsa2048-gidney-2025"]
    titles = {w["key"]: w["title"] for w in est["workloads"]}
    profiles = list(dict.fromkeys(e["profile"] for e in est["physical"]))
    fig, ax = plt.subplots(figsize=(9, 4.5))
    width = 0.8 / len(keys)
    for i, key in enumerate(keys):
        vals = [next((e["physical_qubits"] or 0 for e in est["physical"]
                      if e["workload"] == key and e["profile"] == p), 0) for p in profiles]
        ax.bar([x + i * width for x in range(len(profiles))], vals, width, label=titles[key])
    ax.set_xticks([x + 0.4 - width / 2 for x in range(len(profiles))])
    ax.set_xticklabels([p.split(" (")[0] for p in profiles], fontsize=8)
    ax.set_yscale("log")
    ax.set_ylabel("physical qubits")
    ax.legend(fontsize=8)
    ax.grid(True, axis="y", alpha=0.3)
    return _png(fig, "profiles")


def _mosca(shelf_life: float, migration: float) -> str:
    today = date.today().year
    rows = []
    for label, year in (("Optimistic for the attacker", 2030), ("Middle", 2033), ("Conservative", 2040)):
        z = year - today
        x_plus_y = shelf_life + migration
        verdict = ("<b class=bad>At risk: data encrypted today is exposed before it expires</b>" if x_plus_y > z
                   else "<b class=ok>Safe</b>")
        rows.append([label, year, f"{z:g}", f"{x_plus_y:g}", verdict])
    return _table(["Quantum computer arrival scenario", "Year", "z (years to Q-Day)", "x + y", "Verdict"], rows)


def build(shelf_life: float = 10, migration: float = 5) -> str:
    est = json.loads((RESULTS / "estimates.json").read_text())
    runs = json.loads((RESULTS / "runs.json").read_text()) if (RESULTS / "runs.json").exists() else {}
    workloads = {w["key"]: w for w in est["workloads"]}

    toy_rows = []
    if r := runs.get("rsa"):
        toy_rows.append(["Shor · RSA", f"N = {r['N']}", f"{r['factors'][0]} × {r['factors'][1]}", r["shots"], r["seconds"]])
    if r := runs.get("ecdlp"):
        c = r["curve"]
        toy_rows.append(["Shor · ECDLP", f"F_{c['p']}, |G| = {c['order']}",
                         f"d = {r['recovered']} (true {r['secret']})", r["shots"], r["seconds"]])
    if r := runs.get("grover"):
        toy_rows.append(["Grover · AES-128", f"{r['unknown_bits']} unknown key bits",
                         "key recovered" if r["success"] else "miss", 1, r["seconds"]])
    if r := runs.get("lwe"):
        toy_rows.append(["Grover · LWE", f"n={r['n']}, m={r['m']}, q={r['q']}",
                         "secret recovered" if r["success"] else "miss", 1, r["seconds"]])

    est_rows = []
    for key, w in workloads.items():
        c = w["counts"]
        main = next(e for e in est["physical"] if e["workload"] == key and e["profile"] == MAIN_PROFILE)
        best = min((e for e in est["physical"] if e["workload"] == key and e["physical_qubits"]),
                   key=lambda e: e["physical_qubits"])
        est_rows.append([
            ("<b>" if key.endswith("qday") else "") + html.escape(w["title"]),
            f"{c.get('numQubits', 0):,}", f"{c.get('cczCount', 0):.2e}",
            f"{main['physical_qubits']:,}" if main["physical_qubits"] else "—",
            _fmt_seconds(main["expected_seconds"]),
            f"{best['physical_qubits']:,} ({html.escape(best['profile'].split(' (')[0])})",
            html.escape(w["source"]),
        ])

    grover_rows = [[f"2^{g['maxdepth_log2']}", f"2^{g['serial_toffolis_log2']:.1f}",
                    f"2^{g['parallel_machines_log2']:.1f}", f"2^{g['total_with_maxdepth_log2']:.1f}"]
                   for g in est["grover_aes128"]]
    g0 = est["grover_aes128"][0]

    kem_rows = [[s.name, s.nist_level, s.beta, f"{s.classical_bits:.1f}", s.spec_classical_core_svp,
                 f"{s.quantum_bits:.1f}", f"{s.quantum_bits_laarhoven:.1f}"] for s in ml_kem_security()]

    news = "".join(f'<li><b>{d}</b>: {html.escape(t)} <a href="{u}">source</a></li>' for d, t, u in NEWS)
    gidney_ekera = next(e for e in est["physical"]
                        if e["workload"] == "rsa2048-gidney-ekera-2019" and e["profile"] == MAIN_PROFILE)

    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Q-Day Lab</title><style>
body{{font-family:system-ui,sans-serif;max-width:1100px;margin:auto;padding:24px;background:#0d1117;color:#e6edf3;line-height:1.6}}
h1{{color:#ff7b72}} h2{{color:#79c0ff;border-bottom:1px solid #30363d;padding-bottom:4px;margin-top:40px}}
table{{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px}} th,td{{border:1px solid #30363d;padding:6px 8px;text-align:center}}
th{{background:#161b22}} img{{max-width:100%;background:#fff;border-radius:8px;margin:10px 0}} a{{color:#58a6ff}}
.bad{{color:#ff7b72}} .ok{{color:#3fb950}} .note{{color:#8b949e;font-size:13px}} td:first-child{{text-align:left}}
</style></head><body>
<h1>Q-Day Lab report</h1>
<p class=note>Generated {date.today()} · circuits in Q# with the QDK, resource estimates with <code>qdk.qre</code></p>

<h2>Recent news</h2><ul>{news}</ul>

<h2>1. Attacks executed on the simulator (toy sizes)</h2>
<p>The same Q# circuits that are estimated at full size below were executed end to end at small sizes and recovered the key or factors.</p>
{_table(["Attack", "Instance", "Result", "Shots", "Seconds"], toy_rows)}

<h2>2. Full size: RSA-2048 and secp256k1</h2>
<p>"Main hardware" is {MAIN_PROFILE}. Expected runtime includes repeated shots. The estimator executes Toffoli gates
one after another and does not model yoked storage, so runtimes are upper bounds compared with the papers; qubit counts
are comparable (Gidney–Ekerå 2019: 20 million in the paper, {gidney_ekera['physical_qubits']:,} with this model).</p>
{_table(["Workload", "Logical qubits", "Toffoli", "Physical qubits (main hardware)", "Expected runtime", "Fewest physical qubits (best hardware)", "Source"], est_rows)}
{_frontier_chart(est)}
{_profile_chart(est)}
<p class=note>Why this repo's circuits (red stars) trail the records: textbook Kaliski inversion and 2n exponent bits,
versus approximate residue arithmetic (Chevignard et al.), Ekerå–Håstad exponents and curve-specific circuits.</p>

<h2>3. Grover against AES-128</h2>
<p>One Grover iteration (full AES-128 oracle, 2 plaintext/ciphertext pairs): {g0['toffolis_per_iteration']:,} Toffoli gates
and {g0['logical_qubits']} logical qubits. Iterations needed ≈ 2^{math.log2(g0['iterations']):.1f}.
Under NIST's MAXDEPTH limits the search must be split across parallel machines and the total cost explodes:</p>
{_table(["MAXDEPTH", "Serial depth needed (Toffoli)", "Parallel machines", "Total Toffoli"], grover_rows)}

<h2>4. ML-KEM core-SVP security</h2>
<p>Primal uSVP attack, the methodology of the Kyber specification. The "Spec" column is the published Kyber value; the
match validates the computation. According to IBM and the CIRG, the November 2026 Anthropic quantum attack needs well
beyond 2^1000 quantum operations against these parameters.</p>
{_table(["Scheme", "NIST level", "β", "Classical 0.292β", "Spec", "Quantum 0.257β", "Quantum 0.265β"], kem_rows)}

<h2>5. Mosca's inequality: x + y &gt; z?</h2>
<p>x = how long data must stay secret ({shelf_life:g} years), y = time to migrate to PQC ({migration:g} years),
z = years until Q-Day.</p>
{_mosca(shelf_life, migration)}
</body></html>"""
    out = RESULTS / "report.html"
    out.write_text(page, encoding="utf-8")
    return str(out)
