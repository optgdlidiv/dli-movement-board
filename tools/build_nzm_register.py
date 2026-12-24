#!/usr/bin/env python3
"""Turn the hand-transcribed NZM (Hazrat Nizamuddin) double line train register rows (tools/nzm_register_rows.txt)
into data/nzm_register_2026-12-21.csv and data/nzm_work_items_2026-12-21.csv. Edit the rows file, then rerun.
Row format: sheet(U/D)|date|page|train|description|line|kind|arrive|depart|entered_section|remark|verify(v)
Times are HHMM. arrive = col 6 (train reached NZM), depart = col 15 (train entering section signal sent),
entered_section = col 5, line = col 8 (circled), kind = col 9 as written (ML, M, GL, DAL, EMU, E/G ...; meaning unconfirmed).
Remark 'T' (col 15 'T') = train terminates at NZM, so it has no departure. Rows with no arrival time are the
originating rows marked 'OR' in the register (the rake was already at NZM).
Up sheet: OKA/LPNR -> NZM -> TKJ (R-L on the layout). Down sheet: TKJ -> NZM -> OKA/LPNR (L-R).
Remark text after the train columns (col 18) is kept as written, mostly wagon or rake numbers.
"""
import csv, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = [l.rstrip('\n').split('|') for l in open(root/'tools/nzm_register_rows.txt', encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/NZM.json'))
plat = {l['id']: '/'.join(l['platforms']) for l in lay['lines']}
L, R = lay['connections']['left'], lay['connections']['right']
union = lambda stubs, k: set().union(*[set(s[k]) for s in stubs])
RL_R, RL_L, LR_L, LR_R = union(R, 'rl'), union(L, 'rl'), union(L, 'lr'), union(R, 'lr')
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
    if ln and ln not in plat: reasons.append('line not in NZM layout')
    if ln in plat:
        if sheet == 'U':
            if arr and ln not in RL_R: reasons.append('line not allowed on arrival side (OKA/LPNR) by connection table')
            if dep and ln not in RL_L: reasons.append('line not allowed on departure side (TKJ) by connection table')
        else:
            if arr and ln not in LR_L: reasons.append('line not allowed on arrival side (TKJ) by connection table')
            if dep and ln not in LR_R: reasons.append('line not allowed on departure side (OKA/LPNR) by connection table')
    if not ln: reasons.append('line not written')
    if not arr and not dep: reasons.append('no times')
    elif not arr and not orig: pass
    elif arr and not dep and not term and 'siding' not in rem: reasons.append('departure missing')
    ddate = date
    if arr and dep and dep < arr:
        if int(arr[:2]) * 60 + int(arr[2:]) - int(dep[:2]) * 60 - int(dep[2:]) > 720: ddate = nextday(date)
        else: reasons.append('departure before arrival')
    d = f'{desc} (terminates at NZM)' if term and 'terminate' not in desc else desc
    out.append({'date': date, 'sheet': 'Up' if sheet == 'U' else 'Down', 'sn': sn[sheet], 'page': page, 'train': train,
      'type': 'ECR' if ecr else 'Engine' if eng else 'Train', 'description': d, 'line': ln, 'platform': plat.get(ln, ''), 'code': kind,
      'arrive': hm(arr), 'depart': hm(dep), 'depart_date': ddate if dep else '', 'entered_section': hm(ent),
      'terminates': 'yes' if term else '', 'originates': 'yes' if orig else '',
      'sent_to': 'TKJ' if sheet == 'U' else 'OKA/LPNR', 'remark': rem.replace('T;', '').strip(' ;') if rem != 'T' else '',
      'verify': 'yes' if reasons else '', 'verify_reason': '; '.join(reasons)})
out.sort(key=lambda x: (x['date'], x['arrive'] or x['depart']))
with open(root/'data/nzm_register_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
work = [
 ('2026-12-21', 'Shift handover', 'Charge taken over by Kirti Gupta SM/NZM at 07:00 (21 Dec).', 3, ''),
 ('2026-12-21', 'Shift handover', 'Kirti Gupta relieved at 15:05; SM Sunita Devi took charge at 15:05.', 7, ''),
 ('2026-12-21', 'Shift handover', 'SM Sunita relieved at 22:05. Name of the next SM not legible.', 10, 'yes'),
 ('2026-12-21', 'Block', 'Red note: block on 21 Dec 06:15 to 06:45 (details about T-197 AT, UP BT-3 not fully legible).', 3, 'yes'),
 ('2026-12-21', 'Disconnection', 'Disconnection of SH-243 from 07:05 to 07:25, and of 190 AT from 07:45 to 08:00.', 4, ''),
 ('2026-12-21', 'Disconnection', 'Disconnection of TT-109 AT from 08:15 to 08:30; S-251/SH-121 from 09:35 to 09:50; S-27/SH-123 from 10:25 to 10:40.', 4, ''),
 ('2026-12-21', 'Traffic block', 'Welding work on the main line, traffic block 13:15 to 14:25 between NZM and TKJ.', 6, ''),
 ('2026-12-21', 'Disconnection', 'Points 272 A/B and 123 A/B disconnected 14:20 to 14:40; P-271 15:00 to 15:15; T-176 AT/BT 15:00 to 15:30; T-161 AT/BT 15:15 to 15:35; T-177 AY/BT 15:30 to 15:50; T-272 AT/BT 17:25 to 17:55.', 6, ''),
 ('2026-12-21', 'Disconnection', 'S-22 and P-178 A/B disconnected 21:10 to 21:30; S-91/CO-69 and S-33/SH-131 22:05 to 22:25; S-41/SH-241 22:25 to 22:45; SH-131 and P-195 AB 22:55 to 23:25.', 9, ''),
 ('2026-12-21', 'Traffic block', 'T/B on platform 7 at NZM yard for replacement of coping stone from 22:00 to 03:30 (cancelled at 03:30 on 22 Dec).', 10, ''),
 ('2026-12-22', 'Traffic block', 'Block on Dn GAL EMU/L 01:15 to 02:15 (cancelled 02:15) and TKJ-NDLS Up ML, Dn ML, III ML EMU/L 01:55 to 02:55 (cancelled 02:55).', 11, ''),
 ('2026-12-22', 'Night inspection', 'Night inspection started 01:30 and completed 03:00.', 11, ''),
 ('2026-12-21', 'Stabled rake', 'ECR 12953 rake stabled on III ML (line 3) at 10:15. ECR 12612 rake stabled on III ML at 11:25 and removed at 14:55. ECR 22182 removed from III ML at 16:58. ECR 12963 removed from III ML at 17:40.', 5, 'yes'),
 ('2026-12-21', 'Cancelled line clear', 'Attempts that were not permitted or cancelled: ECR 06574 for CDG (LCC 09:49), BSCS-GZB goods (18:25, 22:15 and 23:55), DCPG-PKYN goods (00:20 on 22 Dec). A first entry for 12050 Gatimaan at 08:15 and a PYLA-BTRA goods entry at 03:19 are also struck out.', 4, 'yes'),
 ('2026-12-21', 'Note', 'Hindi note at the top of pages: do not use a mobile phone for personal reasons while on duty.', 3, ''),
 ('2026-12-22', 'Shift handover', 'Kirty Gupta SM/NZM relieved at 07:05 (22 Dec) by the next SM (name not legible); the note says charge taken over by Kirty Gupta at 07:05, and SM Sunita Devi took charge at 15:00.', 13, 'yes'),
 ('2026-12-22', 'Shift handover', 'SM Sunita Devi relieved at 22:10 on 22 Dec. Name of the next SM not legible.', 18, 'yes'),
 ('2026-12-22', 'Traffic block', 'T/Block on UP ML for rail dolly work, Nzm to TKJ at km 1531/13 to 1532/13, 10:10 to 10:50 (cancelled 10:50). T/Block at PF 3 NZM yard for rail levelling and welding 10:50 to 11:50; an earlier PF 3 block was cancelled at 11:50.', 14, ''),
 ('2026-12-22', 'Stabled rake', 'ECR 12963 rake stabled on III ML (line 3) at 09:45 and removed at 17:45. ECR 22182 rake removed from III ML at 16:50. ECR 22102? rake stabled on III ML at 11:20. 12618 rake stabled on III ML at 22:15.', 14, 'yes'),
 ('2026-12-22', 'Cancelled line clear', 'Not permitted by CHC/DLI: MBMB-ATLP goods via GZB at 14:15, 16:40 and 18:32 (it ran later at 18:59), JSWT-GZB goods at 14:15, DGPG-MXX goods at 21:07 (ran at 00:23 on 23 Dec).', 16, ''),
 ('2026-12-22', 'Disconnection', 'Points T-189 AT and T-199 AT disconnected 22:00 to 22:20; T-36 and T-178 AT 22:20 to 22:40; T-171 AT and T-186 AT 22:40 to 23:00; T-186 BT, T-174 BT 23:00 to 23:20; T-174 AT 23:20 to 23:40.', 19, 'yes'),
 ('2026-12-23', 'Traffic block', 'OHE block TKJ to OKA Dn ML 00:40 to 01:30. T/Block on Up ML 01:10 to 02:40 for rail change.', 19, ''),
]
# extra notes from the 23 to 24 Dec scan (pipe file: date|item|detail|page|verify)
for l in open(root/'tools/nzm_work_items_24dec.txt', encoding='utf8'):
    if l.strip():
        d, item, det, pg, v = l.rstrip('\n').split('|'); work.append((d, item, det, int(pg), 'yes' if v == 'v' else ''))
with open(root/'data/nzm_work_items_2026-12-21.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.writer(f); w.writerow(['date', 'from', 'to', 'item', 'detail', 'register_page', 'verify'])
    for d, item, det, pg, v in work: w.writerow([d, '', '', item, det, pg, v])
print(len(out), 'rows;', sn['U'], 'up,', sn['D'], 'down;', sum(1 for o in out if o['verify']), 'flagged;', sum(1 for o in out if o['type']=='ECR'), 'ECR;', sum(1 for o in out if o['terminates']), 'terminate;', sum(1 for o in out if o['originates']), 'originate')
for o in out:
    if 'allowed' in o['verify_reason'] or 'before' in o['verify_reason'] or 'not in' in o['verify_reason'] or 'missing' in o['verify_reason']: print(' check', o['sheet'], o['train'], o['line'], o['arrive'], o['depart'], o['verify_reason'])
