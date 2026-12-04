import test from "node:test";
import assert from "node:assert/strict";
import {testnetConfig,TEST_NETWORK,TEST_FACILITATOR,ALTERNATE_TEST_FACILITATOR} from "../../services/agent-bounty-truth-gate/testnet_config.mjs";
const good={AE_PAYMENT_TESTNET_ONLY:"true",AE_X402_NETWORK:TEST_NETWORK,AE_X402_FACILITATOR:TEST_FACILITATOR,AE_X402_TEST_PAYEE:"0x"+"a".repeat(40),AE_X402_PRODUCTION_PAYEE:"0x"+"b".repeat(40)};
test("isolated testnet configuration",()=>{const c=testnetConfig(good);assert.equal(c.network,"eip155:84532");assert.equal(c.payment_release_authorized,false);assert.equal(c.testnet_only,true);assert.ok(Object.isFrozen(c));});
for(const [name,overrides] of [
 ["disabled",{AE_PAYMENT_TESTNET_ONLY:"false"}],
 ["missing opt in",{AE_PAYMENT_TESTNET_ONLY:undefined}],
 ["mainnet",{AE_X402_NETWORK:"eip155:8453"}],
 ["wrong facilitator",{AE_X402_FACILITATOR:"https://facilitator.payai.network"}],
 ["missing test wallet",{AE_X402_TEST_PAYEE:undefined}],
 ["missing production pin",{AE_X402_PRODUCTION_PAYEE:undefined}],
 ["zero address",{AE_X402_TEST_PAYEE:"0x"+"0".repeat(40)}],
 ["same wallet",{AE_X402_TEST_PAYEE:"0x"+"B".repeat(40)}]
])test("reject "+name,()=>assert.throws(()=>testnetConfig({...good,...overrides})));

test("explicit independent testnet facilitator selection",()=>{const c=testnetConfig({...good,AE_X402_FACILITATOR:ALTERNATE_TEST_FACILITATOR});assert.equal(c.facilitator,"https://facilitator.x402.rs");assert.equal(c.network,TEST_NETWORK);assert.equal(c.payment_release_authorized,false);});
test("no implicit fallback if facilitator is missing",()=>assert.throws(()=>testnetConfig({...good,AE_X402_FACILITATOR:undefined})));
test("reject lookalike facilitator hostname",()=>assert.throws(()=>testnetConfig({...good,AE_X402_FACILITATOR:"https://facilitator.x402.rs.example.invalid"})));
test("alternate facilitator cannot authorize mainnet",()=>assert.throws(()=>testnetConfig({...good,AE_X402_FACILITATOR:ALTERNATE_TEST_FACILITATOR,AE_X402_NETWORK:"eip155:8453"})));
