#!/usr/bin/env python3
"""Turn the hand-transcribed DBSI double line train register rows (tools/dbsi_register_rows.txt)
into data/dbsi_register_2026-12-21.csv. Edit the rows file, then rerun.
Row format: sheet(U/D)|date|page|train|description|line|arrive|depart|reached_next|sent_to|remark|verify(v)
Times are HHMM. arrive = col 6 (train out of section signal sent, i.e. reached DBSI), depart = col 15
(entering section signal sent), reached_next = col 16 (out of section signal received from next station).
line = the circled number in col 8, read as DBSI line: 1-4 = lines 1-4, 5 = UPEMU, 6 = DNEMU, 7 = DNDAL, 8 = UPDAL
(unconfirmed, but it fits the DBSI connection tables). Up sheet: from DKZ/DEE/PTNR to SSB/ANDI/PTNR.
Down sheet: from SSB/ANDI/PTNR to DKZ/DEE/PTNR.
"""
import csv, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/dbsi_register_rows.txt', encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/DBSI.json'))
LN = {'1': '1', '2': '2', '3': '3', '4': '4', '5': 'UPEMU', '6': 'DNEMU', '7': 'DNDAL', '8': 'UPDAL'}
plat = {l['id']: '/'.join(l['platforms']) for l in lay['lines']}
stub = {s['stub']: s for side in ('left', 'right') for s in lay['connections'][side]}
lines_of = lambda name, key: set(stub[name][key])
# what the connection tables allow
OK_IN = {'U': lines_of('DKZ_UPM-L', 'rl') | lines_of('DEE_1', 'rl') | lines_of('PTNR_UPDAL', 'rl') | lines_of('PTNR_UPEMU', 'rl'),
         'D': lines_of('SSB_DNM-L', 'lr') | lines_of('PTNR_DNEMU', 'lr') | lines_of('PTNR_DNDAL', 'lr')}
OK_OUT = {('U', 'SSB'): lines_of('SSB_UPM-L', 'rl'), ('U', 'PTNR'): lines_of('PTNR_DNEMU', 'lr') | lines_of('PTNR_DNDAL', 'lr'),
          ('D', 'DKZ'): lines_of('DKZ_DNM-L', 'lr'), ('D', 'PTNR'): lines_of('PTNR_DNEMU', 'lr') | lines_of('PTNR_DNDAL', 'lr'),
          ('D', 'DEE'): lines_of('DEE_1', 'lr')}
def hm(t):
    t = t.strip()
    return t[:2] + ':' + t[2:] if t else ''
out = []; sn = {'U': 0, 'D': 0}
for r in rows:
    assert len(r) == 12, r
    sheet, date, page, train, desc, ln, arr, dep, nxt, to, rem, ver = r
    sn[sheet] += 1
    ecr = train.startswith('ECR')
    reasons = []
    if ver.strip() == 'v': reasons.append('reading unclear')
    if ecr: reasons.append('ECR meaning unconfirmed')
    line = LN.get(ln, '')
    if line:
        if sheet == 'U' and line not in OK_IN['U'] and ln: reasons.append('line not allowed on arrival by connection table')
        if (sheet, to) in OK_OUT and line not in OK_OUT[(sheet, to)]: reasons.append('line not allowed towards ' + to + ' by connection table')
    ddate = date
    if dep and arr and dep < arr and not (arr >= '2000' and dep < '0300'): reasons.append('departure before arrival')
    if dep and arr and dep < arr and arr >= '2000' and dep < '0300':
        y, m, d = map(int, date.split('-')); ddate = f'{y}-{m:02d}-{d+1:02d}'
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train, 'type': 'ECR' if ecr else 'Engine' if desc.lower().startswith('engine') else 'Train',
      'description': desc, 'line_no': ln, 'line': line, 'platform': plat.get(line, ''), 'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '',
      'reached_next': hm(nxt), 'sent_to': to, 'remark': rem.strip(), 'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/dbsi_register_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(len(out), 'rows;', sum(1 for o in out if o['sheet']=='Up'), 'up,', sum(1 for o in out if o['sheet']=='Down'), 'down;',
      sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR')
for o in out:
    if 'connection' in o['verify_reason'] or 'before' in o['verify_reason']: print(' check', o['sheet'], o['train'], o['line_no'], o['sent_to'], o['arrive'], o['verify_reason'])
