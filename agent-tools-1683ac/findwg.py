#!/usr/bin/env python3
# Find a monotone (and/or only, fan-in <= 2) circuit of size <= S computing the
# n-input function with truth table T, via kissat on enc8's tight monotone encoding.
# Usage: python3 findwg.py <n> <table-decimal> <S>
# Prints JSON: {"wg": [["and"|"or", [i, j]], ...], "output": o} or exits 1 if UNSAT.
import os, sys, subprocess, json
sys.path.insert(0, '/workspace/.pnp')
n = int(sys.argv[1]); T = int(sys.argv[2]); S = int(sys.argv[3])
os.environ['ENC_N'] = str(n); os.environ['ENC_T'] = str(T)
import enc8

c, meta = enc8.build(S, tight=True, allow_not=False)
cnf = f'/tmp/wg_{n}_{S}.cnf'
c.write(cnf)
r = subprocess.run(['/tmp/kissat/build/kissat', cnf], capture_output=True, text=True, timeout=1800)
out = r.stdout
if 'UNSATISFIABLE' in out:
    print('UNSAT', file=sys.stderr); sys.exit(1)
model = {}
for line in out.splitlines():
    if line.startswith('v '):
        for tok in line[2:].split():
            v = int(tok)
            if v > 0: model[v] = True
            elif v < 0: model[-v] = False
gates, output = enc8.decode(model, meta, S)
ok = all(enc8.simulate(gates, output, x) == bool((T >> x) & 1) for x in range(1 << n))
if not ok:
    print('model does not simulate correctly', file=sys.stderr); sys.exit(2)
wg = [[op, ins] for op, ins in gates]
print(json.dumps({'wg': wg, 'output': output}))
