# dumps v2

Headless merge of **dumps-main**, **ccchk-ub-main**, **stripechk-main**, and card-generation logic from **virtual-card-sorcery-main** (no UI).

| Runtime | Purpose |
|---------|---------|
| **Node** (`npm start`, `src/cli.js`) | Bearer-auth HTTP API on `PORT` |
| **Python** (`python -m ubb`) | Telegram commands (userbot **or** BotFather bot) |

---

## Setup

### Node API

```bash
cd v2
export API_TOKEN="$(openssl rand -base64 32)"   # 24–256 chars
npm start
```

### CLI

```bash
node src/cli.js <cards|bin|stripe> -   # JSON on stdin or file path
```

### Telegram (BotFather bot — default)

No personal session. Create a bot with [@BotFather](https://t.me/BotFather), then:

```bash
pip install -r requirements.txt
export API_ID=...
export API_HASH=...
export BOT_TOKEN=...
export OWNER_ID=...    # your numeric id, e.g. from @userinfobot
# optional: export DUMP_ID=-100...   # group BIN auto-forward
python -m ubb
```

Open a **DM** with your bot and send `.help`. Only **`OWNER_ID`** may run commands; others get **Unauthorized.**

If `TELEGRAM_MODE` is unset, a **`BOT_TOKEN`** selects bot mode automatically (no `STRING_SESSION` needed).

### Telegram (optional userbot)

Uses your **personal account** — only when you set `STRING_SESSION` and `TELEGRAM_MODE=userbot` (or omit `BOT_TOKEN`).

1. `python sessionmaker.py` once → `STRING_SESSION`
2. `export TELEGRAM_MODE=userbot` plus `API_ID`, `API_HASH`, `STRING_SESSION`
3. `python -m ubb`

Commands **edit** your own messages (legacy behavior).

---

## Telegram commands

| Command | Description |
|---------|-------------|
| `.alive` / `.help` | Status and command list |
| `.st` | Stripe $1 check — inline `cc\|mm\|yy\|cvv` or reply to a line; send up to 10 lines to check them in parallel (each on its own proxy exit IP), with a reply streamed per card as it finishes |
| `.gen <pattern> [qty]` | Luhn lines from mask (`x` = random); exp/CVV generated automatically |
| `.bin` | BIN lookup via [bins.sy](https://bins.sy/) |
| `.scrape <peer> <limit>` | Parse card lines from last *limit* channel messages (owner) |
| `.xcrap <peer>` | Same parsing over full channel history (owner) |

If `DUMP_ID` is set, group messages with 15–16 digit numbers may be enriched (bins.ws) and forwarded to that channel.

---

## HTTP API

`Authorization: Bearer <API_TOKEN>` and `Content-Type: application/json` on all `POST /v2/*` routes.  
`GET /health` and `GET /` are public. `GET /help` lists routes (authenticated).

### `POST /v2/cards`

```json
{
  "pattern": "411111xxxxxxxx",
  "quantity": 3,
  "autoGenerateMonth": true,
  "autoGenerateCvv": true
}
```

Optional fixed `month`, `year`, `cvv`. Same generator as `.gen`.

### `POST /v2/bin`

```json
{ "bin": "411111" }
```

### `POST /v2/stripe`

```json
{
  "number": "4111111111111111",
  "expMonth": "12",
  "expYear": "2028",
  "cvc": "123",
  "amount": 1,
  "gateway": "breslov"
}
```

`gateway`: `breslov` (Telegram `.st`) or `bodhicitta`. Response includes `outcome`, `message`, `brand`, `country`, `elapsedMs`.

**Stripe env (required for `.st` / `/v2/stripe`):** legacy donation-site keys in old repos are **expired**. Set on Render:

| Variable | Used by |
|----------|---------|
| `STRIPE_GATEWAY` | `checkout` or `bodhicitta`. If unset, **checkout** runs when `.st` includes a `cs_live_…` link or `STRIPE_CHECKOUT_SESSION_ID` is set. |
| `STRIPE_PUBLISHABLE_KEY` | `.st` — merchant `pk_live_...` |
| `STRIPE_CHECKOUT_SESSION_ID` | optional fallback `cs_live_…` if the link is not pasted in `.st` |
| `STRIPE_CHECKOUT_EMAIL` | optional; if unset, each check uses a **random** `name` + `email` on the confirm payload |
| `STRIPE_CHECKOUT_EXPECTED_AMOUNT` | checkout — cents, default `2000` ($20 Flowstage Artist) |
| `STRIPE_CHECKOUT_POSTAL` / `STRIPE_CHECKOUT_COUNTRY` | checkout billing, defaults `10003` / `US` |
| `STRIPE_API_VERSION` | checkout — default `2026-09-30.endive` (match DevTools `_stripe_version`) |
| `STRIPE_PASSIVE_CAPTCHA_TOKEN` | optional — copy from browser `confirm` body if you get `outcome: challenge` |
| `NONECAP_API_KEY` | optional — [NoneCap](https://nonecap.com/api-reference/) `nc_live_…`; auto-solves Enterprise hCaptcha (`rqdata` from checkout `init`) and calls `verify_challenge` |
| `NONECAP_SOLVE_WAIT` | seconds to wait per solve, 1–90 (default `90`) |
| `STRIPE_CHECKOUT_NONE_CAPTCHA` | set `0` to disable NoneCap even when `NONECAP_API_KEY` is set |
| `STRIPE_CHECKOUT_VIA_PROXY` | set `1` only if your proxy allows `*.stripe.com` (IPRoyal usually **blocks** → 403). Leave unset with IPRoyal |
| `STRIPE_CHECKOUT_PASSIVE_NONE_CAPTCHA` | set `0` to skip pre-confirm NoneCap; default **on** when `NONECAP_API_KEY` is set |
| `STRIPE_CHECKOUT_CAPTCHA_URL` | NoneCap page URL; default `https://checkout.stripe.com/c/pay/{cs_live}` per session |
| `STRIPE_CHECKOUT_DEBUG` | set `1` for full per-step `CHECKOUT-DIAG` logs: proxy mode/URL (password masked), fingerprint, init amount+sitekeys, passive solve, exit IP at each step (proxy **or** direct — works with no proxy too), NoneCap request (page_url, proxy) + solve status/warnings/resolve_ms, confirm status, verify_challenge outcome/error, poll, feedback, and a one-line verdict (`CAPTCHA-TOKEN-REJECTED` vs `PROXY ROTATED` vs `CAPTCHA-PASSED`) so you can tell NoneCap failure from proxy failure |
| `STRIPE_CHECKOUT_USER_AGENT` | optional Chrome UA for checkout + captcha (defaults to desktop Chrome) |
| `STRIPE_PX3` / `STRIPE_PXVID` | optional — PerimeterX fields from browser confirm |
| `STRIPE_CHARGE_URL` | **bodhicitta only** — `.../wp-admin/admin-ajax.php` |
| `STRIPE_DONATION_AMOUNT` | bodhicitta optional custom amount (default `1`) |
| `STRIPE_FORM_NAME` | optional; defaults to `Donation` on bodhicitta-vihara.com |
| `PROXY_URL` / `STRIPE_PROXY_URL` | optional outbound proxy for the charge call (e.g. `http://user:pass@host:port`, `socks5://...`). Stripe API calls go direct since most residential proxies block `*.stripe.com` (403 after CONNECT). |
| `STRIPE_PROXY_ALL` | set `1` to also route Stripe API calls through the proxy (only if your proxy allows Stripe) |
| `STRIPE_TOKEN_VIA_PROXY` | set `1` to route fingerprint + token calls through the proxy (same sticky session as the charge). **Required for CCN:** use a residential proxy that allows `*.stripe.com` — IPRoyal blocks it. With a residential token IP, Radar stops pre-blocking with `generic_decline`, the issuer checks the CVV, and wrong CVV → `incorrect_cvc` → **CCN**. |
| `PROXY_SESSION_MODE` | sticky-session per card: `iproyal` (default), `brightdata`, `oxylabs`, `soax`, **`trueproxies`** (`-session-<id>-lifetime-600`, strips `-rotate`), **`rimeproxies`** (`-country-us-session-<id>-time-600`; optional `RIMEPROXIES_COUNTRY`, `RIMEPROXIES_SESSION_TIME` ≤7200), **`decodo`** (Site Unblocker: `USERNAME-geo-<geo>-session_id-<id>` on `unblock.decodo.com:60000`; optional `DECODO_GEO`, default `United States`), or `off`. Hosted checkout needs sticky mode + **`STRIPE_CHECKOUT_VIA_PROXY=1`**. **NoneCap needs solve IP = submit IP — Decodo Site Unblocker or RimeProxies _Residential_ (`geo.gw…`), not RimeProxies _Budget_ or `dc.decodo.com` DC (blocks `api.stripe.com`).** |
| `DECODO_GEO` | with `PROXY_SESSION_MODE=decodo`, full country name for Unblocker geo (default `United States`) |
| `PROXY_TLS_INSECURE` | set `1` to disable TLS verify when using a MITM proxy; auto-off for host `unblock.decodo.com` |
| `BOT_SESSION_STRING` | optional bot-mode session string; set it to the value logged on first boot so redeploys reuse the session instead of re-authorizing (avoids Telegram `FloodWaitError` on `ImportBotAuthorization`) |
| `STRIPE_BODHI_PUBLISHABLE_KEY` | optional `gateway: bodhicitta` |
| `STRIPE_BODHI_CHARGE_URL` | optional bodhicitta charge URL |

**Before buying a proxy:** set trial `PROXY_URL` on Render (or locally), redeploy or run `python -m ubb.func.proxy_probe`, or DM the bot `.proxytest`. You want **Stripe fingerprint (via proxy)** and **api.stripe.com (via proxy)** both ✅ before paying; IPRoyal often fails those while exit IP still works.

**Hosted Checkout:** paste a `checkout.stripe.com` URL (or bare `cs_live_…`) **in the same `.st` message** as the cards (or replied-to text). Flow: `init` → `payment_pages/…/confirm` → classify `payment_intent.last_payment_error` (`incorrect_cvc` → CCN, `insufficient_funds` → valid). Confirms on the same `cs_live_…` are **serialized** per session id. Without browser captcha tokens, many runs return **`challenge`** (hCaptcha). Set `STRIPE_GATEWAY=checkout` to require checkout even when the link is only in env.

**Bodhicitta:** find `pk_live_...` on the donation page plus `admin-ajax.php`. Extended ajax fields apply for `bodhicitta-vihara.com`.

---

## Render

`render.yaml` defines two **web** services (free plans often block *background workers*):

| Service | Role |
|---------|------|
| **dumps-v2-api** | Node HTTP API (`node src/server.js`) |
| **dumps-v2-bot** | Python: `python -m ubb` in background + Flask `/health` on `PORT` via `scripts/render-bot-start.sh` |

Set `API_TOKEN` on the API service and `BOT_TOKEN`, `OWNER_ID`, `API_ID`, `API_HASH` on the bot service. If blueprint sync fails on the bot, create a **Web Service** manually (Python 3.12, start command `sh scripts/render-bot-start.sh`, health check `/health`).

**Stack:** Node 22.x (no npm deps), Python 3.12 + `requirements.txt`. Do not commit real `config.yml` or sessions.

Optional Flask probe: `python server.py` → `{"status":"ok"}` on `PORT`.