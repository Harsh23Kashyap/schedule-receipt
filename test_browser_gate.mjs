import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {reviewReceipt} from './website/gate.mjs';
const study=JSON.parse(readFileSync('website/study.json','utf8'));
let count=0;
for(const collection of Object.values(study.collections))for(const cell of collection.cells){
 const receipt={native:cell.checked.selection.native,candidates:cell.candidates.filter(x=>x.valid).map(x=>({id:x.id,correct:x.valid,rounds:cell.measurements.filter(row=>row.phase==='validation'&&row.candidate===x.id).map(row=>row.times)}))};
 const result=reviewReceipt(JSON.stringify(receipt));
 assert.equal(result.gate,cell.checked.selection.gate);assert.equal(result.mean,cell.checked.selection.mean);assert.equal(result.challenger,cell.checked.selection.challenger);assert.equal(result.challengerRoundWins,cell.checked.selection.challenger_round_wins);assert.equal(result.switched,cell.checked.selection.switched);count++;
}
for(const text of ['null','{}','{"candidates":[]}','bad'])assert.throws(()=>reviewReceipt(text));
const known={native:'n',candidates:[{id:'n',correct:true,rounds:[[100],[100],[100]]},{id:'c',correct:true,rounds:[[95],[95],[95]]}]};
assert.equal(reviewReceipt(JSON.stringify(known)).gate,'c');known.candidates[1].rounds=[[96],[96],[96]];assert.equal(reviewReceipt(JSON.stringify(known)).gate,'n');
console.log(`${count} native receipts match independent Python policy choices; invalid and 5-percent boundary checks pass`);
