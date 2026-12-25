import assert from 'node:assert/strict';
import test from 'node:test';
import { resolveOutcome } from '../src/stripe.js';

test('declined when message is generic', () => {
  const msg = 'There was an error processing your payment: Your card was declined.';
  assert.equal(resolveOutcome(msg), 'declined');
});

test('ccn when token cvc_check is fail', () => {
  const msg = 'There was an error processing your payment: Your card was declined.';
  assert.equal(resolveOutcome(msg, { cvcCheck: 'fail' }), 'ccn');
});

test('ccn from security code wording', () => {
  assert.equal(resolveOutcome("Your card's security code is incorrect."), 'ccn');
});

test('bodhi legacy generic decline is ccn', () => {
  const msg = 'There was an error processing your payment: Your card was declined.';
  assert.equal(
    resolveOutcome(msg, { cvcCheck: 'unchecked', chargeMessage: msg, legacyGenericCcn: true }),
    'ccn',
  );
});