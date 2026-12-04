// Commercial-hold review candidate. Historical x402 implementation remains in Git history.
// Do not deploy or enable paid settlement until the independent release gate is satisfied.
import {heldHandler} from "./held_handler.mjs";
Deno.serve(heldHandler);
