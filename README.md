# DLI area movement board

A dashboard to track coaching and goods train movements in the DLI (Delhi) area, find lapses, and suggest better use of lines and platforms.

**Status:** first version. It opens on the real DLI and NDLS registers for 04.12.2026 (`data/movements_2026-12-04.csv`). `data/sample_movements.csv` is made-up demo data.

## Screens
- Section map: trains moving on the section lines they used.
- Station view: each station's lines and platforms, with occupancy.
- Line timeline: each line through the day, with clashes outlined in red.
- Line analysis: per line and platform, trains, minutes occupied each hour, peak hour, longest idle gap and clashes, plus trains per hour on each section line.
- Received and despatched: counts and running times per station pair.
- Lapses and suggestions: route checks against the station connection tables, clashes, holds, slow runs, missing reports.
- Your data: paste a CSV to redraw every screen.

## Data format
`data/sample_movements.csv`, one row per train per station:

| column | example | meaning |
|---|---|---|
| train | C101 | train number |
| type | Coaching / Goods | |
| station | GZB | station code |
| line | PF-3 | line as in the station layout |
| arrive | 06:20 | HH:MM, empty at the starting station |
| depart | 06:30 | HH:MM, empty at the last station |
| came_by | 2 | section line used to arrive (e.g. DGL, 5TH, 1UP) |

## Hosting
Plain static site (`index.html`), ready for GitHub Pages: Settings > Pages > Deploy from branch `main`, folder `/`.

## Real data (04.12.2026)
`tools/convert_register.py` turns the register file (`DLI_NDLS_combined_04Dec2026.html`) into the CSV:
`python3 tools/convert_register.py INPUT.html data/movements_2026-12-04.csv`

- NDLS lines are the register's platform numbers (they match the layout). DLI platforms are mapped to DLI line names (e.g. PF-5 and PF-6 are both line 12-11).
- Stops at TKJ, DSA, SZM, DKZ and DEE are estimated from the register's exit line (marked `estimated`), so they are left out of line counts.
- NDLS data runs only to about 16:00. 148 entries are marked verify in the source.
- Not mapped: DLI platform 2A (7 entries), NDLS "15/14" and "-".
