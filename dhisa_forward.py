import asyncio
import os
import re
import sys
from telethon import TelegramClient, Button
from telethon.sessions import StringSession
from telethon.tl.functions.messages import CheckChatInviteRequest

# --- DATA DARI GITHUB SECRETS ---
API_ID = int(os.environ.get("API_ID"))
API_HASH = os.environ.get("API_HASH")
RAW_SESSION = os.environ.get("SESSION_STRING")

SUMBER = -1002995882102
INVITE_HASH = "sNyJkqkda3o5MjQ0"
TUJUAN_1 = -1003839747899
TUJUAN_2 = -1003767837442

client = TelegramClient(StringSession(RAW_SESSION.strip()), API_ID, API_HASH, sequential_updates=True)

STATUS_MOVIE = "Sudah Ditambahkan di Channel Movie"
STATUS_SERIES = "Series Update"
REQ_LINK_TEXT = "Untuk #Req. [DISINI](https://t.me/+1UMfX90JEZ85MzI1)"


def proses_teks_custom(teks: str) -> str:
    if not teks:
        return f"Update Baru 🎬\n\n{STATUS_MOVIE}\n\n{REQ_LINK_TEXT}\n\nSELAMAT MENYAKSIKAN"

    baris_awal = [b.strip() for b in teks.splitlines() if b.strip()]
    judul = baris_awal[0] if baris_awal else "Update Baru 🎬"

    judul = re.sub(r"^\[[^\]]+\]\s*", "", judul)
    judul = re.sub(r"https?://\S+", "", judul)
    judul = re.sub(r"t\.me/\S+", "", judul)
    judul = re.sub(r"@\S+", "", judul)
    judul = re.sub(r"Download\s+via\s*:?.*", "", judul, flags=re.IGNORECASE)
    judul = re.sub(r"[_`~]", "", judul).strip()

    if not judul:
        judul = "Update Baru 🎬"

    pola_series = [
        r"New Episode Released",
        r"New TV Show Added",
        r"\bSeason\s*\d+",
        r"\bS\d+\s*[•\-x]?\s*E\d+",
        r"\bEpisode\s*\d+",
        r"\bE\d+\b",
    ]
    is_series = any(re.search(p, teks, flags=re.IGNORECASE) for p in pola_series)
    status = STATUS_SERIES if is_series else STATUS_MOVIE

    footer = "\n\nSELAMAT MENYAKSIKAN"
    return f"{judul}\n\n{status}\n\n{REQ_LINK_TEXT}{footer}"


async def resolve_sumber(client: TelegramClient):
    # 1. Tarik semua dialog dulu agar cache entity terisi
    async for _ in client.iter_dialogs():
        pass

    # 2. Coba ambil langsung dari ID SUMBER
    try:
        return await client.get_entity(SUMBER)
    except Exception:
        pass

    # 3. Fallback: cek invite hash untuk mengambil chat/channel entity
    invite_info = await client(CheckChatInviteRequest(hash=INVITE_HASH))
    chat = getattr(invite_info, "chat", None)
    if chat is not None:
        return await client.get_entity(chat)

    raise RuntimeError(f"Entity SUMBER ({SUMBER}) tetap tidak ditemukan dari dialog maupun invite.")


async def main():
    print("--- MODE 2 TUJUAN AKTIF --- 🎀")
    try:
        await client.connect()
        if not await client.is_user_authorized():
            raise RuntimeError("SESSION_STRING tidak terotorisasi.")

        source_entity = await resolve_sumber(client)
        dest_1 = await client.get_entity(TUJUAN_1)
        dest_2 = await client.get_entity(TUJUAN_2)

        markup = [Button.url("Channel Utama 💎", "https://t.me/shejua")]

        last_id = 0
        if os.path.exists("last_id.txt"):
            with open("last_id.txt", "r") as f:
                c = f.read().strip()
                if c:
                    last_id = int(c)

        async for msg in client.iter_messages(source_entity, min_id=last_id, limit=None, reverse=True):
            if msg.action or not msg.media:
                continue

            try:
                cap = proses_teks_custom(msg.text)

                await client.send_message(dest_1, cap, file=msg.media, buttons=markup, parse_mode="md")
                print(f"✅ Berhasil Kirim ID {msg.id} ke Tujuan 1")

                await client.send_message(dest_2, cap, file=msg.media, buttons=markup, parse_mode="md")
                print(f"✅ Berhasil Kirim ID {msg.id} ke Tujuan 2")

                last_id = msg.id
                with open("last_id.txt", "w") as f:
                    f.write(str(last_id))

                await asyncio.sleep(5)

            except Exception as e:
                print(f"⚠️ Gagal di ID {msg.id}: {e}")

    except Exception as e:
        print(f"❌ Error: {e}")
        raise


if __name__ == "__main__":
    try:
        with client:
            client.loop.run_until_complete(main())
    except Exception:
        sys.exit(1)
