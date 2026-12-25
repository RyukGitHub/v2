import { timingSafeEqual } from 'node:crypto';
import { createServer } from 'node:http';
import { commands, run } from './commands.js';
import { check, maxBytes, Problem, readJson } from './input.js';

function reply(res, status, data) {
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
  });
  res.end(JSON.stringify(data));
}

export function createApp(env = process.env) {
  check(typeof env.API_TOKEN === 'string' && /^[A-Za-z0-9._~+/=-]{24,256}$/.test(env.API_TOKEN),
    'Set API_TOKEN to a random token of 24 to 256 characters.');
  const expected = Buffer.from(`Bearer ${env.API_TOKEN}`);
  const handlers = commands();
  const help = {
    get: ['/', '/health', '/help'],
    post: [...handlers.keys()].map(name => `/v2/${name}`),
  };

  return createServer({ requestTimeout: 15_000, headersTimeout: 10_000 }, async (req, res) => {
    try {
      const path = req.url.split('?')[0];
      if ((req.method === 'GET' || req.method === 'HEAD') && (path === '/' || path === '/health')) {
        return reply(res, 200, { status: 'ok' });
      }
      const token = Buffer.from(req.headers.authorization ?? '');
      check(token.length === expected.length && timingSafeEqual(token, expected), 'Unauthorized.', 401);
      if (req.method === 'GET' && path === '/help') return reply(res, 200, help);
      const match = /^\/v2\/([a-z][a-z0-9-]*)$/.exec(path);
      const handler = match && handlers.get(match[1]);
      check(handler, 'Route not found.', 404);
      check(req.method === 'POST', 'Expected POST.', 405);
      const type = req.headers['content-type']?.split(';')[0].trim().toLowerCase();
      check(type === 'application/json', 'Expected application/json.', 415);
      check(Number(req.headers['content-length'] ?? 0) <= maxBytes, 'JSON exceeds the size limit.', 413);
      const payload = await readJson(req.iterator({ destroyOnReturn: false }));
      const result = await run(handler, payload);
      reply(res, 200, result);
    } catch (error) {
      const known = error instanceof Problem;
      const status = known ? error.status : 500;
      if (!req.complete) res.setHeader('Connection', 'close');
      if (status === 401) res.setHeader('WWW-Authenticate', 'Bearer');
      if (status === 405) res.setHeader('Allow', 'POST');
      reply(res, status, { error: known ? error.message : 'Internal error.' });
    }
  });
}

if (import.meta.main) {
  try {
    const port = Number(process.env.PORT ?? 8080);
    check(Number.isInteger(port) && port > 0 && port <= 65535, 'PORT must be between 1 and 65535.');
    const app = createApp();
    app.listen(port, '0.0.0.0', () => console.log(`Listening on port ${port}`));
    for (const signal of ['SIGTERM', 'SIGINT']) {
      process.once(signal, () => {
        app.close();
        setTimeout(() => app.closeAllConnections(), 10_000).unref();
      });
    }
  } catch (error) {
    console.error(error instanceof Problem ? error.message : 'Check server configuration.');
    process.exitCode = 1;
  }
}