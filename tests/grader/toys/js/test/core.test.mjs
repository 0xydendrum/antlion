import { test } from 'node:test';
import assert from 'node:assert/strict';
import { clamp, total } from '../src/core.mjs';

test('clamp inside', () => assert.equal(clamp(5, 0, 10), 5));
test('clamp low', () => assert.equal(clamp(-3, 0, 10), 0));
test('clamp high', () => assert.equal(clamp(15, 0, 10), 10));
test('total basic', () => assert.equal(total([1, 2, 3], 10), 6));
test('total clipped', () => assert.equal(total([-5, 20, 3], 10), 13));
test('total empty', () => assert.equal(total([], 10), 0));
