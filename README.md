# DLI area movement board

A dashboard to track coaching and goods train movements in the DLI (Delhi) area, find lapses, and suggest better use of lines and platforms.

**Status:** first mockup. All trains and times are sample data.

## Screens
- Section map: trains moving on the section lines they used.
- Station view: each station's lines and platforms, with occupancy.
- Line timeline: each line through the day, with clashes outlined in red.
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
