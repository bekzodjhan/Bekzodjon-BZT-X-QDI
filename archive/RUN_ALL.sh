#!/usr/bin/env bash
# Re-run every experiment in this archive and report PASS/FAIL.
# Two interpreters: BASE for pure Python, PROOF for the z3 scripts.
# Usage: ./RUN_ALL.sh
set -u
ROOT="$(cd "$(dirname "$0")" && pwd)"
BASE="${BASE:-/workspace/project/.venv-baseline/bin/python}"
PROOF="${PROOF:-/workspace/project/.venv-proof/bin/python}"
REPO="${REPO:-/workspace/project/BZT-EC1}"
fail=0
run() {                       # run <label> <interpreter> <script>
  local label="$1" py="$2" script="$3" t0 t1
  printf '%-34s ' "$label"
  t0=$(date +%s)
  if (cd "$ROOT" && "$py" "$script" >"/tmp/runall_$(basename "$script").log" 2>&1); then
    t1=$(date +%s); echo "PASS ($((t1-t0))s)"
  else
    t1=$(date +%s); echo "FAIL ($((t1-t0))s) -> /tmp/runall_$(basename "$script").log"; fail=1
  fi
}
echo "=== archive experiments (discovery/) ==="
run "phase3/exactness (service vector)"   "$BASE"  phase3/exactness.py
run "phase3/eightbit (structure cost)"    "$BASE"  phase3/eightbit.py
run "phase5/verify (z3 V1-V8)"            "$PROOF" phase5/verify.py
run "phase5/verify2 (lattice, rounding)"  "$BASE"  phase5/verify2.py
run "phase5/verify3 (z3 L1-L3)"           "$PROOF" phase5/verify3.py
run "phase5/mul (H32 multiplication)"     "$BASE"  phase5/mul.py
run "phase7/measure_a21h (A21H v1.4)"     "$BASE"  phase7/measure_a21h.py
run "phase8/compress_bench"               "$BASE"  phase8/compress_bench.py
run "phase9/algebra (determinant)"        "$BASE"  phase9/algebra.py
run "phase9/geometry (orientation)"       "$BASE"  phase9/geometry.py
run "phase10_sweep (eps x classes)"       "$BASE"  phase10_sweep.py
run "phase10b_hybrid (hybrid refuted)"    "$BASE"  phase10b_hybrid.py
echo
echo "=== repository package (BZT-EC1) ==="
if [ -d "$REPO" ]; then
  printf '%-34s ' "pytest tests/test_loggrid.py"
  (cd "$REPO" && "$BASE" -m pytest tests/test_loggrid.py -q >/tmp/runall_loggrid.log 2>&1) \
    && echo "PASS" || { echo "FAIL -> /tmp/runall_loggrid.log"; fail=1; }
  printf '%-34s ' "tools/loggrid_audit.py"
  (cd "$REPO" && "$BASE" tools/loggrid_audit.py >/tmp/runall_audit.log 2>&1) \
    && echo "PASS" || { echo "FAIL -> /tmp/runall_audit.log"; fail=1; }
else
  echo "repository not found at $REPO - skipped"
fi
echo
[ "$fail" -eq 0 ] && echo "ALL PASS" || echo "SOME FAILED"
exit "$fail"
