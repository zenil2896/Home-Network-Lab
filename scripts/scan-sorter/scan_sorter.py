#!/usr/bin/env python3
"""Scan sorter: files scanned documents into folders based on their filename.

The printer saves scans into an inbox folder on the NAS. This script checks
that folder, matches each filename against keyword rules, and moves the file
into the matching folder. Files that match nothing go to "Unsorted".

Standard library only, so it runs anywhere Python 3.8+ does
(NAS Docker container, cron job, or a laptop).

Usage:
    python3 scan_sorter.py --inbox /volume1/Scans/Inbox --dest /volume1/Documents
    python3 scan_sorter.py --watch          # keep running, check every 30s
    python3 scan_sorter.py --dry-run        # show what would happen, move nothing

Settings can also come from environment variables:
    SCAN_INBOX, SCAN_DEST, SCAN_RULES, SCAN_INTERVAL
"""

import argparse
import json
import logging
import os
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

SCAN_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".tif", ".tiff"}
UNSORTED = "Unsorted"
SETTLE_SECONDS = 10  # skip files modified more recently than this (still being written)

log = logging.getLogger("scan-sorter")


def load_rules(path):
    """Load {"Folder/Subfolder": ["keyword", ...]} from a JSON file."""
    with open(path, encoding="utf-8") as f:
        rules = json.load(f)
    if not isinstance(rules, dict) or not rules:
        raise ValueError(f"{path} must be a JSON object of folder -> keywords")
    return {folder: [clean(k) for k in keywords] for folder, keywords in rules.items()}


def clean(text):
    """Lowercase and turn _ - . into spaces, so 'W-2' and 'w_2' both become 'w 2'."""
    return re.sub(r"[_\-.\s]+", " ", text).strip().lower()


def normalize(name):
    """'Electric_Bill-2026.pdf' -> 'electric bill 2026' so keywords match loosely."""
    return clean(Path(name).stem)


def pick_folder(filename, rules):
    """Return the first folder whose keyword appears in the filename, else Unsorted."""
    text = normalize(filename)
    for folder, keywords in rules.items():
        for keyword in keywords:
            if re.search(rf"\b{re.escape(keyword)}\b", text):
                return folder
    return UNSORTED


def year_of(path):
    """Use a year in the filename if there is one, otherwise the file's date."""
    match = re.search(r"\b(19|20)\d{2}\b", path.name)
    if match:
        return match.group(0)
    return str(datetime.fromtimestamp(path.stat().st_mtime).year)


def unique_target(target):
    """Never overwrite: invoice.pdf -> invoice (1).pdf -> invoice (2).pdf ..."""
    if not target.exists():
        return target
    n = 1
    while True:
        candidate = target.with_name(f"{target.stem} ({n}){target.suffix}")
        if not candidate.exists():
            return candidate
        n += 1


def is_ready(path):
    """A scan is ready once the printer has stopped writing to it."""
    return time.time() - path.stat().st_mtime >= SETTLE_SECONDS


def sort_once(inbox, dest, rules, dry_run=False, by_year=True):
    moved = 0
    for path in sorted(inbox.iterdir()):
        if not path.is_file() or path.name.startswith("."):
            continue
        if path.suffix.lower() not in SCAN_EXTENSIONS:
            continue
        if not is_ready(path):
            log.debug("Skipping %s (still being written)", path.name)
            continue

        folder = pick_folder(path.name, rules)
        target_dir = dest / folder
        if by_year and folder != UNSORTED:
            target_dir = target_dir / year_of(path)
        target = unique_target(target_dir / path.name)

        if dry_run:
            log.info("[dry run] %s -> %s", path.name, target.relative_to(dest))
            continue

        target_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(target))
        log.info("Moved %s -> %s", path.name, target.relative_to(dest))
        moved += 1
    return moved


def main():
    here = Path(__file__).resolve().parent
    p = argparse.ArgumentParser(description="File scanned documents by filename.")
    p.add_argument("--inbox", default=os.environ.get("SCAN_INBOX"), help="Folder the printer saves scans to")
    p.add_argument("--dest", default=os.environ.get("SCAN_DEST"), help="Root folder to file documents into")
    p.add_argument("--rules", default=os.environ.get("SCAN_RULES", here / "rules.json"), help="Keyword rules JSON")
    p.add_argument("--watch", action="store_true", help="Keep running and check the inbox on a timer")
    p.add_argument("--interval", type=int, default=int(os.environ.get("SCAN_INTERVAL", 30)), help="Seconds between checks")
    p.add_argument("--no-year", action="store_true", help="Don't add a year subfolder")
    p.add_argument("--dry-run", action="store_true", help="Show what would move without moving anything")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    if not args.inbox or not args.dest:
        p.error("set --inbox and --dest (or SCAN_INBOX and SCAN_DEST)")
    inbox, dest = Path(args.inbox), Path(args.dest)
    if not inbox.is_dir():
        p.error(f"inbox folder not found: {inbox}")
    rules = load_rules(args.rules)
    log.info("Watching %s with %d rule folders", inbox, len(rules))

    while True:
        try:
            sort_once(inbox, dest, rules, dry_run=args.dry_run, by_year=not args.no_year)
        except OSError as e:  # e.g. NAS share briefly unavailable; try again next round
            log.error("Error while sorting: %s", e)
            if not args.watch:
                return 1
        if not args.watch:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    sys.exit(main())
