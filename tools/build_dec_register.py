#!/usr/bin/env python3
"""Turn the hand-transcribed DEC (Delhi Cantt) double line train register rows (tools/dec_register_rows.txt)
into data/dec_register_2026-12-21.csv and data/dec_work_items_2026-12-21.csv. Edit the rows file, then rerun.
Row format: sheet(U/D)|date|page|train|description|line|kind|arrive|depart|entered_section|remark|verify(v)
Times are HHMM. The 8 pages alternate Up, Down, Up, Down ... in time order (21 Dec, and from the 22 Dec scan 22 Dec 01:15 to 23 Dec 04:24).
Up sheet: from PTNR to PM (left to right in the layout), uses lines 1, 2, 4, 5, 6. Down sheet: from PM to PTNR, lines 3, 4, 5, 7.
Column 6 (train out of section signal sent) is blank in this register, so:
  arrive = col 5 (train entering section signal received from the previous station)
  depart = col 14 (private number received from the next station, which is written like a time)
  line   = col 9 (circled digit on pages 3 to 8)
A 'T' in the kind column means 'Thru' was written in col 6 (train ran through).
"""
import csv, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/dec_register_rows.txt', encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/DEC.json'))
plat = {l['id']: '/'.join(l['platforms']) for l in lay['lines']}
R = lay['connections']['right']
UP_OK = set().union(*[set(s['out_of_station']) for s in R])   # lines that reach PM going L-R
DN_OK = set().union(*[set(s['into_station']) for s in R])     # lines that PM trains can enter
hm = lambda t: t[:2] + ':' + t[2:] if t.strip() else ''
nextday = lambda d: '%d-%02d-%02d' % (int(d[:4]), int(d[5:7]), int(d[8:]) + 1)
mins = lambda t: int(t[:2]) * 60 + int(t[2:])
out = []; sn = {'U': 0, 'D': 0}
for r in rows:
    assert len(r) == 12, r
    sheet, date, page, train, desc, ln, kind, arr, dep, ent, rem, ver = r
    sn[sheet] += 1
    ecr = train.upper().startswith('ECR') or 'ECR' in desc.upper().split()
    eng = kind.lower() == 'engine'
    reasons = ['reading unclear'] if ver.strip() == 'v' else []
    if ln and ln not in plat: reasons.append('line not in DEC layout')
    if ln in plat and ln not in (UP_OK if sheet == 'U' else DN_OK): reasons.append('line not allowed on this sheet by connection table')
    if not ln: reasons.append('line not written')
    if not arr and not dep: reasons.append('no times')
    ddate = date
    if arr and dep and dep < arr:
        if mins(arr) - mins(dep) > 720: ddate = nextday(date)
        else: reasons.append('departure before arrival')
    code = 'T' if kind == 'T' else ''
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train,
      'type': 'ECR' if ecr else 'Engine' if eng else 'Train', 'description': desc, 'line': ln, 'platform': plat.get(ln, ''), 'code': code,
      'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '', 'entered_section': hm(ent),
      'terminates': 'yes' if arr and not dep else '', 'originates': 'yes' if dep and not arr else '',
      'sent_to': ('PM' if sheet == 'U' else 'PTNR') if dep else '', 'remark': rem,
      'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/dec_register_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
