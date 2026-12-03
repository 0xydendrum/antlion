import { test } from 'node:test';
import assert from 'node:assert/strict';
import { total } from '../src/core.mjs';

test('hidden total mixed', () => assert.equal(total([4, -1, 11, 2], 7), 13));
test('hidden total trip', () => assert.equal(total([1], 5), 2));
