#!/usr/bin/env python3
"""regen_check.py v2.0 (2026-12-22) — swap check for the fitness knowledge base.

Checks every .md in --new against the file of the same name in --old:
  1. the footer's `bytes: N` equals the file size (the file is complete);
  2. exercise-database.md: every cue line is unchanged, unless the entry is named in --cues-changed;
  3. exercise-database.md: no exercise is lost — every entry of the old file is still an entry or is
     in the Archived list; an entry that moves to the Archived list must be named in --archived.
Prints the size change per file and one RESULT line. Exit code 0 = PASS.

usage: regen_check.py --old current --new new [--cues-changed 26,71] [--archived 114,119]
"""
import argparse, os, re, sys

def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()

def stamp_ok(path):
    data = open(path, 'rb').read()
    m = re.findall(rb'bytes: (\d+)', data[-4000:])
    if not m:
        return None, len(data)
    return int(m[-1]), len(data)

NOTE = re.compile(r'\s*\*\(.*\)\*')
STRUCK = re.compile(r'~~.*?~~')

def norm_cue(line):
    """the cue text of a bullet: struck spans and trailing *( … )* notes do not count"""
    m = re.match(r'^\s*-\s+(.*)$', line)
    if not m:
        return None
    t = NOTE.sub('', STRUCK.sub('', m.group(1))).strip()
    if not t or (t.startswith('(') and t.endswith(')')):
        return None
    return t

def entries(text):
    """{number: {'name':…, 'cues':[…], 'archived':bool}} plus the numbers in the Archived list"""
    lines = text.split('\n')
    out, cur, incue = {}, None, False
    listed = set()
    in_arch = False
    for l in lines:
        m = re.match(r'^## (\d+)\. (.*)$', l)
        if m:
            cur = m.group(1); out[cur] = {'name': m.group(2), 'cues': [], 'archived': False}
            incue = False; in_arch = False
            continue
        if l.startswith('## Archived'):
            cur = None; in_arch = True; incue = False
            continue
        if l.startswith('## ') or l.startswith('# '):
            cur = None; in_arch = False; incue = False
            continue
        if in_arch:
            for part in l.split(' · '):
                mm = re.match(r'^\s*(\d+) \S', part)
                if mm:
                    listed.add(mm.group(1))
            continue
        if cur is None:
            continue
        if l.startswith('*(ARCHIVED'):
            out[cur]['archived'] = True
        if l.startswith('**CUES'):
            incue = True
            continue
        if incue:
            if not l.strip():
                continue
            if l.lstrip().startswith('- '):
                c = norm_cue(l)
                if c:
                    out[cur]['cues'].append(c)
                continue
            incue = False
    return out, listed

def nums(s):
    return set(x.strip() for x in (s or '').split(',') if x.strip())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--old', required=True)
    ap.add_argument('--new', required=True)
    ap.add_argument('--cues-changed', default='')
    ap.add_argument('--archived', default='')
    ap.add_argument('files', nargs='*')
    a = ap.parse_args()
    files = a.files or sorted(f for f in os.listdir(a.new) if f.endswith('.md'))
    fails = 0
    print('regen_check v2.0 — old: %s · new: %s' % (a.old, a.new))
    for f in files:
        np_, op_ = os.path.join(a.new, f), os.path.join(a.old, f)
        st, size = stamp_ok(np_)
        old_size = os.path.getsize(op_) if os.path.exists(op_) else None
        tag = 'new file' if old_size is None else ('unchanged' if open(np_, 'rb').read() == open(op_, 'rb').read() else '%d → %d bytes' % (old_size, size))
        if st is None:
            print('FAIL  %s: no `bytes:` stamp in the footer' % f); fails += 1
        elif st != size:
            print('FAIL  %s: stamp %d, size %d — the file is not complete' % (f, st, size)); fails += 1
        else:
            print('ok    %s: stamp = size (%s)' % (f, tag))
        if f == 'exercise-database.md' and old_size is not None:
            o, olist = entries(read(op_)); n, nlist = entries(read(np_))
            allowed_cues, allowed_arch = nums(a.cues_changed), nums(a.archived)
            lost = moved = changed = 0
            for k, e in o.items():
                was_live = not e['archived']
                if k in n and not n[k]['archived']:
                    if was_live and e['cues'] != n[k]['cues'] and k not in allowed_cues:
                        changed += 1; fails += 1
                        gone = [c for c in e['cues'] if c not in n[k]['cues']]
                        added = [c for c in n[k]['cues'] if c not in e['cues']]
                        print('FAIL  cues changed in entry %s (%s): -%r +%r' % (k, e['name'][:30], gone[:3], added[:3]))
                elif k in nlist or (k in n and n[k]['archived']):
                    if was_live and k not in allowed_arch:
                        moved += 1; fails += 1
                        print('FAIL  entry %s (%s) moved to Archived without --archived' % (k, e['name'][:30]))
                else:
                    lost += 1; fails += 1
                    print('FAIL  entry %s (%s) is gone' % (k, e['name'][:30]))
            for k in olist:
                if k not in n and k not in nlist:
                    lost += 1; fails += 1; print('FAIL  archived name %s is gone' % k)
            live = sum(1 for e in n.values() if not e['archived'])
            cues = sum(len(e['cues']) for e in n.values() if not e['archived'])
            print('ok    exercise-database.md: %d entries in use, %d cue lines, %d names archived' % (live, cues, len(nlist) + sum(1 for e in n.values() if e['archived'])) if not (lost or moved or changed) else 'FAIL  exercise-database.md: %d lost · %d moved · %d with changed cues' % (lost, moved, changed))
    print('RESULT ALL: %s' % ('PASS' if fails == 0 else 'FAIL (%d)' % fails))
    sys.exit(0 if fails == 0 else 1)

if __name__ == '__main__':
    main()
