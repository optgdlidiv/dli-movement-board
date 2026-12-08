#!/usr/bin/env python3
"""Builds data/layouts/*.json from the compact station specs below.

Conventions (same as the connection tables the user shared):
  Each station is drawn left to right. L-R = travel from the left neighbour towards the right neighbour.
  A stub is one entry/exit line to a neighbouring station, e.g. SBB_1 is line 1 of SBB.
  For each stub:  lr = station lines that can be used for L-R travel on this stub,
                  rl = station lines that can be used for R-L travel on this stub.
  Left stub:   lr = enters the station from the stub, rl = leaves the station to the stub.
  Right stub:  lr = leaves the station to the stub,   rl = enters the station from the stub.
  'in' and 'out' are derived from that, so nothing needs to be worked out by the reader.
Run:  python3 tools/build_layouts.py   (from the repo root)
"""
import json, os, re, sys

def rng(*a): return list(a)

def build():
    S = {}
    def st(code, left, right, lines, platforms, ltabs, rtabs, notes=None, shots=None, lines_note=None):
        S[code] = dict(code=code, left=left, right=right, lines=lines, platforms=platforms,
                       L=ltabs, R=rtabs, notes=notes or [], shots=shots, lines_note=lines_note)

    def P(pid, lines, note=None, half=None):
        d = {"id": pid, "lines": lines if isinstance(lines, list) else [lines]}
        if note: d["note"] = note
        if half: d["half"] = half
        return d

    # stub spec: (neighbour, neighbourLine, lr, rl)
    def sub(nb, nl, lr=(), rl=()): return (nb, nl, list(lr), list(rl))
    def both(nb, nl, ls): return sub(nb, nl, ls, ls)
    def minus(allv, *x): return [v for v in allv if v not in x]

    # ---------------- GZB
    g = ["CHG-12","CHG-11","PF-1","PF-2","ML-8","ML-7","PF-3","PF-4","PF-5","PF-6","CHG-2","CHG-1"]
    st("GZB", [("SBB",["1","2","3","4"])], [("GUH",["1UP","2DN"]),("MFH",["DN","UP"]),("CYZ",["DN","UP","3RD"])],
       g, [P(x,x) for x in g if x.startswith("PF-")],
       [sub("SBB",str(i),minus(g,"ML-7"),minus(g,"ML-8")) for i in range(1,5)],
       [sub("GUH","1UP",lr=minus(g,"ML-7","PF-6")), sub("GUH","2DN",rl=minus(g,"ML-8","PF-6")),
        sub("MFH","DN",lr=minus(g,"ML-7","PF-6")), sub("MFH","UP",rl=minus(g,"ML-8","PF-6")),
        sub("CYZ","DN",lr=minus(g,"ML-7")), sub("CYZ","UP",rl=minus(g,"ML-8")),
        sub("CYZ","3RD",rl=["CHG-12","CHG-11","PF-1","PF-2","PF-3","PF-4","PF-5","PF-6","ML-7"])],
       notes=["Lines are listed top to bottom as drawn. A line named PF-n is the line serving platform n; NTES writes platforms as PF-XX(A/B/C/D).",
              "ML-8 is L-R only and ML-7 is R-L only. GZB PF-6 has no route to or from GUH and MFH."],
       shots=["01_layout","02_connections","03_connections","04_connections","05_connections","06_connections"])

    # ---------------- SBB
    s = [str(i) for i in range(1,9)]
    st("SBB", [("DSAP",["1","2"]),("DSBP",["1","2"]),("ANVT",["1","2"])], [("GZB",["1","2","3","4"])],
       s, [P("PF-1","2"),P("PF-2","5"),P("PF-3","6"),P("PF-5","8")],
       [sub("DSAP","1",minus(s,"2"),s), both("DSAP","2",s), sub("DSBP","1",lr=s), sub("DSBP","2",rl=s[:7]),
        sub("ANVT","1",lr=s), sub("ANVT","2",rl=s)],
       [sub("GZB","1",s,s), sub("GZB","2",minus(s,"1"),s), sub("GZB","3",s,s), sub("GZB","4",s,s)],
       notes=["Lines 1, 3, 4 and 7 have no platform drawn. No platform PF-4 was drawn.",
              "SBB_1 L-R to GZB_2 is unticked in the table. GZB's own table lets every SBB stub reach every GZB line except ML-7, so the two tables are not directly comparable (different line naming)."],
       shots=["01_layout","02_left_connections","03_left_connections","04_left_connections","05_right_connections","06_right_connections"])

    # ---------------- ANVT
    a = ["1","1A","2","3","3A","4","5","5A","6","7","8","9","10"]
    st("ANVT", [], [("SBB",["1","2"])], a,
       [P("PF-1","1"),P("PF-2","2"),P("PF-3","3"),P("PF-4","4"),P("PF-5","5"),P("PF-6","6"),P("PF-7","7"),P("PF-9","8"),P("PF-8","10")],
       [], [sub("SBB","1",lr=a), sub("SBB","2",rl=a)],
       notes=["Terminal style: no connections on the left. Lines 1A, 3A, 5A and 9 have no platform. Line 8 is PF-9 and line 10 is PF-8."],
       shots=["01_layout","02_connections"])

    # ---------------- DSBP
    st("DSBP", [("TKJ",["DGL","UGL"])], [("DSAP",["1"]),("SBB",["1","2"])], ["1","2"], [],
       [sub("TKJ","DGL",lr=["1"]), sub("TKJ","UGL",rl=["2"])],
       [sub("DSAP","1",["1"],["2"]), sub("SBB","1",lr=["1"]), sub("SBB","2",rl=["2"])],
       notes=["Line 1 is L-R only and line 2 is R-L only. No platforms drawn.",
              "Routes: TKJ DGL > DSBP 1 > DSAP 1 or SBB 1. SBB 2 or DSAP 1 > DSBP 2 > TKJ UGL.",
              "The memory notes record DSBP's right stub as DSAP_1 with line 1 outbound and line 2 inbound; confirm against DSBP/02_connections.png."],
       shots=["01_layout","02_connections"])

    # ---------------- DSAP
    st("DSAP", [("DSBC",["1"]),("DSA",["1","2"])], [("SBB",["1","2"]),("DSBP",["1"])], ["1","2","3"], [],
       [both("DSBC","1",["1","2"]), sub("DSA","1",["1","2"],["1"]), both("DSA","2",["1","2","3"])],
       [both("SBB","1",["1","2"]), both("SBB","2",["2","3"]), both("DSBP","1",["2","3"])],
       notes=["3 lines, all two-way, no platforms drawn."],
       shots=["01_layout","02_left_connections","03_right_connections"])

    # ---------------- TKJ
    t = ["7","6","4","3","2","1","5"]
    nz = lambda n: sub("NZM",n,minus(t,"3"),minus(t,"4"))
    st("TKJ", [("NDLS",["6THLINE","UPGAL","DNGAL","EASTLINE","WESTLINE","5THLINE"])],
       [("DSBP",["DGL","UGL"]),("NZM",["3RDLINE","EASTLINE","WESTLINE","EMULINE","DNGAL","UPGAL"])],
       t, [P("PF-7","7"),P("PF-6","6"),P("PF-5","4"),P("PF-4","3"),P("PF-3","2"),P("PF-2","1"),P("PF-1","5")],
       [both("NDLS","6THLINE",["7","6"]), sub("NDLS","UPGAL",lr=["4"]), sub("NDLS","DNGAL",rl=["3"]),
        both("NDLS","EASTLINE",["2"]), both("NDLS","WESTLINE",["1"]), both("NDLS","5THLINE",["5"])],
       [sub("DSBP","DGL",lr=minus(t,"3")), sub("DSBP","UGL",rl=minus(t,"4")),
        nz("3RDLINE"), nz("EASTLINE"), nz("WESTLINE"), nz("EMULINE"),
        sub("NZM","DNGAL",rl=["7"]), sub("NZM","UPGAL",lr=["3"],)],
       notes=["Line 4 is L-R only and line 3 is R-L only on both sides.",
              "UNCERTAIN: NZM_UPGAL is L-R only from line 3 in the table. That breaks the line-3 R-L-only rule. The user was asked to confirm; unanswered."],
       shots=["01_layout","02_left_connections","03_left_connections","04_right_connections","05_right_connections","06_right_connections"])

    # ---------------- NDLS
    n = ["16","15","14","13A","13","12","11","10","9","8","7A","7","6","5A","5","4","3","2","1A","1"]
    low = n[n.index("10"):]
    st("NDLS", [("DLI",["1ML","2ML"]),("SZM",["3ML","4ML"]),("DKZ",["3A","4A","3B","4B"]),("DEE",["5ML","6ML"])],
       [("TKJ",["6THLINE","UPGAL","DNGAL","EASTLINE","WESTLINE","5THLINE"])],
       n, [P("PF-"+x,x) for x in [str(i) for i in range(1,17)][::-1]],
       [sub("DLI","1ML",lr=n), sub("DLI","2ML",rl=n), sub("SZM","3ML",lr=n), sub("SZM","4ML",rl=n),
        sub("DKZ","3A",lr=n), sub("DKZ","4A",rl=n), both("DKZ","3B",n), both("DKZ","4B",low),
        both("DEE","5ML",n), both("DEE","6ML",low)],
       [both("TKJ","6THLINE",n), both("TKJ","EASTLINE",n), both("TKJ","WESTLINE",n),
        sub("TKJ","UPGAL",lr=n), sub("TKJ","DNGAL",rl=n), both("TKJ","5THLINE",n[n.index("8"):])],
       notes=["Platform PF-n is on line n. Lines 13A, 7A, 5A and 1A have no platform.",
              "DKZ_4B and DEE_6ML link only lines 10 and below. TKJ_5THLINE links only lines 8 and below."],
       shots=["01_layout","02_layout_lower"]+["%02d_left_connections"%i for i in range(3,11)]+["%02d_right_connections"%i for i in range(11,16)])

    # ---------------- DLI
    d = ["27","26","25","24","23","22","1","2","4A-3A","4-3","6-5","8-7","10-9","12A-11A","12-11","13","14","15","28","29","30"]
    nb1 = minus(d,"13","14")
    dsa = minus(d,"15","28","29","30")
    ndl = d[:d.index("12-11")+1]+["15"]
    st("DLI", [("DKZ",["DN","UP","SL","NL"]),("DEE",["NL","SL"])],
       [("SZM",["DN","UP"]),("DSA",["1","2"]),("NDLS",["1ML","2ML"])],
       d, [P("PF-16","27"),P("PF-15","1"),P("PF-14","2"),P("PF-12","4-3",half="left"),P("PF-13","4-3",half="right"),
           P("PF-11","6-5"),P("PF-10","8-7"),P("PF-9","10-9"),P("PF-5","12-11",half="left"),P("PF-6","12-11",half="right"),
           P("PF-8","13"),P("PF-7","14"),P("PF-4","15"),P("PF-3","28"),P("PF-2","29"),P("PF-1","30")],
       [sub("DKZ","DN",lr=nb1), sub("DKZ","SL",lr=nb1), sub("DKZ","UP",rl=nb1), sub("DKZ","NL",rl=nb1),
        both("DEE","NL",nb1), both("DEE","SL",nb1)],
       [sub("SZM","UP",lr=nb1), sub("SZM","DN",rl=nb1), both("DSA","1",dsa), both("DSA","2",dsa),
        sub("NDLS","1ML",lr=ndl), sub("NDLS","2ML",rl=ndl)],
       notes=["The drawing has 21 line rows (27,26,25,24,23,22,1,2,4A-3A,4-3,6-5,8-7,10-9,12A-11A,12-11,13,14,15,28,29,30). Earlier project notes said 20; the list here is the one from the drawing.",
              "Lines 26 to 22 and 4A-3A, 12A-11A show no platform in the notes. Lines 4-3 and 12-11 are split platforms: two platforms on one line (left half, right half).",
              "Lines 13 (PF-8) and 14 (PF-7) have no left-side link: bay lines, usable only from the right and only with DSA.",
              "Lines 28, 29, 30 reach SZM only. Line 15 reaches SZM and NDLS but not DSA.",
              "Register-only extras: NDLS 3ML-6ML appear in the registers on DLI's right side but not in the layout."],
       shots=["01_layout","02_layout_lower"]+["%02d_left_connections"%i for i in range(3,8)]+["%02d_right_connections"%i for i in range(8,13)])

    # ---------------- DKZ
    k = ["6","5","4","3","2","1"]
    st("DKZ", [("DBSI",["DNM-L","UPM-L"])],
       [("DLI",["DN","UP","SL","NL"]),("NDLS",["3A","4A","3B","4B"])], k,
       [P("PF-1",["4","3"],"Split platform drawn across lines 4 and 3. Which PF is on which line is not recorded."),
        P("PF-2",["4","3"],"See PF-1.")],
       [sub("DBSI","DNM-L",lr=["5","4"]), sub("DBSI","UPM-L",rl=["3","2","1"])],
       [sub("DLI","DN",lr=["5","4"]), sub("DLI","SL",lr=["5","4"]), sub("DLI","UP",rl=["3","2","1"]), sub("DLI","NL",rl=["3","2","1"]),
        sub("NDLS","3A",lr=["5","4"]), sub("NDLS","4A",rl=["3","2","1"]),
        sub("NDLS","3B",["5","4"],["3","2","1"]), sub("NDLS","4B",["5","4"],["3","2","1"])],
       notes=["Line 6 has no link on either side. Lines 5 and 4 are the L-R (down) lines, 3, 2 and 1 the R-L lines.",
              "UNCERTAIN: the left connection table was captured on one page; more rows may have been scrolled off."],
       shots=["01_layout","02_left_connections","03_right_connections","04_right_connections"])

    # ---------------- DBSI
    b = ["1","2","3","4","UPEMU","DNEMU","DNDAL","UPDAL"]
    st("DBSI", [("ANDI",["DNDAL","UPDAL"]),("SSB",["DNM-L","UPM-L"])],
       [("DKZ",["DNM-L","UPM-L"]),("DEE",["1"]),("PTNR",["UPEMU","DNEMU","DNDAL","UPDAL"])], b,
       [P("PF-1","1"),P("PF-2","4","Drawn beside line 4 (reading of drawing)."),P("PF-3","UPEMU","Drawn beside UPEMU (reading of drawing)."),P("PF-4","DNEMU","Drawn beside DNEMU (reading of drawing).")],
       [sub("ANDI","DNDAL",lr=["1","2","3","4","DNDAL"]), sub("SSB","DNM-L",lr=["1","2","3","4","DNDAL"]),
        sub("ANDI","UPDAL",rl=["3","4","UPDAL"]), sub("SSB","UPM-L",rl=["3","4","UPDAL"])],
       [sub("DKZ","DNM-L",lr=["1","2","3","4","UPEMU"]), sub("DKZ","UPM-L",rl=["3","4","DNEMU"]),
        both("DEE","1",["3","4"]), sub("PTNR","UPEMU",rl=["UPEMU"]), sub("PTNR","DNEMU",lr=["DNEMU"]),
        sub("PTNR","DNDAL",lr=["DNDAL"]), sub("PTNR","UPDAL",rl=["UPDAL"])],
       notes=["Lines 2, 3, DNDAL and UPDAL have no platform. EMU lines connect only on the right; DAL lines only link ANDI/SSB and PTNR."],
       shots=["01_layout","02_left_connections","03_left_connections","04_right_connections","05_right_connections","06_right_connections","07_right_connections"])

    # ---------------- DEE
    e = [str(i) for i in range(1,9)]
    e38 = e[2:]
    st("DEE", [("DLI",["NL","SL"]),("NDLS",["5ML","6ML"])], [("DBSI",["1"]),("PTNR",["UP","SOUTH"])], e,
       [P("PF-1","1"),P("PF-2",["4","5"],"One platform beside lines 4 and 5; PF-2 is the left half (reading of drawing).",half="left"),
        P("PF-3",["4","5"],"PF-3 is the right half of the same platform.",half="right"),
        P("PF-4",["7","8"],"One platform beside lines 7 and 8; PF-4 is the left half (reading of drawing).",half="left"),
        P("PF-5",["7","8"],"PF-5 is the right half of the same platform.",half="right")],
       [both("DLI","NL",e38), sub("DLI","SL",["2"]+e38,["1"]+e38),
        sub("NDLS","5ML",["1","2"]+e38,e38), sub("NDLS","6ML",["1","2"]+e38,["1"]+e38)],
       [both("DBSI","1",e38), both("PTNR","SOUTH",e38), sub("PTNR","UP",lr=e)],
       notes=["UNCERTAIN: the rows for DLI_SL line 1 and NDLS_6ML line 1 were hard to read. DLI_SL is taken as R-L only with line 1 and L-R only with line 2. NDLS_6ML is taken as both ways with line 1 and L-R only into line 2. Please confirm against DEE/02 and 03.",
              "Lines 1 and 2 are weakly connected: no way to or from DBSI or PTNR_SOUTH; they leave only via PTNR_UP.",
              "Lines 2, 3 and 6 have no platform."],
       shots=["01_layout","02_left_connections","03_left_connections","04_right_connections"])

    # ---------------- PTNR
    p = [str(i) for i in range(1,13)]
    st("PTNR", [("DEC",["UP","SOUTH","NORTH"]),("BRSQ",["UPDAL","DNDAL"])], [("DBSI",["UPEMU","DNEMU","DNDAL","UPDAL"]),("DEE",["UP","SOUTH"])], p,
       [P("PF-1","1"),P("PF-2",["4","5"],"One platform between lines 4 and 5 (reading of drawing). PF-2 left half.",half="left"),P("PF-3",["4","5"],"Right half.",half="right"),
        P("PF-4",["6","7"],"One platform between lines 6 and 7. PF-4 left half.",half="left"),P("PF-5",["6","7"],"Right half.",half="right"),
        P("PF-6",["8","9"],"One platform between lines 8 and 9. PF-6 left half.",half="left"),P("PF-7",["8","9"],"Right half.",half="right")],
       [sub("DEC","UP",rl=minus(p,"8"))]
       + [sub("DEC",x,lr=minus(p,"7"),rl=minus(p,"8")) for x in ("SOUTH","NORTH")]
       + [sub("BRSQ","UPDAL",lr=minus(p,"7")), sub("BRSQ","DNDAL",rl=minus(p,"8"))],
       [sub("DBSI",x,lr=["5","6","8","9","10","11","12"]) for x in ("UPEMU","UPDAL")]
       + [sub("DBSI",x,rl=["5","6","7","9","10","11","12"]) for x in ("DNEMU","DNDAL")]
       + [sub("DEE","UP",rl=minus(p,"8")), sub("DEE","SOUTH",["3","4","5","6","8","9","10","11","12"],["3","4","5","6","9","10","11","12"])],
       notes=["Line 7 is R-L only and line 8 is L-R only in practice. DBSI links reach only lines 5-12 (not 1 to 4). Lines 1 and 2 reach only DEC and BRSQ on the left and DEE_UP on the right.",
              "Lines 2, 3, 10, 11 and 12 have no platform."],
       shots=["01_layout","02_left_connections","03_left_connections","04_right_connections","05_right_connections","06_right_connections"])

    # ---------------- BRSQ
    st("BRSQ", [("DSJ",["1","2"])], [("PTNR",["UPDAL","DNDAL"])], ["1","2","3","4"], [P("PF-1","1"),P("PF-2","4")],
       [sub("DSJ","1",lr=["1","2","4"]), sub("DSJ","2",rl=["3","4"])],
       [sub("PTNR","UPDAL",lr=["1","2","4"]), sub("PTNR","DNDAL",rl=["3","4"])],
       notes=["Up trains (towards PTNR) use lines 1, 2, 4. Down trains use 3, 4. Line 4 is shared. Lines 2 and 3 have no platform."],
       shots=["01_layout","02_left_connections","03_right_connections"])

    # ---------------- DSJ
    j = [str(i) for i in range(1,9)]
    st("DSJ", [("LPNR",["1","2"])], [("BRSQ",["1","2"])], j,
       [P("PF-1","1"),P("PF-2",["4","5"],"One platform beside lines 4 and 5; PF-2 left half.",half="left"),P("PF-3",["4","5"],"Right half.",half="right")],
       [sub("LPNR","1",lr=["1","2","4","5","6"]), sub("LPNR","2",rl=["1","3","4","5","6"])],
       [sub("BRSQ","1",lr=["1","2","4","5","6"]), sub("BRSQ","2",rl=["1","3","4","5","6"])],
       notes=["Line 2 is L-R only, line 3 is R-L only. Lines 7 and 8 have no link on either side (siding lines). Lines 2, 3, 6, 7, 8 have no platform."],
       shots=["01_layout","02_left_connections","03_right_connections"])

    # ---------------- LPNR
    st("LPNR", [("OKA",["UPDAL","DNDAL"]),("NZM",["UPDAL","DNDAL"])], [("DSJ",["1","2"])], ["1","2","3","4"],
       [P("PF-1","1"),P("PF-2",["2","3"],"One platform between lines 2 and 3 (reading of drawing). PF-2 left half.",half="left"),
        P("PF-3",["2","3"],"Right half.",half="right"),P("PF-4","4","Beside line 4 (reading of drawing).")],
       [sub("OKA","UPDAL",lr=["1"]), sub("OKA","DNDAL",rl=["2"]), sub("NZM","UPDAL",lr=["3"]), sub("NZM","DNDAL",rl=["4"])],
       [sub("DSJ","1",lr=["1","3"]), sub("DSJ","2",rl=["2","4"])],
       notes=["Every line is one-way: lines 1 and 3 go L-R, lines 2 and 4 go R-L. OKA takes lines 1 and 2, NZM takes lines 3 and 4."],
       shots=["01_layout","02_left_connections","03_right_connections"])

    # ---------------- NZM
    z = ["11","10","9","8","7","6","5","4","3","2A","2","1","1A"]
    c3 = ["9","8","7","6","3","2A"]
    tk = lambda n: sub("TKJ",n,c3+["5"],c3+["4"])
    st("NZM", [("TKJ",["3RDLINE","EASTLINE","WESTLINE","EMULINE","DNGAL","UPGAL"])],
       [("OKA",["UPML","DNML","UPGAL","DNGAL"]),("LPNR",["UPDAL","DNDAL"])], z,
       [P("PF-8","10"),P("PF-7",["9","8"],"One platform beside lines 9 and 8 (reading of drawing). PF-7 and PF-6 are its two halves.",half="left"),P("PF-6",["9","8"],"See PF-7.",half="right"),
        P("PF-5",["7","6"],"PF-5 and PF-4 are two halves of one platform beside lines 7 and 6.",half="left"),P("PF-4",["7","6"],"See PF-5.",half="right"),
        P("PF-3",["3","2A"],"PF-3 and PF-2 are two halves of one platform beside lines 3 and 2A.",half="left"),P("PF-2",["3","2A"],"See PF-3.",half="right"),
        P("PF-1","1A","Beside line 1A (reading of drawing).")],
       [tk("3RDLINE"), tk("EASTLINE"), tk("WESTLINE"),
        sub("TKJ","EMULINE",["2A","1A","2"],["2A","1A","1"]), sub("TKJ","DNGAL",rl=["2A","1","1A"]), sub("TKJ","UPGAL",lr=["2A","2","1A"])],
       [sub("OKA","UPML",lr=["10","9","8","7","6","5","3","2A"]), sub("OKA","DNML",rl=["10","9","8","7","6","4","3","2A"]),
        sub("OKA","UPGAL",lr=["2A","2","1A"]), sub("OKA","DNGAL",rl=["2A","1","1A"]),
        sub("LPNR","UPDAL",lr=["7","6","5","3","2A","2","1A"]), sub("LPNR","DNDAL",rl=["7","6","4","3","2A","1","1A"])],
       notes=["Line 11 has no link at all. Line 5 is L-R only and line 4 is R-L only. Lines 1A and 2A are the busiest links.",
              "SOURCE: the NZM screenshots are not in the project folder. This station was written from the project notes only, so it was not re-checked against the images.",
              "Platform positions are a reading of the drawing. Lines 11, 5, 4, 2 and 1 have no platform."],
       shots=None)

    # ---------------- OKA (added 2026-12-08 from the user's chat screenshots, not stored in the repo)
    st("OKA", [("NZM",["UPML","DNML","UPGAL","DNGAL"]),("LPNR",["UPDAL","DNDAL"])], [("TKD",["UPML","DNML","UPGAL","DNGAL"])],
       ["7","6","5","4","3","2","1"],
       [P("PF-4",["6","5"],"One platform between lines 6 and 5 (reading of drawing). PF-4 and PF-3 are its two halves.",half="left"),P("PF-3",["6","5"],"See PF-4.",half="right"),
        P("PF-2",["4","3"],"One platform between lines 4 and 3 (reading). PF-2 and PF-1 are its two halves.",half="left"),P("PF-1",["4","3"],"See PF-2.",half="right"),
        P("PF-1A","1","Beside line 1 (reading of drawing).")],
       [sub("NZM","UPML",lr=["7","6","5"]), sub("NZM","DNML",rl=["7","6","4"]),
        sub("NZM","UPGAL",lr=["6","5","3","2"]), sub("NZM","DNGAL",rl=["6","4","3","1"]),
        sub("LPNR","UPDAL",rl=["6","4","3","1"]), sub("LPNR","DNDAL",lr=["6","5","3","2"])],
       [sub("TKD","UPML",lr=["7","6","5"]), sub("TKD","DNML",rl=["7","6","4"]),
        sub("TKD","UPGAL",lr=["3","2"]), sub("TKD","DNGAL",rl=["3","1"])],
       notes=["Line 7 is ML only. Lines 2 and 1 are GAL/DAL only. Lines 7 and 2 have no platform.",
              "UNCERTAIN: LPNR_UPDAL is R-L (from lines 6, 4, 3, 1) here, but LPNR's own table has OKA_UPDAL as L-R. The naming may be from opposite ends; please confirm.",
              "SOURCE: built from the table readings the user attached in chat. Screenshots are not in the repo yet."],
       shots=None)

    # ---------------- SZM
    st("SZM", [("ANDI",["1","2"])], [("DLI",["DN","UP"]),("NDLS",["3ML","4ML"])], ["4","3","2","1"],
       [P("PF-2","2"),P("PF-1","1")],
       [sub("ANDI","1",lr=["4","3","2"]), sub("ANDI","2",rl=["4","3","1"])],
       [sub("DLI","DN",lr=["4","3","2"]), sub("DLI","UP",rl=["4","3","1"]),
        sub("NDLS","3ML",lr=["4","3","2"]), sub("NDLS","4ML",rl=["4","3","1"])],
       notes=["Lines 4 and 3 are two-way, line 2 is L-R only, line 1 is R-L only. Lines 4 and 3 have no platform.",
              "SOURCE: built from the table readings the user attached in chat. Screenshots are not in the repo yet."],
       shots=None)

    # ---------------- DEC
    d12 = [str(i) for i in range(1,13)]
    sn = lambda n: sub("PTNR",n,minus(d12,"7"),["3","4","5","7","8","9","10","11","12"])
    st("DEC", [("PTNR",["UP","SOUTH","NORTH"])], [("PM",["UP","DN"])], d12,
       [P("PF-1","1"),P("PF-2",["3","4"],"One platform between lines 3 and 4 (reading of drawing). PF-2 and PF-3 are its two halves.",half="left"),P("PF-3",["3","4"],"See PF-2.",half="right"),
        P("PF-4",["7","8"],"One platform between lines 7 and 8 (reading). PF-4 and PF-5 are its two halves.",half="left"),P("PF-5",["7","8"],"See PF-4.",half="right")],
       [sub("PTNR","UP",lr=["1","2"]), sn("SOUTH"), sn("NORTH")],
       [sub("PM","UP",lr=["1","2","3","4","5","6"]), sub("PM","DN",rl=["3","4","5","7"])],
       notes=["Lines 1, 2 and 6 are L-R only, line 7 is R-L only. Lines 8 to 12 link only PTNR SOUTH and NORTH (no PM link).",
              "UNCERTAIN: this table differs from PTNR's own left table, which has DEC_UP R-L from every line except 8, line 7 R-L only and line 8 L-R only. Not resolved; PTNR was left unchanged. Please confirm which is right.",
              "SOURCE: built from the table readings the user attached in chat. Screenshots are not in the repo yet."],
       shots=None)

    # ---------------- DSA
    da = ["DNGD","1","2","3","4","UPGD"]
    st("DSA", [("DLI",["1","2"])], [("DSBC",["1"]),("DSAP",["1","2"])], da,
       [P("PF-1","1"),P("PF-2",["2","3"],"One platform between lines 2 and 3 (reading of drawing). PF-2 and PF-3 are its two halves.",half="left"),P("PF-3",["2","3"],"See PF-2.",half="right"),P("PF-4","4","Beside line 4 (reading of drawing).")],
       [both("DLI","1",da), both("DLI","2",da)],
       [both("DSBC","1",da), both("DSAP","1",da), both("DSAP","2",minus(da,"DNGD"))],
       notes=["Fully two-way station. The only gap is DSAP_2 to DNGD. DNGD and UPGD have no platform.",
              "SOURCE: built from the table readings the user attached in chat. Screenshots are not in the repo yet."],
       shots=None)
    return S

