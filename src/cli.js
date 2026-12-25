import { createReadStream } from 'node:fs';
import { commands, run } from './commands.js';
import { check, Problem, readJson } from './input.js';

async function main([command, file = '-', ...rest]) {
  const handlers = commands();
  const usage = `Usage: node src/cli.js <${[...handlers.keys()].join('|')}> [file.json|-]`;
  if (!command || command === '--help' || command === 'help') {
    console.log(usage);
    return;
  }
  check(handlers.has(command) && rest.length === 0, usage);
  const payload = await readJson(file === '-' ? process.stdin : createReadStream(file));
  const result = await run(handlers.get(command), payload);
  console.log(JSON.stringify(result, null, 2));
}

main(process.argv.slice(2)).catch(error => {
  console.error(error instanceof Problem ? error.message : 'Could not read input or run command.');
  process.exitCode = 1;
});
