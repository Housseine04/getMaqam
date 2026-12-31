import assert from 'node:assert/strict';
import { beforeEach, mock, test } from 'node:test';
import { analyze } from './analyzer.js';

const BUSY = [503, { status: 'error', code: 'busy', message: 'Busy.' }, { 'Retry-After': '3' }];
let requests;

function answers(...list) {
  requests = 0;
  globalThis.fetch = async () => {
    const answer = list[Math.min(requests++, list.length - 1)];
    if (!answer) throw new TypeError('Failed to fetch');
    const [status, body, headers] = answer;
    return new Response(typeof body === 'string' ? body : JSON.stringify(body), { status, headers });
  };
}

async function wait(seconds) {
  for (let i = 0; i < 5; i++) await new Promise(resolve => setImmediate(resolve));
  mock.timers.tick(1000 * seconds);
}

beforeEach(() => {
  mock.timers.reset();
  mock.timers.enable({ apis: ['setTimeout'] });
});

test('gives the answer of the analyzer', async () => {
  answers([200, { status: 'success', results: [] }]);
  assert.deepEqual(await analyze(new Blob()), { status: 'success', results: [], again: false });
});

test('asks a busy analyzer again after the wait it wants', async () => {
  answers(BUSY, [200, { status: 'success' }]);
  const answer = analyze(new Blob());
  await wait(2.9);
  assert.equal(requests, 1);
  await wait(0.1);
  assert.equal((await answer).status, 'success');
});

test('gives up on a busy analyzer, and the take may be sent again', async () => {
  answers(BUSY);
  const answer = analyze(new Blob());
  for (let i = 0; i < 6; i++) await wait(3);
  assert.deepEqual([(await answer).message, (await answer).again, requests], ['Busy.', true, 6]);
});

test('a refused take is not worth sending again', async () => {
  answers([413, { status: 'error', message: 'Too long.' }]);
  assert.deepEqual(await analyze(new Blob()), { status: 'error', message: 'Too long.', again: false });
});

for (const [name, answer] of [['no network', undefined], ['a page from the proxy', [502, '<html>']]]) {
  test(`${name} is told apart from a refusal`, async () => {
    answers(answer);
    const { message, again } = await analyze(new Blob());
    assert.match(message, /did not answer/);
    assert.equal(again, true);
  });
}
