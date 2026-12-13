import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { healthStatus } = require('../dist/health.js');
const { bootstrapStub } = require('../dist/main.js');

test('health stub reports ok / phase-0', () => {
  assert.deepEqual(healthStatus(), { status: 'ok', service: 'backend', phase: 'phase-0' });
  assert.equal(bootstrapStub(), 'backend:ok:phase-0');
});
