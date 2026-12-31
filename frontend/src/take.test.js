import assert from 'node:assert/strict';
import { beforeEach, mock, test } from 'node:test';
import { LONGEST, record } from './take.js';

let microphone; // { open, fail, track }

beforeEach(() => {
  mock.timers.reset();
  mock.timers.enable({ apis: ['setTimeout', 'Date'] });
  const track = { live: true, stop() { this.live = false; } };
  const stream = { getTracks: () => [track] };
  const opened = Promise.withResolvers();
  microphone = { track, open: () => opened.resolve(stream), fail: opened.reject };
  define('navigator', { mediaDevices: { getUserMedia: () => opened.promise } });
  define('AudioContext', class {
    createAnalyser = () => ({});
    createMediaStreamSource = () => ({ connect() {} });
    close() {}
  });
  define('MediaRecorder', class {
    static last;
    state = 'inactive';
    constructor() { MediaRecorder.last = this; }
    start() { this.state = 'recording'; }
    stop() {
      this.state = 'inactive';
      this.ondataavailable({ data: 'sound' });
      this.onstop();
    }
  });
});

const define = (name, value) => Object.defineProperty(globalThis, name, { value, configurable: true, writable: true });
const settle = () => new Promise(resolve => setImmediate(resolve));

function start() {
  const seen = { started: 0, ended: [], errors: [] };
  const take = record({
    onStart: () => seen.started++,
    onEnd: (sound, seconds) => seen.ended.push([sound.size, seconds]),
    onError: error => seen.errors.push(error.message),
  });
  return { take, seen };
}

test('a stopped take gives its sound and its length, and closes the microphone', async () => {
  const { take, seen } = start();
  microphone.open();
  await settle();
  mock.timers.tick(12_000);
  take.stop();
  assert.deepEqual(seen, { started: 1, ended: [['sound'.length, 12]], errors: [] });
  assert.equal(microphone.track.live, false);
});

test('a dropped take closes the microphone and never ends', async () => {
  const { take, seen } = start();
  microphone.open();
  await settle();
  take.drop();
  assert.deepEqual(seen.ended, []);
  assert.equal(microphone.track.live, false);
});

test('a take dropped while the microphone opens records nothing', async () => {
  const { take, seen } = start();
  take.drop();
  microphone.open();
  await settle();
  mock.timers.tick(LONGEST * 1000);
  assert.deepEqual(seen, { started: 0, ended: [], errors: [] });
  assert.equal(microphone.track.live, false);
});

test('a take ends by itself just before the limit', async () => {
  const { seen } = start();
  microphone.open();
  await settle();
  mock.timers.tick((LONGEST - 1) * 1000 - 1);
  assert.deepEqual(seen.ended, []);
  mock.timers.tick(1);
  assert.deepEqual(seen.ended, [['sound'.length, LONGEST - 1]]);
});

test('a take whose microphone went away is kept', async () => {
  const { seen } = start();
  microphone.open();
  await settle();
  mock.timers.tick(20_000);
  MediaRecorder.last.stop(); // as the browser does
  assert.deepEqual(seen.ended, [['sound'.length, 20]]);
});

test('a refused microphone is an error, unless the take was dropped', async () => {
  const kept = start();
  const dropped = start();
  dropped.take.drop();
  microphone.fail(new Error('denied'));
  await settle();
  assert.deepEqual(kept.seen.errors, ['denied']);
  assert.deepEqual(dropped.seen.errors, []);
});

test('a browser that cannot record closes the microphone', async () => {
  define('MediaRecorder', undefined);
  const { seen } = start();
  microphone.open();
  await settle();
  assert.equal(seen.errors.length, 1);
  assert.equal(microphone.track.live, false);
});
