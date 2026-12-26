import os
from dataclasses import dataclass
from pathlib import Path

import yaml


def _setting(key: str, env_name: str | None = None):
    env_name = env_name or key.upper()
    if os.getenv(env_name) is not None:
        return os.getenv(env_name)
    config_path = Path(os.getenv("CONFIG_PATH", "config.yml"))
    if config_path.is_file():
        with config_path.open(encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}
        return data.get(key)
    return None


@dataclass(frozen=True)
class TelegramConfig:
    mode: str
    api_id: int
    api_hash: str
    dump_id: int | None
    string_session: str | None
    bot_token: str | None
    owner_id: int | None
    bot_session: str | None = None


def _resolve_mode() -> str:
    explicit = _setting("telegram_mode", "TELEGRAM_MODE")
    if explicit:
        mode = str(explicit).lower()
        if mode not in {"userbot", "bot"}:
            raise SystemExit("TELEGRAM_MODE must be userbot or bot.")
        return mode
    if _setting("bot_token", "BOT_TOKEN"):
        return "bot"
    if _setting("string_session", "STRING_SESSION"):
        return "userbot"
    raise SystemExit(
        "Configure BotFather mode with BOT_TOKEN + OWNER_ID, "
        "or optional userbot with STRING_SESSION. You may set TELEGRAM_MODE explicitly."
    )


def load_config() -> TelegramConfig:
    mode = _resolve_mode()

    api_id = _setting("api_id", "API_ID")
    api_hash = _setting("api_hash", "API_HASH")
    if not api_id or not api_hash:
        raise SystemExit("Set API_ID and API_HASH (from my.telegram.org).")

    dump_raw = _setting("dump_id", "DUMP_ID")
    dump_id = int(dump_raw) if dump_raw is not None else None

    if mode == "bot":
        token = _setting("bot_token", "BOT_TOKEN")
        owner_raw = _setting("owner_id", "OWNER_ID")
        if not token or not owner_raw:
            raise SystemExit("Bot mode requires BOT_TOKEN and OWNER_ID.")
        bot_session = _setting("bot_session_string", "BOT_SESSION_STRING")
        return TelegramConfig(
            mode=mode,
            api_id=int(api_id),
            api_hash=str(api_hash),
            dump_id=dump_id,
            string_session=None,
            bot_token=str(token),
            owner_id=int(owner_raw),
            bot_session=str(bot_session) if bot_session else None,
        )

    session = _setting("string_session", "STRING_SESSION")
    if not session:
        raise SystemExit("Userbot mode requires STRING_SESSION (or switch to bot mode with BOT_TOKEN).")
    return TelegramConfig(
        mode=mode,
        api_id=int(api_id),
        api_hash=str(api_hash),
        dump_id=dump_id,
        string_session=str(session),
        bot_token=None,
        owner_id=None,
    )