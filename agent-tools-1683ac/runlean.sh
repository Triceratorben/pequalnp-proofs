#!/bin/bash
LEAN=/workspace/leanenv/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean
REPO=/workspace/github__open-goat__pequalnp-proofs/lean
export LEAN_PATH=$REPO/.lake/build/lib/lean:$REPO/.lake/packages/mathlib/.lake/build/lib/lean:$REPO/.lake/packages/batteries/.lake/build/lib/lean:$REPO/.lake/packages/Qq/.lake/build/lib/lean:$REPO/.lake/packages/aesop/.lake/build/lib/lean:$REPO/.lake/packages/Cli/.lake/build/lib/lean:$REPO/.lake/packages/plausible/.lake/build/lib/lean:$REPO/.lake/packages/proofwidgets/.lake/build/lib/lean:$REPO/.lake/packages/importGraph/.lake/build/lib/lean:$REPO/.lake/packages/LeanSearchClient/.lake/build/lib/lean
python3 - "$1" <<'PY'
import subprocess, resource, sys, time
t0 = time.time()
r = subprocess.run(['/workspace/leanenv/elan/toolchains/leanprover--lean4---v4.36.0/bin/lean', sys.argv[1]], capture_output=True, text=True)
ru = resource.getrusage(resource.RUSAGE_CHILDREN)
print(r.stdout, end='')
print(r.stderr, end='')
print(f"[exit {r.returncode}, {time.time()-t0:.1f}s, maxrss {ru.ru_maxrss/1e6:.2f} GB]")
PY
