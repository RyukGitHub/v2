from telethon import events

from ubb.func.proxy_probe import format_probe_report, run_proxy_probe


def register(client, ctx):
    @client.on(events.NewMessage(pattern=r"\.proxytest\b"))
    async def proxy_test(event):
        if not await ctx.allow(event):
            return
        await ctx.respond(event, "Running proxy probe (Stripe CONNECT)…")
        lines = await run_proxy_probe()
        await ctx.respond(event, format_probe_report(lines))