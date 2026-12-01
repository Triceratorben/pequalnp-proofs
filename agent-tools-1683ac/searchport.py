# Python port of the "Fast" search machinery from the fleet's Outside template
# (lean/PEqualNP/Outside/L_meta_114721.lean on open-goat/pequalnp-proofs main).
# Literal transliteration: Nat.rec base step n = base if n==0 else step(n-1, rec(n-1));
# Bool.rec x y c = y if c else x; List.rec base step l = base if l==[] else step(h,t,rec(t)).

nP = 128
fullM = (1 << nP) - 1
hiM = fullM << nP
allM = (1 << (nP + nP)) - 1

def sub(a, b): return a - b if a >= b else 0
def sp(x): return (x >> nP) ^ x
def lor(a, b): return a | b
def land(a, b): return a & b

def cutN(l):
    acc = 0
    for w in reversed(l):
        acc = lor(sp(w), acc)
    return acc

def memN(z, l):
    return any(z == w for w in l)

def isGoal(ws):
    if not ws: return False
    w, t = ws[0], ws[1:]
    if not t:
        return True if w == hiM else (w == fullM)
    return False

def anyK(f, l):
    acc = False
    for c in l:
        v = f(c[0], c[1])
        acc = True if v else acc
    return acc

def dz(base, z): return sub(allM, lor(sp(z), base))

def keep2(e1, a, b, r, z, tail):
    if e1 == 0: return tail
    return [(e1 - 1, [z, a, b] + r)] + tail

def keepB(e1, a, b, r, base, z, tail):
    k2 = keep2(e1, a, b, r, z, tail)
    if dz(lor(base, sp(b)), z) == 0:
        return [(e1, [z, b] + r)] + k2
    return k2

def keepA(e1, a, b, r, base, z, tail):
    kb = keepB(e1, a, b, r, base, z, tail)
    if dz(lor(base, sp(a)), z) == 0:
        return [(e1, [z, a] + r)] + kb
    return kb

def keeps(e, a, b, r, base, z, tail):
    if e == 0: return tail
    return keepA(e - 1, a, b, r, base, z, tail)

def cand0(e, a, b, r, base, z, tail):
    ks = keeps(e, a, b, r, base, z, tail)
    if dz(base, z) == 0:
        return [(e, [z] + r)] + ks
    return ks

def cand(e, thr, a, b, ws, r, base, z, tail):
    if thr <= z:
        if memN(z, ws): return tail
        return cand0(e, a, b, r, base, z, tail)
    return tail

def pairKS(e, thr, a, b, ws, r, base, tail):
    t = tail
    for z in [b ^ land(a, b), a ^ land(a, b), lor(a, b), land(a, b)]:
        t = cand(e, thr, a, b, ws, r, base, z, t)
    return t

def forceN(z, k): return k(z)

def revK(pre, acc, k):
    a = acc
    for p in reversed(pre):
        a = [p] + a
    return k(a)

def insK(x, l, k):
    def rec(l, pre):
        if not l:
            return revK(pre, [x], k)
        y, ys = l[0], l[1:]
        if x <= y:
            return revK(pre, [x, y] + ys, k)
        return rec(ys, [y] + pre)
    return lambda pre: rec(l, pre)

def mkR(thr, sk, rest, k):
    if thr == 0:
        return revK(sk, rest, k)
    def k2(L):
        if not L: return k([])
        h, t = L[0], L[1:]
        return insK(h, t, k)([])
    return revK(sk, rest, k2)

def sortK(l):
    def rec(l, k):
        if not l: return k([])
        x, t = l[0], l[1:]
        def step(s):
            def inner(x2):
                return insK(x2, s, k)([])
            return forceN(x, inner)
        return rec(t, step)
    return lambda k: rec(l, k)

def canonMap(l):
    acc = []
    for c in reversed(l):
        if c[0] == 0:
            zl = c[1]
            if not zl:
                acc = acc
            else:
                z, t = zl[0], zl[1:]
                acc = sortK(t)(lambda s: forceN(z, lambda zp: [(0, [zp] + s)] + acc))
        else:
            acc = [c] + acc
    return acc

def prodN(z, l):
    acc = 1
    for w in l:
        acc = acc * (z ^ w)
    return acc

def candZ(thr, ws, r, base, z, tail):
    A = tail if prodN(z, ws) == 0 else [(0, [z] + r)] + tail
    if dz(base, z) + sub(thr, z) == 0:
        return A
    return tail

def pairZ(thr, a, b, ws, r, base, tail):
    t = tail
    for z in [b ^ land(a, b), a ^ land(a, b), lor(a, b), land(a, b)]:
        t = candZ(thr, ws, r, base, z, t)
    return t

def pairK(e, thr, a, b, ws, r, base, tail):
    if e == 0: return pairZ(thr, a, b, ws, r, base, tail)
    return pairKS(e, thr, a, b, ws, r, base, tail)

