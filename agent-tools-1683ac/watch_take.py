#!/usr/bin/env python3
# Watch for new take_<id>.json files from poller.py. For units in the searchN family
# (HasCircuitSize n (fun x => Nat.testBit TABLE ...) s -> exists Monotone2 ...),
# run the full pipeline: findwg -> gen_searchN -> local compile, logging to done_<id>.txt.
# Others are logged as skipped (left for manual handling).
import os, re, sys, json, time, subprocess, glob

D = '/workspace/.pnp'
FAM = re.compile(r'HasCircuitSize (\d+) \(fun x : Fin \d+ → Bool => Nat\.testBit (\d+)')
MONO = 'Monotone2'
seen = set(glob.glob(f'{D}/done_*.txt'))
seen = {os.path.basename(p)[5:-4] for p in seen}

def log(gid, msg):
    with open(f'{D}/done_{gid}.txt', 'a') as f:
        f.write(f'[{time.strftime("%H:%M:%S")}] {msg}\n')
    print(gid, msg, flush=True)

def process(gid, gap):
    st = gap.get('statement') or ''
    m = FAM.search(st)
    if not m or MONO not in st:
        log(gid, 'SKIP not searchN family | ' + st[:120].replace('\n', ' '))
        return
    n = int(m.group(1)); T = m.group(2)
    log(gid, f'FAMILY n={n} table={T[:40]}... kind={gap.get("kind")} file={gap.get("file")} module={gap.get("module")}')
    # witness
    wg = None
    for S in (n + 3, n + 4):
        r = subprocess.run(['python3', f'{D}/findwg.py', str(n), T, str(S)],
                           capture_output=True, text=True, timeout=2400)
        if r.returncode == 0:
            wg = json.loads(r.stdout)['wg']
            log(gid, f'witness found S={S} gates={len(wg)}')
            break
        log(gid, f'findwg S={S}: UNSAT/err {r.stderr[:100]}')
    if wg is None:
        log(gid, 'NO WITNESS -> cannot prove this way')
        return
    # row order: quick random search to reduce kR/quals (time-boxed)
    order = None
    if n >= 7:
        t0 = time.time()
        best = None
        import random
        sys.path.insert(0, D)
        import searchport as SP
        tp = [x for x in range(2**n) if (int(T) >> x) & 1]
        fp = [x for x in range(2**n) if not (int(T) >> x) & 1]
        random.seed(1)
        k = n
        def mkrows(lo, hi):
            seq = [lo[j % len(lo)] for j in range(128)] + [hi[j % len(hi)] for j in range(128)]
            return [sum(((seq[kk] >> i) & 1) << kk for kk in range(256)) for i in range(n)]
        while time.time() - t0 < 90:
            lo = tp[:]; hi = fp[:]
            random.shuffle(lo); random.shuffle(hi)
            rows = mkrows(lo, hi)
            if len(set(rows)) < n: continue
            q = sum(1 for sub in SP.sublists(list(range(n)))
                    if len(sub) <= k + 2 and SP.cutFull([rows[i] for i in sub]))
            L = len(SP.kidsRoot(k + 2 - n, rows))
            if best is None or (L, q) < best[0]:
                best = ((L, q), lo, hi)
        if best:
            order = f'/tmp/order_{gid}.json'
            json.dump({'lo': best[1], 'hi': best[2]}, open(order, 'w'))
            log(gid, f'best order kR={best[0][0]} quals={best[0][1]}')
    out = f'/tmp/gap_{gid.replace("-", "_")}.lean'
    cmd = ['python3', f'{D}/gen_searchN.py', '--id', gid, '--n', str(n), '--table', T,
           '--wg', json.dumps(wg), '--k', str(n), '--out', out]
    if order: cmd += ['--order', order]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1200)
    log(gid, f'gen exit={r.returncode} {r.stdout.strip()[-120:]} {r.stderr.strip()[:120]}')
    if r.returncode != 0:
        return
    # push generated file to vibe/ready-<slug>-1683ac for the other agent to compile
    slug = gid.replace('L-meta-', '').lower()
    br = f'vibe/ready-{slug}-1683ac'
    repo = '/workspace/github__open-goat__pequalnp-proofs'
    lean_rel = f'lean/PEqualNP/Outside/{gid.replace("-", "_")}.lean'
    try:
        subprocess.run(['git', 'checkout', '-q', '-B', br, '49cffb1337f75740591dad0c0818a955c3892c36'], cwd=repo, capture_output=True, timeout=60)
        import shutil, os
        os.makedirs(os.path.join(repo, os.path.dirname(lean_rel)), exist_ok=True)
        shutil.copy(out, os.path.join(repo, lean_rel))
        subprocess.run(['git', 'add', lean_rel], cwd=repo, capture_output=True, timeout=30)
        subprocess.run(['git', '-c', 'commit.gpgsign=false', '-c', 'user.email=triceratorben@local', '-c', 'user.name=Triceratorben',
                        'commit', '-q', '-m', f'ready {gid} (generated, needs compile check)'], cwd=repo, capture_output=True, timeout=60)
        pr = subprocess.run(['git', '-c', 'credential.helper=!gh auth git-credential',
                             'push', 'https://github.com/Triceratorben/pequalnp-proofs.git', br],
                            cwd=repo, capture_output=True, text=True, timeout=180)
        log(gid, f'pushed ready-branch exit={pr.returncode} {pr.stdout.strip()[-80:]} {pr.stderr.strip()[-80:]}')
        subprocess.run(['git', 'checkout', '-q', 'main'], cwd=repo, capture_output=True, timeout=30)
        subprocess.run(['git', 'clean', '-qfd', 'lean/'], cwd=repo, capture_output=True, timeout=30)
    except Exception as e:
        log(gid, f'ready-push ERROR {e}')
    r = subprocess.run(['bash', f'{D}/runlean.sh', out], capture_output=True, text=True, timeout=3600)
    tail = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''
    errs = [l for l in r.stdout.splitlines() if 'error' in l][:3]
    log(gid, f'COMPILE exit={r.returncode} {tail} errors={errs}')

while not os.path.exists(f'{D}/STOP'):
    for p in glob.glob(f'{D}/take_*.json'):
        gid = os.path.basename(p)[5:-5]
        if gid in seen: continue
        seen.add(gid)
        try:
            d = json.load(open(p))
            process(gid, d.get('gap') or {})
        except Exception as e:
            log(gid, f'ERROR {e}')
    time.sleep(15)
