#!/usr/bin/env python3
"""Turn the hand-transcribed TKJ (Tilak Bridge) double line train register rows (tools/tkj_register_rows.txt)
into data/tkj_register_2026-12-22.csv and data/tkj_work_items_2026-12-22.csv (22 Dec 00:10 to 26 Dec 00:41, from four scans). Edit the rows file, then rerun.
Row format: sheet(U/D)|date|page|train|description|section_line|arrive|depart|entered_section|received_from|sent_to|remark|verify(v)
Times are HHMM.
Up sheet: NDLS -> TKJ -> DSBP or NZM. Down sheet: DSBP or NZM -> TKJ -> NDLS, DSBP or NZM (some Down trains go from NZM to DSBP, or the reverse).
arrive = col 6 (train out of section signal sent, train reached TKJ), depart = col 16 (train out of section signal received, train sent on),
entered_section = col 5. The register has no TKJ line (7, 6, 4 ...) so `line` is left blank; the column `section_line` holds what is written
in col 7/8: GAL, ML, or 5TH / 6TH / EMU for trains that start from or use those TKJ yard lines.
"""
import csv, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/tkj_register_rows.txt', encoding='utf8') if l.strip()]
hm = lambda t: t[:2] + ':' + t[2:] if t.strip() else ''
mins = lambda t: int(t[:2]) * 60 + int(t[2:])
nextday = lambda d: '%d-%02d-%02d' % (int(d[:4]), int(d[5:7]), int(d[8:]) + 1)
out = []; sn = {'U': 0, 'D': 0}
for r in rows:
    assert len(r) == 13, r
    sheet, date, page, train, desc, sl, arr, dep, ent, frm, to, rem, ver = r
    sn[sheet] += 1
    reasons = ['reading unclear'] if ver.strip() == 'v' else []
    if not arr and not dep: reasons.append('no sent time' if ent else 'no times')
    ddate = date
    if arr and dep and dep < arr:
        if mins(arr) - mins(dep) > 720: ddate = nextday(date)
        else: reasons.append('departure before arrival')
    ecr = train.upper().startswith('ECR')
    eng = train == 'LE' or any(k in desc.lower() for k in ('engine', 'pilot', 'machine'))
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train,
      'type': 'ECR' if ecr else 'Engine' if eng else 'Train', 'description': desc, 'line': '', 'section_line': sl, 'platform': '',
      'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '', 'entered_section': hm(ent),
      'received_from': frm, 'terminates': 'yes' if arr and not dep else '', 'originates': 'yes' if dep and not arr else '',
      'sent_to': to if dep else '', 'remark': rem, 'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart'] or x['entered_section']))
