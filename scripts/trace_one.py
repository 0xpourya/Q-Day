"""Traces one workload's logical counts; meant to run in its own memory-capped process."""

import json
import resource
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from qday import estimate  # noqa: E402

kind, size = sys.argv[1], int(sys.argv[2])
tracer = {"rsa": estimate.trace_rsa, "ecdlp": estimate.trace_ecdlp, "aes": estimate.trace_aes_grover}[kind]
start = time.time()
print(json.dumps(tracer(size)))
peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
print(f"peak {peak_mb:.0f} MB, {time.time() - start:.1f} s", file=sys.stderr)
