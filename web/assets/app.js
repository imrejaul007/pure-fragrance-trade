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
  const factor={g:1,kg:1000,oz:28.349523125,lb:453.59237}[f.unit.value];
  const mass=f.mass.valueAsNumber,rate=f.rate.valueAsNumber/100;
  const baseMode=f.mode.value==='base', ml=f.convert.value!=='Mass';
  const oil=mass*rate,base=baseMode?mass:mass-oil,total=baseMode?mass+oil:mass;
  const preset=presets[f.preset.value];
  el('#mass-label').textContent=baseMode?'Starting base weight':'Finished batch weight';
  el('#basis').textContent='Reference example '+preset.low+'–'+preset.high+'% of '+preset.basis+
    (preset.mode===f.mode.value?'.':' · Your selected basis differs from this reference.');
  f.density.required=ml;
  f.density.disabled=!ml;
  const out=el('#calc output');
  const volume=ml?oil*factor/f.density.valueAsNumber:0;
  if(!calc.checkValidity()||![base,oil,total,volume].every(Number.isFinite)){
    out.value='Enter a valid weight and percentage. Volume requires a positive oil density.';
    return;
  }
  const format=x=>Number(x.toPrecision(8)).toString();
  const unit=' '+f.unit.value;
  out.value='Oil '+format(oil)+unit+' · Base '+format(base)+unit+' · Total '+format(total)+unit+
    ' · Oil as a share of finished weight '+format(oil/total*100)+'%'+
    (ml?' · Oil volume '+format(volume)+' ml':'');
 }
 function preset(){
  const r=presets[f.preset.value];
  f.rate.value=r.rate;
  f.mode.value=r.mode;
  update();
 }
 calc.oninput=update;f.preset.onchange=preset;calc.onsubmit=e=>{e.preventDefault();update()};preset()
}
if(el('#recipe')){
 const mass=el('#recipe [name=mass]'),status=el('#scale-status');
 const outputs=[...document.querySelectorAll('#recipe output')];
 function invalid(message){
  outputs.forEach(o=>o.value='—');status.textContent=message;
 }
 function scale(){
  const mg=Math.round(mass.valueAsNumber*1000);
  if(!mass.checkValidity()||!Number.isSafeInteger(mg*100)||mg<1){
   invalid('Enter a positive mass in grams with up to three decimal places.');return;
  }
  const parts=outputs.map((o,i)=>{
   const numerator=mg*Number(o.dataset.share);
   return {i,whole:Math.floor(numerator/100),rest:numerator%100};
  });
  const left=mg-parts.reduce((n,p)=>n+p.whole,0);
  if(parts.some(p=>p.whole===0)){
   invalid('A component is below one milligram. Increase the total to see a rounded breakdown.');return;
  }
  parts.sort((a,b)=>b.rest-a.rest||a.i-b.i);
  parts.forEach(({i,whole},rank)=>outputs[i].value=((whole+(rank<left?1:0))/1000).toFixed(3));
  status.textContent='Total '+(mg/1000).toFixed(3)+' g';
 }
 mass.disabled=false;mass.oninput=scale;scale()
}
if(el('#drafts')){
 const box=el('#drafts');
 function render(){
  const entries=JSON.parse(localStorage.getItem('directory-drafts')||'[]');box.textContent=entries.length?'':'No drafts on this device.';
  entries.forEach((r,i)=>{
   const card=document.createElement('article'),copy=document.createElement('pre');copy.textContent=JSON.stringify(r,null,2);card.append(copy);
   const button=(title,fn)=>{const b=document.createElement('button');b.textContent=title;b.onclick=fn;card.append(b)};
   button('Import text into quote',()=>{try{
    sessionStorage.setItem('pft-import',r.fields?.message||r.fields?.details||r.fields?.body||'');
    location.assign('/request-quote');
   }catch{card.append('Storage unavailable. Please copy your message manually.')}});
   button('Export JSON',()=>{const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([copy.textContent],{type:'application/json'}));link.download='draft.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)});
   button('Delete',()=>{
    try{
     localStorage.setItem('directory-drafts',JSON.stringify(entries.filter((_,j)=>j!==i)));
     render();
    }catch{card.append('Storage is unavailable. The draft was not deleted.')}
   });box.append(card)
  })
 }
 try{render()}catch{box.textContent='Unable to read local drafts.'}
}
if(location.pathname==='/request-quote'&&el('textarea'))try{const draft=sessionStorage.getItem('pft-import');if(draft)el('textarea').value=draft;sessionStorage.removeItem('pft-import')}catch{}
function count(event){
 if(!navigator.sendBeacon||document.body.dataset.metrics!=='yes')return;
 const data=new URLSearchParams({op:'event',event,route:location.pathname,csrf:el('meta[name=csrf]').content});
 navigator.sendBeacon('/events',data)
}
document.addEventListener('click',e=>{const link=e.target.closest('a');if(!link)return;if(link.textContent.includes('Visit supplier'))count('supplier click');else if(['/request-quote','/ar/request-quote'].includes(link.pathname))count('quote start');else if(link.pathname.startsWith('/data/')&&link.pathname.includes('.')||['/api/prices.csv','/api/suppliers.csv'].includes(link.pathname))count('download')});
if(el('.filters'))el('.filters').onsubmit=()=>count(location.pathname==='/suppliers'?'filters':'compare');

const sizeFilter=el('.filters [name=size]');
if(sizeFilter)sizeFilter.addEventListener('change',()=>count('pack change'));
if(el('form [name=op][value=ticket],form [name=op][value=preview-quote]')){
 const form=el('form [name=op][value=ticket],form [name=op][value=preview-quote]').form;
 form.addEventListener('invalid',()=>count('invalid form'),{capture:true,once:true});
}

const studioImage=el('.studio img');
if(studioImage){
 const fallback=()=>{studioImage.hidden=true};
 studioImage.addEventListener('error',fallback,{once:true});
 if(studioImage.complete&&!studioImage.naturalWidth)fallback();
}
