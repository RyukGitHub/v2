import asyncio

from telethon import TelegramClient
from telethon.sessions import StringSession

from ubb import LOGS
from ubb.config import load_config
from ubb.context import RuntimeContext
from ubb.handlers import register_all


async def main() -> None:
    cfg = load_config()
    if cfg.mode == "bot":
        client = TelegramClient(StringSession(), cfg.api_id, cfg.api_hash)
        await client.start(bot_token=cfg.bot_token)
        ctx = RuntimeContext(client, is_bot=True, owner_id=cfg.owner_id, dump_id=cfg.dump_id)
        LOGS.info("Running as BotFather bot; owner_id=%s", cfg.owner_id)
    else:
        client = TelegramClient(
            StringSession(cfg.string_session),
            cfg.api_id,
            cfg.api_hash,
            auto_reconnect=True,
            lang_code="en",
        )
        await client.start()
        ctx = RuntimeContext(client, is_bot=False, owner_id=None, dump_id=cfg.dump_id)
        LOGS.info("Running as userbot.")

    register_all(client, ctx)
    me = await client.get_me()
    label = f"@{me.username}" if me.username else me.id
    print(f"Connected ({cfg.mode}): {label}. Send .help in Telegram.")
    await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())