work = [
 ('2026-12-21', 'Which station', 'The station stamp on every page says Delhi Cantt (DEC). Up sheet = PTNR to PM, Down sheet = PM to PTNR. Lines used match the DEC layout: Up on 1, 2, 4, 5, 6 and Down on 3, 4, 5, 7.', 1, ''),
 ('2026-12-21', 'Times used', 'Column 6 (train out of section signal sent) is blank. Arrival is column 5 (entering section signal received) and sent on is column 14 (private number received from the next station, written like a time). Both are close to the real times but are not exact.', 1, 'yes'),
 ('2026-12-21', 'Shift handover', 'Handover notes at about 06:40 on page 1 (names Vinod Kumar Meena off duty), around 14:00 on page 3, around 22:15 on page 7 (Vinod Kumar Meena on duty) and about 22:20 on page 8 (Abhilesh Kumar Mishra SM/DEC). Names read from handwriting, unconfirmed.', 1, 'yes'),
 ('2026-12-21', 'Not trains, left out of the rows', 'Page 1 around 10:05: a movement on line 2 (written Sen pmt, red TFC Ln 8) and a UTV machine on line 5. Page 3 about 10:37: UTV machine on line 6. Page 4 about 14:30: UTV/machine, red note shifted to line no 11. Page 7 about 22:24: E/E-PT line 6, struck out as wrong entry.', 3, 'yes'),
 ('2026-12-21', 'Line direction changes', 'Red notes record direction changes of the North line at 13:00 (page 4), 17:13 (page 5), 18:45 (page 6), 19:40 (page 7) and about 00:05 on 22 Dec (page 8).', 5, ''),
 ('2026-12-21', 'Other red notes', 'Petrolman visits (05:40 and 23:40), IPS inverter load permit 12:30 to 12:40 (page 3), relay room key handed over 15:35 for MSDAC (page 5), night inspection at PTNR (page 7), OHE key given at 00:05 (page 8).', 1, ''),
 ('2026-12-22', 'Second scan (22 Dec)', 'A 9-page scan of the same register (serials 67 to 71, stamp Delhi Cantt, dated 22.12.2026) was added. Pages alternate Down, Up, Down, Up, Down, Up, Down, Up, Down. Pages 1 to 9 run from about 01:15 on 22 Dec to 04:24 on 23 Dec. Gaps between pages: Up sheet 11:15 to 12:15, 16:10 to 16:35 and 21:10 to 21:35 are not on any page; Down sheet 10:58 to 11:18 and 16:30 to 17:22. Same column rules as 21 Dec (arrive = col 5, sent on = col 14).', 1, 'yes'),
 ('2026-12-22', 'Not trains, left out of the rows', 'Page 1 about 04:50: UTV DEC on line 7, ended at PF 11. Page 3 about 07:33: direction change of North line. Page 4 about 12:45: UTV machine on line 5 (sent 12:45). Page 5 about 16:30: UTV/DRG on line 4, schedule line no 11. Only the first 04:50 and the 16:30 ones are machines, the rest are red notes.', 1, 'yes'),
 ('2026-12-22', 'Rows to check', 'Row 14030 at 10:36 (page 2) has no column 5, arrival taken from column 3. TTM+R/Van line 6 at 10:20 sent on read as 1308, taken as 10:38. FUT/MNAR goods at 14:40 sent on read 1700 (may be 14:50). ECR 74032 at 09:40 has Transfer line (8) in red, followed by a line 6 row with no arrival at 09:40 (read as ADI). Page 7 ECR DMU on line 2 and page 9 DEC-EBN on line 6 are lines the Down sheet should not use. 12457 on 23 Dec (page 8) sent on read as 03:10 against arrival 02:20.', 1, 'yes'),
 ('2026-12-22', 'Red notes', 'Direction changes of North line at 07:33 (page 3), 09:08 (page 2), 13:20 (page 5), 14:05 (page 4), 14:55 (page 7), 20:20 (page 6). OHE disconnection permits on page 5 (point 108 11:30 to 11:45, point 107 12:00 to 12:20). Traffic block of DMT at MRC yard 15:00 to 16:00 (page 4), 16:50 to 17:50 and about 17:40 (page 7). RLDA OHE/TFC block 23:30 to 02:30 on 23 Dec (page 9). Petrolman visits 23:40 and 03:10 on 23 Dec (page 8). Handover to Vinod Kumar Meena about 22:00 (page 8) and to Abhilesh Kumar Mishra at 22:20 (page 9).', 1, ''),
 ('2026-12-24', 'Third scan (24 Dec)', 'An 8-page scan (serials 72 to 75, stamp Delhi Cantt, dated 23.12.2026) was added. Pages alternate Up, Down, Up, Down, Up, Down, Up, Down and run from about 04:45 on 23 Dec to 01:55 on 24 Dec. It continues straight on from the 22 Dec scan (Up ended 03:52, Down 04:24). Gaps between pages: Up 10:20 to 10:58 (page 1 to 3) and 20:03 to 20:26 (page 5 to 7); Down 09:51 to 10:48 (page 2 to 4), 14:31 to 14:45 (page 4 to 6) and 21:15 to 20:41 (page 6 to 8, which overlap because the goods FN/SSB was sent on at 21:15). Same column rules as before (arrive = col 5, sent on = col 14).', 1, 'yes'),
 ('2026-12-24', 'Not trains, left out of the rows', 'Page 3 about 10:35: NDV machine on line 2 (sent on 10:35) and about 13:55 a UTV machine on line 2 (sent on 13:55). Page 6 about 16:25: UTV machine on line 7 (shifted line 07 to 01 in red). Page 7 about 23:37: UTV machine on line 10.', 3, 'yes'),
 ('2026-12-24', 'Rows to check', 'Several train numbers on page 1 (54085, JBPL/EBBM at 08:04, 19604), page 3 (SNL/SHY line 6 at 12:00 with no sent-on, 1CAK/PDLL at 14:35, 14003) and page 6 (MIG/ICMB, GHH/PQFS, FN/SSB) are hard to read. Page 6 14713 has a circled line digit that looks like 8 (taken as 3). The last Down row on page 8 (GHH/ZAGR, 00:17 on 24 Dec) has no line. 00290 on page 5 was read 2040/2045 and taken as 20:00/20:05 from the row order. ECR DMU on page 1 (10:20, line 1) has no sent-on time, and ECR DMU on page 6 (17:15 line 7) has no arrival.', 1, 'yes'),
 ('2026-12-24', 'Red notes', 'Relay room closed 11:35 (page 3). Direction changes of the North line at 11:00 (page 4), 14:30 (page 4) and 19:20 (page 5). Block between DEC and PTNR on the Down line 14:50 to 15:35 and DMT block at PTNR till 15:35 (page 6). Petrolman visits 23:40 on 23 Dec and 01:40 on 24 Dec (page 7). RLDA OHE/TFC block on 24 Dec from about 01:20 to 01:55 (page 8). Handovers: about 14:00 (page 3, an SM Kumar off duty, charge taken over) and about 22:15 to 22:20 (page 7 Vinod Kumar Meena on duty, page 8 Abhilesh Kumar Mishra). Names read from handwriting, unconfirmed.', 1, ''),
 ('2026-12-26', 'Fourth scan (25 Dec)', 'An 8-page scan (serials 81 to 84, stamp Delhi Cantt, dated 25.12.2026) was added. Pages alternate Up, Down, Up, Down, Up, Down, Up, Down. Up pages run 05:40 to 23:57, Down pages 05:30 to 23:20 on 25 Dec. Nothing is in the scan from 24 Dec 02:00 to 25 Dec 05:30. Gaps inside the day: Up 09:51 to 10:50 and 14:05 to 15:02; Down 09:52 to 10:05, 14:00 to 14:09 and 19:30 to 20:10.', 1, 'yes'),
 ('2026-12-26', 'Not trains, left out of the rows', 'Up page 3 about 13:00: UTV machine on line 2 (sent 13:00). Down page 6 about 16:00: UTV machine on line 7, stabled line 11 (red). Red note beside a row at 12:48 on Down page 4: ECR BW 8610/84815, no times, left out.', 3, 'yes'),
 ('2026-12-26', 'Rows to check', 'Many train numbers are hard to read (Up page 1 first rows, FN-SVMS, SET-FM, 19032, 74001, Down page 2 12464 and the SSB train at 07:35, JBPI-JBBM twice, AHA-TTN, 14713, SHM-PSFS). Down page 6 FM-AADI goods and 14661 have unclear circled line digits (14661 read as 8). Down page 8 first four rows have unclear circled line digits (read as 3). The BCM goods stabled on line 10 at 15:23 left at 22:35 with scrap to SBB. FM-ADI goods came Down at 21:30 for reversal and went Up at 21:33.', 1, 'yes'),
 ('2026-12-26', 'Red notes', 'Direction changes of the North line at 11:33 (Up page 3), 16:30 (Up page 5), 20:40 (Up page 7) and 21:20 (Down page 8). Petrolman visits 05:40 to 06:00 and 23:40 to 24:00. Handover about 06:45 (Pooran Chand to Meena), about 14:00 (Akhilesh Kumar), about 22:20 (Kumar to Akhilesh, Meena) and about 22:30 (Akhilesh Kumar).', 1, ''),
 ('2026-12-21', 'Coverage', 'The 8 pages run from about 05:37 to 23:59 on 21 Dec. The first rows (page 2) begin before the 06:00 handover. No gap between pages.', 1, ''),
]
with open(root/'data/dec_work_items_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f); w.writerow(['date', 'from', 'to', 'item', 'detail', 'register_page', 'verify'])
    for d, item, det, pg, v in work: w.writerow([d, '', '', item, det, pg, v])
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR;', sum(1 for o in out if o['type']=='Engine'), 'engine;', sum(1 for o in out if o['terminates']), 'terminate;', sum(1 for o in out if o['originates']), 'originate')
for o in out:
    if any(k in o['verify_reason'] for k in ('allowed', 'before', 'not in', 'no times')): print(' check', o['sheet'], o['train'], o['line'], o['arrive'], o['depart'], o['verify_reason'])
