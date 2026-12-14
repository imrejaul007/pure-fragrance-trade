'use strict';
const one=(s,x=document)=>x.querySelector(s), all=(s,x=document)=>Array.from(x.querySelectorAll(s));
const route=location.pathname.replace(/\/$/,'')||'/', params=new URLSearchParams(location.search);
const remember=(k,v)=>{try{localStorage.setItem('directory-'+k,v);return true}catch{return false}};
const recall=k=>{try{return localStorage.getItem('directory-'+k)}catch{return null}};
const theme=one('#theme-toggle');
theme.checked=document.documentElement.dataset.theme==='emerald';
theme.onchange=()=>{document.documentElement.dataset.theme=theme.checked?'emerald':'dim';remember('theme',document.documentElement.dataset.theme)};
for(const a of all('.nav-link'))if(a.pathname===route)a.classList.add('nav-active');
const toggle=one('.navbar [role=button]');
const menu=toggle.parentNode;
toggle.onclick=()=>menu.classList.toggle('open');
toggle.onkeydown=e=>{if([' ','Enter'].includes(e.key)){e.preventDefault();toggle.click()}};
document.addEventListener('click',e=>{if(!menu.contains(e.target))menu.classList.remove('open')});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){menu.classList.remove('open');document.activeElement.blur()}});
for(const size of all('.size-tab')){
 if(size.value===recall('size')&&!size.disabled&&size.getClientRects().length)size.checked=true;
 size.onchange=()=>remember('size',size.value);
}
const search=one('#price-search-q');
if(search){
 const box=one('#search-suggest');let index=-1,entries=[];
 function suggest(){
  const term=search.value.trim().toLowerCase();box.replaceChildren();index=-1;
  if(!term)return;
  const list=document.createElement('ul');list.className='menu bg-base-100 rounded-box shadow-lg border border-base-300 w-full p-2';
  const matches=entries.filter(([k,[n]])=>n.toLowerCase().includes(term)).sort((a,b)=>Number(b[1][0].toLowerCase().startsWith(term))-Number(a[1][0].toLowerCase().startsWith(term)));
  for(const [k,[n,kind,price]] of matches.slice(0,6)){
   const li=document.createElement('li'),a=document.createElement('a'),span=document.createElement('span');a.href=k;a.textContent=n;a.className='flex justify-between';span.className='text-xs';span.textContent=kind.split('·').pop()+' · '+price+'/oz';a.append(span);li.append(a);list.append(li);
  }
  const more=document.createElement('li'),link=document.createElement('a');link.href=matches.length?'/oils?q='+encodeURIComponent(term):'/oils';link.textContent=matches.length?'See all matches':'No matches · Browse all scents';more.append(link);list.append(more);box.append(list)
 }
 fetch('/oils.json').then(r=>r.json()).then(r=>{entries=Object.entries(r);if(document.activeElement===search)suggest()}).catch(()=>{});
 search.onfocus=search.oninput=suggest;
 search.addEventListener('blur',()=>setTimeout(()=>{if(!box.contains(document.activeElement))box.replaceChildren()},180));
 search.onkeydown=e=>{const a=all('a',box);if(!a.length)return;
  if(e.key==='Escape')box.replaceChildren();
  if(['ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();index=(index+(e.key==='ArrowDown'?1:-1)+a.length)%a.length;a.forEach((v,j)=>v.setAttribute('aria-selected',String(j===index)))}
 };
 search.form.onsubmit=ev=>{const links=all('a',box);if(links.length>1||index===0){ev.preventDefault();location.assign(links[Math.max(index,0)].href)}}
}
if(route==='/oils'){
 const q=one('#oils-q');q.value=params.get('q')||'';
 function filter(){let n=0;for(const item of all('[data-oil]')){item.hidden=!item.dataset.oil.includes(q.value.trim().toLowerCase());if(!item.hidden)n++}one('#empty').hidden=n>0}
 q.oninput=filter;filter()
}
if(route==='/suppliers'){
 const f=one('main form'),items=all('[data-country]'),recent=params.get('sort')==='newest',verified=params.get('filter')==='verified';
 for(const key of ['q','scent','country'])f.elements[key].value=params.get(key)||'';
 if(recent){const parent=items[0].parentNode;items.sort((a,b)=>b.dataset.date.localeCompare(a.dataset.date)).forEach(el=>{parent.append(el);let v=document.createElement('div');v.className='text-xs mt-2';v.textContent='Checked '+el.dataset.date;one('.card-body',el).append(v)})}
 function filter(){
  const {q,scent,country}=Object.fromEntries(new FormData(f));let n=0;
  for(const el of items){const d=el.dataset;el.hidden=!!((verified&&!d.date)||(country&&d.country!==country)||(scent&&!d.families.split(' ').includes(scent))||!q.trim().toLowerCase().split(/\s+/).every(v=>d.keywords.includes(v)));if(!el.hidden)n++}
  one('#found').textContent=n+' supplier'+(n===1?'':'s')+' found'+(recent?' · Latest verification first':'')+(verified?' · Verified only':'');
 }
 f.oninput=filter;f.onsubmit=e=>{e.preventDefault();const sp=new URLSearchParams(new FormData(f));if(recent)sp.set('sort','newest');if(verified)sp.set('filter','verified');history.replaceState({},'',route+'?'+sp);filter()};filter()
}
if(one('#product')){
 const [product,amount,unit,load,density]=['product','amount','unit','load','density'].map(k=>one('#'+k));
 function calc(){
  const vol=unit.selectedOptions[0].textContent.trim()==='ml',d=product.selectedOptions[0].dataset;
  one('#density-wrap').hidden=!vol;
  const g=+amount.value*+unit.value*(vol?+density.value:1)*+load.value/100;
  const ok=Number.isFinite(g)&&g>0&&+load.value>0&&+load.value<=100&&+amount.value>0;
  one('#result-g').textContent=ok?Number(g.toFixed(3))+' g':'—';
  one('#result-oz').textContent=ok?(g/28.349523125).toFixed(2)+' oz':'—';
  one('#result-note').textContent=!ok?'Enter positive quantities and a percentage up to 100.':(+load.value<+d.min?'Below':+load.value>+d.max?'Above':'Within')+' the '+d.min+'–'+d.max+'% reference range.';
 }
 function reset(){const d=product.selectedOptions[0].dataset;load.value=d.load;one('#base-label').textContent=d.base;one('#range-hint').textContent='Example range '+d.min+'–'+d.max+'%';calc()}
 product.onchange=one('#reset-load').onclick=reset;amount.oninput=unit.onchange=load.oninput=density.oninput=calc;reset()
}
if(one('#batch')){
 const b=one('#batch');b.oninput=()=>all('[data-share]').forEach(t=>t.textContent=b.value>0&&b.validity.valid?Number((b.value*t.dataset.share/100).toFixed(4))+' g':'—')
}
if(one('#copy-badge'))one('#copy-badge').onclick=async e=>{
 const el=one('#badge-snippet'),b=e.currentTarget;el.select();try{await navigator.clipboard.writeText(el.value);b.textContent='Copied'}catch{b.textContent='Selected · Copy manually'}
};
if(params.has('tier'))for(const r of all('input[name=plan]'))r.checked=r.value===params.get('tier');
const drafts=()=>JSON.parse(recall('drafts')||'[]');
for(const f of all('form[data-draft]')){
 f.onsubmit=e=>{
  e.preventDefault();const fields=Object.fromEntries(new FormData(f));if(f.dataset.draft!=='/suppliers/claim')delete fields.website;delete fields.fax_number;
  const item={date:new Date().toISOString(),type:f.dataset.draft,page:route,fields};
  const ok=remember('drafts',JSON.stringify([item,...drafts()]));const msg=one('[role=status]',f);
  msg.textContent=ok?'Draft saved locally. ':'Browser storage unavailable. Nothing was saved.';
  if(ok){const a=document.createElement('a');a.href='/drafts';a.className='link';a.textContent='View saved drafts';msg.append(a);f.reset()}
 }
}
function render(){
 const holder=one('#records'),list=drafts();holder.textContent=list.length?'':'No drafts yet.';
 for(const [i,d]of list.entries()){
  const art=document.createElement('article'),a=document.createElement('a'),pre=document.createElement('pre'),del=document.createElement('button'),save=document.createElement('button');
  a.href=d.page;a.className='link';a.textContent=d.type+' · '+new Date(d.date).toLocaleString();
  pre.textContent=Object.entries(d.fields).filter(([,v])=>v).map(([k,v])=>k.replaceAll('_',' ')+' — '+v).join('\n');
  del.className='btn btn-outline';del.textContent='Delete draft';save.className='btn btn-primary';save.textContent='Export JSON';
  save.onclick=()=>{const file=document.createElement('a');file.download='request.json';file.href=URL.createObjectURL(new Blob([JSON.stringify(d,null,2)],{type:'application/json'}));file.click();setTimeout(()=>URL.revokeObjectURL(file.href),500)};
  del.onclick=()=>{list.splice(i,1);remember('drafts',JSON.stringify(list));render()};art.append(a,pre,save,del);holder.append(art)
 }
}
if(one('#records'))render()
