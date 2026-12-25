export const maxBytes = 1_048_576;

export class Problem extends Error {
  constructor(message, status = 400) {
    super(message);
    this.status = status;
  }
}

export function check(condition, message, status) {
  if (!condition) throw new Problem(message, status);
}

export function isRecord(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

export function requiredText(value, field, limit) {
  check(typeof value === 'string' && value.trim().length > 0 && value.length <= limit,
    `${field} must be nonblank text with at most ${limit} characters.`);
  return value;
}

// Shared by files, stdin, HTTP requests and bounded provider responses.
export async function readJson(stream, limit = maxBytes) {
  const chunks = [];
  let bytes = 0;
  for await (const chunk of stream) {
    bytes += chunk.byteLength;
    check(bytes <= limit, 'JSON exceeds the size limit.', 413);
    chunks.push(chunk);
  }
  try {
    const text = new TextDecoder('utf-8', { fatal: true }).decode(Buffer.concat(chunks));
    return JSON.parse(text);
  } catch {
    throw new Problem('Expected a valid UTF-8 JSON document.');
  }
}
