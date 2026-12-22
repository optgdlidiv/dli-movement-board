#!/usr/bin/env python3
"""Turn the hand-transcribed NDLS double line train register rows (tools/ndls_register_rows.txt)
into data/ndls_register_2026-12-21.csv and data/ndls_work_items_2026-12-21.csv. Edit the rows file, then rerun.
Row format: sheet(U/D)|date|page|train|description|line|kind|arrive|depart|entered_section|remark|verify(v)
Times are HHMM. arrive = col 6 (train out of section signal sent, i.e. reached NDLS), depart = col 15 (train entering
section signal sent), entered_section = col 5, line = col 9 (NDLS line = platform number, 1 to 16, 13A once).
kind = the circled code in col 8 where written (6L = 6th line towards TKJ). Both sheets hold arrivals and departures.
"""
import csv, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/ndls_register_rows.txt', encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/NDLS.json'))
plat = {l['id']: '/'.join(l['platforms']) for l in lay['lines']}
hm = lambda t: t[:2] + ':' + t[2:] if t.strip() else ''
out = []; sn = {'U': 0, 'D': 0}
for r in rows:
    assert len(r) == 12, r
    sheet, date, page, train, desc, ln, kind, arr, dep, ent, rem, ver = r
    sn[sheet] += 1
    ecr = train.upper().startswith('ECR') or 'ECR' in rem.upper().split(';')[0:1] or 'ECR' in [t.strip() for t in rem.split(';')]
    reasons = ['reading unclear'] if ver.strip() == 'v' else []
    if ln and ln not in plat: reasons.append('line not in NDLS layout')
    if not ln: reasons.append('line not written')
    if not arr and not dep: reasons.append('no times')
    ddate = date
    if arr and dep and dep < arr:
        reasons.append('departure before arrival')
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train,
      'type': 'ECR' if ecr else 'Train', 'description': desc, 'line': ln, 'platform': plat.get(ln, ''), 'code': kind,
      'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '', 'entered_section': hm(ent),
      'terminates': 'yes' if arr and not dep else '', 'originates': 'yes' if dep and not arr else '',
      'sent_to': '', 'remark': rem, 'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/ndls_register_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
work = [
 ('2026-12-21', 'Shift handover', 'Handover notes on the Down sheet around 22:40 on 20 Dec (page 1) and around 15:20 on 21 Dec (page 5), and on the Up sheet around 06:55 (page 2). Names are not readable, so none are recorded.', 5, 'yes'),
 ('2026-12-21', 'Line clear notes', 'Red notes such as LY (line clear) or EY with a train number show which train was given line clear next. They are kept in the Remark column as written.', 2, 'yes'),
 ('2026-12-21', 'Possible swapped numbers', '12003 and 12004 (Lucknow Shatabdi) and 22435 and 22436 (Vande Bharat) look to be written the other way round for arrival and departure. They are kept as written and flagged.', 2, 'yes'),
 ('2026-12-21', 'Page order', 'The 8 pages follow each other in time (Down 21:29 to 00:20, Up 01:52 to 06:58, Down 07:10 to 09:46, Up 09:40 to 12:11, Down 12:11 to 15:35, Up 15:40 to 18:03, Down 18:06 to 20:21, Up 20:08 to 23:09), so the Up and Down sheet names are the two sides of the book, not train direction. No time gaps between pages.', 2, ''),
 ('2026-12-21', 'Reading', 'Both sheets hold arrivals (cols 5 to 7) and departures (cols 12 to 16). Only the signal sent times were taken; col 7 platform times are not stored.', 3, ''),
]
with open(root/'data/ndls_work_items_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f); w.writerow(['date', 'from', 'to', 'item', 'detail', 'register_page', 'verify'])
    for d, item, det, pg, v in work: w.writerow([d, '', '', item, det, pg, v])
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR')
for o in out:
    if o['verify_reason'] not in ('', 'reading unclear'): print(' check', o['sheet'], o['train'], o['line'], o['verify_reason'])
