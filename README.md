# DLI area movement board

A dashboard to track coaching and goods train movements in the DLI (Delhi) area, find lapses, and suggest better use of lines and platforms.

**Status:** first version. It opens on the real DLI and NDLS registers for 04.12.2026 (`data/movements_2026-12-04.csv`). `data/sample_movements.csv` is made-up demo data.

## Screens
The board works one station at a time. Open a station from the home screen or the bar at the top.
- **Live layout:** the station's own lines and platforms in the middle, its entry and exit lines on each side, and every train as a numbered marker moving in, standing on its line, and moving out. Click an entry or exit line, or a station line, to see which lines it connects to (from your connection tables).
- **Line timeline:** each line through the day, with train numbers on the blocks and clashes outlined in red.
- **Line analysis:** per line, trains, minutes occupied each hour, peak hour, longest idle gap and clashes.
- **Entry and exit:** trains in and out on each entry and exit line, by hour.
- **Lapses and suggestions:** route faults, clashes, long holds, slow runs and suggestions for that station.
- **Full journey:** enter a train number and a station to follow it to. It shows each station the train passes, the entry line, the line or platform used, and the exit line, then runs along the clock. Recorded legs come from the registers, estimated legs from the neighbouring register, and legs beyond the data are projected from the connection tables (the lines the train can use, with times added from standard running times).
- **Your data:** paste a CSV or load the 04 Dec registers.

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

## Station layouts
`data/layouts/` holds the layout of all 20 stations (GZB, SBB, ANVT, DSBP, DSAP, TKJ, NDLS, DLI, DKZ, DBSI, DEE, PTNR, BRSQ, DSJ, LPNR, NZM, OKA, SZM, DEC, DSA): lines, platforms and which line each sits on, neighbours on each side, and the full connection matrix.
- `index.json` lists the stations. `all.json` has everything in one file. `<CODE>.json` is one station.
- `img/<CODE>/` has the layout and connection-table screenshots (NZM, OKA, SZM, DEC and DSA have none yet).
- Per stub (for example `SBB_1`): `lr` and `rl` list the station lines usable for L-R and R-L travel. `into_station` and `out_of_station` give the same thing by side, and `matrix` gives it per line.
- A `notes` list on each station carries uncertain readings (marked UNCERTAIN or SOURCE).
- `tools/build_layouts.py` is the source the JSON is built from. Edit it and run `python3 tools/build_layouts.py`; it also cross-checks neighbouring stations.
- The dashboard shows the data on the `#layouts` page (a link on the home screen).

## Network map
The `#map` page ("Network map" in the top bar) is a bird's-eye schematic of all stations, drawn from `data/layouts/all.json`. Node positions are fixed in `MAPPOS` in `index.html` (edit there to move a node). Links come from each station's neighbours; thickness and brightness show how many lines connect. Click a node to open the station. Dimmed dashed nodes are neighbours with no layout yet (GUH, MFH, CYZ, DSBC, ANDI, SSB, TKD, PM). Movement overlays are not built yet.

## Hosting
Plain static site (`index.html`), ready for GitHub Pages: Settings > Pages > Deploy from branch `main`, folder `/`.

## Real data (04.12.2026)
`tools/convert_register.py` turns the register file (`DLI_NDLS_combined_04Dec2026.html`) into the CSV:
`python3 tools/convert_register.py INPUT.html data/movements_2026-12-04.csv`

- NDLS lines are the register's platform numbers (they match the layout). DLI platforms are mapped to DLI line names (e.g. PF-5 and PF-6 are both line 12-11).
- Stops at TKJ, DSA, SZM, DKZ and DEE are estimated from the register's exit line (marked `estimated`), so they are left out of line counts.
- NDLS data runs only to about 16:00. 148 entries are marked verify in the source.
- Not mapped: DLI platform 2A (7 entries), NDLS "15/14" and "-".

## Train names
`data/train_names.csv` (number,name) gives names for the train numbers shown on the board (tooltips, lists, timeline, train popup). It was matched from the public datameet railways list, which is older than the 2026 timetable, so some names are out of date and many local or special numbers are missing. Add or correct rows in the file and the board picks them up.

## Line-wise movement simulator
`simulator.html` plays any register day on a schematic of any station (SBB, SZM, NZM, BRSQ, DLI, DKZ, NDLS, DEC, TKJ, DBSI, DSJ, ANVT, PTNR). It reads `data/<stn>_register_*.csv` and `data/layouts/<STN>.json`, so a new register CSV in the same columns shows up after adding it to the `STN` list at the top of the script. Open `simulator.html#SBB/2026-12-21` for a direct link.
