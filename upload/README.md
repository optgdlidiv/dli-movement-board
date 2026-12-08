# Station TSR upload system

Parts: `upload/index.html` (the page staff use), `upload/config.js` (holds the web app URL), `apps-script/Code.gs` (receiver).

## How it works
1. Staff choose station, shift (00-08, 08-16, 16-00), date, enter PIN (= station code, e.g. NDLS) and pick PDF/photos. Photos are shrunk in the browser (max 2200 px JPEG).
2. The page POSTs each file to the Apps Script web app. The script checks the PIN, saves the file to your private Drive folder `DLI TSR Uploads/<date>/<shift>/<station>/<time>_<original name>` and adds a row to the sheet `DLI TSR Upload Log` (received_at, station, date, shift, file_name, file_link, file_id, status=new).
3. The script never reads the file contents.

## Deploy (one time, by the Drive owner)
1. Go to script.google.com, New project. Delete the sample code, paste all of `apps-script/Code.gs`, save.
2. Select function `setup` in the toolbar, click Run, and approve the permissions (Drive and Sheets). This creates the private folder and the log sheet in your Drive.
3. Deploy > New deployment > type Web app. Execute as: **Me**. Who has access: **Anyone**. Deploy, and copy the Web app URL (ends in `/exec`).
4. Put that URL in `upload/config.js` between the quotes and commit (or send it to Claude to commit).
5. After any later change to Code.gs: Deploy > Manage deployments > edit > New version.

The Drive folder is private to your account. The web app only accepts uploads; it cannot list or download anything.

## Parsing step (not built yet)
Ask Claude to process the log: it takes rows with status `new`, opens each file via the Drive connector, reads the register (photos/PDF), extracts rows with confidence flags, checks line names against `data/layouts/<STATION>.json`, saves the result in `data/` and sets status to `done`.

## Limits and notes
PIN = station code is weak protection; anyone who knows a code can upload for that station. Move to per-station secrets later if needed. Allowed types: PDF, JPG, PNG, WebP, HEIC (HEIC is not shrunk). Max 12 MB per file at the server, 8 MB from the page.
