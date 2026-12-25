import io
import shlex

from telethon import events

from ubb.func import card_generate


def _parse_args(raw: str) -> tuple[str, int, bool]:
    tokens = shlex.split(raw.strip()) if raw.strip() else []
    if not tokens:
        raise ValueError("Usage: .cards <pattern> [quantity] [auto]")

    auto = False
    quantity = 1
    pattern_parts: list[str] = []

    for token in tokens:
        lower = token.lower()
        if lower == "auto":
            auto = True
            continue
        if pattern_parts and token.isdigit() and quantity == 1 and not pattern_parts[-1].isdigit():
            quantity = int(token)
            if quantity < 1 or quantity > 500:
                raise ValueError("quantity must be 1–500")
            continue
        pattern_parts.append(token)

    pattern = "".join(pattern_parts).replace(" ", "")
    if not pattern:
        raise ValueError("Missing card pattern (digits and x placeholders).")
    return pattern, quantity, auto


def register(client, ctx):
    @client.on(events.NewMessage(pattern=r"\.cards"))
    async def generate_cards(event):
        if not await ctx.allow(event):
            return
        raw = event.message.message[len(".cards") :].strip()
        try:
            pattern, quantity, auto = _parse_args(raw)
            if not card_generate.is_valid_pattern(pattern):
                return await ctx.respond(event, "Pattern is invalid or issuer is not supported.")
            card_type = card_generate.detect_card_type(pattern.replace("x", "0").replace("X", "0"))
            lines = card_generate.generate_valid_cards(
                pattern,
                quantity=quantity,
                auto_generate_month=auto,
                auto_generate_year=auto,
                auto_generate_cvv=auto,
            )
            body = (
                f"**Type** {card_type}\n"
                f"**Pattern** `{pattern}`\n"
                f"**Count** {len(lines)}\n\n"
                + "\n".join(f"`{line}`" for line in lines)
            )
            if len(body) > 4000:
                payload = "\n".join(lines).encode("utf-8")
                with io.BytesIO(payload) as handle:
                    handle.name = f"{pattern[:12]}_cards.txt"
                    await ctx.send_document(
                        event,
                        handle,
                        caption=f"{card_type} × {len(lines)} from `{pattern}`",
                    )
            else:
                await ctx.respond(event, body)
        except ValueError as exc:
            await ctx.respond(event, str(exc))
        except Exception as exc:
            await ctx.respond(event, f"Generation failed: `{exc}`")