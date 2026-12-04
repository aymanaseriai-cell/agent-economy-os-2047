// Isolated x402 testnet configuration. Never a production release authorization.
export const TEST_NETWORK="eip155:84532";
export const TEST_FACILITATOR="https://x402.org/facilitator";
export function testnetConfig(env){
 if(!env||env.AE_PAYMENT_TESTNET_ONLY!=="true")throw Error("testnet_not_enabled");
 if(env.AE_X402_NETWORK!==TEST_NETWORK)throw Error("testnet_network_required");
 if(env.AE_X402_FACILITATOR!==TEST_FACILITATOR)throw Error("testnet_facilitator_required");
 const address=env.AE_X402_TEST_PAYEE;
 const production=env.AE_X402_PRODUCTION_PAYEE;
 const valid=x=>typeof x==="string"&&/^0x[0-9a-f]{40}$/i.test(x)&&!/^0x0{40}$/i.test(x);
 if(!valid(address)||!valid(production)||address.toLowerCase()===production.toLowerCase())throw Error("distinct_test_payee_required");
 return Object.freeze({network:TEST_NETWORK,facilitator:TEST_FACILITATOR,payTo:address,price:"$0.005",testnet_only:true,payment_release_authorized:false});
}
