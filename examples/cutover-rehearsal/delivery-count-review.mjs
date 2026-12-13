// Synthetic review only. Run: node delivery-count-review.mjs
// No environment variables, network, customer data, or production integrations.
import assert from 'node:assert/strict';

const expectedOrders = ['DEMO-318', 'DEMO-319'];
const canonicalOrders = [...expectedOrders];
const delivery = (order, acceptanceId, step, observation = 'acknowledged') =>
  ({ order, type: 'order-confirmation', acceptanceId, step, observation });

const other = delivery('DEMO-319', 'sink-2', 'new');
const lost = delivery('DEMO-318', 'sink-1', 'old', 'timeout-after-accept');
const cases = [
  { id: 'lost-ack-retried-without-second-acceptance', receipts: [lost, other],
    attempts: 3, shouldPass: true },
  { id: 'parallel-duplicate', receipts: [lost, other, delivery('DEMO-318', 'sink-3', 'new')],
    attempts: 3, shouldPass: false },
  { id: 'delayed-replay-accepted-again', receipts: [lost, other, delivery('DEMO-318', 'sink-4', 'replay')],
    attempts: 3, shouldPass: false },
  { id: 'unrelated-order-missing', receipts: [lost], attempts: 2, shouldPass: false },
];

// Inputs are fictional receiver-side acceptance receipts, not workflow attempts.
// The same receipt appearing twice in a snapshot is one acceptance; different
// receipt IDs are two acceptances even if the business identifiers are equal.
function reconcile(orders, receipts) {
  const pairs = new Map();
  const receiptKeys = new Map();
  for (const row of receipts) {
    if (!orders.includes(row.order) || row.type !== 'order-confirmation' || !row.acceptanceId) return false;
    const pair = JSON.stringify([row.order, row.type]);
    if (receiptKeys.has(row.acceptanceId)) {
      if (receiptKeys.get(row.acceptanceId) !== pair) return false;
      continue;
    }
    receiptKeys.set(row.acceptanceId, pair);
    pairs.set(pair, (pairs.get(pair) ?? 0) + 1);
  }
  return orders.every(order => pairs.get(JSON.stringify([order, 'order-confirmation'])) === 1);
}

const result = cases.map(c => {
  assert.deepEqual(canonicalOrders, expectedOrders); // Row-only control always passes.
  const pass = reconcile(expectedOrders, c.receipts);
  assert.equal(pass, c.shouldPass, c.id);
  return { case: c.id, rows_match: true, attempts: c.attempts, accepted: c.receipts.length,
    decision: pass ? 'PASS' : 'HOLD' };
});
assert.equal(reconcile(expectedOrders, [lost, { ...lost }, other]), true);
assert.equal(reconcile(expectedOrders, [lost, { ...other, acceptanceId: lost.acceptanceId }]), false);
console.log(JSON.stringify({ synthetic: true, assertions: 6, results: result }, null, 2));
