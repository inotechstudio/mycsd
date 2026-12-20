#!/usr/bin/env python3
"""Hantar senarai event dari events.db ke website MyCSD Hunting (Lovable).

Guna pustaka standard sahaja. Jalan sekali, atau berulang dengan --loop.

Tetapan (env var, atau dalam creds.py yang sudah di-gitignore):
    SYNC_URL    contoh: https://<domain-anda>/api/ingest
    SYNC_TOKEN  nilai yang sama dengan rahsia INGEST_TOKEN di Lovable

Contoh:
    python3 sync_to_cloud.py --dry-run        # papar ringkasan, tidak hantar apa-apa
    python3 sync_to_cloud.py                  # hantar sekali
    python3 sync_to_cloud.py --loop 300       # hantar setiap 5 minit
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date

from titles import dedupe_key
from webapp import load_events

FORMATS = {"online", "fizikal", "hybrid"}
MAX_EVENTS = 5000  # had di server
TIMEOUT = 60


def setting(name):
    value = os.environ.get(name)
    if value:
        return value.strip()
    try:
        import creds
    except ImportError:
        return ""
    return str(getattr(creds, name, "") or "").strip()


def valid_date(text):
    if not isinstance(text, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return False
    try:
        year = date.fromisoformat(text).year
    except ValueError:
        return False
    return 2000 <= year <= 2100


def clean(text, limit):
    text = " ".join(str(text).split()) if text else ""
    return text[:limit] or None


def to_payload(row):
    """Tukar satu event kepada bentuk yang diterima server, atau None kalau tidak sah."""
    title = clean(row.get("title"), 300)
    start = row.get("date_start")
    if not title or not valid_date(start):
        return None
    end = row.get("date_end")
    link = clean(row.get("link"), 2000)
    if link and not re.match(r"https?://", link, re.I):
        link = None
    fmt = row.get("event_format")
    key = "|".join(dedupe_key(title, start))
    return {
        "dedupe_key": key[:300],
        "title": title,
        "date_start": start,
        "date_end": end if valid_date(end) else None,
        "price": clean(row.get("price"), 40),
        "event_format": fmt if fmt in FORMATS else None,
        "event_time": clean(row.get("time"), 80),
        "link": link,
    }


def build_snapshot():
    events, skipped, seen = [], 0, set()
    for row in load_events():
        item = to_payload(row)
        if item is None:
            skipped += 1
            continue
        if item["dedupe_key"] in seen:
            continue
        seen.add(item["dedupe_key"])
        events.append(item)
    # Hantar yang paling baharu dahulu jika melebihi had.
    events.sort(key=lambda e: e["date_start"], reverse=True)
    return events[:MAX_EVENTS], skipped


def send(url, token, events):
    body = json.dumps({"full": True, "events": events}).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + token,
            "User-Agent": "mycsd-sync/1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace")


def run_once(url, token, dry_run):
    events, skipped = build_snapshot()
    print("%s  %d event sedia dihantar, %d dilangkau (tidak sah)" % (time.strftime("%F %T"), len(events), skipped))
    if dry_run:
        for item in events[:5]:
            print("   ", item["date_start"], item["title"][:60])
        print("--dry-run: tiada apa dihantar.")
        return True
    if not events:
        print("Tiada event untuk dihantar; dilangkau supaya laman tidak dikosongkan.")
        return False
    status, text = send(url, token, events)
    print("Jawapan server:", status, text[:300])
    return status == 200


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="papar ringkasan sahaja, jangan hantar")
    parser.add_argument("--loop", type=int, metavar="SAAT", help="ulang setiap SAAT saat (minimum 60)")
    args = parser.parse_args()

    url, token = setting("SYNC_URL"), setting("SYNC_TOKEN")
    if not args.dry_run:
        if not url.startswith(("https://", "http://localhost", "http://127.0.0.1")):
            sys.exit("SYNC_URL belum ditetapkan atau tidak selamat (mesti https://).")
        if len(token) < 24:
            sys.exit("SYNC_TOKEN belum ditetapkan (mesti sama dengan INGEST_TOKEN, sekurang-kurangnya 24 aksara).")

    if not args.loop:
        sys.exit(0 if run_once(url, token, args.dry_run) else 1)

    wait = max(60, args.loop)
    while True:
        try:
            run_once(url, token, args.dry_run)
        except Exception as error:  # rangkaian terputus dan sebagainya: cuba lagi nanti
            print("Gagal:", error)
        time.sleep(wait)


if __name__ == "__main__":
    main()
