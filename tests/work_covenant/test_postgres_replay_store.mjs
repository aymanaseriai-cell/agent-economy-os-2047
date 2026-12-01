import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createPostgresReplayStore} from '../../services/agent-work-covenant-2047/postgres-replay-store.mjs';
const key='a'.repeat(64), expiry='2026-11-19T12:05:00Z';
function fixture({reserved=true,fail,malformed=false}={}){
 const calls=[];let released;
 const client={async query(q,params){calls.push([q,params]);if(q===fail)throw Error('connection failure');if(q.startsWith('SELECT'))return {rows:malformed?[{reserved:'true'}]:[{reserved}]};return {command:q};},release(destroy){released=destroy;}};
 return {calls,get released(){return released;},reserve:createPostgresReplayStore({connect:async()=>client})};
}
test('returns true only after committed parameterized insert',async()=>{const f=fixture();assert.equal(await f.reserve(key,expiry),true);assert.deepEqual(f.calls[3][1],[key,expiry]);assert.equal(f.calls[4][0],'COMMIT');assert.equal(f.released,false);});
test('duplicate returns false after commit',async()=>{const f=fixture({reserved:false});assert.equal(await f.reserve(key,expiry),false);assert.equal(f.released,false);});
test('ambiguous commit fails closed and destroys connection',async()=>{const f=fixture({fail:'COMMIT'});await assert.rejects(f.reserve(key,expiry));assert.equal(f.released,true);});
test('malformed response never commits',async()=>{const f=fixture({malformed:true});await assert.rejects(f.reserve(key,expiry));assert.equal(f.calls.some(([q])=>q==='COMMIT'),false);assert.equal(f.released,true);});
test('rejects invalid inputs before connecting',async()=>{const f=fixture();await assert.rejects(f.reserve('bad',expiry));await assert.rejects(f.reserve(key,'2026-02-30T12:05:00Z'));assert.equal(f.calls.length,0);});
test('unavailable pool fails closed',async()=>{const reserve=createPostgresReplayStore({connect:async()=>{throw Error('offline')}});await assert.rejects(reserve(key,expiry));});
