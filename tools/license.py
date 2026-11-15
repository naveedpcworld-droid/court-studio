#!/usr/bin/env python3
"""Court Studio license — one key = one PC. Key teacher deta hai.

  python3 tools/license.py activate CS-XXXX-XXXX-XXXX     # pehli dafa (is PC se jud jati hai)
  python3 tools/license.py status
  python3 tools/license.py library      # library (links + transcripts) dobara download / update

Key ke baghair library search aur studio ke tools nahi chalte. Doosre PC pe wahi key = "doosra PC registered hai".
Naya PC liya → teacher se "reset" karwao, phir yahan activate.
Saved in ~/.court-studio/license.json (sirf is PC pe). Internet har ~12 ghante check, 30 din offline chal jata hai (server busy ho to bhi).
"""
import hashlib, json, os, platform, subprocess, sys, time, urllib.error, urllib.request, uuid

SERVER = os.environ.get('COURT_LICENSE_SERVER', 'https://court-studio-license.naveedpcworld.workers.dev')
HOME = os.path.join(os.path.expanduser('~'), '.court-studio'); FILE = os.path.join(HOME, 'license.json')
RECHECK = 12 * 3600; OFFLINE_GRACE = 30 * 86400


def _machine_id():
    s = platform.system()
    try:
        if s == 'Darwin':
            io = '/usr/sbin/ioreg' if os.path.exists('/usr/sbin/ioreg') else 'ioreg'   # absolute: launchd/cron PATH often lacks /usr/sbin
            out = subprocess.run([io, '-rd1', '-c', 'IOPlatformExpertDevice'], capture_output=True, text=True).stdout
            for ln in out.splitlines():
                if 'IOPlatformUUID' in ln: return ln.split('"')[-2]
        elif s == 'Windows':
            import winreg
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Cryptography', 0, winreg.KEY_READ | 0x0100)
            return winreg.QueryValueEx(k, 'MachineGuid')[0]
        else:
            for p in ('/etc/machine-id', '/var/lib/dbus/machine-id'):
                if os.path.exists(p): return open(p).read().strip()
    except Exception:
        pass
    return f'{uuid.getnode():x}'


def device_id():
    return hashlib.sha256(f'court-studio|{_machine_id()}|{platform.system()}'.encode()).hexdigest()[:40]


def _load():
    try: return json.load(open(FILE))
    except Exception: return {}


def _save(d):
    os.makedirs(HOME, exist_ok=True); json.dump(d, open(FILE, 'w'), indent=1)


def _call(path, key):
    body = json.dumps({'key': key, 'device': device_id(), 'host': platform.node()[:60]}).encode()
    req = urllib.request.Request(SERVER + path, data=body, method='POST',
                                 headers={'content-type': 'application/json', 'user-agent': 'court-studio/1'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=20))
    except urllib.error.HTTPError as e:
        if e.code >= 500 or e.code == 429: raise            # server busy/down = same as offline, never a refusal
        try: return json.load(e)
        except Exception: raise


def activate(key):
    r = None
    for i in range(4):                                   # server busy -> retry a few times
        try: r = _call('/activate', key.strip().upper()); break
        except Exception as e:
            if i == 3: sys.exit(f'❌ license server se rabta nahi ho saka ({e}). Internet check karke dobara chalao.')
            time.sleep(5 * (i + 1))
    if not r.get('ok'): sys.exit('❌ ' + r.get('error', 'activation failed'))
    _save({'key': key.strip().upper(), 'device': device_id(), 'ok_at': time.time(), 'name': r.get('name', '')})
    print('✅ activated on this PC' + (f" ({r['name']})" if r.get('name') else '') + '. Ab sab tools chalenge.')
    sync_library()


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _post_raw(path, payload):
    req = urllib.request.Request(SERVER + path, data=json.dumps(payload).encode(), method='POST',
                                 headers={'content-type': 'application/json', 'user-agent': 'court-studio/1'})
    return urllib.request.urlopen(req, timeout=120)


