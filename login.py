
import asyncio, sys
sys.path.insert(0, "/home/inotechstudio/ops/mycsd-events")
from creds import API_ID, API_HASH, PHONE
from telethon import TelegramClient

async def main():
    client = TelegramClient("/home/inotechstudio/ops/mycsd-events/session", API_ID, API_HASH)
    await client.start(phone=PHONE)  # prompts for code on stdin
    me = await client.get_me()
    print("LOGGED IN AS:", me.first_name, me.phone)
    await client.disconnect()

asyncio.run(main())
