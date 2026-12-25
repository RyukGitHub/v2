import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { once } from 'node:events';
import { readFile } from 'node:fs/promises';
import { after, before, describe, test } from 'node:test';

// Only localhost requests use the real fetch. Provider calls are intercepted.
const localFetch = globalThis.fetch;
let providerRequests = 0;
globalThis.fetch = async () => {
  providerRequests++;
  return Response.json([['Hola', 'en']]);
};
after(() => { globalThis.fetch = localFetch; });

const { commands } = await import('../src/commands.js');
const utilities = await import('../src/utilities.js');
const { createApp } = await import('../src/server.js');

test('removed provider is absent from exports and command registration', () => {
  assert.equal('createTranslator' in utilities, false);
  assert.equal(commands().has('translate'), false);
  assert.equal(commands().has('lyrics'), false);
  assert.equal(commands().has('lyrics-fetch'), false);
  assert.equal('findLyrics' in utilities, false);
  assert.equal('fetchLyrics' in utilities, false);
  assert.equal('lookupIpReputation' in utilities, false);
  assert.equal(commands().has('ip-reputation'), false);
  assert.equal('createPasteStore' in utilities, false);
  assert.equal(commands().has('pastes'), false);
  assert.equal(commands().has('ip'), false);
  assert.equal(commands().has('parse-cards'), false);
  assert.equal('inspectIp' in utilities, false);
});

describe('removed HTTP feature', () => {
  const token = randomUUID();
  const app = createApp({
    API_TOKEN: token,
    // Old environment settings must not reactivate the removed feature.
    LIBRETRANSLATE_URL: 'invalid-old-setting',
    LIBRETRANSLATE_API_KEY: 'unused-test-value',
  });
  let base;
  before(async () => {
    app.listen(0, '127.0.0.1');
    await once(app, 'listening');
    base = `http://127.0.0.1:${app.address().port}`;
  });
  after(async () => {
    const closed = once(app, 'close');
    app.close();
    app.closeAllConnections();
    await closed;
  });

  for (const text of ['Hello', 'Tea & coffee + cake']) {
    test(`rejects the old route for ${JSON.stringify(text)} without contacting a provider`, async () => {
      const response = await localFetch(base + '/v2/translate', {
        method: 'POST',
        headers: { authorization: `Bearer ${token}`, 'content-type': 'application/json' },
        body: JSON.stringify({ text, source: 'auto', target: 'es' }),
      });
      assert.equal(response.status, 404);
      assert.deepEqual(await response.json(), { error: 'Route not found.' });
      assert.equal(providerRequests, 0);
    });
  }

  test('help contains neither the removed route nor its capability flag', async () => {
    const response = await localFetch(base + '/help', { headers: { authorization: `Bearer ${token}` } });
    assert.equal(response.status, 200);
    const help = await response.json();
    assert.equal(help.post.includes('/v2/translate'), false);
    assert.equal(Object.hasOwn(help, 'translationEnabled'), false);
    assert.equal(providerRequests, 0);
  });

  test('rejects removed paste routes', async () => {
    const headers = { authorization: `Bearer ${token}`, 'content-type': 'application/json' };
    const response = await localFetch(base + '/v2/pastes', {
      method: 'POST',
      headers,
      body: JSON.stringify({ text: 'Tea & coffee + cake' }),
    });
    assert.equal(response.status, 404);
    assert.deepEqual(await response.json(), { error: 'Route not found.' });
    assert.equal(providerRequests, 0);
  });
});

test('CLI rejects the removed command for both earlier examples', () => {
  for (const text of ['Hello', 'Tea & coffee + cake']) {
    const result = spawnSync(process.execPath, ['--input-type=module', '-e', `
      globalThis.fetch = () => { throw new Error('Unexpected provider request'); };
      process.argv = [process.execPath, 'src/cli.js', 'translate'];
      await import('./src/cli.js');
    `], {
      cwd: new URL('..', import.meta.url),
      input: JSON.stringify({ text, target: 'es' }), encoding: 'utf8', env: {},
    });
    assert.equal(result.status, 1, result.stderr);
    assert.match(result.stderr, /Usage:/);
    assert.doesNotMatch(result.stderr, /Unexpected provider request/);
    assert.equal(result.stdout, '');
  }
});

test('deployment settings and user documentation have no removed feature references', async () => {
  for (const filename of ['render.yaml', 'README.md', 'config.example.yml']) {
    const text = await readFile(new URL('../' + filename, import.meta.url), 'utf8');
    assert.doesNotMatch(text, /translat|LIBRE|\.tr\b|lyrics|\.eval\b|songlyrics|fraudchkip|ip-reputation|fraud.score|\.paste\b|hastebin|\/v2\/pastes|parse-cards|POST \/v2\/ip\b/i, filename);
  }
});
