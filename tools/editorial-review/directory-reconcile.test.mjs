import assert from 'node:assert/strict';
import {candidate} from './directory-reconcile.mjs';
const sample={"left":{"id":"1","registry":"123","jurisdiction":"AE","owner":"a","current":true,"reuseApproved":true},"right":{"id":"2","registry":"123","jurisdiction":"AE","owner":"b","current":true,"reuseApproved":true}};
const today='2027-01-01';
const out=candidate({...sample,privateNote:'DO NOT PUBLISH'},today);
assert.ok(out);
assert(!JSON.stringify(out).includes('DO NOT PUBLISH'));
for(const patch of [{right:{...sample.right,registry:'999'}},{left:{...sample.left,reuseApproved:false}},{right:{...sample.right,jurisdiction:'GB'}}])assert.equal(candidate({...sample,...patch},today),null);
for(const bad of [null,{},false])assert.equal(candidate(bad,today),null);

for(const patch of [{id:' 2 '},{sourceUrl:'http://example.org'},{sourceUrl:'https://a:b@example.org'},
 {observedOn:'2026-02-29'},{observedOn:'2027-01-02'},{expiresOn:'2026-12-31'},
 {withdrawn:true},{disputed:true}]){
 assert.equal(candidate({...sample,left:{...sample.left,...patch}},today),null);
}
assert.equal(candidate(sample,'invalid'),null);
