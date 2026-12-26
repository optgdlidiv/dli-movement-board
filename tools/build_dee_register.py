#!/usr/bin/env python3
"""Turn the hand-transcribed DEE (Delhi Sarai Rohilla) double line train register rows (tools/dee_register_rows.txt)
into data/dee_register_2026-12-23.csv and data/dee_work_items_2026-12-23.csv. Edit the rows file, then rerun.
Row format: sheet(U/D)|date|page|train|description|line|arrive|depart|entered_section|remark|verify(v)
Times are HHMM. arrive = col 6 (train out of section signal sent, i.e. train reached DEE), depart = col 15
(train entering section signal sent), entered_section = col 5. line = circled number in col 9 (1 to 8).
A train with only an arrival has 'T' (terminated) in col 15; a train with only a departure is marked 'Originated'.
Up sheet: from DLI/NDLS side to PTNR/DBSI (left to right in the layout). Down sheet: PTNR/DBSI to DLI/NDLS.
"""
import csv, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/dee_register_rows.txt', encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/DEE.json'))
plat = {l['id']: '/'.join(l['platforms']) for l in lay['lines']}
L, R = lay['connections']['left'], lay['connections']['right']
UP_OK = set().union(*[set(s['into_station']) for s in L]) & set().union(*[set(s['out_of_station']) for s in R])
DN_OK = set().union(*[set(s['into_station']) for s in R]) & set().union(*[set(s['out_of_station']) for s in L])
hm = lambda t: t[:2] + ':' + t[2:] if t.strip() else ''
nextday = lambda d: '%d-%02d-%02d' % (int(d[:4]), int(d[5:7]), int(d[8:]) + 1)
mins = lambda t: int(t[:2]) * 60 + int(t[2:])
out = []; sn = {'U': 0, 'D': 0}
for r in rows:
    assert len(r) == 11, r
    sheet, date, page, train, desc, ln, arr, dep, ent, rem, ver = r
    sn[sheet] += 1
    ecr = train.upper().startswith('ECR') or desc.upper().startswith('ECR')
    eng = train.upper().startswith(('E/E', 'L/ENG', 'ENGINE')) or 'ENGINE' in desc.upper()
    tw = 'TOWER' in train.upper()
    reasons = ['reading unclear'] if ver.strip() == 'v' else []
    if ln and ln not in plat: reasons.append('line not in DEE layout')
    if ln in plat and ln not in (UP_OK if sheet == 'U' else DN_OK): reasons.append('line not allowed on this sheet by connection table')
    if not ln: reasons.append('line not readable or not in layout')
    ddate = date
    if arr and dep and dep < arr:
        if mins(arr) - mins(dep) > 720: ddate = nextday(date)
        else: reasons.append('departure before arrival')
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train,
      'type': 'ECR' if ecr else 'Engine' if eng else 'Tower wagon' if tw else 'Train', 'description': desc, 'line': ln, 'platform': plat.get(ln, ''),
      'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '', 'entered_section': hm(ent),
      'terminates': 'yes' if arr and not dep else '', 'originates': 'yes' if dep and not arr else '',
      'sent_to': ('PTNR/DBSI' if sheet == 'U' else 'DLI') if dep else '', 'remark': rem.strip(),
      'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/dee_register_2026-12-23.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
