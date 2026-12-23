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

Second register (rows with kind DSA, pages DSA-1 to DSA-7, one 7-page scan dated 22 and 23 Dec 2026): the DLI to DSA line double line
register. Up sheet = trains received from DSA, Down sheet = trains sent to DSA. Up rows: entered_section = col 5, arrive = col 7 (time
written beside the private number, read as arrival at the DLI platform), depart = col 8 (time written beside the initials, read as the
train leaving the platform). Down rows: depart = col 15 (train entering section signal sent); no arrival is written. The circled number
in col 9 is the DLI platform. Per the DLI connection table DSA reaches every line except 15, 28, 29, 30 (PF-4, PF-3, PF-2, PF-1).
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
    if kind == 'DSA' and pf in ('1', '2', '3', '4'): reasons.append('platform not reachable from DSA per connection table')
    if not arr and not dep: reasons.append('no times' if not ent else 'no arrival or departure time')
    elif arr and not dep: reasons.append('departure missing')
    ddate = date
    if arr and dep and dep < arr:
        if mins(arr) - mins(dep) > 720: ddate = nextday(date)
        else: reasons.append('departure before arrival')
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train,
      'type': 'ECR' if ecr else 'Engine' if eng else 'Train', 'description': desc, 'line': line, 'platform': ('PF-' + pf) if pf and pf != '-' else '', 'code': kind,
      'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '', 'entered_section': hm(ent),
      'terminates': '', 'originates': 'yes' if (not arr and dep) else '',
      'sent_to': ('DKZ/DEE' if sheet == 'U' else 'DSA') if kind == 'DSA' else 'NDLS' if sheet == 'U' else 'SZM/DKZ/DEE', 'remark': rem,
      'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/dli_register_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
work = [
 ('2026-12-21', 'Shift handover', 'Charge taken over by Manoj Gupta SS/SM DLI around 00:00 (note says 21/12/2026). Handover at about 06:20 on 21 Dec. Rohit Kumar SM took over at about 12:20. Jitender SS took over at 18:00 on 21 Dec. Names and times from handwriting, unconfirmed.', 29, 'yes'),
 ('2026-12-21', 'Block', 'SL (slow line) block back notes at 06:52, 07:55 and 08:15 on page 24 to 35. Details not legible.', 35, 'yes'),
 ('2026-12-20', 'Note', 'Page for 20 Dec 23:40 to 23:55 sits just before the 21 Dec 00:00 handover, so these two rows are dated 20 Dec.', 30, 'yes'),
 ('2026-12-21', 'Data gap', 'No rows between 22:55 and 24:00 on 21 Dec in the photos supplied. Some photos are blurred or repeated, so a few rows were read from the clearer copy.', 14, 'yes'),
 ('2026-12-22', 'DSA line register', 'A separate 7-page register of the DLI to DSA line (Up = received from DSA, Down = sent to DSA) covers 22 Dec 00:04 to 23 Dec 08:32. Up arrival and departure times are read from the two time-like entries beside col 7 and col 8, Down trains have only the col 15 time. The onward side of Up trains is not written, so sent_to is assumed to be DKZ/DEE.', 1, 'yes'),
 ('2026-12-22', 'Shift handover', 'Roy Kumar SM DLI took over at about 06:14 on 22 Dec, relieved at about 14:00 (note to Rakesh Kumar SS/DLI), Ghanshyam Yadav at about 22:00 (Rakesh Kumar relieved), then Sushil Kumar SM DLI at about 06:00 on 23 Dec. Names from handwriting, unconfirmed.', 5, 'yes'),
 ('2026-12-22', 'Trains held outside', 'Between 16:30 and 18:50 on 22 Dec many Up trains waited outside the DLI home signal behind other trains (remarks ahead 64904, 64107, 64024, ECR 64583, 19270, 64906, 64151), with 40 to 90 minutes between section entry and arrival. Candidate lapse to look at.', 4, 'yes'),
 ('2026-12-22', 'Direction changes', 'Direction permitted 06:18 (P.No DSA/65, DLI/69), direction back at 06:42, direction permitted 18:53 (DLI/26, DSA/39), cancelled 19:29 (DLI/81, DSA/80). Signal down 23:20 on 22 Dec.', 2, 'yes'),
 ('2026-12-22', 'Platforms', 'Several circled platform numbers are 17, 18 or 24, which are not in the DLI layout, and some Down rows have no platform. The DLI connection table says DSA does not reach PF-1 to PF-4 (lines 15, 28, 29, 30), so no DSA trains were read on those.', 1, 'yes'),
]
with open(root/'data/dli_work_items_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f); w.writerow(['date', 'from', 'to', 'item', 'detail', 'register_page', 'verify'])
    for d, item, det, pg, v in work: w.writerow([d, '', '', item, det, pg, v])
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', dups, 'duplicates dropped;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR;', sum(1 for o in out if o['line']), 'with a mapped line')
