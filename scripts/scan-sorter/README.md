# Scan sorter

The network printer (IoT VLAN) saves scans over SMB into an inbox folder on the UGREEN NAS (Trusted VLAN). This script checks that inbox, reads each filename, and moves the file into the right folder. The only firewall hole it needs is firewall rule 2 (printer → NAS, TCP 445).

```
Inbox/Electric_Bill-2025.pdf  →  Documents/Finance/Bills/2025/Electric_Bill-2025.pdf
Inbox/W-2 2026.pdf            →  Documents/Finance/Taxes/2026/W-2 2026.pdf
Inbox/scan0042.pdf            →  Documents/Unsorted/scan0042.pdf
```

## How it works
- **Keyword rules** live in `rules.json`, a list of folders and the words that send a file there. The first match wins, so put more specific folders first.
- **Matching is whole-word and ignores case.** `_`, `-` and `.` count as spaces, so `Electric_Bill` matches `bill`, but `billing` doesn't.
- **Year subfolders:** it uses a year in the filename if one is there, otherwise the file's date. Turn this off with `--no-year`.
- **It never overwrites a file.** A duplicate becomes `name (1).pdf`.
- **It skips half-written scans.** A file has to sit untouched for 10 seconds before it gets moved.
- **No match** goes to `Unsorted/`, so nothing gets lost.
- It uses only Python's standard library, so there's nothing to install.

## Setup
```bash
cp rules.example.json rules.json      # then edit rules.json to match your folders
python3 scan_sorter.py --inbox /volume1/Scans/Inbox --dest /volume1/Documents --dry-run
```
Run with `--dry-run` first. It prints where each file would go and moves nothing.

## Running it on the NAS
**Option A: Docker** (UGOS Pro Docker app). Mount the share and run it in watch mode:
```bash
docker run -d --name scan-sorter --restart unless-stopped \
  -v /volume1/Scans/Inbox:/inbox -v /volume1/Documents:/docs \
  -v /volume1/docker/scan-sorter:/app \
  python:3.12-slim python3 /app/scan_sorter.py --inbox /inbox --dest /docs --rules /app/rules.json --watch
```

**Option B: scheduled task.** Run it every few minutes without `--watch`. Each run sorts whatever is in the inbox, then exits.

## Options
| Flag | Env var | Default | What it does |
|---|---|---|---|
| `--inbox` | `SCAN_INBOX` | required | Folder the printer saves to |
| `--dest` | `SCAN_DEST` | required | Root folder to file into |
| `--rules` | `SCAN_RULES` | `rules.json` next to the script | Keyword rules |
| `--watch` | | off | Keep running |
| `--interval` | `SCAN_INTERVAL` | 30 | Seconds between checks in watch mode |
| `--no-year` | | off | Don't add year subfolders |
| `--dry-run` | | off | Show moves without doing them |
| `-v` | | off | Debug logging |

## Ideas for v2
- OCR the PDF text (ocrmypdf) so files named `scan0042.pdf` can be sorted too
- Send a notification for anything that lands in `Unsorted/`
- Log every move to a CSV so there's an audit trail
