
"""Live listener: new mycsd posts -> events.db."""
import asyncio, sqlite3, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parser import parse_event
from collector import init_db, title_key
from telethon import TelegramClient, events
from creds import API_ID, API_HASH

async def main():
    con = init_db()
    client = TelegramClient("session", API_ID, API_HASH)
    await client.start()

    @client.on(events.NewMessage(chats="mycsd"))
    async def h(ev):
        if not ev.message.text:
            return
        e = parse_event(ev.message.text)
        if not e:
            return
        tk = title_key(e["title"])
        dup = con.execute("SELECT 1 FROM events WHERE normtitle=? AND date_start IS ? AND price IS ? AND normtitle != ''",
                          (tk, e["date_start"], e["price"])).fetchone()
        if dup and len(tk) > 5:
            return
        con.execute("INSERT OR IGNORE INTO events (msg_id,title,date_start,date_end,price,event_format,time,links,raw,posted_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (ev.message.id, e["title"], e["date_start"], e["date_end"], e["price"],
                     e["event_format"], e["time"], ",".join(e["links"]), e["raw"],
                     ev.message.date.strftime("%Y-%m-%d %H:%M")))
        con.commit()
        print("ADDED:", e["title"][:60], flush=True)

    print("listener live", flush=True)
    await client.run_until_disconnected()

asyncio.run(main())
