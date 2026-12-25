import { check, Problem, readJson, requiredText } from './input.js';
import { detectCardType, generateValidCards, isValidPattern } from './cards.js';

function parseBinsSyPayload(digits, payload) {
  check(payload?.ok === true, 'BIN lookup rejected.');
  const result = payload.result ?? payload;
  const level = String(result.level || result.brand || '').trim() || '—';
  const bank = result.bankname || result.bank || '—';
  return {
    bin: digits,
    brand: result.vendor || result.scheme,
    type: result.type,
    level,
    bank,
    country: result.country,
    code: result.country_code,
    scheme: result.scheme,
    prepaid: result.prepaid,
    source: result.source,
  };
}

export async function lookupBin({ bin }, send = fetch) {
  const digits = requiredText(String(bin), 'bin', 16).replace(/\D/g, '').slice(0, 8);
  check(digits.length >= 6, 'bin must contain at least six digits.');
  try {
    const response = await send('https://bins.sy/api.php', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
        Origin: 'https://bins.sy',
        Referer: 'https://bins.sy/',
      },
      body: new URLSearchParams({ bin: digits }),
      signal: AbortSignal.timeout(12_000),
      redirect: 'error',
    });
    if (!response.ok) {
      await response.body?.cancel();
      throw new Error();
    }
    return parseBinsSyPayload(digits, await readJson(response.body, 65_536));
  } catch (error) {
    if (error instanceof Problem) throw error;
    throw new Problem('BIN provider unavailable or returned invalid data.', 502);
  }
}

export function generateCards(payload) {
  const pattern = requiredText(payload.pattern, 'pattern', 32);
  check(isValidPattern(pattern), 'pattern is not a supported card mask.');
  const quantity = Number(payload.quantity ?? 1);
  check(Number.isInteger(quantity) && quantity > 0 && quantity <= 500, 'quantity must be 1-500.');
  const cards = generateValidCards({
    pattern,
    month: payload.month,
    year: payload.year,
    cvv: payload.cvv,
    quantity,
    autoGenerateMonth: Boolean(payload.autoGenerateMonth),
    autoGenerateYear: Boolean(payload.autoGenerateYear),
    autoGenerateCvv: Boolean(payload.autoGenerateCvv),
  });
  return { type: detectCardType(pattern.replace(/x/gi, '0')), count: cards.length, cards };
}