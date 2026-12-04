// Review-only separate Base Sepolia candidate. Never deploy as a production service.
import {makeTestnetApp} from "./testnet_app.ts";
const env=Object.fromEntries(["AE_PAYMENT_TESTNET_ONLY","AE_X402_NETWORK","AE_X402_FACILITATOR","AE_X402_TEST_PAYEE","AE_X402_PRODUCTION_PAYEE"].map(k=>[k,Deno.env.get(k)]));
Deno.serve(makeTestnetApp(env).fetch);
