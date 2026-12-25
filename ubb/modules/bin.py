import re

from telethon import events

from ubb.func import bin_lookup


def register(client, ctx):
    @client.on(events.NewMessage(pattern=r"\.bin"))
    async def srbin(event):
        if not await ctx.allow(event):
            return
        body = event.message.message[len(".bin ") :]
        reply = await event.get_reply_message()
        if reply and reply.message:
            body = reply.message
        digits = re.sub(r"\D", "", body)
        if len(digits) < 6:
            return await ctx.respond(event, "Provide at least six BIN digits.")
        try:
            data = await bin_lookup.lookup(digits)
            await ctx.respond(
                event,
                f"BIN `{data['bin']}`\n"
                f"Brand **{data.get('brand')}**\n"
                f"Type **{data.get('type')}**\n"
                f"Level **{data.get('level')}**\n"
                f"Bank **{data.get('bank')}**\n"
                f"Country **{data.get('country')} ({data.get('code')})**",
            )
        except Exception as exc:
            await ctx.respond(event, f"BIN lookup failed: `{exc}`")