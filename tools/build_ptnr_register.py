#!/usr/bin/env python3
"""Turn the hand-transcribed PTNR register rows (tools/ptnr_register_rows.txt)
into data/ptnr_register_2026-12-05.csv. Edit the rows file, then rerun.
Row format: page|sheet|train|description|line|came_by|arrive|depart|sent_to|remark|verify(v)
"""
import csv, json, re, sys, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/ptnr_register_rows.txt', encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/PTNR.json'))
plat = {l['id']: '/'.join(l['platforms']) for l in lay['lines']}
mins = lambda t: int(t[:2])*60+int(t[3:]) if t.strip() else None
def kind(desc, train, line, came=''):
    d = desc.upper()
    if re.match(r'(EL|EI|DSL)\b|\bDSL GHH|POWER|LOCO|CANCEL|VP\b|TLW', d) and not re.search(r'EXP|PASS', d):
        return 'Loco/light'
    if re.search(r'EXP|PASS|EMU|DMU|ECR|ODYSSEY|MSTR|RAJ|DEEPIKA|VANDE|GARIB', d): return 'Coaching'
    if re.fullmatch(r'[12]\d{4}', train or '') or (train and train[0]=='5' and len(train)==5) or (train and train[:2]=='74'): return 'Coaching'
    if re.search(r'BOX|GT|BCN|W/C|FTR|GC|HRP|STPB|MTSS|PSRS|SLOG|CC\b|DUK|BOXN|SPR|FN\b|VIA|STD', d): return 'Goods'
    return 'Goods' if came in ('DAL','NL') else 'Unknown'
out = []; day = 0; page = None; prev = None
for r in rows:
    pg, sheet, train, desc, line, came, arr, dep, to, rem, ver = r
    arr, dep = arr.strip(), dep.strip()
    if pg != page: page, day, prev = pg, 0, None
    t = mins(arr) if arr else mins(dep)
    if t is not None:
        if prev is not None and t < prev - 360: day += 1
        prev = t
    d0 = 5 + day
    d1 = d0
    if arr and dep and mins(dep) < mins(arr):
        d1 = d0 + 1 if mins(arr) >= 1200 else d0   # past midnight only for late-evening arrivals
        if d1 == d0: ver = 'v'
    out.append({'date': f'2026-12-{d0:02d}', 'sheet': sheet, 'page': pg, 'train': train, 'description': desc,
      'type': kind(desc, train, line, came), 'line': line, 'platform': plat.get(line, ''), 'came_by': came,
      'arrive': arr, 'depart': dep, 'depart_date': f'2026-12-{d1:02d}' if dep else '', 'sent_to': to,
      'remark': rem, 'verify': 'yes' if ver.strip() == 'v' else ''})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/ptnr_register_2026-12-05.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(len(out), 'rows;', sum(1 for o in out if o['verify']), 'flagged verify;', ', '.join(f"{k}={sum(1 for o in out if o['type']==k)}" for k in ('Coaching','Goods','Loco/light','Unknown')))
