#!/usr/bin/env python3
"""OPTIONAL — let DeepSeek (or any OpenAI-compatible model) write script.json instead of Claude.

  python3 tools/write_script.py <project>            # uses SCRIPT_PROVIDER from config.env
  python3 tools/write_script.py <project> --force    # overwrite an existing script.json (old one -> script.prev.json)
  python3 tools/write_script.py --test               # check key / model with a tiny request

config.env:
  SCRIPT_PROVIDER = claude (default: Claude Code writes it, this tool does nothing)
                  | openrouter | deepseek | custom
  SCRIPT_API_KEY  = key for that provider
  SCRIPT_MODEL    = optional (openrouter: deepseek/deepseek-chat · deepseek: deepseek-chat)
  SCRIPT_BASE_URL = only for custom (any OpenAI-compatible /v1 URL)

Input : projects/<name>/transcript.txt (+ source.txt title, layout/labels are left to Claude).
Output: projects/<name>/script.json in the exact schema voice.py / build.py read. The result is
validated (times inside the hearing, `at` snapped to a real transcript line, word counts, ids)
and names that are not in the transcript/title are flagged. One automatic retry with the errors.
"""
import argparse, json, os, re, sys, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from common import proj_dir, STUDIO, target_len

DEFAULTS = {
    'openrouter': ('https://openrouter.ai/api/v1', 'deepseek/deepseek-chat'),
    'deepseek':   ('https://api.deepseek.com/v1', 'deepseek-chat'),
    'custom':     ('', ''),
}
# Commentary targets — measured on competitors, see docs/SCRIPT-GUIDE.md "Pacing" (keep in sync)
HOOK_WORDS = (35, 60)          # Verdictly / CourtroomAlice hook = 12-16 s
BLOCK_WORDS = (45, 120)        # mid blocks 16-45 s
OUTRO_WORDS = (60, 140)        # outro 20-55 s
BLOCK_EVERY_MIN = 4.5          # one block per ~4-5 min of court (measured 4.0-5.3 min)


def cfg():
    c = {}
    p = os.path.join(STUDIO, 'config.env')
    if os.path.exists(p):
        for ln in open(p, encoding='utf-8'):
            if '=' in ln and not ln.strip().startswith('#'):
                k, v = ln.strip().split('=', 1); c[k.strip()] = v.strip().strip('"')
    for k in ('SCRIPT_PROVIDER', 'SCRIPT_API_KEY', 'SCRIPT_BASE_URL', 'SCRIPT_MODEL'):
        if os.environ.get(k): c[k] = os.environ[k]
    return c


def endpoint(c):
    prov = (c.get('SCRIPT_PROVIDER') or 'claude').lower()
    if prov == 'claude':
        return prov, None, None, None
    if prov not in DEFAULTS:
        sys.exit(f'SCRIPT_PROVIDER={prov}? use claude | openrouter | deepseek | custom')
    base, model = DEFAULTS[prov]
    base = (c.get('SCRIPT_BASE_URL') or base).rstrip('/')
    model = c.get('SCRIPT_MODEL') or model
    key = c.get('SCRIPT_API_KEY')
    if not base: sys.exit('SCRIPT_PROVIDER=custom needs SCRIPT_BASE_URL in studio/config.env')
    if not model: sys.exit('SCRIPT_PROVIDER=custom needs SCRIPT_MODEL in studio/config.env')
    if not key: sys.exit(f'SCRIPT_API_KEY missing in studio/config.env (provider {prov}) — see config.env.example')
    return prov, base, model, key


def chat(base, model, key, messages, json_mode=True):
    body = {'model': model, 'messages': messages, 'temperature': 0.6, 'max_tokens': 8000}
    if json_mode: body['response_format'] = {'type': 'json_object'}
    req = urllib.request.Request(base + '/chat/completions', data=json.dumps(body).encode(), method='POST',
                                 headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json',
                                          'HTTP-Referer': 'https://court-studio.local', 'X-Title': 'Court Studio'})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors='ignore')[:400]
        if e.code in (401, 403): sys.exit(f'script API key rejected ({e.code}): {msg}')
        if e.code == 400 and json_mode:                  # some providers don't know response_format
            return chat(base, model, key, messages, json_mode=False)
        sys.exit(f'script API error {e.code}: {msg}')
    except urllib.error.URLError as e:
        sys.exit(f'cannot reach {base}: {e.reason}')
    try:
        return r['choices'][0]['message']['content']
    except (KeyError, IndexError, TypeError):
        sys.exit(f'unexpected API answer: {str(r)[:400]}')


def parse_json(txt):
    txt = re.sub(r'^```(?:json)?|```$', '', txt.strip(), flags=re.M).strip()
    try:
        return json.loads(txt)
    except ValueError:
        m = re.search(r'\{.*\}', txt, re.S)
        if m:
            try: return json.loads(m.group(0))
            except ValueError: pass
    return None


