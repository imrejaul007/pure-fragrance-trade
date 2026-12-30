// Local register audit. Does not grant release approval or update evidence.
import {readFileSync} from 'node:fs'

function report(source){
 const counts={Tested:0,Review:0,External:0,Decision:0,Documented:0}
 const phases=[]
 let id=0
 for(const line of source.split(/\r?\n/)){
  const heading=line.match(/^## (\d+) · (.+)$/)
  if(heading){
   if(+heading[1]!==phases.length)throw Error('Missing or repeated phase near '+line)
   phases.push({phase:phases.length,title:heading[2],total:0,tested:0,remaining:[]})
  }
  if(!/^\| \d+ \|/.test(line))continue
  const [number,owner,task,status,evidence]=line.slice(2,-2).split(' | ')
  const phase=phases.at(-1)
  if(!phase||number!==String(++id).padStart(2,'0')||!owner?.trim()||!task?.trim()||
    !Object.hasOwn(counts,status)||!evidence?.trim())throw Error('Invalid task near '+number)
  counts[status]++
  phase.total++
  if(status==='Tested')phase.tested++
  else phase.remaining.push({number,owner,task,status,evidence})
 }
 if(id!==72||phases.length!==12||phases.some(p=>!p.total))throw Error('Incomplete acceptance register')
 for(const [status,count] of Object.entries(counts)){
  if(!source.includes('| '+status+' | '+count+' |'))throw Error('Stale summary for '+status)
 }
 return {source:'ACCEPTANCE.md',total:id,counts,phases}
}
const source=readFileSync(new URL('../ACCEPTANCE.md',import.meta.url),'utf8')
const result=report(source)
if(process.argv.includes('--json'))console.log(JSON.stringify(result,null,2))
else for(const phase of result.phases){
 console.log(phase.phase,phase.title,phase.tested+'/'+phase.total,'marked tested')
 for(const row of phase.remaining)console.log('  ',row.number,row.status,row.owner,'—',row.task)
}