def norm(x): return re.sub(r'[^A-Z0-9]', '', x.upper())

def finish(S):
    out = {}
    for code, s in S.items():
        lines = [dict(id=l, platforms=[p["id"] for p in s["platforms"] if l in p["lines"]]) for l in s["lines"]]
        def mk(side, tabs):
            res = []
            for nb, nl, lr, rl in tabs:
                inn, outt = (lr, rl) if side == "left" else (rl, lr)
                dirs = "both" if lr and rl else ("L-R only" if lr else "R-L only")
                m = {}
                for l in s["lines"]:
                    a, b = l in lr, l in rl
                    m[l] = "both" if a and b else "L-R" if a else "R-L" if b else None
                res.append(dict(stub=f"{nb}_{nl}", station=nb, line=nl, direction=dirs,
                                lr=lr, rl=rl, into_station=inn, out_of_station=outt, matrix=m))
            return res
        shots = None
        if s["shots"]:
            shots = [f"img/{code}/{x}.png" for x in s["shots"]]
        out[code] = dict(code=code,
            drawn_left_to_right="L-R = travel from the left neighbours towards the right neighbours; R-L is the reverse.",
            neighbours=dict(left=[dict(station=a, lines=b) for a, b in s["left"]],
                            right=[dict(station=a, lines=b) for a, b in s["right"]]),
            lines=lines, platforms=s["platforms"],
            connections=dict(left=mk("left", s["L"]), right=mk("right", s["R"])),
            notes=s["notes"], screenshots=shots)
    return out

