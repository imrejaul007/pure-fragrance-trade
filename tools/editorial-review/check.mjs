// Run locally with a JSON array on stdin. No records are written or published.
import {readFileSync} from 'node:fs';
import {candidate} from './directory-reconcile.mjs';
const rows=JSON.parse(readFileSync(0,'utf8'));
if(!Array.isArray(rows)||!rows.length)throw Error('Expected a non-empty array');
const asOf=new Date().toISOString().slice(0,10);
const results=rows.map((r,index)=>({index,candidate:candidate(r,asOf)}));
console.log(JSON.stringify({asOf,reviewRequired:true,results},null,2));
if(results.some(x=>!x.candidate))process.exitCode=1;
