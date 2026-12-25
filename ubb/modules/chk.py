import re
import time

from telethon import events

from ubb.func import stripe as stripe_flow

VALID_PREFIX = ("37", "34", "4", "51", "52", "53", "54", "55", "64", "65", "6011")


def _extract_card(raw: str) -> tuple[str, str, str, str] | None:
    parts = re.findall(r"\d+", raw)
    if len(parts) < 4:
        return None
    return parts[0], parts[1], parts[2], parts[3]


def register(client, ctx):
    @client.on(events.NewMessage(pattern=r"\.st"))
    async def st_charge(event):
        if not await ctx.allow(event):
            return
        body = event.message.message[len(".st ") :]
        reply = await event.get_reply_message()
        if reply and reply.message:
            body = reply.message
        parsed = _extract_card(body)
        if not parsed:
            return await ctx.respond(event, "Could not parse card fields.")
        ccn, mm, yy, cvv = parsed
        if not ccn.startswith(VALID_PREFIX):
            return await ctx.respond(event, "Unsupported issuer prefix.")

        started = time.perf_counter()
        try:
            result = await stripe_flow.check_card(ccn, mm, yy, cvv, amount=1)
        except Exception as exc:
            return await ctx.respond(event, f"Check failed: `{exc}`")

        elapsed = round(time.perf_counter() - started, 2)
        ok = result["outcome"] in {"ccn", "live", "valid"}
        icon = "✅" if ok else "❌"
        amount = result.get("amount", 1)
        cvc_check = result.get("cvc_check") or "—"
        proxy_ip = result.get("proxy_ip")
        client_ip = result.get("client_ip") or "—"
        ip_line = (
            f"**Proxy IP** `{proxy_ip}`\n"
            if proxy_ip
            else f"**IP (direct)** `{client_ip}`\n"
        )
        await ctx.respond(
            event,
            f"{icon} **Stripe ${amount}**\n"
            f"**Card** `{ccn}|{mm}|{yy}|{cvv}`\n"
            f"**Outcome** `{result['outcome']}`\n"
            f"**Message** `{result['message']}`\n"
            f"**Brand** {result.get('brand')}\n"
            f"**Country** {result.get('country')}\n"
            f"**CVC check** `{cvc_check}`\n"
            + ip_line
            + f"**Elapsed** {elapsed}s",
        )