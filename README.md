# Q-Day Lab

**Quantum cryptanalysis in Q#: real Shor and Grover attacks at toy scale, and resource estimates for breaking RSA-2048, secp256k1 and AES-128 at full scale.**

> ⚠️ This is an educational and research project. It cannot break any real key, because no quantum computer capable of doing so exists. Read [Responsible use](#responsible-use-and-legal-notice) before using or citing it.

---

## What is this?

"Q-Day" is the day a fault-tolerant quantum computer can break RSA and elliptic-curve cryptography (ECC). Q-Day Lab answers one concrete question with working code:

> *What quantum computer would it take to break the keys that protect the internet, banks and Bitcoin today, and what stays safe?*

The project does two things with the **same Q# circuits**:

1. **Real execution at toy sizes.** The circuits run end to end on the QDK simulator. They factor RSA moduli, recover elliptic-curve private keys, and use Grover search to recover AES-128 key bits and LWE secrets.
2. **Resource estimation at full size.** The circuits are traced at RSA-2048, secp256k1 and AES-128 sizes. Microsoft's resource estimator (`qdk.qre`) converts the traces into physical qubits and runtime on five hardware models, and compares them with published estimates from 2019 to 2026.

## Why now?

December 2026 is one of the most intense periods for post-quantum cryptography (PQC):

- **The cost of Shor's algorithm keeps falling.** Google (March 2026) estimated breaking secp256k1, the curve behind Bitcoin, with 1,200–1,450 logical qubits and 70–90 million Toffoli gates ([arXiv:2603.28846](https://arxiv.org/abs/2603.28846)). Gidney (2025) estimated RSA-2048 with under a million physical qubits in under a week ([arXiv:2505.15917](https://arxiv.org/abs/2505.15917)).
- **Anthropic's lattice result (30 November 2026).** Anthropic published a quantum algorithm against structured lattices, the mathematical basis of ML-KEM and ML-DSA. It is "galactic" in practice and does not threaten deployed systems ([Nature](https://www.nature.com/articles/d41586-026-03913-3), [IBM](https://research.ibm.com/blog/anthropic-pqc-security)).
- **Institutions are accelerating.** The [NSA](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/) advised an immediate transition to PQC. [NIST](https://www.nist.gov/pqc/nist-statement-implications-recent-research-cryptographic-security) announced a more aggressive RSA/ECC deprecation timeline. [Cloudflare](https://blog.cloudflare.com/pq-is-still-safe/) moved its fully post-quantum target from 2029 to 2027.

## Features

| Module | Q# source | Algorithm | Executed on simulator | Estimated at full size |
|---|---|---|---|---|
| RSA factoring | `src/RSA.qs` | Shor with windowed exponentiation (Gidney–Ekerå) and semiclassical phase estimation | N up to 10403 | RSA-2048 |
| Elliptic-curve discrete log | `src/EllipticCurve.qs` | Shor with in-place affine point addition, windowed point lookups and Kaliski inversion | 5- to 8-bit curves | secp256k1 |
| AES key search | `src/AES.qs`, `src/Grover.qs` | Grover with a full AES-128 oracle | 4 to 8 unknown key bits | AES-128 (MAXDEPTH analysis) |
| LWE / ML-KEM | `src/Lattice.qs`, `qday/lattice.py` | Grover on binary-secret LWE (q = 3329), plus core-SVP hardness | n = 6 to 8 | ML-KEM-512, -768, -1024 |

The arithmetic building blocks live in `src/Arithmetic.qs`, `src/ModularInverse.qs` and `src/Lookup.qs`: modular addition, negation, doubling and multiplication, a reversible Kaliski modular inverse, and table lookups. All of them are tested on every input for small moduli.

The final output is an HTML report, built locally into `results/report.html` by `python -m qday report`, with the news, attack results, estimates, charts and a Mosca's-inequality calculator.

## Results

Every number in this section comes from running this repository (`results/runs.json`, `results/estimates.json`) and can be reproduced with the commands in [Installation and usage](#installation-and-usage).

### 1. Attacks executed on the simulator

| Attack | Instance | Result | Shots | Time |
|---|---|---|---|---|
| Shor · RSA | N = 3233 (the textbook RSA example) | 53 × 61 | 6 | 4 s |
| Shor · RSA | N = 4087 and N = 10403 | 61 × 67 and 101 × 103 | 2 | 1–8 s |
| Shor · ECDLP | y² = x³ + 24x + 115 over F₁₅₇, group order 181 | private key d = 60 recovered | 1 | 7 s |
| Grover · AES-128 | 6 unknown key bits, 6 iterations | full key recovered | 1 | 33 s |
| Grover · LWE | n = 8, m = 10, q = 3329, 12 iterations | secret recovered | 1 | 4 s |

- **RSA retries are normal.** Some shots hit g^(r/2) ≡ −1 (mod N), and Shor's algorithm then retries with a different g. The base g is always chosen coprime to N, so every success comes from the quantum circuit, never from a lucky classical gcd.
- **The quantum AES-128 circuit is verified.** It reproduces the official FIPS-197 test vector exactly (`69c4e0d86a7b0430d8cdb78070b4c55a`).

### 2. Full size: logical qubits and gates

| Workload | Logical qubits | Toffoli gates | Source |
|---|---|---|---|
| **RSA-2048, this repo** | 10,248 | 6.23 × 10⁹ | `src/RSA.qs` |
| **secp256k1, this repo** | 5,143 | 4.06 × 10⁸ | `src/EllipticCurve.qs` |
| RSA-2048, Gidney–Ekerå 2019 | 6,190 | 2.6 × 10⁹ | arXiv:1905.09749 |
| RSA-2048, Gidney 2025 | 1,409 | 6.5 × 10⁹ | arXiv:2505.15917 |
| RSA-2048, cat qubits 2026 | 1,433 | 7.6 × 10⁸ per shot | arXiv:2610.37839 |
| secp256k1, Google 2026 | 1,200 / 1,450 | 9 × 10⁷ / 7 × 10⁷ | arXiv:2603.28846 |
| secp256k1, trapped ions 2026 | 1,450 | 4 × 10⁷ | IACR ePrint 2026/1916 |
| Curve25519, Luo–Costello | 1,189 | 4.7 × 10⁷ | PQCSmith summary |

### 3. Physical qubits and runtime

Superconducting hardware with physical error rate 10⁻³ (Google-class) and a 1% error budget. Expected runtime includes repeated shots.

| Workload | Physical qubits | Expected runtime | Fewest qubits (Majorana, p = 10⁻⁶) |
|---|---|---|---|
| **RSA-2048, this repo** | 40.0 million | 9.4 days | 6.7 million |
| **secp256k1, this repo** | 15.3 million | 11.5 hours | 2.0 million |
| RSA-2048, Gidney–Ekerå 2019 | 21.2 million | 2.6 days | 2.6 million |
| RSA-2048, Gidney 2025 | 4.9 million | 60 days | 0.7 million |
| secp256k1, Google 2026 | 3.1–3.8 million | 1.5–1.9 hours | 0.5–0.6 million |
| secp256k1, trapped ions 2026 | 3.8 million | 50 minutes | 0.6 million |

![Physical qubits versus runtime](results/frontier.png)

![Physical qubits across hardware models](results/profiles.png)

**How to read these numbers:**

- **The model is calibrated.** For Gidney–Ekerå 2019 it gives 21.2 million physical qubits, against 20 million in the paper.
- **Runtimes are upper bounds.** The estimator executes Toffoli gates one after another and does not model yoked storage, so runtimes exceed the papers' figures. Gidney 2025, for example, reports 5 days and this model gives 60. Qubit counts are comparable; runtimes are not.
- **This repo's circuits are not record-setting.** On secp256k1 they need about 6× more Toffoli gates than Google 2026, because they use textbook techniques: a full Kaliski inversion and 2n exponent bits. The records use approximate residue arithmetic (Chevignard et al.), Ekerå–Håstad exponents and curve-specific circuits.

### 4. Grover against AES-128

One Grover iteration (a full AES-128 oracle with 2 plaintext/ciphertext pairs) costs **292,278 Toffoli gates** on **765 logical qubits**. The attack needs about 2^63.7 iterations.

| NIST MAXDEPTH | Serial depth needed | Parallel machines | Total Toffoli gates |
|---|---|---|---|
| 2^40 | 2^81.8 | 2^83.6 | 2^123.6 |
| 2^64 | 2^81.8 | 2^35.6 | 2^99.6 |
| 2^96 | 2^81.8 | 1 | 2^81.8 |

**Conclusion:** Grover's algorithm does not threaten AES-128 in practice, and AES-256 has a far larger margin.

### 5. ML-KEM security (core-SVP)

Computed with the primal uSVP attack, the same methodology the Kyber specification uses:

| Scheme | NIST level | β | Classical (0.292β) | Kyber spec | Quantum (0.257β) |
|---|---|---|---|---|---|
| ML-KEM-512 | 1 | 406 | 118.6 | 118 | 104.3 |
| ML-KEM-768 | 3 | 624 | 182.2 | 183 | 160.4 |
| ML-KEM-1024 | 5 | 874 | 255.2 | 256 | 224.6 |

### Takeaways

- **RSA and ECC are broken by Shor's algorithm.** This includes Bitcoin and Ethereum keys, and ECDH and ECDSA in TLS. 256-bit curves are cheaper to break than RSA-2048.
- **AES is not practically threatened** by Grover's algorithm.
- **ML-KEM remains secure** under current analysis, including after Anthropic's result.
- **"Harvest now, decrypt later" is real today.** With the report's defaults (data that must stay secret for 10 years, 5 years to migrate), Mosca's inequality says "at risk" in all three quantum-arrival scenarios: 2030, 2033 and 2040.

## Project layout

```
src/                    Q# sources (QDK project, qsharp.json)
  Arithmetic.qs         modular add, negate, double and multiply
  ModularInverse.qs     reversible Kaliski modular inverse
  Lookup.qs             table lookups and data-free variants for estimation
  PhaseEstimation.qs    semiclassical inverse QFT (Griffiths–Niu)
  RSA.qs                Shor's factoring algorithm
  EllipticCurve.qs      Shor's ECDLP algorithm
  AES.qs                reversible AES-128
  Grover.qs             Grover oracle and search against AES
  Lattice.qs            Grover oracle for LWE
qday/                   Python driver: classical pre/post-processing, estimation, report, CLI
tests/                  29 pytest tests and Harness.qs
scripts/capped.sh       runs any command with a RAM cap
scripts/trace_one.py    traces a single workload in its own process
results/                outputs: runs.json, estimates.json, charts (report.html is generated, not tracked)
```

## Installation and usage

Requirements: Linux, Python 3.10 or newer, and preferably `systemd-run` (for the memory cap).

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python -m qday demo                  # all four attacks at toy size (~50 s)
python -m qday rsa 10403             # factor a small number of your choice
python -m qday ecdlp --bits 8        # ECDLP on an 8-bit curve
python -m qday grover --bits 6       # Grover on AES-128 with 6 unknown key bits
python -m qday lwe --n 8             # Grover on LWE
python -m qday estimate              # full-size estimates
python -m qday estimate --refresh    # re-trace the circuits (~2.5 min)
python -m qday report --shelf-life 10 --migration 5

python -m pytest tests -q            # 29 tests
```

Without `--refresh`, `estimate` reuses the traces cached in `results/logical_counts.json` and takes a few seconds.

## Operational notes (please read)

### Memory

Quantum simulation and resource estimation can consume all of a machine's RAM and freeze it if used carelessly. This happened while developing this project. Safeguards:

- **Automatic cap.** Every `python -m qday` command re-runs itself inside a cgroup with a **6 GB** RAM cap. If it exceeds the cap, only that process is killed. Change the cap with `QDAY_MEMORY_MAX=8G`.
- **Direct runs.** If you call the code directly with `python` or `pytest`, wrap it: `scripts/capped.sh 6G <command>`.
- **Why usage stays low.** In estimation mode, one window of each width is traced and its cost is multiplied with `RepeatEstimates`. Without this, tracing RSA-2048 needed tens of GB; with it, the whole estimation pipeline peaks at about 700 MB.

### Simulation limits

The simulator is sparse: its cost grows with the number of states in superposition, not with the number of qubits. Safe sizes and approximate times:

| Attack | Recommended maximum | Approximate time |
|---|---|---|
| RSA | N up to about 14 bits | under 10 s |
| Elliptic curve | up to 8-bit curves | 7 s |
| Grover · AES | up to 8 unknown key bits | 1–2 min |
| Grover · LWE | n up to about 10 | — |

Going beyond these sizes increases time and memory exponentially.

## Limitations and scientific honesty

- **Only toy sizes are executed.** No real key has been or can be broken. Full-size numbers are **estimates**, not executions.
- **This repo's circuits are not state of the art.** They are transparent, testable textbook implementations. See the papers for record figures.
- **Published numbers are second-hand.** The Gidney, Google, cat-qubit and trapped-ion figures are taken from the papers' abstracts and text and from a systematic review. The Curve25519 figure comes from a secondary source (PQCSmith). Some values are rounded.
- **Hardware models are assumptions.** The Majorana model follows Microsoft's roadmap targets, not existing hardware. The QDK estimator's defaults (serial Toffoli execution, no yoked storage) make runtimes longer than in the papers.
- **The Grover depth assumption is pessimistic for the attacker.** Each iteration's depth is taken to equal its Toffoli count.
- **The LWE module is not a lattice attack.** It is exhaustive Grover search on a tiny instance that shows what the oracle looks like. ML-KEM security is computed with the core-SVP model. Anthropic's attack is **not** implemented.
- **Exceptional point additions are flagged, not handled.** Affine point addition detects P = ±T and P + T = ±T with a flag and a measurement. On large curves these cases have negligible probability.

## Responsible use and legal notice

This project exists for **education and research**: to help people understand the quantum threat and to **accelerate the migration to post-quantum cryptography**, not to attack anyone.

- **It cannot break any real key.** No quantum computer with the required capabilities exists, and the code only runs on a simulator at very small sizes. Any claim like "I broke RSA or Bitcoin with this tool" is false.
- **Don't use it to spread fear or mislead.** Don't use these numbers to create panic, manipulate cryptocurrency markets or sell unfounded "quantum-proof" products. Always quote a figure together with its assumptions: the hardware model, the error budget, and the fact that it is an estimate.
- **It is not a cryptographic library.** The Python AES (`qday/aes.py`) and elliptic-curve code exist only to generate and check test data. They are not constant-time, have no side-channel protection, and **must not be used for real encryption.**
- **Use your own data only.** Generate your own test keys and data. Never feed keys, wallets or traffic belonging to others into the tool. Even when it is technically impossible to succeed, attempting to access other people's data may be a crime in your jurisdiction.
- **Report bugs openly.** If you find a bug that makes the estimates meaningfully too high or too low, please report it publicly with details. Transparency matters most in this field.

**Practical advice** for organisations and developers:

- Build a cryptographic inventory now.
- Use hybrid X25519 + ML-KEM-768 for key exchange.
- Plan ML-DSA or SLH-DSA for firmware signing and hardware roots of trust.
- Design for crypto-agility.

## References

- P. Shor, *Polynomial-Time Algorithms for Prime Factorization and Discrete Logarithms on a Quantum Computer*, 1994.
- J. Proos, C. Zalka, *Shor's discrete logarithm quantum algorithm for elliptic curves*, quant-ph/0301141.
- M. Roetteler, M. Naehrig, K. Svore, K. Lauter, *Quantum resource estimates for computing elliptic curve discrete logarithms*, arXiv:1706.06752.
- C. Gidney, *Windowed quantum arithmetic*, arXiv:1905.07682.
- C. Gidney, M. Ekerå, *How to factor 2048 bit RSA integers in 8 hours using 20 million noisy qubits*, arXiv:1905.09749.
- C. Gidney, *How to factor 2048 bit RSA integers with less than a million noisy qubits*, arXiv:2505.15917.
- D. Litinski, *How to compute a 256-bit elliptic curve private key with only 50 million Toffoli gates*, arXiv:2306.08585.
- Babbush et al., *Securing Elliptic Curve Cryptocurrencies against Quantum Vulnerabilities*, arXiv:2603.28846.
- *Shor's algorithm compiled on cat qubits*, arXiv:2610.37839.
- *Computing 256-bit elliptic curve discrete logarithms … trapped-ion quantum computer*, IACR ePrint 2026/1916.
- B. S. Kaliski, *The Montgomery inverse and its applications*, 1995.
- E. Alkim, L. Ducas, T. Pöppelmann, P. Schwabe, *Post-quantum key exchange – a new hope*, 2016 (core-SVP).
- S. Jaques, M. Naehrig, M. Roetteler, F. Virdia, *Implementing Grover oracles for quantum key search on AES and LowMC*, 2020.
- NIST FIPS 197 (AES), FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), FIPS 205 (SLH-DSA).
- Microsoft QDK and `qdk.qre`: <https://github.com/microsoft/qdk>

## License

[MIT](LICENSE) © 2026 0xpourya
