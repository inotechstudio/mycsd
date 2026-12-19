
import asyncio, sys
sys.path.insert(0, "/home/inotechstudio/ops/mycsd-events")
from creds import API_ID, API_HASH
from telethon import TelegramClient

async def main():
    client = TelegramClient("/home/inotechstudio/ops/mycsd-events/session", API_ID, API_HASH)
    await client.start()
    msgs = []
    async for m in client.iter_messages("mycsd", limit=15):
        if m.text:
            msgs.append((m.date.strftime("%Y-%m-%d %H:%M"), m.text))
    await client.disconnect()
    print("GOT", len(msgs), "text posts")
    for d, t in msgs[:6]:
        print("="*60)
        print("POST", d)
        print(t[:500])

asyncio.run(main())
