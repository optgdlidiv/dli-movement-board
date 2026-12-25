#!/usr/bin/env python3
"""Turn the hand-transcribed DSJ (Delhi Safdarjung) double line train register rows (tools/dsj_register_rows.txt)
into data/dsj_register_2026-12-21.csv. Edit the rows file, then rerun.
Row format: sheet(U/D)|date|page|train|description|line|arrive|depart|entered_section|remark|verify(v)
Times are HHMM. arrive = col 6 (out of section signal sent, i.e. train reached DSJ), depart = col 15
(train entering section signal sent), entered_section = col 5 (signal received that the train entered the section from the previous station).
line = col 7 (platform/line number). Up sheet: LPNR -> DSJ -> BRSQ. Down sheet: BRSQ -> DSJ -> LPNR.
"""
import csv, json, pathlib, datetime
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/dsj_register_rows.txt', encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/DSJ.json'))
plat = {l['id']: '/'.join(l['platforms']) for l in lay['lines']}
stub = {s['stub']: s for side in ('left', 'right') for s in lay['connections'][side]}
OK = {'U': set(stub['LPNR_1']['lr']) & set(stub['BRSQ_1']['lr']), 'D': set(stub['LPNR_2']['rl']) & set(stub['BRSQ_2']['rl'])}
hm = lambda t: t[:2] + ':' + t[2:] if t.strip() else ''
out = []; sn = {'U': 0, 'D': 0}
for r in rows:
    assert len(r) == 11, r
    sheet, date, page, train, desc, ln, arr, dep, ent, rem, ver = r
    sn[sheet] += 1
    nextday = dep.startswith('+'); dep = dep.lstrip('+')  # '+HHMM' = despatched the day after the arrival date
    ddate = (datetime.date.fromisoformat(date) + datetime.timedelta(days=1)).isoformat() if nextday else date
    reasons = ['reading unclear'] if ver.strip() == 'v' else []
    if ln and ln not in OK[sheet]: reasons.append('line not allowed on this sheet by connection table')
    if not arr or not dep: reasons.append('arrival or departure time missing')
    if arr and dep and dep < arr and not nextday: reasons.append('departure before arrival')
    ecr = train.startswith('ECR') or desc.upper().startswith('ECR')
    typ = 'ECR' if ecr else 'Engine' if 'engine' in desc.lower() or train.endswith('ENG') else 'Tower wagon' if 'TOWER' in train else 'Train'
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train, 'type': typ,
      'description': desc, 'line': ln, 'platform': plat.get(ln, ''), 'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '',
      'entered_section': hm(ent), 'sent_to': 'BRSQ' if sheet == 'U' else 'LPNR', 'remark': rem.strip(),
      'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/dsj_register_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR')
for o in out:
    if 'allowed' in o['verify_reason'] or 'before' in o['verify_reason']: print(' check', o['sheet'], o['train'], o['line'], o['verify_reason'])
