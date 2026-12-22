#!/usr/bin/env python3
"""Turn the hand-transcribed SBB (Sahibabad) double line train register rows (tools/sbb_register_rows.txt)
into data/sbb_register_2026-12-21.csv. Edit the rows file, then rerun.
Row format: sheet(U/D)|date|page|train|description|line|arrive|depart|entered_section|code|remark|verify(v)
Times are HHMM. arrive = col 6 (train out of section signal sent, i.e. reached SBB), depart = col 15
(entering section signal sent), entered_section = col 5. line = col 8 (circled), read as the SBB line 1-8.
code = col 9 (ML, GAL, SR, A1, AT: unconfirmed, probably the route or line group the train used).
Down sheet (pages 1-12): from ANVT/DSAP/DSBP to GZB, GZB lines I and II. Up sheet (pages 13-18): from GZB to ANVT/DSAP/DSBP, GZB lines III and IV.
"""
import csv, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/sbb_register_rows.txt', encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/SBB.json'))
plat = {l['id']: '/'.join(l['platforms']) for l in lay['lines']}
hm = lambda t: t[:2] + ':' + t[2:] if t.strip() else ''
out = []; sn = {'U': 0, 'D': 0}
for r in rows:
    assert len(r) == 12, r
    sheet, date, page, train, desc, ln, arr, dep, ent, code, rem, ver = r
    sn[sheet] += 1
    reasons = ['reading unclear'] if ver.strip() == 'v' else []
    if ln not in plat: reasons.append('line not in SBB layout')
    if not arr or not dep: reasons.append('arrival or departure time missing')
    if arr and dep and dep < arr and not (arr >= '2300' and dep < '0100'): reasons.append('departure before arrival')
    if ent and arr and ent > arr and not (ent >= '2300' and arr < '0100'): reasons.append('entered section after arrival')
    ecr = train.startswith('ECR') or desc.upper().startswith('ECR') or ' ECR' in desc.upper()
    ddate = date
    if arr and dep and dep < arr and arr >= '2300' and dep < '0100':
        y, m, d = map(int, date.split('-')); ddate = f'{y}-{m:02d}-{d+1:02d}'
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train, 'type': 'ECR' if ecr else 'Engine' if 'engine' in desc.lower() else 'Train',
      'description': desc, 'line': ln, 'platform': plat.get(ln, ''), 'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '',
      'entered_section': hm(ent), 'code': code, 'sent_to': 'GZB' if sheet == 'D' else 'ANVT/DSAP/DSBP', 'remark': rem.strip(),
      'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/sbb_register_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR')
