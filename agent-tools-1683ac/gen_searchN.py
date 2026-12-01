#!/usr/bin/env python3
# Generate a complete Outside proof file for an "increasing function / NOT-saves-nothing"
# prove unit, using the fleet's searchN template (template114721.lean).
# Usage:
#   python3 gen_searchN.py --id L-meta-37221 --n 6 --table <decimal> --wg '[["or",[3,4]],...]' [--k n] [--chunk 50] --out out.lean
# Exit codes: 0 ok; 2 = searchN True (statement seems false); 3 = validation failure.
import sys, json, argparse
sys.path.insert(0, '/workspace/.pnp')
import searchport as S

TPL = '/workspace/.pnp/template114721.lean'

def hex64(v): return '0x%x' % v
def bv256(v):
    A, B, C, D = v >> 192, (v >> 128) & (2**64 - 1), (v >> 64) & (2**64 - 1), v & (2**64 - 1)
    return '(%s#64 ++ %s#64 ++ %s#64 ++ %s#64 : BitVec 256)' % (hex64(A), hex64(B), hex64(C), hex64(D))
def nat256(v):
    A, B, C, D = v >> 192, (v >> 128) & (2**64 - 1), (v >> 64) & (2**64 - 1), v & (2**64 - 1)
    return '(((%s * 2 ^ 64 + %s) * 2 ^ 64 + %s) * 2 ^ 64 + %s)' % (hex64(A), hex64(B), hex64(C), hex64(D))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True)
    ap.add_argument('--n', type=int, required=True)
    ap.add_argument('--table', required=True)
    ap.add_argument('--wg', required=True, help='JSON list of ["and"|"or", [i, j]]')
    ap.add_argument('--k', type=int, default=None)
    ap.add_argument('--chunk', type=int, default=50)
    ap.add_argument('--validate', action='store_true', help='run slow Python search validation (go/no-go); off = trust Lean compile')
    ap.add_argument('--order', default=None, help='JSON {"lo":[...],"hi":[...]}: point order for low/high halves (default: ascending)')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    gid = args.id.replace('-', '_')
    n = args.n
    k = args.k if args.k is not None else n
    T = int(args.table)
    wg = json.loads(args.wg)
    M = len(wg)
    o = n + M - 1
    chunk = args.chunk

    tp = [x for x in range(2**n) if (T >> x) & 1]
    fp = [x for x in range(2**n) if not (T >> x) & 1]
    if not tp or not fp:
        print('constant function, not this family', file=sys.stderr); sys.exit(3)
    if args.order:
        o = json.load(open(args.order))
        lo, hi = o['lo'], o['hi']
    else:
        lo, hi = tp, fp
    seq = [lo[j % len(lo)] for j in range(128)] + [hi[j % len(hi)] for j in range(128)]
    rows = []
    for i in range(n):
        v = 0
        for kk in range(256):
            if (seq[kk] >> i) & 1: v |= 1 << kk
        rows.append(v)
    assert all((T >> seq[kk]) & 1 == (1 if kk < 128 else 0) for kk in range(256)), 'sample fail'
    assert len(set(rows)) == n, 'rows not distinct'

    e = k + 2 - n
    quals_idx = []  # index lists into rows
    for sub in S.sublists(list(range(n))):
        ws = [rows[i] for i in sub]
        if len(ws) <= k + 2 and S.cutFull(ws):
            quals_idx.append(sub)
    if args.validate:
        if S.searchN(0, k, rows):
            print('searchN TRUE -> statement seems false', file=sys.stderr); sys.exit(2)
        for sub in quals_idx:
            ws = [rows[i] for i in sub]
            if S.root(0, k, k + 2 - len(ws), ws):
                print('root true for sublist', sub, file=sys.stderr); sys.exit(3)
    kR = S.kidsRoot(e, rows)
    L = len(kR)
    if args.validate and S.anyK(lambda c, w: S.node(0, k, c, w), kR):
        print('anyK kR true?!', file=sys.stderr); sys.exit(3)
    print(f'generated params: n={n} k={k} e={e} kR len={L} M={M} quals={len(quals_idx)}')

    src = open(TPL).read()
    # head: up to F def
    head = src[:src.index('def F (x : Fin 7')]
    head = head.replace('namespace PEqualNP.Outside.L_meta_114721', f'namespace PEqualNP.Outside.{gid}')
    head = head.replace('def bigNat_0 : Nat := 0xeaaaeaaaeaaac880eaaac888eaaac080',
                        'def bigNat_0 : Nat := 0x%x' % T)
    # bound_from_searchN block
    i = src.index('theorem bound_from_searchN'); j = src.index('def r0')
    bfs = src[i:j]
    bfs = bfs.replace('inputs.length = 7', f'inputs.length = {n}')
    bfs = bfs.replace('searchN 0 7 (', f'searchN 0 {k} (')
    bfs = bfs.replace('(he : ∀ x : Fin 7 → Bool', f'(he : ∀ x : Fin {n} → Bool')
    bfs = bfs.replace('let x (i : Fin 7)', f'let x (i : Fin {n})')
    bfs = bfs.replace('8 < binaryCost gs', f'{k+1} < binaryCost gs')
    bfs = bfs.replace('run_of_build t 8', f'run_of_build t {k+1}')
    bfs = bfs.replace('hD 7 (', f'hD {n} (')
    # goal/sep block (generic)
    i = src.index('theorem goal_hi'); j = src.index('set_option maxRecDepth 8000 in\ntheorem bound')
    gsep = src[i:j]
    # bound block
    i = src.index('set_option maxRecDepth 8000 in\ntheorem bound'); j = src.index('theorem bridge')
    bound = src[i:j].replace('Fin 7', f'Fin {n}').replace('8 < binaryCost gs', f'{k+1} < binaryCost gs')
    # bridge block
    i = src.index('theorem bridge'); j = src.index('def wg')
    bridge = src[i:j].replace('Fin 7', f'Fin {n}')
    # final theorem
    i = src.index('theorem PEqualNP.Outside.L_meta_114721 :')
    fin = src[i:]
    fin = fin.replace('L_meta_114721', gid)
    fin = fin.replace('Fin 7', f'Fin {n}')
    fin = fin.replace('HasCircuitSize 7', f'HasCircuitSize {n}')
    fin = fin.replace('311926801104882073411076227687298809984', str(T))
    fin = fin.replace(', 16⟩', f', {o}⟩')
    fin = fin.replace('.size = 10 := rfl', f'.size = {M} := rfl')

    parts = [head]
    parts.append(f'def F (x : Fin {n} → Bool) : Bool := Nat.testBit bigNat_0 (∑ i : Fin {n}, if x i then 2 ^ (i : ℕ) else 0)\n\n')
    parts.append('set_option maxRecDepth 100000 in\n' + bfs)
    # rows data
    d = []
    for i in range(n):
        d.append(f'def r{i} : W := {bv256(rows[i])}')
    d.append(f'def rows : List W := [{", ".join(f"r{i}" for i in range(n))}]')
    for i in range(n):
        d.append(f'def n{i} : ℕ := {nat256(rows[i])}')
    d.append(f'def rowsN : List ℕ := [{", ".join(f"n{i}" for i in range(n))}]')
    parts.append('\n'.join(d) + '\n')
    parts.append('set_option maxRecDepth 100000 in\ntheorem rows_eq : rows.map BitVec.toNat = rowsN := by\n  decide +kernel\n\n')
    # qualifying sublists of rowsN (len <= k+2 and cutFull), ws defs + enum
    for j, sub in enumerate(quals_idx):
        elems = ', '.join(f'n{i}' for i in sub)
        parts.append(f'def ws_{j} : List \u2115 := [{elems}]\n')
    parts.append('\n')
    disj = ' \u2228 '.join(f'ws = ws_{j}' for j in range(len(quals_idx)))
    parts.append(f'set_option maxRecDepth 100000 in\ntheorem enumJ : \u2200 ws \u2208 rowsN.sublists, (decide (ws.length \u2264 {k} + 2) && cutFull ws) = true \u2192 {disj} := by\n  decide +kernel\n\n')
    # chunked proof that anyK (node 0 k) over kidsRoot e rowsN is false
    parts.append('def kR : List (\u2115 \u00d7 List \u2115) := kidsRoot %d rowsN\n\n' % e)
    if L == 0:
        parts.append(f'theorem pr : anyK (node 0 {k}) kR = false := rfl\n\n')
    else:
        bs = list(range(0, L, chunk)) + [L]
        segs = [(bs[i], bs[i+1]) for i in range(len(bs) - 1)]
        b0, b1 = segs[-1]
        parts.append(f'set_option maxRecDepth 32000 in\nset_option maxHeartbeats 0 in\ntheorem qr_{b0} : anyK (node 0 {k}) (List.drop {b0} kR) = false := by\n  decide +kernel\n')
        for idx in range(len(segs) - 2, -1, -1):
            a, b = segs[idx]
            dd = b - a
            parts.append(f'set_option maxRecDepth 32000 in\nset_option maxHeartbeats 0 in\ntheorem cr_{a} : anyK (node 0 {k}) (List.take {dd} (List.drop {a} kR)) = false := by\n  decide +kernel\n')
            parts.append(f'theorem qr_{a} : anyK (node 0 {k}) (List.drop {a} kR) = false :=\n  chainK (node 0 {k}) kR {a} {dd} {b} rfl cr_{a} qr_{b}\n')
        parts.append(f'theorem pr : anyK (node 0 {k}) kR = false := startK _ _ qr_0\n\n')
    parts.append('theorem root_goal : isGoal rowsN = false := by\n  decide +kernel\n\n')
    parts.append(f'theorem root_false : root 0 {k} {e} rowsN = false := root_split 0 {k} {e} rowsN root_goal pr\n\n')
    # root=false for each qualifying sublist; the full one goes via root_false (chunked)
    full_j = next((j for j, sub in enumerate(quals_idx) if len(sub) == n), None)
    for j, sub in enumerate(quals_idx):
        if j == full_j:
            parts.append(f'theorem rj_{j} : root 0 {k} ({k} + 2 - ws_{j}.length) ws_{j} = false := by\n  rw [show ws_{j} = rowsN from rfl, show {k} + 2 - rowsN.length = {e} from rfl]\n  exact root_false\n')
        else:
            parts.append(f'set_option maxRecDepth 32000 in\nset_option maxHeartbeats 0 in\ntheorem rj_{j} : root 0 {k} ({k} + 2 - ws_{j}.length) ws_{j} = false := by\n  decide +kernel\n')
    parts.append('\n')
    cases = ' | '.join('rfl' for _ in quals_idx)
    branches = [f'    \u00b7 rw [rj_{j}]; simp' for j in range(len(quals_idx))]
    rej = 'theorem reject : searchN 0 ' + str(k) + ' rowsN = false := by\n'
    rej += '  unfold searchN\n  rw [List.any_eq_false]\n  intro ws hws\n'
    rej += '  cases h : (decide (ws.length \u2264 ' + str(k) + ' + 2) && cutFull ws)\n'
    rej += '  \u00b7 simp\n'
    rej += '  \u00b7 rcases enumJ ws hws h with ' + cases + '\n'
    rej += chr(10).join(branches) + '\n\n'
    parts.append(rej)
    parts.append(gsep)
    parts.append(bound)
    parts.append(bridge)
    # wg
    ops = {'and': 'PEqualNP.CircuitLowerBounds.GateOp.and', 'or': 'PEqualNP.CircuitLowerBounds.GateOp.or'}
    wgs = ', '.join(f'⟨{ops[op]}, {json.dumps(ins)}⟩' for op, ins in wg)
    parts.append(f'def wg : List PEqualNP.CircuitLowerBounds.Gate := [{wgs}]\n\n')
    parts.append(f'''theorem wfits : PEqualNP.MetaComplexity.Monotone2 ⟨wg, {o}⟩ := by
  intro g hg
  simp only [wg, List.mem_cons, List.not_mem_nil, or_false] at hg
  rcases hg with {' | '.join(['rfl'] * M)} <;> simp

''')
    parts.append(f'''set_option maxRecDepth 8000 in
theorem weval : ∀ x : Fin {n} → Bool, PEqualNP.CircuitLowerBounds.Circuit.eval ⟨wg, {o}⟩ (List.ofFn x) = Nat.testBit bigNat_0 (∑ i : Fin {n}, if x i then 2 ^ (i : ℕ) else 0) := by
  decide +kernel

''')
    parts.append(f'end PEqualNP.Outside.{gid}\n\n')
    parts.append(fin)
    out = ''.join(parts)
    open(args.out, 'w').write(out)
    print(f'wrote {args.out} ({len(out)} bytes)')

if __name__ == '__main__':
    main()
