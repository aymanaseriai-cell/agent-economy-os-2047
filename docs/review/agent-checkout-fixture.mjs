// Offline demonstration only: fake actors, receipts and credits, no network or wallets.
// Processes a trusted fixture, never a buyer-submitted payment claim.
// In-memory maps are NOT durable. Real deployments require a verified settlement provider,
// transactionally unique order and receipt IDs, authentication, and explicit release approval.
function fixtureCheckout() {
  const orders = new Map([
    ["demo-order-a", { buyer:"fictional-company", amount:5, unit:"DEMO_CREDIT", recipient:"demo-recipient" }],
    ["demo-order-b", { buyer:"fictional-company", amount:5, unit:"DEMO_CREDIT", recipient:"demo-recipient" }]
  ]);
  const issued = new Map(), usedReceipts = new Set();
  return {
    // A trusted mock verifier must supply this evidence. Do not wire this sample to buyer requests.
    deliver(orderId, actor, evidence) {
      const order = orders.get(orderId);
      if (!order || actor?.buyer !== order.buyer || actor?.authorized !== true) return {status:"DENIED"};
      if (issued.has(orderId)) return issued.get(orderId);
      if (!evidence || evidence.source !== "trusted-fixture" || evidence.status !== "FINAL" || typeof evidence.id !== "string" || !evidence.id) return {status:"WAITING"};
      if (evidence.orderId !== orderId || evidence.amount !== order.amount || evidence.unit !== order.unit || evidence.recipient !== order.recipient || usedReceipts.has(evidence.id)) return {status:"DENIED"};
      const result = Object.freeze({status:"DELIVERED", reportId:`synthetic-report:${orderId}`});
      usedReceipts.add(evidence.id);
      issued.set(orderId,result);
      return result;
    },
    count() { return issued.size; }
  };
}

function testFixtureCheckout() {
  const g=fixtureCheckout(), a="demo-order-a", b="demo-order-b";
  const buyer={buyer:"fictional-company",authorized:true};
  const e={source:"trusted-fixture",id:"fictional-receipt",orderId:a,status:"FINAL",amount:5,unit:"DEMO_CREDIT",recipient:"demo-recipient"};
  const same=(x,y)=>{if(x!==y)throw Error(`Expected ${y}, got ${x}`);};
  same(g.deliver(a,buyer,null).status,"WAITING");
  same(g.deliver(a,buyer,{...e,status:"PENDING"}).status,"WAITING");
  same(g.deliver(a,buyer,{...e,recipient:"other-fixture"}).status,"DENIED");
  same(g.deliver(a,buyer,{...e,amount:4}).status,"DENIED");
  same(g.deliver(a,buyer,{...e,source:"untrusted-fixture"}).status,"WAITING");
  same(g.deliver(a,{...buyer,authorized:false},e).status,"DENIED");
  const first=g.deliver(a,buyer,e);
  same(first.status,"DELIVERED");
  same(g.deliver(a,buyer,e),first);
  same(g.deliver(b,buyer,{...e,orderId:b}).status,"DENIED");
  same(g.deliver(a,{buyer:"other-fixture",authorized:true},e).status,"DENIED");
  same(g.count(),1);
  return 11;
}

console.log(`Passed ${testFixtureCheckout()} offline assertions.`);