def crosscheck(out):
    msgs = []
    for a, A in out.items():
        for sideA in ("left", "right"):
            nbs = {x["station"] for x in A["neighbours"][sideA]}
            for b in nbs:
                if b not in out:
                    continue
                B = out[b]
                facing = [sd for sd in ("left", "right") if any(x["station"] == a for x in B["neighbours"][sd])]
                if not facing:
                    msgs.append(f"{a} lists {b} on its {sideA} but {b} does not list {a} on either side")
                    continue
                sdB = facing[0]
                # section stubs by normalised neighbour-line name
                sa = {norm(c["line"]): c for c in A["connections"][sideA] if c["station"] == b}
                sb = {norm(c["line"]): c for c in B["connections"][sdB] if c["station"] == a}
                if a > b: continue
                for key in sorted(set(sa) | set(sb)):
                    ca, cb = sa.get(key), sb.get(key)
                    if not ca or not cb:
                        msgs.append(f"{a}/{b}: stub '{key}' only in {a if ca else b}'s table, not in the other")
                        continue
                    # travel A->B and B->A
                    ab_a = bool(ca["out_of_station"]); ba_a = bool(ca["into_station"])
                    ab_b = bool(cb["into_station"]); ba_b = bool(cb["out_of_station"])
                    if ab_a != ab_b or ba_a != ba_b:
                        msgs.append(f"{a}/{b} stub {key}: {a} says {a}>{b}={ab_a}, {b}>{a}={ba_a}; {b} says {a}>{b}={ab_b}, {b}>{a}={ba_b}")
    return msgs

if __name__ == "__main__":
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "layouts")
    os.makedirs(root, exist_ok=True)
    out = finish(build())
    for code, d in out.items():
        with open(os.path.join(root, code + ".json"), "w") as f: json.dump(d, f, indent=1)
    with open(os.path.join(root, "all.json"), "w") as f: json.dump(out, f, separators=(",", ":"))
    idx = dict(about="Station layouts for the DLI area. Load all.json for everything, or <CODE>.json per station. See tools/build_layouts.py for the conventions.",
               stations=[dict(code=c, file=c + ".json", lines=len(d["lines"]), platforms=len(d["platforms"]),
                              left=[x["station"] for x in d["neighbours"]["left"]], right=[x["station"] for x in d["neighbours"]["right"]],
                              uncertain=any("UNCERTAIN" in n or "SOURCE" in n for n in d["notes"]),
                              screenshots=d["screenshots"]) for c, d in out.items()])
    with open(os.path.join(root, "index.json"), "w") as f: json.dump(idx, f, indent=1)
    for m in crosscheck(out): print("XCHECK", m)
    print("wrote", len(out), "stations")
