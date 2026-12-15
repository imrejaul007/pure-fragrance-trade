'use strict';
const el=s=>document.querySelector(s);
const root=document.documentElement;
try{root.dataset.theme=localStorage.getItem('pft-theme')||'light'}catch{}
el('#theme').onclick=()=>{root.dataset.theme=root.dataset.theme==='dark'?'light':'dark';try{localStorage.setItem('pft-theme',root.dataset.theme)}catch{}};
const menu=el('#menu'),nav=el('#nav');
function showMenu(on){nav.classList.toggle('open',on);menu.setAttribute('aria-expanded',String(on))}
menu.onclick=()=>showMenu(!nav.classList.contains('open'));
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open')){showMenu(false);menu.focus()}});
document.addEventListener('click',e=>{if(!e.target.closest('header'))showMenu(false)});
if(el('#back'))el('#back').onclick=()=>history.back();
if(el('#suggestions')){
 const input=el('[list=suggestions]');
 input.addEventListener('focus',async()=>{try{
  const results=await (await fetch('/api/search')).json();
  for(const r of results){const option=document.createElement('option');option.value=r.label;el('#suggestions').append(option)}
 }catch{}},{once:true})
}
const calc=el('#calc');
if(calc){
 const presets=JSON.parse(el('#presets').textContent), f=calc.elements;
 function update(){
  const factor={g:1,kg:1000,oz:28.349523125,lb:453.59237}[f.unit.value],mass=Number(f.mass.value),rate=Number(f.rate.value)/100;
  const oil=mass*rate,base=f.mode.value==='base'?mass:mass-oil,ml=f.convert.value!=='Mass';
  f.density.required=ml; f.density.disabled=!ml;
  const format=x=>Number(x.toFixed(5)).toString();
  el('#calc output').value=calc.checkValidity()&&Number.isFinite(base+oil)?'Oil '+format(oil)+' '+f.unit.value+' · Base '+format(base)+' '+f.unit.value+' · Total '+format(base+oil)+' '+f.unit.value+(ml?' · Oil volume '+format(oil*factor/Number(f.density.value))+' ml':''):'Enter a valid weight, rate and density for volume.'
 }
 function preset(){const r=presets[f.preset.value];f.rate.value=r.rate;el('#basis').textContent='Example range '+r.low+'–'+r.high+'% · starting material · '+r.basis;update()}
 calc.oninput=update;f.preset.onchange=preset;calc.onsubmit=e=>{e.preventDefault();update()};preset()
}
if(el('#recipe')){
 const mass=el('[name=mass]');
 const scale=()=>document.querySelectorAll('#recipe output').forEach(o=>{o.value=mass.checkValidity()?(parseFloat(o.closest('td').previousElementSibling.textContent)*Number(mass.value)/100).toFixed(3):'—'});
 mass.oninput=scale;scale()
}
if(el('#drafts')){
 const box=el('#drafts');
 function render(){
  const entries=JSON.parse(localStorage.getItem('directory-drafts')||'[]');box.textContent=entries.length?'':'No drafts on this device.';
  entries.forEach((r,i)=>{
   const card=document.createElement('article'),copy=document.createElement('pre');copy.textContent=JSON.stringify(r,null,2);card.append(copy);
   const button=(title,fn)=>{const b=document.createElement('button');b.textContent=title;b.onclick=fn;card.append(b)};
   button('Import text into quote',()=>{sessionStorage.setItem('pft-import',r.fields.message||r.fields.details||r.fields.body||'');location.assign('/request-quote')});
   button('Export JSON',()=>{const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([copy.textContent],{type:'application/json'}));link.download='draft.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)});
   button('Delete',()=>{entries.splice(i,1);localStorage.setItem('directory-drafts',JSON.stringify(entries));render()});box.append(card)
  })
 }
 try{render()}catch{box.textContent='Unable to read local drafts.'}
}
if(location.pathname==='/request-quote'&&el('textarea'))try{const draft=sessionStorage.getItem('pft-import');if(draft)el('textarea').value=draft;sessionStorage.removeItem('pft-import')}catch{}
document.querySelectorAll('.scroll').forEach(n=>{n.tabIndex=0;n.setAttribute('role','region');n.setAttribute('aria-label','Scrollable table')});
function count(event){
 const data=new URLSearchParams({op:'event',event,route:location.pathname,csrf:el('meta[name=csrf]').content});
 navigator.sendBeacon('/events',data)
}
document.addEventListener('click',e=>{const link=e.target.closest('a');if(!link)return;if(link.textContent.includes('Visit supplier'))count('supplier click');else if(link.pathname==='/request-quote')count('quote start');else if(link.pathname.startsWith('/data/')&&link.download!==undefined&&link.pathname.includes('.'))count('download')});
if(el('.filters'))el('.filters').onsubmit=()=>count(location.pathname==='/suppliers'?'filters':'compare');
