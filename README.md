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

## Hantar ke website baharu (MyCSD Hunting di Lovable)
`sync_to_cloud.py` menghantar senarai event bersih dari `events.db` ke `POST /api/ingest` pada website baharu. Pustaka standard sahaja.

1. Di Lovable: More -> Secrets, tambah `INGEST_TOKEN` (rentetan rawak, sekurang-kurangnya 24 aksara).
2. Di server ini, dalam `creds.py` (sudah di-gitignore), tambah:

        SYNC_URL = "https://<domain-website>/api/ingest"
        SYNC_TOKEN = "<nilai yang sama dengan INGEST_TOKEN>"

3. Cuba dahulu tanpa menghantar: `python3 sync_to_cloud.py --dry-run`
4. Hantar sekali: `python3 sync_to_cloud.py`
5. Hantar berkala: `python3 sync_to_cloud.py --loop 300` (contoh unit systemd pengguna, `~/.config/systemd/user/mycsd-sync.service`):

        [Unit]
        Description=MyCSD Hunting sync
        After=network-online.target

        [Service]
        WorkingDirectory=/path/ke/mycsd
        ExecStart=/usr/bin/python3 sync_to_cloud.py --loop 300
        Restart=on-failure

        [Install]
        WantedBy=default.target

Setiap hantaran ialah snapshot penuh: event yang sudah tiada dalam senarai dibuang dari website. Server menolak snapshot kosong, dan melangkau pembuangan jika lebih separuh event akan hilang sekaligus (tanda eksport rosak).
