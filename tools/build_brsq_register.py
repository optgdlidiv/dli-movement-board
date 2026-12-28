#!/usr/bin/env python3
"""Turn the hand-transcribed BRSQ double line train register rows (tools/brsq_register_rows.txt)
into data/brsq_register_2026-12-21.csv and data/brsq_work_items_2026-12-21.csv. Edit the rows file, then rerun.
Row format: sheet(U/D)|date|page|train|description|line|kind|arrive|depart|entered_section|remark|verify(v)
Times are HHMM. arrive = col 6 (train reached BRSQ), depart = col 15 (train entering section signal sent),
entered_section = col 5, line = col 8 (circled), kind = col 9 as written (ML, M, GL, DAL, EMU, E/G ...; meaning unconfirmed).
Source is a phone photo of 4 spreads, low resolution, so every row is flagged for verification.
Up sheet (left page): DSJ -> BRSQ -> PTNR (L-R, lines 1, 2, 4). Down sheet (right page): PTNR -> BRSQ -> DSJ (R-L, lines 3, 4).
The circled number written like 'm' on page 1 Up rows is read as line 1, circled marks on Down rows as line 3.
Remark text after the train columns (col 18) is kept as written, mostly wagon or rake numbers.
"""
import csv, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/brsq_register_rows.txt', encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/BRSQ.json'))
plat = {l['id']: '/'.join(l['platforms']) for l in lay['lines']}
L, R = lay['connections']['left'], lay['connections']['right']
union = lambda stubs, k: set().union(*[set(s[k]) for s in stubs])
LR_L, LR_R, RL_R, RL_L = union(L, 'lr'), union(R, 'lr'), union(R, 'rl'), union(L, 'rl')
hm = lambda t: t[:2] + ':' + t[2:] if t.strip() else ''
nextday = lambda d: '%d-%02d-%02d' % (int(d[:4]), int(d[5:7]), int(d[8:]) + 1)
out = []; sn = {'U': 0, 'D': 0}
for r in rows:
    assert len(r) == 12, r
    sheet, date, page, train, desc, ln, kind, arr, dep, ent, rem, ver = r
    sn[sheet] += 1
    toks = [t.strip() for t in rem.split(';')]
    term = 'T' in toks
    orig = not arr and bool(dep)
    ecr = train.upper().startswith('ECR') or 'ECR' in desc.upper().split()
    eng = train in ('E/L', 'L/E') or 'engine' in desc.lower()
    reasons = ['reading unclear'] if ver.strip() == 'v' else []
    if ln and ln not in plat: reasons.append('line not in BRSQ layout')
    if ln in plat:
        ok = (LR_L & LR_R) if sheet == 'U' else (RL_L & RL_R)
        if ln not in ok: reasons.append('line not allowed on this sheet by connection table')
    if not ln: reasons.append('line not written')
    if not arr and not dep: reasons.append('no times')
    elif arr and not dep: reasons.append('departure missing')
    ddate = date
    if arr and dep and dep < arr:
        if int(arr[:2]) * 60 + int(arr[2:]) - int(dep[:2]) * 60 - int(dep[2:]) > 720: ddate = nextday(date)
        else: reasons.append('departure before arrival')
    d = f'{desc} (terminates at BRSQ)' if term and 'terminate' not in desc else desc
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train,
      'type': 'ECR' if ecr else 'Engine' if eng else 'Train', 'description': d, 'line': ln, 'platform': plat.get(ln, ''), 'code': kind,
      'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '', 'entered_section': hm(ent),
      'terminates': 'yes' if term else '', 'originates': 'yes' if orig else '',
      'sent_to': 'PTNR' if sheet == 'U' else 'DSJ', 'remark': rem.replace('T;', '').strip(' ;') if rem != 'T' else '',
      'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/brsq_register_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
