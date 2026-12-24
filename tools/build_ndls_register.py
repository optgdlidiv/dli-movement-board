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
    if arr and dep and dep < arr and arr >= '1800' and dep <= '0700':
        import datetime
        ddate = (datetime.date.fromisoformat(date) + datetime.timedelta(days=1)).isoformat()
        dep_next = True
    else: dep_next = False
    if arr and dep and dep < arr and not dep_next:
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
 ('2026-12-23', 'Second scan (22 to 23 Dec)', 'A 6-page scan (DocScanner 23 Dec) was added. By time it runs: page 3 (Down sheet, 22 Dec 22:23 to 23 Dec 07:12), page 1 (Down, 06:41 to 09:47), page 4 (Up, 07:20 to 15:01, mostly departures and ECR), page 2 (Up, 09:43 to 11:53), page 5 (Down, 11:52 to 14:00), page 6 (Up, 14:10 to 15:40). 22 Dec 00:00 to 22:23 is not in the scan and the pages stop around 15:40 on 23 Dec. Where the same train is on two pages (12303, 15303, 04163) arrival and departure were merged into one row.', 1, 'yes'),
 ('2026-12-23', 'Not trains, left out of the rows', 'Page 3 around 00:03 to 01:40: engineering/EIP block entries on lines 4, 1A, 1 and 13A (PRTP EIBCH SPR, CECJ-GFPA EIP cont, SCSP PMRG EIP BOX, copilot NDG 12113), with times 00:41 to 01:50 and numbers 32609 and 27513. Page 3 and 6 handover notes (Anuj Tiwari, SM NDLS) around 07:00 and 15:00. Page 3 red note: Red Pad (?) NDY at 22:50.', 3, 'yes'),
 ('2026-12-23', 'Rows to check', 'Page 3 row 10016: red B/R 12012 PF 1 in the departure columns, no departure time. ECR 22823 arrival 07:28 is long after entry 06:50. Page 4 ECR 12429 and ECR 12423 (line 8) names and times; ECR 04088 line 1A reading. 15308 entered time. Page 6: 12561 and 12024 rows are nearly blank. 12056 arrival read 11:43 against entry 11:46. 12017 has no line written.', 4, 'yes'),
 ('2026-12-24', 'Third scan (28 pages, TSR NDLS 23 Dec)', 'A clearer 28-page scan holds four NDLS registers: GAL (8 pages, Up and Down sheets, 22 Dec 23:54 to 24 Dec 00:00), ML main line (16 pages, 22 Dec 20:50 to 24 Dec 00:48) and the 5th/6th line sheets (4 pages). The GAL and ML rows are new and carry the code GAL or ML; the 5th/6th line pages for 22 Dec 22:23 to 23 Dec 17:00 were already loaded (PR 37), and 23 Dec 15:23 to 24 Dec 05:53 was added. Rows that match an earlier reading (same train, line and time within 45 minutes) were merged, with the clearer scan winning; 8 earlier rows with a different line or number were replaced. Dates written on the pages: 22-12-26 for the first pages, 23-12-26 for the rest, 24/12/2026 on the 5th/6th line Up page.', 1, 'yes'),
 ('2026-12-24', 'Not trains, left out of the rows', 'Engineering and block entries on GAL, ML and 5th/6th lines (EIP, CHG PLT, C/E, T/E, tower wagon, test wagon, light engines to a shed, OMS special, C. pilot) and shift handover notes (Anuj Tiwari, SM NDLS) around 07:00, 15:00 and 23:00. They are on the pages but are not train movements for this view.', 1, 'yes'),
 ('2026-12-24', 'Rows to check', 'GAL: 12017 and 12003 have no line written; 22421 (written 27421), 12397 (written 12297), 64474 arrival, 12056 arrival (read 11:43, taken 11:53), ECR 12223 or 12225, ECR 22462 times. ML: 12012 line 1 or 2, 12556 arrival, 12498 line, 64062 and 64464 times, 14212 appears twice, 64910 two rows, ECR 6445? and ECR 2244? numbers. Trains that appear on both the GAL or ML sheet and the 5th/6th line sheet (20985, 12556, 02418) were merged into one row. The clock-time order of some ML Up rows is out of book order (64409). Rows that cross midnight show the departure on the next day.', 1, 'yes'),
 ('2026-12-24', 'Gaps', '22 Dec 00:00 to 20:50 is in none of the scans. 23 Dec 01:00 to 04:00 and 24 Dec 00:50 to 05:00 have only a few movements because mostly engineering blocks were written. The ML Down sheet covers up to 23:20 on 23 Dec and the GAL sheets up to 24:00.', 1, 'yes'),
 ('2026-12-21', 'Reading', 'Both sheets hold arrivals (cols 5 to 7) and departures (cols 12 to 16). Only the signal sent times were taken; col 7 platform times are not stored.', 3, ''),
]
with open(root/'data/ndls_work_items_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f); w.writerow(['date', 'from', 'to', 'item', 'detail', 'register_page', 'verify'])
    for d, item, det, pg, v in work: w.writerow([d, '', '', item, det, pg, v])
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR')
for o in out:
    if o['verify_reason'] not in ('', 'reading unclear'): print(' check', o['sheet'], o['train'], o['line'], o['verify_reason'])
