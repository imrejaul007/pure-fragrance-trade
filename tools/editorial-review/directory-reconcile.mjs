// Offline editorial check. A candidate still requires human review.
const filled=x=>typeof x==='string'&&x.trim().length>0;
const date=x=>filled(x)&&/^\d{4}-\d{2}-\d{2}$/.test(x)&&Number.isFinite(Date.parse(x))&&new Date(x).toISOString().slice(0,10)===x;
const source=x=>{try{const url=new URL(x);return url.protocol==='https:'&&!url.username&&!url.password}catch{return false}};
function project(r,asOf){
 if(!date(asOf))return null;
 const a=r.left,b=r.right;
 if(!a||!b||![a,b].every(x=>filled(x.id)&&filled(x.owner)&&filled(x.registry)&&filled(x.jurisdiction)&&x.reuseApproved===true&&x.current===true))return null;
 if(a.id.trim()===b.id.trim())return null;
 for(const row of [a,b]){
  if('sourceUrl' in row&&(!filled(row.sourceUrl)||!source(row.sourceUrl)))return null;
  if('observedOn' in row&&(!date(row.observedOn)||row.observedOn>asOf))return null;
  if('expiresOn' in row&&(!date(row.expiresOn)||row.expiresOn<asOf))return null;
  if(row.disputed===true||row.withdrawn===true)return null;
 }
 if(a.registry!==b.registry||a.jurisdiction!==b.jurisdiction)return null;
 return {leftId:a.id,rightId:b.id,action:'review alias',owners:[a.owner,b.owner]}
}
export function candidate(input,asOf){
 if(!input||typeof input!=='object')return null;
 return project(input,asOf);
}
