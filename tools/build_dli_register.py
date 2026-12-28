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
 ('2026-12-24', 'ND-side register', 'A 28-page DLI register scan (14 Up sheets, 14 Down sheets, pages ND-1 to ND-28) covers the whole of 24 Dec 00:00 to 24:00. Up sheet = trains received from SZM, DKZ, DEE; Down sheet = trains received from ND (NDLS). Columns read as for 21 Dec: platform col 4 (circled) or boxed col 14 for trains that start at DLI, arrival col 6, departure col 15 (col 16 when col 15 is a dash). Pages are photographed in Up/Down pairs, so the page number is the scan order, not the book page.', 1, 'yes'),
 ('2026-12-24', 'Shift handover', 'Duty change at 00:00 on 24 Dec, Mandeep SM DLI took over at about 06:35, Priyanka SM DLI at about 12:50, Keshav Ram SM DLI at about 18:00, and a night handover noted after 23:58. Names from handwriting, unconfirmed.', 6, 'yes'),
 ('2026-12-24', 'Block / signal notes', 'SL (slow line) block back at 00:50 and 01:15 (page ND-2, ND-4). Block between DEE and DLI on the north line from 11:25 to 11:35, cleared 11:42 (page ND-12). H/up in N.S. at 16:44 on 19404 (page ND-19). Program change and cancelled at 18:30 on an NDLS pilot (page ND-21).', 12, 'yes'),
 ('2026-12-24', 'Incomplete rows', 'Some Down rows have no times (12259 Duronto at 14:17 and an NDLS HSK 54423 row at 19:30 were replaced by their later completed entries; a 64465 PNP row at 17:55 and 12445 at 21:17 show D.D.D with no departure). Page 24 Dec 21:30 to 22:03 has no Up rows.', 16, 'yes'),
 ('2026-12-24', 'Platforms', 'Platform 2A (page ND-3) and 24 (pages ND-1, ND-9, ND-17) are not in the DLI layout. Many Up and Down rows have no platform. Rows of trains that start at DLI use the boxed number in col 14.', 3, 'yes'),
 ('2026-12-25', 'West register', 'A 14-page scan "log west 25-12-2026" (each page is a spread, Up sheet on top, Down sheet below, pages W-1U/W-1D to W-14U/W-14D) holds the DLI double line register for Fri 25 Dec 2026, 00:00 to about 02:10 on 26 Dec. Same layout as the 24 Dec ND-side register: Up = received from SZM, DKZ, DEE, Down = received from ND (the Down col 9 neighbour gives where the train was sent). Platform = circled col 4 or boxed col 14, arrival col 6, departure col 15 (col 16 if missing). 290 rows added, all flagged for checking.', 1, 'yes'),
 ('2026-12-25', 'Shift handover', 'Mandeep SM DLI off duty about 12:15, Priyanka SM DLI took over (note at 12:30 on page W-8). Priyanka off duty and Keshav Ram SM DLI took over at about 18:00 (pages W-10, W-11). Keshav Ram handed to Mandeep SM DLI at about 00:00 on 26 Dec (page W-14). Also Mandeep took charge at about 06:15 on 25 Dec (page W-3). Names from handwriting, unconfirmed.', 3, 'yes'),
 ('2026-12-25', 'Block / line notes', 'Notes on page W-1 (about 01:15 to 02:24): block between DSBI/SSP and SM, UP and DN ML work, DEE-DLI SL no movement, programme change, block cleared at 02:24. DSL line block back at 05:15 (page W-3). OHE block clear at ND 2:25 (page W-1). Details not legible.', 1, 'yes'),
 ('2026-12-25', 'Programme change', 'Programme change by DEE at 11:54 on ECR 04088 (page W-7). PF change by CM at the last moment on 14088 at about 10:34 (page W-6).', 7, 'yes'),
 ('2026-12-25', 'Held / long dwell', 'ECR 12616 shows 14:09 to 15:15 at platform 24 (about 1 hour). 64052 PWL SSB on page W-8 shows 13:45 entry but 14:47 arrival. 15905 had a long wait between entry (12:17) and arrival (12:45). 14331 was stopped by LCC due to OPRS at 16:18 and reappeared at 16:28 (page W-10).', 8, 'yes'),
 ('2026-12-25', 'Incomplete / odd rows', 'Several Down rows are written out of time order (CHG pilot with times 18:57 to 19:03 in the 16:15 slot, AGSA-JTN 20:09 to 20:25 in the 17:36 slot, ECR 22430 and RE-BRN MUT at 23:00 to 00:13 in the 20:2x slots, ECR 15565 at 16:26 on page W-9). An ECR 12441 row on page W-8 was dropped as an incomplete duplicate of its later entry. No Up rows between 20:22 and 21:15 (ground signal note on page W-13). Platforms 18, 22, 24 are not in the DLI layout.', 13, 'yes'),
 ('2026-12-25', 'DSA line register (east)', 'A 6-page scan "New Doc 12-26-2026 09.22" (pages DSA-8 to DSA-13, each a spread with the Up sheet and the Down sheet, some pages scanned upside down) holds the DLI to DSA line double line register from 22:37 on 24 Dec to about 02:15 on 26 Dec. Same reading as the earlier DSA scan: Up rows entered = col 5, arrival = col 7, departure = col 8 (col 6 used where col 7 is hard to read); Down rows only the col 15 time. Platform = circled number. Dates follow the arrival (or departure) time, so times after midnight are on the next date. 24 Dec 00:00 to 22:37 and 23 Dec 08:32 to 24 Dec are not in this scan.', 8, 'yes'),
 ('2026-12-25', 'Shift handover', 'About 06:00 to 06:30 on 25 Dec charge made over to Sushil Kumar SM DLI (page DSA-9). Relieved at 14:00 and Rakesh Kumar Singh took over (page DSA-10). Rakesh Kumar Singh handed over to Ghanshyam Yadav SM DLI at about 22:00 (page DSA-13). Names from handwriting, unconfirmed.', 9, 'yes'),
 ('2026-12-25', 'Direction changes', 'Direction permitted 18:45 (P.No DLI/30, DSA/31), cancelled 19:20 (DLI/48, DSA/88), permitted 19:57 (DLI/95, DSA/11), cancelled 20:25 (DLI/53, DSA/50) on page DSA-12. In those windows several Down rows have remarks S/L or N/L, and 12225 Kaifiyat at 20:25 shows ACP with 62 minutes.', 12, 'yes'),
 ('2026-12-25', 'Held / ahead notes', 'On page DSA-11 Up trains waited behind others between 17:00 and 18:50 (64024 ahead of ECR 64583 with a point note, 64906 behind ECR 64583, 64151 behind 64906). Trains with a plan note (will go as ...) are on pages DSA-9 and DSA-10. Strike-outs on the left of the Down sheets are cancelled plans and were not added.', 11, 'yes'),
 ('2026-12-25', 'Incomplete / odd rows', 'A few times are unclear: 64409 at 23:12 on 24 Dec (col 7 hard to read), 13051 entered time (2047 written but arrival 19:56), 20963 and 14322 on page DSA-11, and the 12:20 to 12:40 rows on page DSA-10. Platforms 18 (64112 at 12:20, 24685 at 01:10) are not in the DLI layout, and 12225 at platform 3 is flagged because DSA does not reach it per the connection table.', 10, 'yes'),
 ('2026-12-27', 'West register', 'A 14-page scan "Image to PDF 20261228 03.03.19" (page 1 is the rotated Down sheet of the night 26/27 Dec, pages 2 to 14 are spreads with the Up sheet on the left and the Down sheet on the right, W27-1D to W27-14U) holds the DLI double line register for Sun 27 Dec 2026, 00:08 to about 01:15 on 28 Dec. Same reading rules as the 26 Dec west scan: Up = from SZM, DKZ, DEE (col 9 ND means to ND), Down = from ND (col 8 and col 9 as written), platform = circled col 4 or boxed col 14, arrival col 6, departure col 15. 292 rows added, all flagged for checking. The Up sheet is blank for 00:00 to 03:00 (page 1 is Down only).', 1, 'yes'),
 ('2026-12-27', 'Shift handover', 'Priyanka SM DLI took charge at about 06:30 on 27 Dec (page W27-3), charge made over to Prempal at about 12:10 (page W27-7), Mandeep SM DLI took over at about 18:00 (page W27-11), and Sunita Rani SM DLI took over at about 00:00 on 28 Dec (page W27-14). Names from handwriting, unconfirmed.', 11, 'yes'),
 ('2026-12-27', 'Held / long dwell', 'Down CHG pilot at pf 12A shows 12:58 entry and 14:00 arrival (page W27-7). ECR 15565 reached DLI at 16:38 from DKZ with entry at 14:30 and a 16:46 to 17:45 section time (page W27-8). Several Down trains show 20 to 30 minutes between entry and arrival (64437 at 07:17 to 07:42, 64411 at 10:32 to 10:58, 64443 at 20:00 to 20:35).', 8, 'yes'),
 ('2026-12-27', 'Skipped / unreadable rows', 'Not added: overwritten 64051 row at 00:33 (page 1), a cancelled 12303 plan at 09:37 (LCC cancelled 09:42), 12715 first entry at 14:32 (LCC cancelled), a Down ELE ENG ND for 12230 row with unreadable times (page W27-9), an ECR DLI-TKJ row at 16:08 (Up, page W27-9), a JRNA/JST row at about 00:36 on 28 Dec (page W27-14), a Chg Pilot ND row cancelled by LCC at 13:53 (page W27-8), and block back / permit entries without trains. 19610 at 00:28 on 28 Dec is cut off at the page edge (no departure). Platforms 14A, 22, 23, 24 are not in the DLI layout.', 14, 'yes'),
]
with open(root/'data/dli_work_items_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f); w.writerow(['date', 'from', 'to', 'item', 'detail', 'register_page', 'verify'])
    for d, item, det, pg, v in work: w.writerow([d, '', '', item, det, pg, v])
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', dups, 'duplicates dropped;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR;', sum(1 for o in out if o['line']), 'with a mapped line')
