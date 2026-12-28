#!/usr/bin/env python3
"""Turn the hand-transcribed DKZ double line train register rows (tools/dkz_register_rows.txt)
into data/dkz_register_2026-12-21.csv and data/dkz_work_items_2026-12-21.csv. Edit the rows file, then rerun.
Row format: sheet(U/D)|date|page|train|description|line|kind|arrive|depart|entered_section|remark|verify(v)
Times are HHMM. arrive = col 6 (train out of section signal sent, i.e. reached DKZ), depart = col 15 (train entering
section signal sent), entered_section = col 5, line = circled number in col 9 (DKZ line 1 to 6).
Up sheet (left page): DLI -> DKZ -> DBSI, uses lines 3, 2, 1. Down sheet (right page): DBSI -> DKZ -> DLI, uses lines 5, 4.
Red rows are shunting work to or from DEE (via point 38); they have a line 1 but no real train. The register covers
20 Dec 23:54 to about 03:00 on 22 Dec (sheets serial 6 and 10), then 22 Dec 04:11 to 23 Dec 02:14 (sheets serial 11 to 14, scan dated 22-12-2026; its page 1 repeats serial 10), then 23 Dec 09:04 to 24 Dec 00:20 (sheets serial 16 to 18, pages 10 to 12; sheet 15 missing), then 24 Dec 00:33 to 25 Dec 00:23 (sheets serial 18 to 22, pages 12 to 16), then 25 Dec 00:46 to 22:00 plus Down rows to 26 Dec 00:06 (scan dated 25-12-2026: page 1 is sheet 20 of 24 Dec, pages 2 to 6 are sheets 23 to 27, pages 17 to 22 here), then 26 Dec 19:12 to 28 Dec 01:48 (scan 'New Doc 12-28-2026', 5 pages, labelled 23 to 27 here; sheets 28 onwards up to 26 Dec 19:00 not supplied).
"""
import csv, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/dkz_register_rows.txt', encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/DKZ.json'))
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
    if ln and ln not in plat: reasons.append('line not in DKZ layout')
    if ln in plat:
        ok = (RL_L & RL_R) if sheet == 'U' else (LR_L & LR_R)
        if ln not in ok: reasons.append('line not allowed on this sheet by connection table')
    if not ln: reasons.append('line not written')
    if not arr and not dep: reasons.append('no times')
    elif arr and not dep: reasons.append('departure missing')
    ddate = date
    if arr and dep and dep < arr:
        if int(arr[:2]) * 60 + int(arr[2:]) - int(dep[:2]) * 60 - int(dep[2:]) > 720: ddate = nextday(date)
        else: reasons.append('departure before arrival')
    d = f'{desc} (terminates at DKZ)' if term and 'terminate' not in desc else desc
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train,
      'type': 'ECR' if ecr else 'Engine' if eng else 'Train', 'description': d, 'line': ln, 'platform': plat.get(ln, ''), 'code': kind,
      'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '', 'entered_section': hm(ent),
      'terminates': 'yes' if term else '', 'originates': 'yes' if orig else '',
      'sent_to': 'DBSI' if sheet == 'U' else 'DLI', 'remark': rem.replace('T;', '').strip(' ;') if rem != 'T' else '',
      'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/dkz_register_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
