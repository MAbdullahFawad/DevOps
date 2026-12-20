import assert from 'node:assert/strict';
import {percent} from './src/metrics.ts';
assert.equal(percent(0.86483),'86.48%');
assert.equal(percent(0),'0.00%');