with open(root/'data/tkj_register_2026-12-22.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
work = [
 ('', 'Which station and sheets', 'Station stamp says Tilak Bridge (TKJ), date 22/12/2026, pages continue to 00:50 on 23 Dec. Up sheet: from NDLS, sent to DSBP/NZM. Down sheet: received from DSBP/NZM, sent to NDLS, DSBP or NZM.', 1, ''),
 ('', 'No TKJ line in the register', 'The register shows only the section line used (GAL or ML in columns 7 and 8), not TKJ lines 7, 6, 4 and so on. So the TKJ line column is blank and section_line holds GAL, ML, 5TH, 6TH or EMU.', 1, ''),
 ('', 'Station codes read', 'BP was read as DSBP and NZ/NM as NZM. A few destination codes are smudged and marked unclear.', 1, 'yes'),
 ('', 'Missing pages', 'The scan jumps in time. Down sheet serial pages 29, 32, 34 and 36 are not in it, and the Up sheet has gaps too: Up 04:15 to 08:16, 10:25 to 12:25, 14:18 to 16:35, 18:17 to 20:40. Down 05:54 to 07:59, 10:37 to 12:18, 14:27 to 16:44, 18:06 to 20:50. Counts for these hours are incomplete until those pages are scanned.', 1, 'yes'),
 ('2026-12-22', 'Traffic block', 'TFC block on UP GAL at TKJ yard (km 1533/30 to 1532/96) for OTV work, 00:45 to 02:45 (page 1).', 1, ''),
 ('2026-12-22', 'Power and traffic blocks', 'Block on E/S 2336 and 401 between NZM-TKJ-NZM on DN GAL and EMU line 01:15 to 02:15. Block on E/S 2182 between TKJ and BPAL on DN GAL 01:40 to 02:40 (cancelled 02:15 and 02:40). Down sheet: block on UP GAL between BPAL and TKJ (km 1/87 to 1/89) for rail change and plating work 00:45 to 02:15; E/S 2203 block between BPAL and TKJ on UP GAL km 3-4 about 01:00 to 02:00, cancelled 01:35.', 1, 'yes'),
 ('2026-12-22', 'Night inspection and gantry block', 'Night inspection by SS/NZM 01:30 to 05:00. Gantry block between NZM-TKJ-NDLS E/S 2921, 2923, 2925 on EMU and 5th line; 2590, 2592, 2594 on DN ML; 2901, 2903, 2905 on UP ML; 453 on 3rd ML; 2313 on DN DAL and 2302 on UP GAL, 01:55 to 02:55, cancelled 02:45 and 02:55 (page 1 Down).', 1, 'yes'),
 ('2026-12-22', 'OTV block', 'TFC block on DN GAL between TKJ and BPAL for OTV work 04:10 to 05:20, OTV machine sent to BPAL at 04:15, block cancelled 05:20. HTPP-HTGLD (goods via GZB) held at TKJ by this block, arrived 05:34 against entry 04:11.', 2, 'yes'),
 ('2026-12-22', 'Shift handover', 'Relieved and charge handed over to Sanjay Kumar at 08:00 (page 3 Up). Down page 3 has a matching note for 08:00 signed by Deepak Kumar SM/TKJ.', 3, 'yes'),
 ('2026-12-22', 'Relay room', 'Relay room opened by ESM/TKJ for Kavach staff (page 4, block cancelled 10:25) and closed 14:10 by ESM (page 5).', 4, 'yes'),
 ('2026-12-22', 'ECR 64470', 'ECR 64470 arrived Up from NDLS at 10:20 on ML, was regulated at TKJ till evening, and left Down for NDLS at 17:02 (page 6). Remark beside it mentions ECR 14737.', 4, 'yes'),
 ('2026-12-22', 'ECRs formed at TKJ', 'ECR 14727 rake and ECR 14737 rake came Up to TKJ (terminating, ECR to TKD). ECR 15207 came Up and waited on the 5th line (ready 17:25), 15207 TKJ-SSA went out at 17:35. 14728 TKJ-SGNR originated at TKJ 17:55, 64568 TKJ-ASE originated at 18:15 and ECR 12430 left from the 6th line at 22:02.', 6, 'yes'),
 ('2026-12-22', 'Shift handover', 'Charge handed over by Roshan Singh SM at about 22:30 to 23:10 (Up page 7 note, Down page 7 note). Names read from handwriting, unconfirmed.', 7, 'yes'),
 ('2026-12-23', 'Second scan (DocScanner 24 Dec, 11 pages)', 'Continues the register from 22 Dec 23:38 to 24 Dec 00:41. The overlap to 00:53 was already loaded and is not repeated. SLSP-PMRG and PUX-CCIJ now have their times. Register pages 9 to 19 in this file are the 11 pages of this second scan.', 9, ''),
 ('2026-12-23', 'Missing pages in second scan', 'Down sheet jumps from 18:23 to 20:22 and the Up sheet from 18:05 to 20:39, so one pair of pages (about 18:05 to 20:40) is not in the scan. Up sheet also has quiet gaps with no entries at 04:31 to 06:04, 08:35 to 09:32 and 14:37 to 15:07, probably no trains but worth a check against the book.', 9, 'yes'),
 ('2026-12-23', 'Shift handovers', 'Handover at 08:00 (Sanjay Kumar SM/TKJ relieved Roshan Singh SM/TKJ), at about 16:00 to 16:17 and at about 23:15 to 23:45 (Roshan Singh SM takes charge again). Names read from handwriting, unconfirmed.', 12, 'yes'),
 ('2026-12-23', 'Fog', 'Foggy weather noted at 23:15 on 23 Dec, visibility 60 metres, MATS started 23:20. Trains after that show longer hold times (for example 12452 held 17 minutes, 12556 13 minutes). Page 19.', 19, 'yes'),
 ('2026-12-23', 'ECRs at TKJ on 23 Dec', 'ECR 14737 and ECR 14727 came Up about 10:00 to 10:25 and terminated (for TKD), ECR 64470 came Up 10:45 and was regulated at TKJ till 16:48, when it left Down for NDLS. ECR 64567 terminated 11:18, ECR 22446 held at TKJ for scheduled maintenance and watering from 12:25. ECR 54424 went Up 13:45 (sent 16:05) and came back Down 17:50. ECR 12307 terminated at TKJ 17:03, ECR 14728 and ECR 64568 terminated 17:53 and 18:10. ECR 22962, 12430 and 15207 train formed at TKJ evening. ECR Tejas left TKJ 6th line at 00:40 on 24 Dec. Several ECR numbers are unclear.', 13, 'yes'),
 ('2026-12-24', 'Third scan (DocScanner 25 Dec, 12 pages)', 'Continues the register from 24 Dec 00:46 to 25 Dec 00:52 (Up serial 49 on, Down serials 49 to 60). Pages are rotated 90 degrees, Up sheet left and Down sheet right on each page. The overlap to 00:41 was already loaded. BL-FN and KNL-BPRD (Down) now have full times and replace the two earlier entry-only rows.', 20, ''),
 ('2026-12-24', 'Block and fog notes', 'Power and traffic block on DN GAL between TKJ and BP (DSBP) 04:00 to 05:30 for OTV machine work, cancelled 05:20 because the work finished early (page 21). Foggy weather (MATS) from 23:15 on 23 Dec cleared at 07:20 and was noted again, cleared 11:05. Block cancelled at 15:55 (page 27).', 21, 'yes'),
 ('2026-12-24', 'Shift handovers', 'Charge handed over at 08:00 (Up sheet to S K, Down sheet note names Gurung SM relieving Roshan Singh), at about 16:00 (Deepak Kumar SM takes charge) and at 23:10 (Roshan Singh SM takes charge again). Names read from handwriting, unconfirmed.', 22, 'yes'),
 ('2026-12-24', 'ECRs and empty rakes on 24 Dec', 'ECR 22823 came Down 01:45 and was regulated at TKJ on the EMU line till 07:35. ECR 14727 and ECR 14833 rake terminated at TKJ (about 09:13 and 10:20) and went out as ECR 14737 (09:45) and ECR 14727 TKD (10:50). ECR 64470 terminated 11:20 on the 5th line and left Down for NDLS at 16:55. ECR 64561 TKD went out 11:54, ECR 64491 NZM went Up at 12:31 and came back Down 17:31, ECR 22462 terminated Up 13:44 and left Down at 18:40 after waiting from 16:20. ECR 12229 waited 19:00 to 20:10 after maintenance, ECR 12429 waited 18:34 to 21:52, ECR 20156 waited 19:48 to 21:05, ECR 14728 and ECR 64568 formed at TKJ about 17:55 and 19:35. E/NZM and E/NDLS entries are empty rakes. Many ECR numbers are unclear.', 24, 'yes'),
 ('2026-12-24', 'Long holds seen', 'MTY-KNZN goods held 42 minutes (06:28 to 07:10), PNHR-GCWS goods held 1h33 (21:00 to 22:33), PYALA-AO goods held 2h39 (17:52 to 20:31), light engine on the EMU line held 38 minutes (13:20 to 13:58). Some of these are written entry times that may be misread.', 25, 'yes'),
 ('2026-12-25', 'End of scan', 'Pages end at about 00:52 on 25 Dec. The Up sheet has no entries written between 05:00 and 06:11 on 24 Dec (page 3 starts at 06:11), probably no trains but worth a check. Line clear for 12878 was cancelled at 16:41 and given again at 16:58 (not counted twice).', 31, 'yes'),
 ('2026-12-25', 'Fourth scan (DocScanner 26 Dec, 14 pages)', 'Continues the register from 25 Dec 00:26 to 26 Dec 00:41 (Up serial 61 on, Down serials 61 to 72). Page 1 of the scan only repeated what was already loaded to 00:52 and is not counted again; register pages 32 to 43 in this file are its other pages. The scan has the same page (Down serial 70, 18:18 to 20:56) twice, once only is counted. Down page 4 is cut off at the bottom of the scan, so some rows on the last pages may be missing.', 32, ''),
 ('2026-12-25', 'Shift handovers', 'Charge handed over at 08:00 on 25 Dec (Roshan Singh SM relieved, names of the incoming SM unreadable), at about 16:00 to 16:15 (Deepak Kumar SM takes charge) and at 23:10 (Roshan Singh SM takes charge again). Names read from handwriting, unconfirmed.', 35, 'yes'),
 ('2026-12-25', 'VIP move (PM)', 'VIP move noted from 09:10 to 09:32 (Up sheet page 4) and a return move from 09:56 to 10:11 (page 5). Trains in this window were held: 12951 Mumbai Rajdhani, 64903, 64109 (about 19 min) and 15565 show remarks VIP move.', 35, 'yes'),
 ('2026-12-25', 'Night inspection', 'Night inspection by SS/TKJ from 01:05 to 04:00 on 25 Dec (page 32).', 32, ''),
 ('2026-12-25', 'ECRs at TKJ on 25 Dec', 'ECR 14737 terminated at TKJ at 09:00 and left for TKD at 09:39. ECR 14727 came Up 09:55 (ready 10:20) and left as ECR 14727 TKD at 10:45. ECR 64470 terminated 10:33 on the 5th line and left Down for NDLS at 16:55. ECR 64567 terminated 12:17 and left for TKD at 12:20. ECR 22462 terminated 10:45 and left Down for NDLS at 16:30 after scheduled maintenance. ECR 14728 terminated 17:24 and left as 14728 TKJ-SGNR at 17:55. ECR 64568 terminated 18:25 and left as 64568 TKJ-BSC. ECR 14738 terminated 18:32 and left as 14738 TKJ-BNW at 18:35. ECR 12429 waited from 18:50 to 22:35, ECR 12229 from 20:05 to 21:10 and ECR 20156 from 19:58 to 20:24 on the 5th line. Many ECR numbers are unclear.', 36, 'yes'),
 ('2026-12-25', 'Long holds seen', 'BSPS-GZB goods held 1h20 (16:08 to 17:28), ECR 12429 held 3h45 (18:50 to 22:35), PNHR-type goods held up to 49 minutes (MKIGI-PMKM 17:35 to 18:24), 12402 Nandadevi held 44 minutes (05:42 to 06:26), ECR 64491 held 36 minutes on the Up side (13:25 to 14:01). Some of these come from written times that may be misread.', 39, 'yes'),
 ('2026-12-26', 'End of scan', 'Pages end at about 00:41 on 26 Dec. The last Down entries (SGH-PMKM goods and a DTE machine for NDLS) only have the line clear and entry times, no arrival. Up has quiet gaps with no entries 04:28 to 05:59 on 25 Dec and 14:30 to 15:01, probably no trains.', 43, 'yes'),
]
with open(root/'data/tkj_work_items_2026-12-22.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f); w.writerow(['date', 'from', 'to', 'item', 'detail', 'register_page', 'verify'])
    for d, item, det, pg, v in work: w.writerow([d, '', '', item, det, pg, v])
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR;', sum(1 for o in out if o['type']=='Engine'), 'engine')
for o in out:
    if any(k in o['verify_reason'] for k in ('before', 'no ')): print(' check', o['sheet'], o['train'], o['arrive'], o['depart'], o['verify_reason'])
