
"""Backfill MyCSD channel posts -> sqlite events DB."""
import asyncio, sqlite3, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parser import parse_event
from telethon import TelegramClient
from creds import API_ID, API_HASH

DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "events.db")
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 1000

def init_db():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY,
        msg_id INTEGER UNIQUE,
        title TEXT, date_start TEXT, date_end TEXT,
        price TEXT, event_format TEXT, time TEXT, links TEXT,
        raw TEXT, posted_at TEXT)""")
    c.commit()
    return c

def title_key(t):
    import re
    t = re.sub(r"[^a-z0-9 ]", "", (t or "").lower())
    return re.sub(r"\s+", " ", t).strip()

async def main():
    con = init_db()
    client = TelegramClient("session", API_ID, API_HASH)
    await client.start()
    n_new = n_skip = 0
    async for m in client.iter_messages("mycsd", limit=LIMIT):
        if not m.text:
            continue
        try:
            ev = parse_event(m.text)
        except Exception:
            continue
        if not ev:
            continue
        # dedupe: same msg_id OR same (title_key + date_start + price)
        exists = con.execute("SELECT 1 FROM events WHERE msg_id=?", (m.id,)).fetchone()
        if exists:
            n_skip += 1
            continue
        tk = title_key(ev["title"])
        dup = con.execute("SELECT 1 FROM events WHERE normtitle=? AND date_start IS ? AND price IS ? AND normtitle != ''",
                          (tk, ev["date_start"], ev["price"])).fetchone()
        if dup and len(tk) > 5:
            n_skip += 1
            continue
        con.execute("INSERT INTO events (msg_id,title,date_start,date_end,price,event_format,time,links,raw,posted_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (m.id, ev["title"], ev["date_start"], ev["date_end"], ev["price"],
                     ev["event_format"], ev["time"], ",".join(ev["links"]), ev["raw"],
                     m.date.strftime("%Y-%m-%d %H:%M")))
        n_new += 1
    con.commit()
    total = con.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    con.close()
    await client.disconnect()
    print(f"backfill done: new={n_new} skipped={n_skip} total={total}")

asyncio.run(main())