def read_transcript(d):
    p = os.path.join(d, 'transcript.txt')
    if not os.path.exists(p): sys.exit(f'missing {p} — run fetch.py + cases.py first')
    lines = []
    for ln in open(p, encoding='utf-8'):
        m = re.match(r'\s*\[\s*([\d.]+)\]\s*(.*)', ln)
        if m: lines.append((float(m.group(1)), m.group(2).strip()))
    if not lines: sys.exit('transcript.txt is empty / wrong format')
    return lines


def prompt(lines, title, n_blocks, hearing_min, target_min):
    guide = open(os.path.join(STUDIO, 'docs', 'SCRIPT-GUIDE.md'), encoding='utf-8').read()
    tx = '\n'.join(f'[{t:.1f}] {s}' for t, s in lines)
    return f"""You write the narrator script for a YouTube courtroom-commentary video (Verdictly / CourtroomAlice style).
Follow this guide exactly (it is partly Roman Urdu; the script itself must be ENGLISH):

=== GUIDE ===
{guide}
=== END GUIDE ===

Source video title: {title or '(unknown)'}
Hearing length: {hearing_min:.0f} min. Target final video: about {target_min:.0f} min.
Write: 1 hook + about {n_blocks} commentary blocks (p1..p{n_blocks}) + 1 outro.

HARD RULES
- Facts ONLY from the transcript below. No invented names, dates, amounts, charges or outcomes.
  If a name is not clearly in the transcript or title, say "the judge" / "this defendant".
- Hook {HOOK_WORDS[0]}-{HOOK_WORDS[1]} words, ends with "Let's get into it."
- Each block {BLOCK_WORDS[0]}-{BLOCK_WORDS[1]} words. Outro {OUTRO_WORDS[0]}-{OUTRO_WORDS[1]} words, ends with a comment question.
- Numbers in words ("thirty days"). No profanity.
- Every block "at" MUST be a start time copied from a transcript line, where a sentence ends, in time order,
  spread through the hearing (not bunched). Never put the verdict in the hook or highlights.
- "highlights": 2-4 hottest moments [start,end] (4-10 s each, 15-30 s total), before the verdict.
- "hearing": [first relevant line time, verdict/last relevant line end].

Return ONLY one JSON object, no markdown:
{{"title": "...", "info": {{"case_title": "...", "court": "...", "charge": "...", "judge": "..."}},
 "highlights": [[a,b],[a,b]], "hearing": [a,b], "skip": [], "auto_trim": 2.5,
 "vo": [{{"id":"hook","broll":<second>,"text":"..."}}, {{"id":"p1","at":<second>,"text":"..."}}, ...,
        {{"id":"outro","broll":<second near verdict>,"text":"..."}}]}}
(info fields: use "" when not in the transcript.)

=== TRANSCRIPT (seconds) ===
{tx}
"""