def flt0(a, b, base):
    t1 = sub(allM, lor(sp(land(a, b)), base))
    t2 = sub(allM, lor(sp(a) ^ sp(b) ^ sp(land(a, b)), base))
    t3 = sub(allM, lor(sp(a) ^ sp(land(a, b)), base))
    t4 = sub(allM, lor(sp(b) ^ sp(land(a, b)), base))
    return (t1 * t2 * t3 * t4) == 0

def fltT(a, b, base): return True

def innerK(flt, e, thr, ws, a, post):
    def f(acc, sk, tail):
        if not post: return tail
        b, rest = post[0], post[1:]
        def ih(acc2, sk2, tail2):
            return innerK(flt, e, thr, ws, a, rest)(acc2, sk2, tail2)
        if flt(a, b, lor(acc, cutN(rest))):
            return mkR(thr, sk, rest,
                lambda r: pairK(e, thr, a, b, ws, r, lor(acc, cutN(rest)),
                                ih(lor(acc, sp(b)), [b] + sk, tail)))
        return ih(lor(acc, sp(b)), [b] + sk, tail)
    return f

def outerK(flt, e, thr, ws, post):
    def f(acc, pre, tail):
        if not post: return tail
        a, rest = post[0], post[1:]
        def ih(acc2, pre2, tail2):
            return outerK(flt, e, thr, ws, rest)(acc2, pre2, tail2)
        return innerK(flt, e, thr, ws, a, rest)(acc, pre, ih(lor(acc, sp(a)), [a] + pre, tail))
    return f

def kidsG(flt, e, h, t, ws):
    return innerK(flt, e, 0, ws, h, t)(hiM, [], outerK(flt, e, h, ws, t)(lor(hiM, sp(h)), [h], []))

def kids(e, ws):
    if not ws: return []
    h, t = ws[0], ws[1:]
    if e == 0: return kidsG(flt0, e, h, t, ws)
    return canonMap(kidsG(fltT, e, h, t, ws))

def kidsRoot(e, ws):
    flt = flt0 if e == 0 else fltT
    return canonMap(outerK(flt, e, 0, ws, ws)(hiM, [], []))

def crossC(l, p, q):
    if not l:
        return (p != 0) and (q != 0)
    w, t = l[0], l[1:]
    def ih(p2, q2): return crossC(t, p2, q2)
    if p == 0: return False
    if q == 0: return False
    if ih(land(p, w), land(q, w >> nP)): return True
    return ih(p ^ land(p, w), q ^ land(q, w >> nP))

def collOK(c, ws):
    if c == 0: return True
    return not crossC(ws, fullM, fullM)

def node(c, k, e, ws):
    if k == 0: return isGoal(ws)
    if isGoal(ws): return True
    if collOK(c, ws):
        return anyK(lambda e2, ws2: node(c, k - 1, e2, ws2), kids(e, ws))
    return False

def root(c, k, e, ws):
    if isGoal(ws): return True
    return anyK(lambda cc, ww: node(c, k, cc, ww), kidsRoot(e, ws))

def cutFull(ws): return lor(cutN(ws), hiM) == allM

def sublists(l):
    if not l: return [[]]
    rest = sublists(l[1:])
    return rest + [[l[0]] + s for s in rest]

def searchN(c, k, inputs):
    for ws in sublists(inputs):
        if len(ws) <= k + 2 and cutFull(ws) and root(c, k, k + 2 - len(ws), ws):
            return True
    return False

if __name__ == '__main__':
    import sys, json, time
    def parse_rows(path):
        txt = open(path).read()
        import re
        rs = re.findall(r'def r\d+ : W := \((0x[0-9a-f]+)#64 \+\+ (0x[0-9a-f]+)#64 \+\+ (0x[0-9a-f]+)#64 \+\+ (0x[0-9a-f]+)#64 : BitVec 256\)', txt)
        rows = []
        for a, b, c, d in rs:
            rows.append((int(a, 16) << 192) | (int(b, 16) << 128) | (int(c, 16) << 64) | int(d, 16))
        return rows
    path = sys.argv[1]; k = int(sys.argv[2])
    rows = parse_rows(path)
    print('n rows =', len(rows))
    t0 = time.time()
    kR = kidsRoot(2, rows)
    print('kidsRoot 2 len =', len(kR), f'{time.time()-t0:.1f}s')
    t0 = time.time()
    v = anyK(lambda c, w: node(0, k, c, w), kR)
    print('anyK (node 0 %d) kR =' % k, v, f'{time.time()-t0:.1f}s')
    t0 = time.time()
    print('searchN 0 %d rows =' % k, searchN(0, k, rows), f'{time.time()-t0:.1f}s')
    # only_full property
    bad = [ws for ws in sublists(rows) if len(ws) <= k + 2 and cutFull(ws) and ws != rows]
    print('only_full violations:', len(bad))