work = [
 ('2026-12-21', 'Shift handover', 'M K Singh SM took charge at 15:00 on 21 Dec (page 3 note). He was relieved at 22:00 and Deepak Kumar took over (page 4).', 3, ''),
 ('2026-12-21', 'Staff note', 'Sh. Dilip and Lokesh at the BRSQ panel room after patrolling (page 1). Patrolling staff Rajender and Nanku arrived 04:35 and 23:15, Rajender and Manku at 01:55 on 22 Dec.', 1, 'yes'),
 ('2026-12-21', 'Disconnection', 'Track circuit disconnections noted in red on page 3: AG1 T from 18:35 to 19:05 and IT term 19:20 to 19:50, and on the Down side 04 AT/BT 16:15 to 16:45 (numbers partly legible).', 3, 'yes'),
 ('2026-12-22', 'Block', 'Up/Down block notes on 22 Dec at about 03:20 and 04:35. Details not legible.', 4, 'yes'),
 ('2026-12-24', 'Shift handover', 'Up and Down sheets: Deepak Kumar relieved at 07:00, M K Singh took charge at 15:00, Deepak Kumar took over again at about 22:00 (24 Dec scan).', '24-1', ''),
 ('2026-12-24', 'Block / disconnection', 'Block notes 09:55 and 10:25, T-405 disconnection 10:55 to 11:35 (Up sheet 24-1); T-41AT disconnection 15:30 to 16:00 (Down 24-2); T-41BT disconnection 18:25 to 18:55 (Up 24-2).', '24-1', 'yes'),
 ('2026-12-24', 'Staff note', 'Night patrolling staff Ravinder and Tushant arrived 23:15. VIP movement noted 21:00 to 21:35 on the Down sheet. The loco pilot of ECR 22581 reported that ACP was pulled 4 times between PTNR and BRSQ by an unknown person (Down 24-2).', '24-2', 'yes'),
 ('2026-12-24', 'Data gap', 'Scan covers 24 Dec 03:30 to 25 Dec 00:21 only. Up sheet has no rows 13:27 to 14:10 and 16:46 to 19:24, Down sheet none 15:30 to 17:13 (blank in the register or not photographed). 23 Dec and 24 Dec 00:00 to 03:30 are still missing.', '24-1', 'yes'),
 ('2026-12-25', 'Shift handover', 'Deepak Kumar relieved at 07:00 (25-2); Bhola Ram Meena at 05:00; Mukesh Singh took charge at 15:00; Deepak Kumar took over at 22:00 (25-6).', '25-2', ''),
 ('2026-12-25', 'Block / disconnection', 'CH-5 disconnected 00:26 to 00:50 and CH-4 01:20 to 01:50 (25-2, 25-3); track circuit disconnection 10:00 to 10:30 and 11:30 to 12:00 (25-4, 25-5); traffic block DSJ to BRSQ Up DAL 14:45 to 15:25 (25-4); relay room closed 18:52 (25-6); T-01CT disconnected 00:35 to 01:05 on 26 Dec (25-7).', '25-4', 'yes'),
 ('2026-12-25', 'Staff note', 'Night patrolling staff arrived 01:35 and 02:45; ECR 04087 stalled on line 4 from 16:28 and left Up at 23:07; VIP movement noted around 19:00 to 19:30 (25-6, margin note).', '25-6', 'yes'),
 ('2026-12-25', 'Data gap', 'Up sheet 25 Dec has no page for about 15:17 to 23:05 (only a cut edge of that page is visible in the scan), so Up rows for that period are missing. Down sheet rows run 00:31 to 22:54 and 23:00 onwards is missing. Up 25 Dec 07:41 to 08:05 blank.', '25-6', 'yes'),
 ('2026-12-26', 'Shift handover', 'Deepak Kumar SM relieved at 07:00 (26-2); Mukesh Singh Rawat took charge at 15:00 (26-2); handed over at about 22:05 (26-3).', '26-2', ''),
 ('2026-12-26', 'Block / disconnection', 'T-01CT disconnected 00:35 to 01:05, T-02CT 02:25 to 02:55, T-17TF 03:10 to 03:40 (26-1); CH-2 disconnected 09:45 to 10:15, CH-03 10:25 to 10:55 (26-2).', '26-1', 'yes'),
 ('2026-12-26', 'Staff note', 'Night patrolling staff Ravinder and Tushant arrived 23:15, 01:35 and 04:40 (26-1). ECR 19019 stabled on Up line 1 from 04:38 and left 13:20; ECR 4005 stabled on Up line 1 at 18:30; ECR 04441 shown stabled on Up line 4 (26-3, no times); BTMW ECR stabled on Down line 4 at 02:00 (26-1). 30-wagon MBMB-ATLP rake found jammed on Up and released by TM Sandeep (26-3).', '26-1', 'yes'),
 ('2026-12-26', 'Data gap', 'Scan covers 26 Dec 00:00 to 22:05 on both sheets. Down sheet after 21:54 and Up after 22:01 on 26 Dec are not in this scan. The first rows on page 26-1 repeat rows already loaded from page 25-7.', '26-3', 'yes'),
 ('2026-12-27', 'Shift handover', 'Mukesh Singh Rawat took charge at 15:00 on 27 Dec (27-1); Deepak Kumar took over at 22:00 (27-2, 27-3). Night shift staff Rajender Meena and Rajender Prashad on the Down sheet 28 Dec (27-3).', '27-1', ''),
 ('2026-12-27', 'Block / disconnection', 'Up sheet 27-2: T-02AT disconnected 19:10 to 19:40, reconnected 19:40, disconnected again 19:40 to 20:10, reconnected 20:10 (numbers partly legible). 28 Dec 27-3: another disconnection about 01:30 to 02:00 (numbers not legible).', '27-2', 'yes'),
 ('2026-12-27', 'Staff note', 'ECR 4005 shown on Up line 1 at 18:50 (to NZM, for stabling) and left 18:52. Down sheet ends 27 Dec with Couple E/L TKD at 23:05 and resumes at 00:08 on 28 Dec.', '27-2', 'yes'),
 ('2026-12-27', 'Data gap', 'Scan covers Up 27 Dec 08:14 to 28 Dec 05:53 and Down 09:42 to 28 Dec 05:59. Missing: 26 Dec 22:05 to 27 Dec 08:14 (Up) and 09:42 (Down). Down has no rows 15:37 to 16:47, Up none 22:17 to 23:14. Scan ends 28 Dec about 06:00.', '27-3', 'yes'),
 ('2026-12-21', 'Data gap', 'No Up rows between 14:10 and 16:17 and the Down sheet has a gap near 14:25 to 15:12 in the photos supplied.', 2, 'yes'),
]
with open(root/'data/brsq_work_items_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f); w.writerow(['date', 'from', 'to', 'item', 'detail', 'register_page', 'verify'])
    for d, item, det, pg, v in work: w.writerow([d, '', '', item, det, pg, v])
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR;', sum(1 for o in out if o['terminates']), 'terminate;', sum(1 for o in out if o['originates']), 'originate')
for o in out:
    if 'allowed' in o['verify_reason'] or 'before' in o['verify_reason'] or 'not in' in o['verify_reason'] or 'missing' in o['verify_reason']: print(' check', o['sheet'], o['train'], o['line'], o['arrive'], o['depart'], o['verify_reason'])
