// Run with node tests/test_atlas.js. Synthetic Vision landmarks only.
const assert = require("node:assert/strict");
const HandState = require("../src/freefall/atlas/gesture.js");
const DepthGrip = require("../src/freefall/atlas/depth.js");

function pose(gap, x = .5, size = .15) {
  const p = Array.from({length: 21}, () => [0, 0, 0]);
  p[0] = [x, .65, 1];
  p[9] = [x, .65 - size, 1];
  p[5] = [x - size / 3, .65 - size, 1];
  p[17] = [x + size / 3, .65 - size, 1];
  p[6] = [x, .65 - 1.4 * size, 1];
  p[8] = [x, .65 - 2 * size, 1];
  p[4] = [x + gap * size, .65 - 2 * size, 1];
  return p;
}

function pinch(gap, move = 0) {
  const hand = new HandState();
  const frames = [pose(.7), pose(.7), pose(gap), pose(gap), pose(gap, .5 + move), pose(.7)];
  return frames.flatMap((p, i) => hand.feed(p, 1, i * 80).events);
}

assert.deepEqual(pinch(.2), []);
assert.deepEqual(pinch(.04), ["click"]);
assert.deepEqual(pinch(.04, .1), ["rotate"]);

const pair = new DepthGrip();
const grip = (size, time) => pair.feed([pose(.04, .3, size), pose(.04, .7, size)], 1, time);
grip(.15, 0);
grip(.15, 50);
assert.equal(grip(.15, 100).locked, true);
assert.ok(grip(.12, 150).delta > 0);
assert.ok(grip(.19, 200).delta < 0);
const drop = pair.feed([pose(.04)], 1, 250);
assert.equal(drop.block, true);
assert.equal(drop.delta, 0);
