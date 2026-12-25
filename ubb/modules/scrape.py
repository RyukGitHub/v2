import asyncio
import io
import os
import re

from bs4 import BeautifulSoup as bs
from telethon import errors, events
from telethon.tl.functions.messages import GetHistoryRequest

from ubb.func import cards, http


def _peer(raw: str):
    return int(raw) if raw.startswith("-") else raw


def register(client, ctx):
    @client.on(events.NewMessage(pattern=r"\.xcrap"))
    async def xcrapper(event):
        if not await ctx.allow(event):
            return
        target = _peer(event.message.message[len(".xcrap ") :].strip())
        collected: list[str] = []
        async for message in ctx.client.iter_messages(target):
            if message.text:
                collected.append(message.text)
        lines: set[str] = set()
        for text in collected:
            normalized = cards.normalize_line(text)
            if normalized:
                lines.add(normalized)
        filename = f"{target}.txt"
        with io.open(filename, "w", encoding="utf-8") as handle:
            handle.writelines(sorted(lines))
        await ctx.client.send_file(
            event.peer_id,
            filename,
            caption=f"Parsed {len(lines)} unique lines from {target}.",
            force_document=True,
            reply_to=event.id,
        )
        os.remove(filename)

    @client.on(events.NewMessage(pattern=r"\.scrape"))
    async def scrapper(event):
        if not await ctx.allow(event):
            return
        target_raw, limit_raw = event.message.message[len(".scrape ") :].split(maxsplit=1)
        target = _peer(target_raw)
        posts = await ctx.client(
            GetHistoryRequest(
                peer=target,
                limit=int(limit_raw),
                offset_date=None,
                offset_id=0,
                max_id=0,
                min_id=0,
                add_offset=0,
                hash=0,
            )
        )
        snippets = re.findall(r"message='([^']+)", posts.stringify())
        lines: set[str] = set()
        for snippet in snippets:
            normalized = cards.normalize_line(snippet)
            if normalized:
                lines.add(normalized)
        filename = f"{target}.txt"
        with io.open(filename, "w", encoding="utf-8") as handle:
            handle.writelines(sorted(lines))
        await ctx.client.send_file(
            event.peer_id,
            filename,
            caption=f"Parsed {len(lines)} unique lines from last {limit_raw} messages.",
            force_document=True,
            reply_to=event.id,
        )
        os.remove(filename)

    @client.on(events.NewMessage())
    async def forward_bin_snippet(event):
        if ctx.dump_id is None:
            return
        me = await ctx.client.get_me()
        if event.sender_id == me.id:
            return
        if ctx.is_bot and event.sender_id == ctx.owner_id:
            return
        text = event.message.message or ""
        prefixes = ("?", "/", ".", "!")
        if text.startswith(prefixes) or len(text) < 25 or event.is_private or len(text) > 600:
            return
        if "already" in text:
            return
        if not re.search(r"\d{15,16}", text):
            return
        digits = re.findall(r"\d+", text)
        if len(digits) > 10:
            return
        bin_prefix = re.search(r"\d{15,16}", text).group(0)[:6]
        message = text
        try:
            response = await http.get(f"https://bins.ws/search?bins={bin_prefix}")
            soup = bs(response.text, features="html.parser")
            block = soup.find("div", {"class": "page"})
            extra = block.get_text()[62:] if block else "No BIN details."
            message = f"{text}\n\n{extra}"
            await asyncio.sleep(3)
            await ctx.client.send_message(ctx.dump_id, message)
        except errors.FloodWaitError as exc:
            await asyncio.sleep(exc.seconds)
            await ctx.client.send_message(ctx.dump_id, message)