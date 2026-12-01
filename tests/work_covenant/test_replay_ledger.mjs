import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,rmSync,writeFileSync,symlinkSync,renameSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawn} from 'node:child_process';
import {initializeReplayLedger,openReplayLedger} from '../../services/agent-work-covenant-2047/replay-ledger.mjs';
const key='a'.repeat(64), expiry='2026-11-19T12:05:00Z', later='2026-11-20T12:05:00Z';
function fixture(t){const dir=mkdtempSync(join(tmpdir(),'replay91-'));t.after(()=>rmSync(dir,{recursive:true,force:true}));return join(dir,'ledger.sqlite');}
const moduleURL=new URL('../../services/agent-work-covenant-2047/replay-ledger.mjs',import.meta.url).href;
function worker(path,crash=false){return new Promise((resolve,reject)=>{
  const code=`import {openReplayLedger} from ${JSON.stringify(moduleURL)};const l=openReplayLedger(process.argv[1]);const ok=l.reserveReplayKey(${JSON.stringify(key)},${JSON.stringify(expiry)});if(process.argv[2]==='crash'&&ok)process.kill(process.pid,'SIGKILL');console.log(ok?'yes':'no');l.close();`;
  const p=spawn(process.execPath,['--input-type=module','-e',code,path,crash?'crash':'normal'],{stdio:['ignore','pipe','pipe']});let out='',err='';const timer=setTimeout(()=>p.kill('SIGKILL'),12000);p.stdout.on('data',b=>out+=b);p.stderr.on('data',b=>err+=b);p.on('error',e=>{clearTimeout(timer);reject(e)});p.on('close',(status,signal)=>{clearTimeout(timer);if(crash&&signal==='SIGKILL')resolve('crashed');else if(status===0)resolve(out.trim());else reject(Error(err||String(status)));});});}
test('explicit bootstrap and no reset',t=>{const path=fixture(t);assert.throws(()=>openReplayLedger(path));initializeReplayLedger(path);assert.throws(()=>initializeReplayLedger(path));const l=openReplayLedger(path);try{assert.equal(l.reserveReplayKey(key,expiry),true);assert.equal(l.reserveReplayKey(key,later),false);}finally{l.close();}});
test('persist across close and reopen, including later expiration',t=>{const path=fixture(t);initializeReplayLedger(path);let l=openReplayLedger(path);assert.equal(l.reserveReplayKey(key,expiry),true);l.close();l=openReplayLedger(path);try{assert.equal(l.reserveReplayKey(key,later),false);assert.equal(l.reserveReplayKey('b'.repeat(64),later),true);}finally{l.close();}});
test('eight separate processes compete for one durable claim',async t=>{const path=fixture(t);initializeReplayLedger(path);const results=await Promise.all(Array.from({length:8},()=>worker(path)));assert.equal(results.filter(x=>x==='yes').length,1);assert.equal(results.filter(x=>x==='no').length,7);});
test('committed claim survives abrupt process termination',async t=>{const path=fixture(t);initializeReplayLedger(path);assert.equal(await worker(path,true),'crashed');assert.equal(await worker(path),'no');});
test('missing or corrupt ledger fails closed, no auto recreation',t=>{const path=fixture(t);initializeReplayLedger(path);renameSync(path,path+'.moved');assert.throws(()=>openReplayLedger(path));writeFileSync(path,'not a database',{mode:0o600});assert.throws(()=>openReplayLedger(path));});
test('reject invalid claims and symlink ledger paths',t=>{const path=fixture(t);initializeReplayLedger(path);const l=openReplayLedger(path);try{assert.throws(()=>l.reserveReplayKey('bad',expiry));assert.throws(()=>l.reserveReplayKey(key,'2026-02-30T12:05:00Z'));assert.equal(l.reserveReplayKey(key,expiry),true);}finally{l.close();}symlinkSync(path,path+'.alias');assert.throws(()=>openReplayLedger(path+'.alias'));});
test('review rollback keeps ledger; re-enable rejects prior evidence',t=>{const path=fixture(t);initializeReplayLedger(path);let l=openReplayLedger(path);assert.equal(l.reserveReplayKey(key,expiry),true);l.close(); // Disable review feature, do not delete or restore older ledger.
 l=openReplayLedger(path);try{assert.equal(l.reserveReplayKey(key,later),false);}finally{l.close();}});
