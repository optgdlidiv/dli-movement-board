"""Convert the DLI + NDLS register file (HTML with an embedded JSON object D)
into the dashboard CSV: data/movements_<date>.csv.

Usage: python3 tools/convert_register.py INPUT.html OUTPUT.csv
"""
import re, sys, json, csv, collections

# Register line code -> (neighbour station, section line key on our map)
CODE = {
 'NDLS': {'N1': ('DLI', '1ML'), 'N2': ('DLI', '2ML'), 'N3': ('DLI', '3ML'), 'N4': ('DLI', '4ML'),
          'N5': ('DLI', '5ML'), 'N6': ('DLI', '6ML'),
          'BE': ('TKJ', 'EAST'), 'BW': ('TKJ', 'WEST'), 'B5': ('TKJ', '5TH'), 'BGD': ('TKJ', 'DNGAL'),
          'BGU': ('TKJ', 'UPGAL'), 'B6': ('TKJ', '6TH')},
 'DLI': {'DNL': ('DEE', 'NL'), 'DSL': ('DEE', 'SL'), 'DKZi': ('DKZ', 'DN'), 'DKZo': ('DKZ', 'UP'),
         'SZMi': ('SZM', 'DN'), 'SZMo': ('SZM', 'UP'), 'ENL': ('DSA', 'N/L'), 'ESL': ('DSA', 'S/L'),
         'N1': ('NDLS', '1ML'), 'N2': ('NDLS', '2ML'), 'N3': ('NDLS', '3ML'), 'N4': ('NDLS', '4ML'),
         'N5': ('NDLS', '5ML'), 'N6': ('NDLS', '6ML')},
}
# DLI register gives platform numbers; our DLI layout is by line number.
DLI_PF = {'16': '27', '15': '1', '14': '2', '13': '4-3', '12': '4-3', '11': '6-5', '10': '8-7', '9': '10-9',
          '8': '13', '7': '14', '6': '12-11', '5': '12-11', '4': '15', '3': '28', '2': '29', '1': '30',
          '3A': '4A-3A', '4A': '4A-3A', '11A': '12A-11A', '12A': '12A-11A'}
NDLS_LINES = set('16 15 14 13A 13 12 11 10 9 8 7A 7 6 5A 5 4 3 2 1A 1'.split())
EST_RUN = {'TKJ': 12, 'DEE': 10, 'DKZ': 10, 'SZM': 10, 'DSA': 10, 'DLI': 14, 'NDLS': 14}
GOODS = re.compile(r"COAL|RAKE|BOX|BCN|BTPN|BOBR|BRN|BLC|BCACM|WAGON|GOODS|CONT|NMG|TANK|MTSS|LE\b|L/E", re.I)

def norm(t):
    m = re.search(r'\d{5}', t)
    return m.group(0) if m else re.sub(r'\s+', '', t).upper()

def main(src, out):
    s = open(src, encoding='utf-8').read()
    m = re.search(r'(?:const|let|var)\s+D\s*=\s*', s)
    D, _ = json.JSONDecoder().raw_decode(s[m.end():])
    R = sorted(D['R'], key=lambda r: (r['s'], r['i']))
    unmapped = collections.Counter()
    visits = []  # one per train per station visit
    open_v = {}
    for r in R:
        st, k, key = r['st'], r['k'], (r['st'], norm(r['t']))
        code = CODE[st].get(r['ln'] or '')
        if not code:
            unmapped[(st, 'line code', r['ln'])] += 1
        pf = (r['pf'] or '').strip()
        if st == 'NDLS':
            line = pf if pf in NDLS_LINES else ''
        else:
            line = DLI_PF.get(pf, '')
        if pf not in ('', '-') and not line:
            unmapped[(st, 'platform', pf)] += 1
        if k == 'T':
            c2 = CODE[st].get(r.get('ln2') or '')
            visits.append(dict(st=st, id=norm(r['t']), raw=r['t'], line='', pf='', a=r['s'], d=r['e'],
                               came=code, went=c2, v=r['v']))
            continue
        if k == 'A':
            v = dict(st=st, id=norm(r['t']), raw=r['t'], line=line, pf=pf, a=r['e'], d=None, came=code, went=None, v=r['v'])
            visits.append(v); open_v[key] = v
        else:  # D
            v = open_v.pop(key, None)
            if v and v['d'] is None and r['s'] >= v['a'] - 5:
                v['d'] = r['s']; v['went'] = code; v['v'] = v['v'] or r['v']
                if line and v['line'] and line != v['line']:
                    v['pf2'] = pf
            else:
                visits.append(dict(st=st, id=norm(r['t']), raw=r['t'], line=line, pf=pf, a=None, d=r['s'],
                                   came=None, went=code, v=r['v']))
    # chain visits of the same train number into runs (split if more than 3 h apart)
    by = collections.defaultdict(list)
    for v in visits:
        by[v['id']].append(v)
    rows, seen = [], collections.Counter()
    for tid, vs in by.items():
        vs.sort(key=lambda v: v['a'] if v['a'] is not None else v['d'])
        runs, cur = [], [vs[0]]
        for v in vs[1:]:
            p = cur[-1]; pt = p['d'] if p['d'] is not None else p['a']; vt = v['a'] if v['a'] is not None else v['d']
            if vt - pt > 180 or p['st'] == v['st']:
                runs.append(cur); cur = [v]
            else:
                cur.append(v)
        runs.append(cur)
        for run in runs:
            seen[tid] += 1
            name = tid if seen[tid] == 1 else f'{tid}-{seen[tid]}'
            ty = 'Goods' if GOODS.search(run[0]['raw']) else 'Coaching'
            stops = []
            f = run[0]
            if f['came']:
                nb, key = f['came']
                t0 = (f['a'] if f['a'] is not None else f['d']) - EST_RUN.get(nb, 10)
                stops.append([nb, '', '', t0, '', '', 'yes', ''])
            for i, v in enumerate(run):
                came = v['came'][1] if v['came'] else ''
                stops.append([v['st'], v['line'], v.get('pf', ''), v['a'], v['d'], came, '', 'yes' if v['v'] else ''])
            l = run[-1]
            if l['went']:
                nb, key = l['went']
                t1 = (l['d'] if l['d'] is not None else l['a']) + EST_RUN.get(nb, 10)
                stops.append([nb, '', '', t1, '', key, 'yes', ''])
            for s_ in stops:
                rows.append([name, ty] + s_)
    hm = lambda m: '' if m in (None, '') else f'{int(m)//60 % 24:02d}:{int(m) % 60:02d}' if m >= 0 else '00:00'
    with open(out, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['train', 'type', 'station', 'line', 'platform', 'arrive', 'depart', 'came_by', 'estimated', 'verify'])
        for r in rows:
            w.writerow([r[0], r[1], r[2], r[3], r[4], hm(r[5]), hm(r[6]), r[7], r[8], r[9]])
    print('visits', len(visits), 'rows', len(rows), 'trains', sum(seen.values()))
    for k, n in unmapped.most_common():
        print('unmapped', k, n)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
