import asyncio

from telethon import TelegramClient
from telethon.errors.rpcerrorlist import FloodWaitError
from telethon.sessions import StringSession

from ubb import LOGS
from ubb.config import load_config
from ubb.context import RuntimeContext
from ubb.handlers import register_all


async def _start_bot(client: TelegramClient, bot_token: str) -> None:
    """Sign in, surviving Telegram's ImportBotAuthorization flood wait.

    A fresh session re-authorizes on every start; Telegram floods that. Reuse
    BOT_SESSION_STRING across deploys to skip it entirely. If we do hit a flood,
    wait it out once instead of crash-looping (which deepens the ban).
    """
    try:
        await client.start(bot_token=bot_token)
    except FloodWaitError as exc:
        LOGS.warning(
            "Telegram flood wait %ss on bot sign-in. Set BOT_SESSION_STRING to "
            "reuse the session and stop re-authorizing on each restart. Waiting…",
            exc.seconds,
        )
        await asyncio.sleep(exc.seconds + 5)
        await client.start(bot_token=bot_token)


async def main() -> None:
    cfg = load_config()
    if cfg.mode == "bot":
        session = StringSession(cfg.bot_session) if cfg.bot_session else StringSession()
        client = TelegramClient(session, cfg.api_id, cfg.api_hash)
        await _start_bot(client, cfg.bot_token)
        if not cfg.bot_session:
            saved = client.session.save()
            LOGS.info(
                "Bot session ready. To stop re-auth floods on redeploy, set env "
                "BOT_SESSION_STRING to this value:\n%s",
                saved,
            )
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