work = [
 ('2026-12-21', 'Shift handover', 'Relieved at 08:15 by SM Pankaj Kumar Jha (DKZ), who took charge at 08:00 per the notes. At 16:15 he handed over to K N Pandey. At 23:45 Jay Mangal SM DKZ took charge (the note says relieved at 00:15 on 22 Dec). Names read from handwriting, unconfirmed.', 3, 'yes'),
 ('2026-12-21', 'Signal disconnection', 'Disconnection of signal no. 37 from 08:30 to 08:50, reconnected at 08:50 with indication on the panel (page 3).', 3, ''),
 ('2026-12-21', 'Power block', 'P/B and T/B permitted by CNL from 12:10 to 13:20 for OHE work at points 143a, 143b and 149a, 149b. Cancelled at 13:20 (page 5).', 5, 'yes'),
 ('2026-12-21', 'Relay room', 'Relay room opened at 10:20 for MSDAC description (DKZ 63, CNL 17), closed at 12:15 (page 3).', 3, 'yes'),
 ('2026-12-22', 'Night inspection', 'Night inspection by SS DKZ noted around 02:00 (page 9).', 9, 'yes'),
 ('2026-12-21', 'Shunting', 'Red rows are shunting movements between DEE and DKZ via point 38, mostly with ECR rakes. They appear as engine or ECR rows with a line 1 and no real train number.', 1, ''),
 ('2026-12-22', 'Shift handover', 'Jay Mangal SM DKZ relieved at 08:15 by K N Pandey. At 16:15 relieved again (note says taken over at 15:45 by a Sm DKZ, name unclear). At 00:15 on 23 Dec K N Pandey took charge (name of the SM relieved unclear). Names read from handwriting, unconfirmed.', 2, 'yes'),
 ('2026-12-22', 'Track disconnection', 'Disconnection of track no. 06 AT/BT/CT for MTS from 08:50, reconnected at 09:20 (page 2).', 2, ''),
 ('2026-12-23', 'Point disconnection', 'Disconnection of point no. 150 A/B for MTS from 01:28, reconnected at 01:55 (page 5).', 5, ''),
 ('2026-12-22', 'Long halts', 'ECR 12691 Up line 3 08:38 to 10:30, ECR 74109 Up line 3 10:30 to 12:15, ECR 15308 Down line 5 13:33 to 14:01, ECR 15565 Down line 5 15:16 to 16:02.', 3, ''),
 ('2026-12-22', 'Data note', 'Page 1 of the 22-12-2026 scan is serial 10 (already loaded from the 21 Dec scan), so only pages 2 to 5 (serial 11 to 14) were added. Up rows have a gap 16:42 to 18:12 on 22 Dec; check the register for missing entries.', 4, 'yes'),
 ('2026-12-23', 'Third scan (5 photos)', 'Pages 1 and 2 repeat 22 Dec sheets already loaded. Pages 3 to 5 are register sheets 16, 17 and 18 (page labels 10, 11, 12 here): 23 Dec 09:04 to 24 Dec 00:20. Sheet 15 (about 02:14 to 09:00 on 23 Dec) is missing from every scan. Down rows have no entries 13:14 to 14:22 and Up rows none 13:40 to 15:15 in the pages supplied. An Up shunt row for ECR 14036 around 15:30 has no times and was left out.', 10, 'yes'),
 ('2026-12-23', 'Shift handover', 'Jay Mangal SM DKZ relieved at 16:15 (take charge 15:45) by Vishal Meena, SM DKZ (name read from handwriting). At 23:45 another SM took over, relief note dated 24-12-2026 (name unclear). 15909 Awadh Assam Express ran 1 h 30 min late (note on page 11).', 11, 'yes'),
 ('2026-12-23', 'Long halts', 'MJCL-ICNB goods (container, 27379) Down line 6 19:18 to 23:54 (times unclear). ECR 15565 Down line 5 14:55 to 15:37, ECR 12417 Down line 5 17:16 to 17:34, ECR 64102 Down line 5 17:54 to 18:24, 64018 Down line 4 17:43 to 18:16.', 11, 'yes'),
 ('2026-12-24', 'Fourth scan (5 photos, named 23-12-2026)', 'Pages are register sheets 18 to 22 (page labels 12 to 16). Page 1 is sheet 18 (23 Dec evening); rows to 00:20 were already loaded, so only the rows after that (24 Dec 00:33 onwards) were added. Pages 2 to 5 are sheets 19 to 22: 24 Dec 04:28 to 25 Dec 00:23. This scan does not cover 23 Dec 02:14 to 09:00, that window is still empty.', 12, 'yes'),
 ('2026-12-24', 'Shift handover', 'Vishal Meena SM DKZ relieved at 08:15 on 24 Dec (took charge 07:45) by an SM whose name is unclear; Vishal Meena took over again at 19:45, relief at 20:15 (note), and K N Pandey took charge at 00:15 on 25 Dec. Names read from handwriting, unconfirmed.', 13, 'yes'),
 ('2026-12-24', 'Local block', 'Local block X-575 allowed by CNL for lead-party work on line no. 06 LPO I and II from 12:00 to 13:30 (90 minutes), cancelled at 13:36. Lines 04 and 05 were allowed for train movement (page 14, handwriting partly unclear).', 14, 'yes'),
 ('2026-12-24', 'Relay room', 'Relay room opened by ESM at 13:00 to check MSDAC description (DK2 72, CNL 53), closed at 13:20 (page 14).', 14, 'yes'),
 ('2026-12-24', 'Long halts', 'ECR 74004 Up line 2 12:19 to 14:01, ECR 18565 Up line 1 13:59 to 14:43, ECR 14049 Up line 2 16:36 to 17:46, Crane and relief van Up line 2 04:55 to 05:45, 64932 Down line 4 21:22 to 22:19 (blocks 64910, which waited about 30 min), 54032 Down line 4 16:17 to 17:33.', 13, 'yes'),
 ('2026-12-24', 'Data gap', 'Up rows have a gap 21:10 to 21:42 on 24 Dec. The last Down line (DSL-DKZ, line 6, 00:22 on 25 Dec) has no times and was left out.', 16, 'yes'),
 ('2026-12-25', 'Fifth scan (6 pages, TSR DKZ 25-12-2026)', 'Page 1 is sheet 20 (24 Dec evening), already loaded to 00:22, so only the rows after that (25 Dec 00:46 onwards) were added. Pages 2 to 6 are sheets 23 to 27, 25 Dec 02:25 to 26 Dec 00:06. No sheet between page 1 (ends about 01:02) and page 2 (starts 02:25) was supplied; check for missing sheets 21 and 22. The last Down row (ENB-CSDJ goods) was still on hand at the 00:15 handover.', 17, 'yes'),
 ('2026-12-25', 'Shift handover', 'K N Pandey took charge at 00:15 on 25 Dec (relief note on page 1). Vishal Meena SM DKZ took charge at 07:45, relieving K N Pandey at 08:15. At 16:00 Gaurav took charge (note on page 4). Gaurav was relieved at 00:15 on 26 Dec by K N Pandey. Names read from handwriting, unconfirmed.', 19, 'yes'),
 ('2026-12-25', 'Power and traffic block', 'Power and traffic block permitted by CHC/NDLS for the complete DKZ yard from 01:15 to 02:15 (page 1), cancelled at 02:24 as per CHC. The register note is in red.', 17, 'yes'),
 ('2026-12-25', 'Line clear cancelled', 'Line clear cancelled at 01:04 for ECR 7118 (NDLS), the row has no times (page 1). Line clear cancelled at 06:12 for 12138 F2K to CSMT, which then ran at 06:31 (page 2). Line clear cancelled again around 14:15 for ECR 15565, which stayed on Down line 5 until 16:24 (M/O to relief, page 4).', 17, 'yes'),
 ('2026-12-25', 'Long halts', 'ECR 14047 Down line 5 04:08 to 04:56, 54032 Down line 4 12:16 to 13:06 (14732 waited outside behind it), ECR 15565 Down line 5 14:10 to 16:24, 64018 Down line 4 17:47 to 18:26, ABSA-JTTN goods Down line 6 17:37 to 20:05, RE-BRN goods Down line 6 20:23 to 23:46, ECR 20805 Up line 1 08:43 to 09:27, ECR 22823 Up line 1 14:28 to 14:49, 64031 Up line 3 12:15 to 12:56 (12485 and 15305 waited outside behind it).', 19, 'yes'),
 ('2026-12-25', 'Data gap', 'Up rows have no entries from 21:49 to 22:00 and none after 23:05 in the pages supplied. The DSL-DKZ line 6 row of 00:22 and the page 1 row for ECR 7118 have no times and were left out.', 22, 'yes'),
 ('2026-12-27', 'Sixth scan (5 pages, New Doc 12-28-2026)', 'Phone-quality scan with Up sheet on the left and Down sheet on the right. Page 1 starts at 19:12 on 26 Dec (Up) and 20:28 (Down); page 5 ends at 00:20 to 01:48 on 28 Dec. Nothing was supplied for 26 Dec 00:06 to about 19:00, so 26 Dec has evening rows only. Page labels 23 to 27. Handwriting is small and many times are guesses, so most rows are flagged for checking.', 23, 'yes'),
 ('2026-12-27', 'Shift handover', 'Pankaj Kumar Jha took charge at 23:45 on 26 Dec (note on page 1) and the next SM, Vishal Meena (0 to 8 shift), took charge at 00:15 on 27 Dec, relieved at 08:15 after a 07:45 takeover by another SM (name unclear). At 16:15 on 27 Dec the relief note names Pankaj Kumar Jha who took charge at 16:00, and relieved on 27 Dec at 00:15 on 28 Dec; Vishal Meena took charge again. Names read from handwriting, unconfirmed.', 23, 'yes'),
 ('2026-12-27', 'Long halts', 'MBMB-ANLP goods Down line 5 21:25 on 26 Dec to about 00:19 (times unclear), 14118 Down line 4 22:13 to 22:46 on 26 Dec, ECR 13365 Down line 5 14:26 to 16:36 (on hand at the 16:15 handover), 64012 Down line 4 17:44 to 18:17, ECR 74011 Down line 5 19:25 to 20:03, ECR 14036 Up line 1 12:55 to 13:26 on 27 Dec, ECR 18477 Up line 1 23:39 on 26 Dec to 00:35.', 25, 'yes'),
 ('2026-12-27', 'Data gap', 'Page 1 Up row for 14024 and the DK2-ASA engine movement at 00:15 on 28 Dec (41175 + 32806, via PTNR) are unclear. Down row for an engine shifted into yard on line 6 at 21:05 on 27 Dec has no departure.', 27, 'yes'),
 ('2026-12-21', 'Data gap', 'No Down rows between 07:10 and 08:16, and no Up rows between 16:56 and 17:58 in the pages supplied.', 3, 'yes'),
]
with open(root/'data/dkz_work_items_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f); w.writerow(['date', 'from', 'to', 'item', 'detail', 'register_page', 'verify'])
    for d, item, det, pg, v in work: w.writerow([d, '', '', item, det, pg, v])
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR;', sum(1 for o in out if o['terminates']), 'terminate;', sum(1 for o in out if o['originates']), 'originate')
for o in out:
    if 'allowed' in o['verify_reason'] or 'before' in o['verify_reason'] or 'not in' in o['verify_reason'] or 'missing' in o['verify_reason']: print(' check', o['sheet'], o['train'], o['line'], o['arrive'], o['depart'], o['verify_reason'])
