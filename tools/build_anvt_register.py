#!/usr/bin/env python3
"""Turn the hand-transcribed ANVT register rows (tools/anvt_register_rows.txt)
into data/anvt_register_2026-12-20.csv. Edit the rows file, then rerun.
Row format: A|D|sn|train|sched_pf|actual_pf|sched|actual|late|remark|verify(v)
late = minutes, or BT / RT / cld. The station is not written on the page and was
inferred as ANVT (unconfirmed), so the rows use the ANVT line numbers.
"""
import csv, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
import datetime
SRC = [('tools/anvt_register_rows.txt', '2026-12-20'), ('tools/anvt_register_rows_2026-12-23.txt', '2026-12-23'), ('tools/anvt_register_rows_2026-12-24.txt', '2026-12-24'), ('tools/anvt_register_rows_2026-12-25.txt', '2026-12-25'), ('tools/anvt_register_rows_2026-12-26.txt', '2026-12-26')]
rows = [(d, l.rstrip('\n').split('|')) for f, d in SRC for l in open(root/f, encoding='utf8') if l.strip()]
lay = json.load(open(root/'data/layouts/ANVT.json'))
pf2line = {p: l['id'] for l in lay['lines'] for p in l['platforms']}
def line_of(pf):
    pf = pf.strip()
    return pf2line.get('PF-' + pf, pf if pf.endswith('A') else '')   # 3A, 5A are lines
mins = lambda t: int(t[:2])*60+int(t[3:]) if t.strip() else None
out = []
for day, (kind, sn, train, spf, apf, sch, act, late, rem, ver) in rows:
    nxt = (datetime.date.fromisoformat(day) + datetime.timedelta(days=1)).isoformat()
    ver = ver.strip() == 'v'
    ecr = train.startswith('ECR')
    status = 'Cancelled' if late == 'cld' else ''
    dact = day
    lm = ''
    if sch and act:
        d = mins(act) - mins(sch)
        if d < -720:
            d += 1440
            dact = day if rem.startswith('ARR.on') else nxt   # 'ARR.on PD': booked the previous day, arrived on this sheet's day
        lm = d
        w = None if late in ('BT', 'RT', '') else int(late)
        if (late == 'BT' and d >= 0) or (late == 'RT' and d != 0) or (w is not None and abs(w - d) > 5): ver = True
    out.append({'date': day, 'kind': 'Arrival' if kind == 'A' else 'Departure', 'sn': sn, 'train': train,
      'type': 'ECR' if ecr else 'Coaching', 'sched_pf': spf, 'pf': apf, 'line': line_of(apf), 'sched': sch, 'actual': act,
      'date_actual': dact if act else '', 'late_min': lm, 'status': status, 'remark': rem.strip(), 'verify': 'yes' if ver else ''})
with open(root/'data/anvt_register_2026-12-20.csv', 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(len(out), 'rows;', sum(1 for o in out if o['verify']), 'flagged verify;', sum(1 for o in out if o['type']=='ECR'), 'ECR')
for o in out:
    if o['verify']: print(' verify', o['kind'], o['sn'], o['train'], o['sched'], o['actual'], o['late_min'])