def validate(S, lines, known_text):
    errs, warns = [], []
    if not isinstance(S, dict): return ['answer is not a JSON object'], warns
    t0, t1 = lines[0][0], lines[-1][0] + 15
    starts = [t for t, _ in lines]
    h = S.get('hearing')
    if not (isinstance(h, list) and len(h) == 2 and all(isinstance(x, (int, float)) for x in h) and h[0] < h[1]):
        errs.append('"hearing" must be [start, end] seconds'); h = [t0, t1]
    h = [max(t0 - 1, float(h[0])), min(t1, float(h[1]))]; S['hearing'] = h
    hl = S.get('highlights') or []
    if hl:
        if not all(isinstance(x, list) and len(x) == 2 and x[0] < x[1] for x in hl): errs.append('"highlights" must be [[a,b],...]')
        else: S['highlights'] = [[float(a), float(b)] for a, b in hl if h[0] - 1 <= a and b <= h[1] + 1][:4]
    vo = S.get('vo')
    if not isinstance(vo, list) or len(vo) < 3: return errs + ['"vo" needs hook, blocks, outro'], warns
    ids = [v.get('id') for v in vo if isinstance(v, dict)]
    if len(ids) != len(vo) or len(set(ids)) != len(ids): errs.append('every vo item needs a unique "id"')
    if 'hook' not in ids: errs.append('missing vo "hook"')
    if 'outro' not in ids: errs.append('missing vo "outro"')
    last = -1
    for v in vo:
        if not isinstance(v, dict): continue
        txt = (v.get('text') or '').strip(); n = len(txt.split()); vid = v.get('id')
        if not txt: errs.append(f'{vid}: empty text'); continue
        lo, hi = HOOK_WORDS if vid == 'hook' else OUTRO_WORDS if vid == 'outro' else BLOCK_WORDS
        if n < lo * 0.7 or n > hi * 1.4: errs.append(f'{vid}: {n} words (want {lo}-{hi})')
        elif not lo <= n <= hi: warns.append(f'{vid}: {n} words (target {lo}-{hi})')
        if vid in ('hook', 'outro'):
            b = v.get('broll')
            if not isinstance(b, (int, float)): v['broll'] = h[0] if vid == 'hook' else max(h[0], h[1] - 20)
            else: v['broll'] = min(max(float(b), h[0]), h[1] - 2)
            v.pop('at', None)
        else:
            a = v.get('at')
            if not isinstance(a, (int, float)): errs.append(f'{vid}: needs "at" (seconds)'); continue
            snap = min(starts, key=lambda s: abs(s - a))         # must sit on a real line start
            if not h[0] < snap < h[1]: errs.append(f'{vid}: at {a} is outside the hearing {h}')
            if snap <= last: errs.append(f'{vid}: at {snap} not after the previous block')
            v['at'] = snap; last = snap; v.pop('broll', None)
    # names / numbers that are not in the transcript = likely invented
    low = known_text.lower()
    for v in vo:
        if not isinstance(v, dict): continue
        for nm in set(re.findall(r"\b(?:Judge|Officer|Mr\.|Ms\.|Mrs\.|Attorney|Prosecutor)\s+([A-Z][a-zA-Z'-]+)", v.get('text', ''))):
            if nm.lower() not in low: errs.append(f'{v.get("id")}: name "{nm}" is not in the transcript/title (invented?)')
        for num in re.findall(r'\$\s?[\d,]+|\b\d{2,}\b', v.get('text', '')):
            if re.sub(r'[$,\s]', '', num) not in re.sub(r'[$,\s]', '', low): warns.append(f'{v.get("id")}: number "{num}" not in transcript — check it')
    return errs, warns


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project', nargs='?'); ap.add_argument('--force', action='store_true')
    ap.add_argument('--test', action='store_true')
    a = ap.parse_args()
    prov, base, model, key = endpoint(cfg())
    if prov == 'claude':
        print('SCRIPT_PROVIDER=claude (default) -> Claude Code writes script.json itself (docs/SCRIPT-GUIDE.md).\n'
              'To use DeepSeek set SCRIPT_PROVIDER=openrouter|deepseek|custom + SCRIPT_API_KEY in studio/config.env.')
        return
    if a.test:
        print(f'{prov} {model}:', chat(base, model, key, [{'role': 'user', 'content': 'Reply with {"ok": true}'}])[:200]); return
    if not a.project: ap.error('project name needed')
    d = proj_dir(a.project); out = os.path.join(d, 'script.json')
    if os.path.exists(out) and not a.force:
        sys.exit(f'{out} already exists — use --force to replace it (old copy is kept as script.prev.json)')
    lines = read_transcript(d)
    title = open(os.path.join(d, 'source.txt'), encoding='utf-8').read().strip() if os.path.exists(os.path.join(d, 'source.txt')) else ''
    hear_s = lines[-1][0] - lines[0][0]
    n_blocks = max(2, round(target_len(hear_s) / 60 / BLOCK_EVERY_MIN))
    known = title + '\n' + '\n'.join(s for _, s in lines)
    msgs = [{'role': 'system', 'content': 'You output strict JSON only.'},
            {'role': 'user', 'content': prompt(lines, title, n_blocks, hear_s / 60, target_len(hear_s) / 60)}]
    S = errs = None
    for attempt in (1, 2):
        print(f'[{prov} {model}] writing script (try {attempt}) ...', flush=True)
        ans = chat(base, model, key, msgs)
        S = parse_json(ans)
        errs, warns = validate(S, lines, known) if S is not None else (['answer was not valid JSON'], [])
        if not errs: break
        print('  problems:', *errs, sep='\n   - ')
        msgs += [{'role': 'assistant', 'content': ans},
                 {'role': 'user', 'content': 'Fix these problems and return the full corrected JSON only:\n- ' + '\n- '.join(errs)}]
    if errs:
        bad = os.path.join(d, 'script.draft.json'); json.dump(S, open(bad, 'w'), indent=1)
        sys.exit(f'script still has problems after retry — draft saved to {bad}. Fix by hand (or let Claude write it).')
    S.setdefault('auto_trim', 2.5); S.setdefault('skip', []); S['script_by'] = f'{prov}:{model}'
    if os.path.exists(out): os.replace(out, os.path.join(d, 'script.prev.json'))
    json.dump(S, open(out, 'w'), indent=1, ensure_ascii=False)
    for w in warns: print('  check:', w)
    nb = sum(1 for v in S['vo'] if v['id'] not in ('hook', 'outro'))
    print(f'OK -> {out}  (hook + {nb} blocks + outro, {sum(len(v["text"].split()) for v in S["vo"])} words). Next: voice.py')


if __name__ == '__main__':
    main()
