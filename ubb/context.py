from dataclasses import dataclass

from telethon import TelegramClient


@dataclass
class RuntimeContext:
    client: TelegramClient
    is_bot: bool
    owner_id: int | None
    dump_id: int | None

    async def allow(self, event, *, reply_on_deny: bool = True) -> bool:
        if self.is_bot:
            if event.sender_id == self.owner_id:
                return True
            if reply_on_deny and event.is_private:
                await event.reply("Unauthorized.")
            return False

        me = await self.client.get_me()
        if event.sender_id == me.id:
            return True
        if reply_on_deny:
            await event.reply("Not allowed.")
        return False

    async def respond(self, event, text: str) -> None:
        if self.is_bot:
            await event.reply(text)
        else:
            await event.edit(text)

    async def send_document(self, event, file, *, caption: str) -> None:
        await self.client.send_file(
            event.chat_id,
            file,
            caption=caption,
            reply_to=event.id,
            force_document=True,
        )
        if not self.is_bot:
            await event.delete()