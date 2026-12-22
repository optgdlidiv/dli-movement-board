#!/usr/bin/env python3
"""Turn the hand-transcribed DLI double line train register rows (tools/dli_register_rows.txt)
into data/dli_register_2026-12-21.csv and data/dli_work_items_2026-12-21.csv. Edit the rows file, then rerun.
Row format: sheet(U/D)|date|page|train|description|platform|kind|arrive|depart|entered_section|remark|verify(v)
Source: 42 photos (about 20 distinct pages, many pages photographed twice) of the DLI register for 21 Dec 2026.
Times are HHMM. arrive = col 6 (train reached DLI), depart = col 15 (train entering section signal sent),
entered_section = col 5, platform = circled number in col 4 (or the boxed number in col 14 for trains that
start at DLI). Platform is mapped to a DLI layout line with the same table as tools/convert_register.py.
kind = col 7 as written (ML, SL, NL, WL, or the NDLS line such as 4ML, 6ML).
Up sheet = trains from SZM, DKZ, DEE (towards NDLS). Down sheet = trains from ND (NDLS) to SZM, DKZ, DEE.
Many rows are guesses (blurred photos), so every row is flagged for verification.
"""
import csv, json, pathlib, re
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/dli_register_rows.txt', encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/DLI.json'))
plat = {l['id']: '/'.join(l['platforms']) for l in lay['lines']}
DLI_PF = {'16': '27', '15': '1', '14': '2', '13': '4-3', '12': '4-3', '11': '6-5', '10': '8-7', '9': '10-9',
          '8': '13', '7': '14', '6': '12-11', '5': '12-11', '4': '15', '3': '28', '2': '29', '1': '30',
          '3A': '4A-3A', '4A': '4A-3A', '11A': '12A-11A', '12A': '12A-11A'}
hm = lambda t: t[:2] + ':' + t[2:] if t.strip() else ''
mins = lambda t: int(t[:2]) * 60 + int(t[2:])
nextday = lambda d: '%d-%02d-%02d' % (int(d[:4]), int(d[5:7]), int(d[8:]) + 1)
out = []; sn = {'U': 0, 'D': 0}; seen = {}; dups = 0
for r in rows:
    assert len(r) == 12, r
    sheet, date, page, train, desc, pf, kind, arr, dep, ent, rem, ver = r
    num = re.sub(r'\D', '', train)
    key = (sheet, num or train, date)
    t0 = mins(arr or dep) if (arr or dep) else None
    if t0 is not None and any(abs(t0 - t1) <= 15 for t1 in seen.get(key, [])):
        dups += 1; continue          # same train photographed on two pages
    if t0 is not None: seen.setdefault(key, []).append(t0)
    sn[sheet] += 1
    ecr = train.upper().startswith('ECR') or 'ECR' in rem.upper()
    eng = train.upper().startswith('E/') or 'engine' in desc.lower() or 'pilot' in train.lower()
    reasons = ['reading unclear'] if ver.strip() == 'v' else []
    line = DLI_PF.get(pf, '')
    if not pf or pf == '-': reasons.append('platform not written')
    elif not line: reasons.append('platform not in DLI layout')
    if not arr and not dep: reasons.append('no times')
    elif arr and not dep: reasons.append('departure missing')
    ddate = date
    if arr and dep and dep < arr:
        if mins(arr) - mins(dep) > 720: ddate = nextday(date)
        else: reasons.append('departure before arrival')
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train,
      'type': 'ECR' if ecr else 'Engine' if eng else 'Train', 'description': desc, 'line': line, 'platform': ('PF-' + pf) if pf and pf != '-' else '', 'code': kind,
      'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '', 'entered_section': hm(ent),
      'terminates': '', 'originates': 'yes' if (not arr and dep) else '',
      'sent_to': 'NDLS' if sheet == 'U' else 'SZM/DKZ/DEE', 'remark': rem,
      'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/dli_register_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
work = [
 ('2026-12-21', 'Shift handover', 'Charge taken over by Manoj Gupta SS/SM DLI around 00:00 (note says 21/12/2026). Handover at about 06:20 on 21 Dec. Rohit Kumar SM took over at about 12:20. Jitender SS took over at 18:00 on 21 Dec. Names and times from handwriting, unconfirmed.', 29, 'yes'),
 ('2026-12-21', 'Block', 'SL (slow line) block back notes at 06:52, 07:55 and 08:15 on page 24 to 35. Details not legible.', 35, 'yes'),
 ('2026-12-20', 'Note', 'Page for 20 Dec 23:40 to 23:55 sits just before the 21 Dec 00:00 handover, so these two rows are dated 20 Dec.', 30, 'yes'),
 ('2026-12-21', 'Data gap', 'No rows between 22:55 and 24:00 on 21 Dec in the photos supplied. Some photos are blurred or repeated, so a few rows were read from the clearer copy.', 14, 'yes'),
]
with open(root/'data/dli_work_items_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f); w.writerow(['date', 'from', 'to', 'item', 'detail', 'register_page', 'verify'])
    for d, item, det, pg, v in work: w.writerow([d, '', '', item, det, pg, v])
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', dups, 'duplicates dropped;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR;', sum(1 for o in out if o['line']), 'with a mapped line')
