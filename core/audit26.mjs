import fs from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const [stem='score',input='events.json']=process.argv.slice(2);
const json=f=>JSON.parse(fs.readFileSync(f,'utf8'));
const sha=f=>createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const {info,...meta}=json(stem+'.json');
const source=json(input).filter(x=>x[1].length);
const expected=source.flatMap(([t,ns])=>ns.map(([m,inst])=>{
 let p=m-54;
 if(p>24)p-=12*Math.ceil((p-24)/12);
 if(p<0)p+=12*Math.ceil(-p/12);
 return [2*t,p,inst].join('/');
})).sort();
assert.equal(info.length,expected.length);
assert.equal(meta.events,source.length);
assert.ok(meta.size.every(s=>s>0&&s<=50));
const matches=fs.readFileSync(stem+'_game.txt','utf8').trim().split(/^PLAY \d+\r?\n/m).slice(1);
let automatic=false;
if(meta.repeat){
 assert.equal(meta.materials.lever,1);
 const auto=matches.shift().trim().split(/\r?\n/);
 assert.equal(auto.pop(),'END 0 notes '+expected.length*2+' elapsed '+(meta.ticks*4+300)+' unrestored 0 placementErrors 0');
 assert.deepEqual(auto.filter(l=>l.startsWith('STATE')).map(l=>l.split(' ')[1]),['true','false','true','false']);
 const played=auto.filter(l=>l.startsWith('NOTE ')).map(l=>l.split(' '));
 for(let i=0;i<2;i++){
   const lap=played.slice(i*info.length,(i+1)*info.length);
   const start=+lap[0][6];
   assert.deepEqual(lap.map(([,x,y,z,inst,p,t])=>[(t-start)/2,+p,inst,+x,+y,+z].join('/')).sort(),info.map(r=>r.join('/')).sort());
 }
 automatic=true;
}
assert.equal(matches.length,2);
const rounds=matches.map((section,i)=>{
 const lines=section.trim().split(/\r?\n/);
 const end=lines.pop();
 assert.equal(end,'END '+(i+1)+' notes '+expected.length+' elapsed '+(meta.ticks*2+150)+' unrestored 0 placementErrors 0');
 const lights=lines.find(x=>x.startsWith('LIGHTS'));
 assert.equal(lights,'LIGHTS '+(meta.materials.redstone_lamp||0)+'/'+(meta.materials.redstone_lamp||0));
 const states=lines.filter(x=>x.startsWith('STATE'));
 const retries=lines.filter(x=>x.startsWith('REPRESS'));
 assert.deepEqual(retries,i&&meta.lamp?[30,1000,2650,5060].filter(t=>t<meta.ticks*2).map(t=>'REPRESS '+t):[]);
 if(meta.lamp){assert.equal(states.length,2);
 assert.ok(states[0].includes('true')&&states[1].includes('false'));}
 const actual=lines.filter(x=>x.startsWith('NOTE ')).map(l=>{
  const [tag,x,y,z,inst,p,t]=l.split(' ');
  assert.equal(tag,'NOTE');return [+t,+p,inst,+x,+y,+z];
 });
 const start=actual[0][0],last=actual.at(-1)[0];
 assert.deepEqual(actual.map(([t,p,inst])=>[t-start,p,inst].join('/')).sort(),expected);
 assert.deepEqual(actual.map(([t,...rest])=>[(t-start)/2,...rest].join('/')).sort(),info.map(r=>r.join('/')).sort());
 const locations=new Set(actual.map(a=>a.slice(3).join('/'))).size;
 assert.equal(locations,meta.materials.note_block);
 const ids=new Map();
 for(const [,p,i,x,y,z] of actual){
 const key=[x,y,z].join();assert.ok(!ids.has(key)||ids.get(key)===p+'/'+i);ids.set(key,p+'/'+i);
 }
 const moments=new Set(actual.map(a=>a[0])).size;
 assert.equal(moments,source.length);
 if(meta.lamp)assert.ok(+states[1].split(" ")[2]>last);
 return {states,retries,lights,pass:i+1,firstGameTick:start,lastGameTick:last,scoreSeconds:(last-start)/20,notes:actual.length,uniqueNoteBlocks:locations,moments,wrongTimingPitchOrInstrument:0,wrongPosition:0,placementErrors:0,unrestoredBlocks:0};
});
const result={automatic,schematic:stem+'.litematic',sha256:sha(stem+'.litematic'),scoreSha256:sha(input),...meta,engine:'Minecraft Java 26.1.2 GameTestServer (4790), isolated world, ServerLevel.tick',observed:'NOTE_BLOCK events accepted by the server queue, no client audio recording',rounds};
fs.writeFileSync(stem+'_report.json',JSON.stringify(result,null,2));
console.log(result.rounds);