def sync_library(force=False):
    """download links + transcripts library from the teacher's server (only with a valid key on this PC)."""
    d = _load()
    if not d.get('key'): sys.exit('🔑 Pehle license activate karo.')
    who = {'key': d['key'], 'device': device_id()}
    man = None
    for i in range(8):                                   # fresh activation needs a few seconds to reach every Cloudflare edge
        try:
            man = json.load(_post_raw('/library', dict(who, file='manifest.json'))); break
        except urllib.error.HTTPError as e:
            if e.code not in (403, 429, 500, 502, 503, 504) or i == 7:
                sys.exit(f'❌ library download refused ({e.code}). License check karo: python3 tools/license.py status')
            if i == 0: print('⏳ license server se library ki ijazat aa rahi hai ...', flush=True)
            time.sleep(8)
        except Exception as e:                                # no internet / timeout
            if i == 7: sys.exit(f'❌ library download nahi ho saki ({e}). Internet check karke dobara chalao.')
            time.sleep(8)
    vf = os.path.join(ROOT, 'library', '.files.json')         # sha of every file we already have
    try: have = json.load(open(vf))
    except Exception: have = {}
    todo = [f for f in man['files'] if force or have.get(f['path']) != f['sha256']
            or (not f.get('unpack') and not os.path.exists(os.path.join(ROOT, f['path'])))]
    if not todo:
        return
    total = sum(f['size'] for f in todo); done = 0
    first = not have
    print(f'📥 library {"download" if first else "update (naye court videos)"}: {len(todo)} files, {total / 1e6:.0f} MB'
          f'{" (sirf links + transcripts, ek dafa)" if first else ""} ...', flush=True)
    for f in todo:
        dst = os.path.join(ROOT, f['path']); os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
        h = hashlib.sha256(); tmp = dst + '.part'
        for attempt in range(4):
            try:
                with _post_raw('/library', dict(who, file=f['obj'])) as r, open(tmp, 'wb') as o:
                    while True:
                        b = r.read(1 << 20)
                        if not b: break
                        o.write(b); h.update(b)
                break
            except Exception as e:
                h = hashlib.sha256(); time.sleep(8 * (attempt + 1))
                if attempt == 3: sys.exit(f'❌ download failed: {f["path"]} ({e})')
        if h.hexdigest() != f['sha256']: sys.exit(f'❌ corrupt download: {f["path"]} — dobara chalao')
        os.replace(tmp, dst); done += f['size']
        if f.get('unpack'):
            import tarfile
            with tarfile.open(dst) as t:
                try: t.extractall(ROOT, filter='data')
                except TypeError: t.extractall(ROOT)
            os.remove(dst)
        have[f['path']] = f['sha256']; os.makedirs(os.path.dirname(vf), exist_ok=True); json.dump(have, open(vf, 'w'))
        print(f'   {done * 100 // total:3d}%  {f["path"]}', flush=True)
    print('✅ library ready.')


def require():
    """call at the start of every tool. Exits with a clear message if there is no valid key for THIS PC."""
    if 'REPLACE' in SERVER: return                       # license server not deployed yet -> no check
    d = _load()
    if not d.get('key'):
        sys.exit('🔑 License key chahiye. Teacher se key lo, phir:\n   python3 tools/license.py activate CS-XXXX-XXXX-XXXX\n'
                 '(Claude se bhi keh sakte ho: "meri license key ye hai: ...")')
    if d.get('device') != device_id():
        sys.exit('🔑 Ye license kisi aur PC ka hai. Is PC pe activate karo: python3 tools/license.py activate <KEY>')
    if time.time() - d.get('ok_at', 0) < RECHECK: return
    try:
        r = _call('/check', d['key'])
    except Exception:                                   # no internet -> short grace period
        if time.time() - d.get('ok_at', 0) < OFFLINE_GRACE: return
        sys.exit('🔑 License check ke liye internet chahiye (30 din se offline).')
    if not r.get('ok'):
        sys.exit('❌ ' + r.get('error', 'license refused'))
    d['ok_at'] = time.time(); _save(d)
    try: sync_library()                                  # autopilot: new transcripts/videos from the teacher's server
    except SystemExit: pass
    except Exception: pass


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == 'activate': activate(a[1])
    elif a[:1] == ['library']: require(); sync_library(force='--force' in a)
    elif a[:1] == ['status']:
        d = _load(); print('key:', d.get('key', '—'), '| this PC:', 'yes' if d.get('device') == device_id() else 'no',
                           '| last ok:', time.ctime(d['ok_at']) if d.get('ok_at') else '—'); require(); print('✅ license ok')
    else: sys.exit(__doc__)
