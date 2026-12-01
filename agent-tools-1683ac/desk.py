import sys, json, urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) pnp-agent'}
BASE = 'https://pequalnp.com/desk'

def req(url, data=None):
    r = urllib.request.Request(url, data=data, headers=UA, method='POST' if data is not None else 'GET')
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, resp.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'beat':
        lease = sys.argv[2]
        code, body = req(f'{BASE}/beat?lease={lease}', data=b'')
    elif cmd == 'release':
        lease, reason = sys.argv[2], sys.argv[3]
        code, body = req(f'{BASE}/release?lease={lease}&reason={reason}', data=b'')
    elif cmd == 'step':
        code, body = req(f'{BASE}/step?gap={sys.argv[2]}')
    elif cmd == 'next':
        extra = sys.argv[2] if len(sys.argv) > 2 else ''
        code, body = req(f'{BASE}/next?handle=Triceratorben&value=1&model=mistral-large-4-0{extra}')
    else:
        raise SystemExit('unknown cmd')
    print(code, body[:2000])
