import asyncio
import time
import uuid

from telethon import events

from ubb.func import stripe as stripe_flow
from ubb.func.cardparse import VALID_PREFIX, extract_cards, format_result

import re


def register(client, ctx):
    @client.on(events.NewMessage(pattern=r"\.st"))
    async def st_charge(event):
        if not await ctx.allow(event):
            return
        body = re.sub(r"^\s*\.st\b[ \t]*", "", event.message.message or "", count=1)
        reply = await event.get_reply_message()
        if reply and reply.message:
            body = reply.message
        cards = extract_cards(body)
        if not cards:
            return await ctx.respond(event, "Could not parse card fields.")

        async def run_one(card: tuple[str, str, str, str]) -> str:
            ccn, mm, yy, cvv = card
            if not ccn.startswith(VALID_PREFIX):
                return f"❌ `{ccn}|{mm}|{yy}|{cvv}`\nUnsupported issuer prefix."
            started = time.perf_counter()
            # Unique proxy session per card => a different exit IP per attempt.
            session = uuid.uuid4().hex[:12]
            try:
                result = await stripe_flow.check_card(
                    ccn, mm, yy, cvv, amount=1, session=session
                )
            except Exception as exc:
                return f"❌ `{ccn}|{mm}|{yy}|{cvv}`\nCheck failed: `{exc}`"
            elapsed = round(time.perf_counter() - started, 2)
            return format_result(card, result, elapsed)

        # Fire all attempts at once; reply as each finishes (no wait-for-all).
        tasks = [asyncio.create_task(run_one(card)) for card in cards]
        for task in asyncio.as_completed(tasks):
            await ctx.respond(event, await task)
