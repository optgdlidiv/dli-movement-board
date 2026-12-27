#!/usr/bin/env python3
"""Turn the hand-transcribed SZM (Subzi Mandi) double line train register rows (tools/szm_register_rows.txt)
into data/szm_register_2026-12-21.csv and data/szm_work_items_2026-12-21.csv. Edit the rows file, then rerun.
Row format: sheet(U/D)|date|page|train|description|line|arrive|depart|entered_section|sent_to_or_remark|remark|verify(v)
For Down rows field 10 is the destination (NDLS or DLI); for Up rows field 10 is a note (trains go on to ANDI).
Times are HHMM. arrive = col 6 (train out of section signal sent, train reached SZM), depart = col 15 (train entering
section signal sent, train sent on), entered_section = col 5. line = circled number (col 7 on most pages, col 9 on pages 3 and 4).
Up sheet: DLI/NDLS -> SZM -> ANDI (R-L on the layout, lines 4, 3, 1). Down sheet: ANDI -> SZM -> DLI/NDLS (L-R, lines 4, 3, 2).
"""
import csv, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/szm_register_rows.txt', encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/SZM.json'))
plat = {l['id']: '/'.join(l['platforms']) for l in lay['lines']}
stub = {s['stub']: s for side in ('left', 'right') for s in lay['connections'][side]}
OK = {'U': set(stub['ANDI_2']['rl']) & set(stub['DLI_UP']['rl']), 'D': set(stub['ANDI_1']['lr']) & set(stub['DLI_DN']['lr'])}
hm = lambda t: t[:2] + ':' + t[2:] if t.strip() else ''
nextday = lambda d: '%d-%02d-%02d' % (int(d[:4]), int(d[5:7]), int(d[8:]) + 1)
out = []; sn = {'U': 0, 'D': 0}
for r in rows:
    if r[0] == 'U' and len(r) == 11: r.insert(9, '')
    if r[0] == 'D' and len(r) == 11: r.append('')
    if r[0] == 'U' and r[9] == 'SZM->ANDI': r[9] = ''
    assert len(r) == 12, r
    sheet, date, page, train, desc, ln, arr, dep, ent, to, rem, ver = r
    sn[sheet] += 1
    reasons = ['reading unclear'] if ver.strip() == 'v' else []
    if ln and ln not in OK[sheet]: reasons.append('line not allowed on this sheet by connection table')
    if not arr or not dep: reasons.append('arrival or departure time missing')
    ddate = date
    if arr and dep and dep < arr:
        if arr >= '2300' and dep < '0100': ddate = nextday(date)
        else: reasons.append('departure before arrival')
    ecr = train.upper().startswith('ECR') or desc.upper().startswith('ECR') or ' ECR' in desc.upper()
    typ = 'ECR' if ecr else 'Engine' if 'engine' in desc.lower() else 'Train'
    train = train.rstrip('BC') if train[:-1].isdigit() and train[-1] in 'BC' else train
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train, 'type': typ,
      'description': desc, 'line': ln, 'platform': plat.get(ln, ''), 'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '',
      'entered_section': hm(ent), 'sent_to': 'ANDI' if sheet == 'U' else to, 'remark': rem.strip(),
      'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/szm_register_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
work = [
 ('2026-12-20', 'Shift handover', 'Staff relieved at about 23:15 on 20 Dec, new duty SM/SZM took over. Names not legible.', 1, 'yes'),
 ('2026-12-21', 'Shift handover', 'Relieved at 08:00 (21 Dec). Name not legible.', 2, 'yes'),
 ('2026-12-21', 'Shift handover', 'Relieved at 16:15 (21 Dec), taken over at 16:15 by a Sharma (first name not legible). Clearer rescan sent 23 Dec.', 4, 'yes'),
 ('2026-12-21', 'Shift handover', 'Relieved at 23:35 (21 Dec), Sunil Kumar SM/SZM on duty from 23:35 (clearer rescan of 23 Dec).', 6, ''),
 ('2026-12-21', 'Stabled rake', 'Down sheet page 3: line 3 has ECR/DLI and ECR engine DLI stabled at 11:10.', 3, 'yes'),
 ('2026-12-21', 'ECR movement', 'ECR 15658 came Up (line 1) at 14:43, left at 14:50, stabled on line 4 and was sent Down to DLI at 18:25 (clearer rescan; earlier reading said 13:35 and 17:49).', 4, 'yes'),
 ('2026-12-22', 'Note', 'Red note on Down sheet, 05:50: MATS (unclear) to be applied for by CNK/DDK at 05:50.', 6, 'yes'),
 ('2026-12-23', 'Shift handover', 'Relieved at 23:15 (23 Dec), Sunil Kumar SM/SZM on duty. Off duty 08:10 on 24 Dec (relief name not legible), next relief 16:0x on 24 Dec, Sunil Kumar again on duty from 23:25 on 24 Dec. Scan of 24 Dec 2026.', 1, 'yes'),
 ('2026-12-24', 'ECR movement', 'ECR 22430 DLI came Up 01:24 and stabled on line 4 (power 22945). ECR 15658 came Up 14:19, stabled and left Down to DLI 17:50. ECR 22492? DLI left Down 18:23 (possibly the 22430 rake). ECR RCKN left Down to NDLS 19:40 (destination changed from DLI). ECR LDH/HWH came Down line 3 at 23:26 and stayed.', 3, 'yes'),
 ('2026-12-24', 'Signal note', 'Up signal C-2 calling-on disconnected about 10:25 to 10:50 and reconnected 10:50 (Up page 2, reading unclear).', 2, 'yes'),
 ('2026-12-24', 'Note', 'MATS clear at 10:40 (Down page 2).', 2, 'yes'),
 ('2026-12-26', 'Shift handover', 'Sunil Kumar SM/SZM relieved at 08:00, relieved by next SM/SZM (name not legible); 16:10 relieved, Singh SM/SZM on duty; 23:30 Sunil Kumar SM/SZM on duty again (scan of 26 Dec 2026).', 2, 'yes'),
 ('2026-12-26', 'ECR movement', 'ECR 15658 came Up line 4 at 09:01 and stabled, sent Down to DLI at 19:17. ECR 14201? DLI Up 08:05. ECR 22491 DLI Up 10:03, then Down line 3 at 17:07 and held until 18:35 (sent to DLI). ECR 14206 Down to DLI 16:00. ECR (SZB, 64470?) Down line 3 08:39, held until 09:19.', 2, 'yes'),
 ('2026-12-26', 'Track block', 'Down line 2 (T-2) permit for maintenance from 18:20 to 18:40, received back at 18:40 (Down page 3-4 note).', 3, 'yes'),
 ('2026-12-26', 'Note', 'Down 12926 ASR-BDTS has an earlier entry about 16:00 with no times; completed at 16:13.', 3, 'yes'),
 ('2026-12-21', 'Note', 'Hindi note at the top of Up pages: do not use mobile phone during duty.', 3, ''),
]
with open(root/'data/szm_work_items_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f); w.writerow(['date', 'from', 'to', 'item', 'detail', 'register_page', 'verify'])
    for d, item, det, pg, v in work: w.writerow([d, '', '', item, det, pg, v])
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR')
for o in out:
    if 'allowed' in o['verify_reason'] or 'before' in o['verify_reason']: print(' check', o['sheet'], o['train'], o['line'], o['verify_reason'])
