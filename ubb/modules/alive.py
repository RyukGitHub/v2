from platform import python_version

from telethon import events, version


def register(client, ctx):
    @client.on(events.NewMessage(pattern=r"\.alive"))
    async def amialive(event):
        if not await ctx.allow(event):
            return
        me = await ctx.client.get_me()
        if ctx.is_bot:
            text = (
                "**Bot online**\n"
                f"**Username** @{me.username}\n"
                f"**Owner** `{ctx.owner_id}`\n"
                f"**Telethon** `{version.__version__}`\n"
                f"**Python** `{python_version()}`"
            )
        else:
            text = (
                "**Userbot online**\n"
                f"**Telethon** `{version.__version__}`\n"
                f"**Python** `{python_version()}`\n"
                f"**Account** [{me.first_name}](tg://user?id={me.id})"
            )
        await ctx.respond(event, text)

    @client.on(events.NewMessage(pattern=r"\.help"))
    async def helper(event):
        if not await ctx.allow(event):
            return
        mode_line = "BotFather bot (owner DM)" if ctx.is_bot else "user account"
        await ctx.respond(
            event,
            f"**Mode:** {mode_line}\n"
            "**Commands**\n"
            "• `.alive` — process health\n"
            "• `.st` — stripe check (reply or inline card line)\n"
            "• `.gen <pattern> [qty]` — generate Luhn lines (exp/CVV auto)\n"
            "• `.bin` — BIN metadata\n"
            "• `.scrape <peer> <limit>` — collect card lines from channel history\n"
            "• `.xcrap <peer>` — scrape full channel history\n"
            "• `.proxytest` — test PROXY_URL + Stripe CONNECT (trial providers)",
        )