work = [
 ('2026-12-23', 'Which station', 'Station stamp on the pages reads Delhi Sarai Rohilla (DEE), not Delhi Cantt. Up sheet is headed receiving from DLI/DKZ, sending to PTNR/DBSI. Down sheet is receiving from PTNR/DBSI, sending to DLI/DKZ. Serial numbers 25 to 32. 8-page scan (DocScanner 24 Dec).', 1, ''),
 ('2026-12-23', 'Times used', 'Arrival = column 6 (out of section signal sent, train reached DEE). Departure = column 15 (entering section signal sent). Col 5 is kept as entered_section. A T in column 15 means the train terminated at DEE (no departure). Trains marked Originated have only a departure. Line = circled number in column 9, 1 to 8; it agrees with the DEE connection tables (Down trains only use lines 3 to 8).', 1, 'yes'),
 ('2026-12-23', 'Coverage', 'Pages 1 to 6 are 23 Dec from about 05:00 to 21:45. Up sheet on page 3 (13:30 to 14:00) holds only block and handover notes, and the Down sheet on page 3 only block notes, so there are no trains on it. Pages 7 and 8 are night shift in a fast scrawl: page 7 runs 22:10 to about 02:00 on 24 Dec, page 8 about 03:00 to 07:57 on 24 Dec. Rows on pages 7 and 8 are all flagged.', 7, 'yes'),
 ('2026-12-24', 'Not loaded (too unclear)', 'Page 7 after midnight (about 00:00 to 02:00) on both sheets, including a 54420 pass at about 00:07, an Originated Light ANVT 15207 on 24 Dec about 02:00 and a Gwr/Jan row about 00:34. Page 8 Up rows before 03:30 and Down rows between 02:30 and 05:00 (about 4 rows). Page 1 Down shunting engine (22400?) at about 05:12 with no times except sent-on.', 7, 'yes'),
 ('2026-12-23', 'Washing line (WL)', 'Several ECR rakes arrive on the washing line (written WL in column 9, which is not one of the 8 layout lines): ECR 12436 10:32, one more at 11:05 and ECR 14415 at 13:24 on 23 Dec. They are in the table but not drawn on the line plot. ECR rows written WL/04, WL/05, WL/07 on page 6 are read as lines 4, 5, 7.', 2, 'yes'),
 ('2026-12-23', 'Direction changes and blocks', 'DN/S line between DEE and PTNR: direction change DN to UP 15:17 (page 4), UP to DN 15:43, DN to UP 16:40, UP to DN 17:00, DN to UP 19:55. Block back on DN/S line for placement of ECR 20805 NDLS L4 to L7, 15:18 to 15:35. Block forward on UP/N line for placement of 12066 from line 2 to 1, 15:20 to 15:40 (cancelled 15:38). Block on UP/N line for shunt engine with 7 coaches to old sick line 18:55 to 19:15. Traffic block 15:45 for truck pass, B/B on S/L between DEE and DLI 8:00 onward (page 1), disconnection of PT No. 116 9:45 to 10:15 (page 2).', 4, ''),
 ('2026-12-23', 'Delays recorded', '15715 reached the track at 15:54 but was received only at 16:28 because 12066 was being placed from line 2 to line 1. 20937 waited outside at 19:52 because 20473 was sent late. 74002 waited outside at about 21:00 for a shunting movement (power of 14713 from line 4 to 5). 12985 Double Decker stabled on line 5 at 12:45, 22481 stabled on line 3 at 07:40 and later on line 3 again at 21:30.', 4, ''),
 ('2026-12-23', 'Handover and other notes', 'Handover 06:30 to P.K. Gupta (page 1), 14:00 complete charge taken over (page 4), SM Sant Achal Singh on duty 23/12 (page 3), complete charge handed over to P.K. Gupta in the evening (page 6). Petrolman visits 06:32, 06:40 on 24 Dec and 23:30 to 00:30. Pathway block by SSE C&W/DEE 23:28 to 23:45 (cancelled 23:43). Names read from handwriting, unconfirmed.', 1, 'yes'),
('2026-12-25', 'Second DEE scan (pages 9 to 15)', 'Scan "WhatsApp Scan 25 Dec 2026" (8 pages, stamp Delhi Sarai Rohilla). Page 1 of it (serial 32, 24 Dec 05:00 to 07:57) repeats rows already loaded from the first scan and was not added again. Pages 2 to 8 (serials 33 to 39) run from 24 Dec 08:02 to 25 Dec about 07:18 and are new. Same column rule: arrive = col 6, depart = col 15. Rows with a washing line (WL) or line 9 have no line in the table and are flagged.', 9, 'yes'),
 ('2026-12-25', 'Late night and early morning', 'From 22:00 on 24 Dec the register is in a faster hand: 74001, 12455 (originated via DBSI), 19032, 22482, 12457 and the engine movements are all flagged. 54086 shows departure before arrival (23:07 against 23:08), so one of the two times is misread. Engines for 49050 and 43550+29565 and 4098+36519 were read as line 9 (washing line), not in the 8-line layout.', 14, 'yes'),
 ('2026-12-24', 'Blocks and delays (24 Dec)', 'Traffic block 12:30 to 12:50 and 12:30 to 15:30 on DEE yard (DLI side) for points T-1, T-2, T-4 and water changing. Block forward on UP/N line DEE-PTNR 15:20 to 15:32 and 17:47 to 18:10 and 21:40 to 21:55 for shunting and for placing 22482 from line 3 to 1. Direction change on DN/S line DEE-PTNR at 16:46 and 17:07. Gantry block 01:15 to 03:45 on 25 Dec (DLI/CNL), cleared 02:24. 15716 held outside until 20:30 because OMS special NDLS berthed on line 4 (20:16). 19404 and 14029 delayed outside because 12986 was given priority. 74002 waited outside because 15013 held the track. T/block 22:10 to 22:30 for truck pass. Rail bus BWSN-NDLS twice found occupied.', 11, ''),
 ('2026-12-24', 'Handover and other notes', 'Complete charge taken over 14:34 (page 11), handed over 22:00 to Mr Narendra Sehrawat (page 13). Night petrolman staff arrived 06:33 on 25 Dec, 04:30 and 00:35. Names read from handwriting, unconfirmed.', 11, 'yes'),
 ('2026-12-26', 'Third DEE scan (pages 16 to 21)', 'Scan "WhatsApp Scan 26 Dec 2026" (7 pages, stamp Delhi Sarai Rohilla). Its page 1 (serial 39, 25 Dec 04:15 to 07:16) is the page already loaded as page 15 and was not added again. Pages 2 to 7 (serials 40 to 45) run from 25 Dec 07:33 to 26 Dec about 09:25 and are new. Same column rule: arrive = col 6, depart = col 15. Page 2 numbers are 16 and so on up to 21.', 16, 'yes'),
 ('2026-12-26', 'Sent-on times guessed', 'In many Up and Down rows column 15 is written earlier than the line clear time in columns 12 and 13, so it cannot be right. For those rows the sent-on time was estimated a few minutes after the line clear received time and the row is flagged. Check them against the original book if exact sent-on times matter.', 16, 'yes'),
 ('2026-12-26', 'Page 19 (serial 43, 25 Dec about 20:00 to 23:00) is too blurred', 'The scan of this page is out of focus and overexposed. The whole Up sheet and the Down rows after about 21:30 (including a gap from about 21:30 to 23:05 on both sheets) could not be read and are NOT loaded. The Down rows from 20:12 to 21:41 were read only roughly (train numbers and times) and are all flagged. A clearer photo of this page would help.', 19, 'yes'),
 ('2026-12-26', 'Washing line and lines not readable', 'Washing line (WL) rows have no line in the table. A few ECR rows written WL/n (for example WL/4) are read as line n. ECR 12441 (page 17, 13:04) has unreadable arrival cells, so it is loaded as originated at 13:19.', 16, 'yes'),
 ('2026-12-26', 'Blocks and notes (25 to 26 Dec)', 'Blocks forward and back on UP/NR line for placing ECR 12441 (12:30 to 13:45), for ECR 12066 from line 2 to line 1 (15:25 to 15:40), for ECR 20805 and ECR 12415 on 26 Dec about 08:10 to 08:45, and on DN/S line for placing ECR 22481 (about 08:35 to 08:45). Block for pathway truck pass 14:00 to 14:15. 12486 and 22481 stabled (12486 at 12:40 and 16:45, 22481 on line 3 at 20:10 and again 26 Dec, 22402 at 03:21 and 9:10). 15308 Sirsa held for platform 5 and 20487 Malani had no room at 12:28. Night petrolmen arrived 00:30, 02:30, 04:30 and 06:35. Handover about 17:50 on 25 Dec. Names read from handwriting, unconfirmed.', 17, ''),
]
with open(root/'data/dee_work_items_2026-12-23.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f); w.writerow(['date', 'from', 'to', 'item', 'detail', 'register_page', 'verify'])
    for d, item, det, pg, v in work: w.writerow([d, '', '', item, det, pg, v])
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR;', sum(1 for o in out if o['type']=='Engine'), 'engine;', sum(1 for o in out if o['terminates']), 'terminate;', sum(1 for o in out if o['originates']), 'originate')
for o in out:
    if any(k in o['verify_reason'] for k in ('allowed', 'before', 'not in')): print(' check', o['date'], o['sheet'], o['train'], o['line'], o['verify_reason'])
