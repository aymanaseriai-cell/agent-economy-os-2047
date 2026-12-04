// Review-only separate Base Sepolia candidate. Never deploy as a production service.
import {Hono} from "npm:hono@4.9.9";
import {paymentMiddleware} from "npm:@x402/hono@2.28.0";
import {x402ResourceServer,HTTPFacilitatorClient} from "npm:@x402/core@2.28.0/server";
import {ExactEvmScheme} from "npm:@x402/evm@2.28.0/exact/server";
import {testnetConfig} from "./testnet_config.mjs";
const config=testnetConfig(Object.fromEntries(["AE_PAYMENT_TESTNET_ONLY","AE_X402_NETWORK","AE_X402_FACILITATOR","AE_X402_TEST_PAYEE","AE_X402_PRODUCTION_PAYEE"].map(k=>[k,Deno.env.get(k)])));
const app=new Hono();
app.use("*",async(c,next)=>{c.header("Cache-Control","no-store");await next();});
app.get("/health",c=>c.json({testnet_only:true,network:config.network,payment_release_authorized:false}));
const server=new x402ResourceServer(new HTTPFacilitatorClient({url:config.facilitator})).register(config.network,new ExactEvmScheme());
app.use(paymentMiddleware({"GET /testnet/sample":{accepts:{scheme:"exact",network:config.network,payTo:config.payTo,price:config.price},description:"TESTNET ONLY: synthetic sample",mimeType:"application/json"}},server));
app.get("/testnet/sample",c=>c.json({synthetic:true,testnet_only:true,commercial_revenue:false,payment_release_authorized:false}));
Deno.serve(app.fetch);
