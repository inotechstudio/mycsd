# MyCSD Events

Website kalendar event MyCSD (t.me/mycsd) — Telethon userbot scrape -> SQLite -> website stdlib-only (port 8060).

## Fail
- `parser.py` — parse post Telegram (BM/EN dates, harga, format)
- `collector.py` — backfill sejarah channel ke `events.db`
- `listener.py` — live listener (post baru -> DB)
- `webapp.py` — website kalendar (Kalendar/Senarai, filter harga/format, search) — jalan via systemd `mycsd-web`
- `titles.py` — normalisasi tajuk (dedupe)
- `login.py` / `test_read.py` — sekali login & ujian baca channel

## Rahsia (JANGAN commit — dalam .gitignore)
- `creds.py` — API_ID/API_HASH/PHONE
- `session.session` — Telethon login

## DB
`events.db` (gitignored): table `events(msg_id UNIQUE, title, normtitle, date_start, date_end, price, event_format, time, links, raw, posted_at)`

## Jalankan
    systemctl --user start mycsd-web mycsd-listener
    # web: http://192.168.0.118:8060
