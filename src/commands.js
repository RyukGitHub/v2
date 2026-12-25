import { check, isRecord } from './input.js';
import { generateCards, lookupBin } from './utilities.js';
import { stripeCheck } from './stripe.js';

export function commands() {
  return new Map([
    ['bin', lookupBin],
    ['cards', payload => generateCards(payload)],
    ['stripe', stripeCheck],
  ]);
}

export async function run(handler, payload) {
  check(isRecord(payload), 'Expected a JSON object.');
  return handler(payload);
}