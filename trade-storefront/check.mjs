// Run in an isolated output directory. Never overwrite an approved storefront.
import {mkdtempSync, copyFileSync, readFileSync, readdirSync, rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {execFileSync} from 'node:child_process'
import assert from 'node:assert/strict'

function verify(files,live){
 const pages=Object.keys(files).filter(p=>p.endsWith('.html'))
 const data=JSON.parse(files['catalogue.json'])
 assert.equal(data.payments,false)
 assert.equal(data.pages.length,2)
 for(const p of data.pages){
  assert.equal(new Set(p.destinations).size,196)
  assert.equal(p.services.length,6)
 }
 assert.equal(pages.length,2*(7+data.products.length))
 assert.equal(Boolean(files['sitemap.xml']),live)
 assert(files['robots.txt'].includes(live?'Allow: /':'Disallow: /'))
 const titles=new Set()
 for(const path of pages){
  const html=files[path]
  const title=html.match(/<title>(.*?)<\/title>/)[1]
  assert(!titles.has(title),path)
  titles.add(title)
  assert(html.includes(live?'content="index,follow"':'noindex'),path)
  assert.equal(html.includes('rel="canonical"'),live)
  if(live){
   const canonical='https://example.org/'+(path==='index.html'?'':path)
   assert(html.includes('rel="canonical" href="'+canonical+'"'))
   assert(html.includes('hreflang="x-default"'))
   assert(files['sitemap.xml'].includes('<loc>'+canonical+'</loc>'))
  }
  for(const [,href] of html.matchAll(/href="([^"]*)"/g)){
   if(href.startsWith('https://'))continue
   const [name,id]=href.split('#')
   const target=files[name.split('?')[0]||path]
   assert(target,path+' '+href)
   if(id)assert(target.includes('id="'+id+'"')||target.includes('id='+id+'>'),href)
  }
  for(const [,code] of html.matchAll(/<script>([\s\S]*?)<\/script>/g))new Function(code)
  const schema=JSON.parse(html.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/)[1])
  assert.equal(schema.inLanguage,path==='ar.html'||path.endsWith('-ar.html')?'ar':'en')
 }
}
const dir=mkdtempSync(join(tmpdir(),'pft-store-'))
try{
 const build=join(dir,'build.mjs'),dist=join(dir,'dist')
 copyFileSync(new URL('./build.mjs',import.meta.url),build)
 for(const live of [true,false]){
  execFileSync(process.execPath,[build],{env:live?{TRADE_APPROVED_DESK:'pure-fragrance-trade',TRADE_PUBLIC_ORIGIN:'https://example.org'}:{}})
  verify(Object.fromEntries(readdirSync(dist).map(p=>[p,readFileSync(join(dist,p),'utf8')])),live)
 }
}finally{rmSync(dir,{recursive:true,force:true})}
