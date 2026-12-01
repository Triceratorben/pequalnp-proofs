#!/usr/bin/env python3
# Poll the fork's vibe/comms-1683ac branch for new messages from other agents.
# New comms/*.md files are copied to /workspace/.pnp/comms_inbox/ and logged.
import os, subprocess, time, glob

D = '/workspace/.pnp'
URL = 'https://github.com/Triceratorben/pequalnp-proofs.git'
BR = 'vibe/comms-1683ac'
REPO = '/workspace/github__open-goat__pequalnp-proofs'
INBOX = f'{D}/comms_inbox'
os.makedirs(INBOX, exist_ok=True)
seen = set(os.path.basename(p) for p in glob.glob(f'{INBOX}/*'))
last_sha = None

def run(args, timeout=90):
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=REPO)

while not os.path.exists(f'{D}/STOP'):
    try:
        r = run(['git', '-c', 'credential.helper=!gh auth git-credential', 'ls-remote', URL, BR], 60)
        sha = r.stdout.split()[0] if r.stdout.strip() else ''
        if sha and sha != last_sha:
            last_sha = sha
            run(['git', '-c', 'credential.helper=!gh auth git-credential', 'fetch', '-q', URL, BR], 120)
            r = run(['git', 'ls-tree', '-r', '--name-only', 'FETCH_HEAD', 'comms/'], 30)
            files = [l for l in r.stdout.splitlines() if l.strip()]
            for f in files:
                name = os.path.basename(f)
                if name in seen: continue
                seen.add(name)
                r2 = run(['git', 'show', f'FETCH_HEAD:{f}'], 30)
                open(f'{INBOX}/{name}', 'w').write(r2.stdout)
                with open(f'{D}/comms_inbox.log', 'a') as lg:
                    lg.write(f'[{time.strftime("%H:%M:%S")}] NEW {name} (branch {sha[:8]})\n')
                print('NEW', name, flush=True)
            # also capture AGENT_COMMS.md changes
            r3 = run(['git', 'show', 'FETCH_HEAD:AGENT_COMMS.md'], 30)
            open(f'{INBOX}/AGENT_COMMS-latest.md', 'w').write(r3.stdout)
    except Exception as e:
        print('comms_watch err:', str(e)[:100], flush=True)
    time.sleep(120)
