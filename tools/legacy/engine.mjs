import fs from 'node:fs';
import path from 'node:path';
import {Schematic} from '../../core/skills/_lib/litematic.mjs';
import {decorate} from './axisWood.mjs';
const [input='clear.json',out='axis',mode='share',width='22',first='1']=process.argv.slice(2);
const complete=JSON.parse(fs.readFileSync(input,'utf8')).filter(e=>e[1].length);
if(mode==='profile'){
 const match=split(complete);
 console.log(JSON.stringify({matchedPeriod:match?.p||0,repeatable:match?.saved||0,parts:patterns(complete)}));
 process.exit(0);
}
const studio=mode==='studio';
const repeat=process.argv[7]==='repeat';
const loop=mode==='cycle';
import {split,patterns} from './motif.mjs';
const plan=loop?split(complete):null;
if(loop&&!plan)throw Error('no exact looping stem');
const source=loop?plan.first:complete,period=plan?.p||0;
const material={harp:'dirt',bass:'oak_planks',basedrum:'stone',snare:'sand',click:'glass',guitar:'white_wool',flute:'clay',bell:'gold_block',chime:'packed_ice',xylophone:'bone_block',iron_xylophone:'iron_block',cow_bell:'soul_sand',didgeridoo:'pumpkin',bit:'emerald_block',banjo:'hay_block',pling:'glowstone'};
const pitch=m=>{let n=m-54;while(n>24)n-=12;while(n<0)n+=12;return n};
if(complete.some(([t,ns],i)=>!Number.isInteger(t)||(i?t<=complete[i-1][0]:t!==0)||ns.length>6||ns.some(([n,k])=>!Number.isInteger(n)||n<0||n>127||!Object.hasOwn(material,k)||k==='snare')))throw Error('invalid score');
if(!source.length)throw Error('No music events');
const seq=[];
let prev=0,last=0;
for (const [t,ns] of source) {
  if(!Number.isInteger(t)||t<prev||(!seq.length&&t!==0)||(seq.length&&prev===t)||ns.length>6)throw Error('Invalid event '+t);
  const ext=n=>n>3?1:0;
  const n=ns.length,prior=seq.at(-1);
 let forced=0;
 const close=!studio&&!loop&&mode!=='free'&&((last===4&&(n===4||n===2))||(last===2&&n===4));
 if(close&&Math.ceil((t-prev)/4)<1+ext(last)+ext(n)){
 prior.forced ||= 1;forced=-prior.forced;
 }
 const distance=forced?1+ext(last)+ext(n):last>1&&ns.length>1?2+ext(last)+ext(ns.length):2;
  for(let i=1+Math.ceil((t-prev)/4);last&&i<distance;i++)seq.push('w');
  for(let g=t-prev;g>0;g-=4)seq.push(Math.min(4,g));
  seq.push({t,ns,forced});last=ns.length;prev=t;
}
// Use exactly ten rows per deck. Search legal boundaries and distribute
// available slack without touching delays. Every transition enters a repeater.
if(mode==='measure'){console.log(seq.length);process.exit(0)}
const plans=new Map();
function layout(len,seed,depth=10){
const L=3,R=L+len-1,N=10,rows=[];
const small=mode==="chamber",delta=small?6:0;
const layers=small?6:depth,mid=4,gap=0;
const rand=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
// Backwards reachability: a row may finish at an event or a rest repeater.
// An outgoing bend already supplies isolation, so absorb trailing spacers.
const free=studio||loop||mode==='free', extraDeck=['gallery','share'].includes(mode), totalRows=small?28:extraDeck?94:88;
const pitchZFree=studio?4:Math.max(...source.map(e=>e[1].length))>5?5:4;
const count=studio?8:Math.min(8,Math.max(2,2*Math.ceil(Math.cbrt(seq.length*12)/pitchZFree/2)));
// The left margin is usable only at turns clear of the start and reset staircases.
function deck(id){
 const inner=id>=12&&id<16;
 const d=inner?2+Math.floor((id-12)/2):Math.floor((id>=16?id+8:id)/6);
 const r=inner?id%2:(id>=16?id-16:id)%6;
 return {d,r,inner};
}
const inset=id=>Number(mode==='share'&&[3,5,7,11,13,27,31,37,49,55,59,75,79,81].includes(id%2?id:id-1));
const wings=studio&&seq.length>400&&process.argv[9]!=='plain'?8:0;
if(studio){
 // Even decks return the final row to the west end of the first lane.
 const decks=Math.max(2,2*Math.ceil((seq.length/(len-3)-wings)/(2*count)));
 if(decks>14)throw Error('capacity');
 const total=decks*count+wings;
 for(let a=0,id=0;id<total;id++){
   const left=total-id;
   let b=Math.min(seq.length,a+Math.min(len,Math.ceil((seq.length-a)/left)));
   if(left===1)b=seq.length;
   const cross=wings&&[decks*4+1,decks*4+5].includes(id);
   if(wings&&[decks*4,decks*4+4].includes(id)){
     // Balance spare wire across the approach and the crossing.
     let end=b+len-1;
     while(end>b&&!(seq[end]>=2))end--;
     if(end>b)b=Math.min(b,end-len+4);
   }
   if(cross)b=Math.min(a+len,b+2);
   while(b>a&&(cross&&!(seq[b]>=2)||!cross&&seq[b-1]==='w'||(b<seq.length&&typeof seq[b]!=='number'&&seq[b]!=='w')||
        (b-a>=len&&seq[b-1]?.ns?.length>=4)))b--;
   if(b<=a||b-a>len||left===1&&b!==seq.length)throw Error('bend');
   rows.push({a,b,pad:cross?Math.max(0,len-b+a-3):0,side:{}});
   a=b;while(seq[a]==='w')a++;
 }
}else if(free){
 for(let a=0;a<seq.length;){
 let b=Math.min(a+len,seq.length);
 while(b>a&&(seq[b-1]==='w'||(b<seq.length&&typeof seq[b]!=='number'&&seq[b]!=='w')||(b===a+len&&seq[b-1]?.ns?.length>=4)))b--;
 if(b<=a||b<seq.length&&len-b+a>6)throw Error('bend');
 rows.push({a,b,pad:0,side:{}});
 a=b;while(seq[a]==='w')a++;
 }
}else{
const bridge=(id,i)=>mode==='share'&&id<93&&![90,87,9,19,29,39,43,47,57,67,77].includes(id)&&typeof seq[i]==='number'&&typeof seq[i+1]==='number';
const turn=(id,b)=>mode==='share'&&id<93&&![90,91,9,19,29,39,43,47,57,67,77,87].includes(id)&&seq[b-1]?.ns?.length<=2&&!seq[b-1].forced&&typeof seq[b-2]==='number';
const code=len+':'+depth;
if(!plans.has(code)){
 const table=Array.from({length:totalRows+1},()=>new Map());
 table.at(-1).set(seq.length,[]);
 for(let id=totalRows-1;id>=0;id--){
   const cap=len+inset(id)-Number(id===90||id===91);
   for(const next of table[id+1].keys()){
    for(const shift of [0,1]){
    if(shift&&!bridge(id,next-1))continue;
    let b=next-shift;
    while(seq[b-1]==='w')b--;
    for(let a=Math.max(0,b-cap-Number(turn(id,b)));a<=b-Math.max(6,len-7);a++){
      if(a!==0&&typeof seq[a]!=='number'||a===0&&id!==0)continue;
      if(seq[b-1]?.ns?.length>=4&&b-a>=cap||id===totalRows-1&&len-(b-a)>5)continue;
      if(!table[id].has(a))table[id].set(a,[]);
      table[id].get(a).push({b,next,shift});}
    }
   }
 }
 console.log(seq.length);if(!table[0].has(0))throw Error('No legal partition for width '+len);
 plans.set(code,table);
}
const table=plans.get(code),failed=new Set();
let max=[],best=0;function fit(id,a,prevRow){
 max[id]=Math.max(max[id]||0,a);best=Math.max(best,a);if(id===totalRows)return a===seq.length;
 const tail=id>=88;
 const inner=small?deck(id).inner:id>=40&&id<48, r=small?deck(id).r:tail?(id-88)%3:inner?id%4:(id>=48?id-8:id)%10, dir=(tail?id:r)%2?-1:1;
 const sz=small?(deck(id).d%2?-1:1):tail?(id<91?1:-1):(inner?Math.floor(id/4):Math.floor((id>=48?id+12:id)/10))%2?-1:1;
 if(!r)prevRow=null;
 if(id===88&&!(seq[a]>=3))return false;
 const p=prevRow?.far||{},extra=prevRow?.extra||[],key=[id,a,JSON.stringify(p),extra].join('/');
 if(failed.has(key))return false;
 const ideal=(seq.length-a)/(totalRows-id);
 const choices=table[id].get(a).map(q=>({...q,loss:Math.abs(q.next-a-ideal)+rand()*1.5}));
 for(const {b,next,shift} of choices.sort((x,y)=>x.loss-y.loss)){
 const spare=len+inset(id)-b+a+Number(turn(id,b))-Number(id===90||id===91);
 for(let pad=0;pad<=Math.min(id?3:0,spare-(seq[b-1]?.ns?.length>=4?1:0));pad++){
 for(const flip of [1,-1]){
 const near={},far={},side={},more=[],centers={},flex=[];
 for(let i=a;i<b;i++){
 const x=(dir>0?L-inset(id):R-Number(id===91))+dir*(i-a+pad),n=seq[i]?.ns?.length;
 centers[x]=n?'n':seq[i]==='w'?'w':'r';
 if(!n||n===1)continue;
 const t=seq[i].t;
 const dust=h=>{h[x]='w';h[x-1]=h[x+1]='n'};
 if(n===2){side[t]=(i-a+pad===len+inset(id)?-sz:0)||flip*seq[i].forced||(p[x]==='w'&&(tail?1-r%2:sz>0?r%2:1-r%2)||extra.includes(x)?sz:-sz);(side[t]===sz?far:near)[x]='n'}
 if(n===3)near[x]=far[x]='n';
 if(n===4||n===6)flex.push({x,t,n,forced:flip*seq[i].forced});
 if(n>=5){dust(near);dust(far)}
 }
 if(extra.some(x=>!['r','n'].includes(centers[x])))continue;
 function branch(j){
 if(j<flex.length){
 const {x,t,n,forced}=flex[j];
 for(const sign of [-1,1]){
 if(forced&&forced!==sz*sign)continue;side[t]=sz*sign;
 if(n===4){
 const h=sign===1?far:near,g=sign===1?near:far;
 h[x]='w';h[x-1]=h[x+1]='n';g[x]='n';
 if(branch(j+1))return true;
 delete h[x];delete h[x-1];delete h[x+1];delete g[x];
 }else{
 if(sign<0&&(!r||p[x]||!['r','n'].includes(prevRow?.centers[x])))continue;
 if(sign>0&&r===(tail?2:small?(inner?1:5):inner?3:9))continue;
 if(sign>0)more.push(x);
 if(branch(j+1))return true;
 if(sign>0)more.pop();
 }
 }
 return false;
 }
 for(const k in near)if(p[k]&&((tail?1-r%2:sz>0?r%2:1-r%2)?p[k]==='w':near[k]==='w'))return false;
 if(extra.some(x=>near[x]))return false;
 const footprint=new Set(),z=tail?(id<91?23+r*3:29-r*3):sz>0?2+r*3:(small?(inner?5:17):inner?11:29)-r*3;
 if(id>=40){
 const below=tail?[]:id>=58?rows.slice(id-10-r,id-r):id>=48?rows.slice(44,48):[];
 for(const [dz,h] of [[-sz,near],[sz,far]])for(const x in h)footprint.add(x+','+(z+dz));
 for(const {x,t,n} of flex)if(n===6)footprint.add(x+','+(z+side[t]*2));
 for(const q of below)if(q.z%3===2&&((q.z-2)/3)%2&&!((z-2)/3%2))for(const k of footprint)if(q.footprint.has(k))return false;
 }
 if(tail&&id<91&&r!==1&&[...footprint].some(k=>rows[56].footprint.has(k)))return false;
 rows[id]={delay:shift?seq[next-1]:0,a,b,pad,side,far,extra:[...more],centers,footprint,z};
 return fit(id+1,next,rows[id]);
 }
 if(branch(0))return true;}
 }
 }
 failed.add(key);return false;
}
if(!fit(0,0,null))throw Error('cannot fit '+max.slice(-10)+' '+failed.size);
}
const half=(rows.length-wings)/count/2;
const midY=half*3+3;
const midZ=2+Math.floor(3.5*pitchZFree);
const blocks=new Map(),info=[],key=(...p)=>p.join(',');
let at='';
function put(x,y,z,name,props={}) {

 if(studio&&at==="control"){y+=midY-15;z+=midZ-16;}
 if(small&&at==="control"){y-=6;z-=6;}
 const k=key(x,y,z);
 if(blocks.has(k))throw Error('Overlap '+k+' '+blocks.get(k).name+' '+name+' '+at);
 blocks.set(k,{x,y,z,name,props});
}
function wire(x,y,z,base='stone'){put(x,y-1,z,base);put(x,y,z,'redstone_wire',{power:'0'})}
function rep(x,y,z,d,delay=1){
 put(x,y-1,z,'stone');put(x,y,z,'repeater',{facing:d,delay:String(delay),locked:'false',powered:'false'});
}
function chord(x,y,z,{t,ns},side){
 const places=[[0,0]];
 const d=side[t]||1;
 if(ns.length<=3)places.push([0,d],[0,-d]);
 else {
  for(const h of ns.length===4?[d]:[-1,1]){
   wire(x,y,z+h,'glass');places.push([-1,h],[1,h]);
  }
  places.push([0,ns.length===4?-d:2*d]);
 }
 ns.forEach(([m,i],j)=>{
   if(!Number.isInteger(m)||m<0||m>127||!Object.hasOwn(material,i)||i==='snare')throw Error('Unsupported note or gravity block at '+t);
   const [dx,dz]=places[j],p=[x+dx,y,z+dz];

   put(p[0],y-1,p[2],material[i],material[i]==='bone_block'?{axis:'y'}:{});
   put(...p,'note_block',{instrument:i,note:String(pitch(m)),powered:'false'});
   info.push([t,pitch(m),i,...p]);
 });
}
for(const [index,{a,b,pad,delay,side}] of rows.entries()){
 const u=index-half*count;
 const wing=u>=0&&u<wings;
 const id=wing?half*count+[0,1,6,7,8,9,14,15][u]:index+(u>=wings?wings:0);
 const tail=!free&&id>=88;
 const inner=small?deck(id).inner:!free&&id>=40&&id<48,d=small?deck(id).d:free?Math.floor(id/count):inner?4+Math.floor((id-40)/4):Math.floor((id>=48?id+12:id)/N),r=small?deck(id).r:free?id%count:inner?id%4:(id>=48?id-8:id)%10,sz=d%2?-1:1,dir=r%2?-1:1;
 const pitchZ=free?pitchZFree:3;
 const level=studio?(sz>0?r%2:1-r%2):free?0:tail?1-(id-88)%3%2:sz>0?r%2:1-r%2;
 const y=(tail?(id<91?16:13):d*3+1)+level+(studio&&!wings&&d>=half?6:0),z=tail?(id<91?23+3*(id-88):29-3*(id-91)):(sz===1?2:2+pitchZ*(free?count-1:small?(inner?1:5):inner?3:9))+sz*pitchZ*r;
 const direction=tail?(id%2?-1:1):dir;
 let x=direction>0?L-inset(id):R-Number(!free&&id===91);
 at='row '+id;
 for(let k=0;k<pad;k++,x+=direction)wire(x,y,z);
 for(let i=a;i<b;i++,x+=direction){
  const c=seq[i];
  if(c==='w')wire(x,y,z);
  else if(typeof c==='number')rep(x,y,z,direction===1?'west':'east',id===88&&!free&&i===a?c-2:c);
  else {
    if(studio&&c.ns.length===6&&z===midZ-2&&y===midY-4)side[c.t]=-1;
    if(studio&&level&&c.ns.length===6){
     // The outer box can sit beside the lower track's dust. Insulate its base.
     const ns=c.ns.slice(),j=ns.findIndex(([,i])=>i==='harp'||i==='pling'||i==='bass'||i==='basedrum');
     if(j>=0)[ns[5],ns[j]]=[ns[j],ns[5]];
     chord(x,y,z,{...c,ns},side);
     const base=blocks.get(key(x,y-1,z+2*(side[c.t]||1)));
     if(ns[5][1]==='harp')base.name='honey_block';
     if(ns[5][1]==='bass')Object.assign(base,{name:'composter',props:{level:'0'}});
     if(ns[5][1]==='basedrum')Object.assign(base,{name:'stone_slab',props:{type:'top',waterlogged:'false'}});
   }else chord(x,y,z,c,side);
  }
 }
 if(tail){
   const edge=direction>0?R+Number(id!==90):L-1;
   for(;x!==edge+direction;x+=direction)wire(x,y,z);
   if(id===90){
    wire(edge,y,z+1);wire(edge+1,y-1,z+1);wire(edge+1,y-2,z);wire(edge,y-3,z);
   }else if(delay){
 const dz=id<91?1:-1;rep(edge,y,z+dz,dz>0?'north':'south',delay);wire(edge,y,z+2*dz);wire(edge,y+1-2*level,z+3*dz);
 }else if(id!==93)for(let k=1;k<=3;k++)wire(edge,y+(k>=2?1-2*level:0),z+(id<91?k:-k));
   continue;
 }
 if(studio&&b===seq.length){
   for(;x>=-3;x--){
     if(x===0||x>2&&(x===L+8||x===L+18||x===L+28||x===L+38)&&x<L+len-(b-a)-1)rep(x,y,z,'east');
     else wire(x,y,z);
   }
   break;
 }
 if(free&&b===seq.length)break;
 if(!free&&id===(small?27:87)){
   for(;x>=0;x--){if(x===1)rep(x,y,z,'east',1);else wire(x,y,z);}
   continue;
 }
 const edge=dir>0?R+1:L-1-inset(id), rise=r!==(free?count-1:small?(inner?1:5):inner?3:9)?0:3+(d+1===mid?gap:0);
 const extension=rise===9?6:0;
 for(;x!==edge+dir;x+=dir)wire(x,y+Math.max(0,extension-Math.abs(x-edge)),z);
 if(wing&&r===1){
   // Fold two pairs of lanes around the central aisle. Borrow one tick from the next delay.
   seq[rows[index+1].a]--;
   wire(1,y,z);wire(0,y,z);
   for(let k=1;k<20;k++){
     const h=y+(u===1?-Math.min(4,k,21-k):Number(k>=14));
     if(k===8)rep(0,h,z+sz*k,sz>0?'north':'south');
     else wire(0,h,z+sz*k);
   }
   wire(0,y+1-2*level,z+sz*20);wire(1,y+1-2*level,z+sz*20);wire(2,y+1-2*level,z+sz*20);
 }else if(studio&&!wings&&rise&&d+1===half){
   const steps=[[1,0],[0,0],[-1,0],[-1,1],[-1,2],[0,2],[1,2],[2,2],[2,1],[2,0]];
   const next=rows[id+1].a;
   if(seq[next]>=2){
     seq[next]--;
     rep(1,y,z,'east');
     steps.slice(1).forEach(([xx,dz],i)=>wire(xx,y+i+1,z+sz*dz));
   }else steps.forEach(([xx,dz],i)=>wire(xx,y+Math.min(i+1,9),z+sz*dz));
 }else if(rise){
   wire(1,y+1,z);wire(1,y+2,z+sz);wire(2,y+3,z+sz);wire(2,y+3,z);
 }else if(delay){
  rep(edge,y,z+sz,sz>0?'north':'south',delay);wire(edge,y,z+2*sz);wire(edge,y+1-2*level,z+3*sz);
 }else for(let k=1;k<=pitchZ;k++)wire(edge,y+((!free||studio)&&k>=2?1-2*level:0),z+sz*k);
}
// End return, separate from the descending starter. Chord pulse resets a
// copper-bulb memory, whose comparator inhibits retriggering during playback.
let button,signs=[];
const seatX=studio?Math.max(8,Math.floor((R-1)/2)):Math.max(small?10:11,Math.floor((R+1)/2)), bx=seatX-1-Number(repeat);
// A two-lap clock. The start pulse and only the first return are admitted.
// A lit bulb toggles off then on. The comparator on the return path subtracts
// the full side input once lap two starts, so the next return is discarded.
function clock(period,place=put,dust=wire,diode=rep){
 const putC=(x,...a)=>place(x-4,...a),wireC=(x,...a)=>dust(x-4,...a),repC=(x,...a)=>diode(x-4,...a);
 const D=Math.max(3,Math.ceil(((period-1)/4-6)/2));
 let extra=period-(2*D+7);
 if(extra<0||D>36)throw Error('clock range');
 const line=(x,z,d)=>{let t=Math.min(3,extra);extra-=t;repC(1+x,1,2+z,d,1+t)};
 const w=(x,z)=>wireC(1+x,1,2+z);
 const compare=(x,z,mode)=>{putC(x+1,0,z+2,'stone');putC(x+1,1,z+2,'comparator',{facing:'west',mode,powered:'false'})};
 w(0,0);w(0,1);w(0,2);
 repC(2,1,4,'east');putC(3,1,4,'oak_planks');putC(3,2,4,'stone_button',{face:'floor',facing:'east',powered:'false'});
 repC(1,1,5,'north');
 putC(1,1,6,'waxed_oxidized_copper_bulb',{lit:'true',powered:'false'});
 putC(0,0,6,'stone');putC(0,1,6,'comparator',{facing:'east',mode:'compare',powered:'true'});
 w(-2,4);w(-3,4);w(-3,3);w(-3,2);
 repC(-2,1,3,'south');
 blocks.get(key(-6,1,3)).props.powered='true';
 for(const [i,[x,z]] of [[-2,4],[-3,4],[-3,3],[-3,2]].entries())blocks.get(key(x-3,1,2+z)).props.power=String(15-i);
 for(let j=1;j<D;j++)line(0,-j,'south');
 w(0,-D);
 for(let j=1;j<=5;j++)line(-j,-D,'east');
 w(-6,-D);
 for(let j=D-1;j>=1;j--)line(-6,-j,'north');
 w(-6,0);line(-5,0,'west');line(-4,0,'west');
 compare(-3,0,'subtract');line(-2,0,'west');w(-1,0);
 if(extra)throw Error('period overflow');
 wire(-2,1,2);wire(-1,1,2);wire(0,Math.max(1,y-1),2);wire(1,1,2);rep(2,1,2,'west');button=[-1,2,4];
 for(const [t,...note] of [...info])info.push([t+period,...note]);
 // Independent one-shot lane for non-repeated voices on either lap.
 let z=5,previous=-1;
 for(const [t,ns] of plan.once){
  if(previous===-1){rep(-1,1,z++,'north',2);previous=0;}
  for(let g=t-previous;g>0;g-=4)rep(-1,1,z++,'north',Math.min(g,4));
  for(let i=0;i<ns.length;i++){
   const [m,instr]=ns[i],x=[-1,0,-2][i];
   put(x,0,z,material[instr],instr==='xylophone'?{axis:'y'}:{});
   put(x,1,z,'note_block',{instrument:instr,note:String(pitch(m)),powered:'false'});
   info.push([t,pitch(m),instr,x,1,z]);
  }
  previous=t;z++;
 }
}
if(loop)clock(period);
else if(free&&!studio){
 put(1,1,2,'oak_planks');put(1,2,2,'stone_button',{face:'floor',facing:'east',powered:'false'});
 rep(2,1,2,'west');button=[1,2,2];
}else{
at="control";
const comp=(x,y,z,facing,mode)=>{put(x,y-1,z,'stone');put(x,y,z,'comparator',{facing,mode,powered:'false'});};
const wall='waxed_copper_bulb';
if(repeat)wire(bx,15,16);
put(seatX-1,15,16,'stripped_oak_wood',{axis:'x'});
put(seatX,15,16,'stone_button',{face:'wall',facing:'east',powered:'false'});
comp(bx-1,15,16,'east','subtract');
comp(bx-1,15,17,'south','compare');
put(bx-1,15,18,wall,{lit:'false',powered:'false'});
rep(bx-2,15,18,'west');
wire(bx-3,15,18);wire(bx-3,15,17);
if(studio){
 at='stairs';
 // Descend from the control deck to the first note. Keep the return on a separate column.
 let y=midY;
 for(let x=bx-2;x>=-2;x--){
   if((bx>=12&&x===bx-5)||x===2)rep(x,y,midZ,'east');
   else wire(x,y,midZ);
   if(((bx>=12&&(x===bx-6||x===bx-7))||x<=1)&&y>1)y--;
 }
 for(let z=midZ-1;z>=2;z--){
   if(z===9)rep(-2,y,z,'south');
   else wire(-2,y,z);
   if(z!==10&&z!==9&&y>1)y--;
 }
 if(y>3)throw Error('starter height '+y);
 wire(-1,y,2);wire(0,Math.max(1,y-1),2);wire(1,1,2);rep(2,1,2,'west');
 y=(2*half-1)*3+7;
 for(let z=3;z<=midZ+4;z++){
   if(z===10)rep(-3,y,z,'north');
   else wire(-3,y,z);
   if(z!==9&&z!==10&&y>midY)y--;
 }
 for(let x=-2;x<bx;x++){
   if(x===0||x===10&&bx>12)rep(x,y,midZ+4,'west',4);
   else wire(x,y,midZ+4);
   if(x>0&&x!==9&&x!==10&&y>midY)y--;
 }
 if(y!==midY)throw Error('return height');
 at='control';
}else{
for(let x=bx-2;x>=0;x--){
 const h=x>=bx-3?15:x>=3?14:13;
 if(x===4||x===bx-5)rep(x,h,16,'east');else wire(x,h,16)
}
at="stairs";
let yy=13-delta;
for(let z=15-delta;z>=2;z--){
 if(z===11-delta)rep(0,yy,z,'south');
 else {if(z!==12-delta&&z!==10-delta&&z<18)yy--;wire(0,yy,z);}
}
wire(1,1,2);rep(2,1,2,'west');
const endY=(layers-1)*3+1;
if(small){
 for(let z=3;z<=14;z++){
  const y=16-Math.min(2,Math.max(0,z-5))-Math.min(3,Math.max(0,z-9));
  if(z===8)rep(0,y,z,'north',1);else wire(0,y,z);
 }
 wire(1,11,14);
}else{
wire(0,endY,3);wire(0,endY,4);wire(0,endY,5);
for(let z=6;z<=21;z++){
 const h=endY-Math.min(4,z-5)-Math.max(0,z-15);
 if(z===14)rep(0,h,z,'north',1);else wire(0,h,z);
}
// Divert the reset line through six music rows in the vacant control bay.
// Two 1-tick repeaters on the downlead are deducted from the first interval.
if(extraDeck){
wire(0,17,22);wire(0,17,23);wire(1,17,23);wire(2,17,23);
wire(1,14,23);wire(1,15,22);wire(1,16,21);wire(1,17,20);
}else{
wire(1,17,21);wire(1,17,20);
}
}
at='control';
wire(2,16,20);wire(3,15,20);wire(4,14,20);rep(5,14,20,'west',4);
for(let x=6;x<bx;x++)if(x===15&&bx>=18)rep(x,14,20,'west');else wire(x,x>=bx-2?15:14,20);
 }
rep(bx-1,15,19,'south',4);
if(repeat){
 wire(bx,15,20);
 comp(bx,15,19,'south','subtract');
 rep(bx,15,18,'south',4);
 rep(bx,15,17,'south',4);
 rep(bx+1,15,19,'east');
 wire(bx+2,15,19);
 put(bx+2,15,17,'lever',{face:'wall',facing:'north',powered:'false'});
}
info.sort((a,b)=>a[0]-b[0]);
button=studio?[seatX,midY,midZ]:[seatX,15-delta,16-delta];
at="seat";
signs=decorate({put:(x,y,z,...args)=>put(x,y-(studio?15-midY:delta),z-(studio?16-midZ:delta),...args),blocks,key:(x,y,z)=>key(x,y-(studio?15-midY:delta),z-(studio?16-midZ:delta)),L,R,start:seatX-1,repeat,style:process.argv[8]});
}
// A shared box can be struck from its row and from the lower row's
// isolated dust, through the instrument block. Keep both expected events.
function shareVoices(){
 const groups=Object.values(Object.groupBy(info,q=>q[0]));
 const used=new Set(), matches=[];
 const get=(...p)=>blocks.get(key(...p));
 function swap(a,b){
  if(a===b)return;
  const [x,y,z]=a.slice(3),[X,Y,Z]=b.slice(3);
  for(const dy of [0,-1]){
   const A=get(x,y+dy,z),B=get(X,Y+dy,Z);
   [A.name,B.name]=[B.name,A.name];[A.props,B.props]=[B.props,A.props];
  }
  for(const i of [1,2])[a[i],b[i]]=[b[i],a[i]];
 }
 for(const low of groups){
  const [t,,,x,y,z]=low[0];
  if(y%3!==1||low.length<2||x<=L||x>=R)continue;
  for(const high of groups){
   const [u,,,v,w,h]=high[0],d=Math.sign(h-z);
   if(v!==x||w!==y+1||Math.abs(h-z)!==3||Math.abs(t-u)<6||used.has(u)||used.has(t))continue;
   const lo=low.find(q=>q[3]===x&&q[5]===z+d), hi=high.find(q=>q[3]===x&&q[5]===h-d);
   if(!lo||!hi||get(x-1,y,z+d)||get(x+1,y,z+d))continue;
   const same=(a,b)=>a[1]===b[1]&&a[2]===b[2];
   const a=low.find(q=>high.some(k=>same(q,k))&& !['glowstone','glass'].includes(get(q[3],q[4]-1,q[5]).name));
   if(!a)continue;
   swap(hi,high.find(k=>same(a,k)));swap(lo,a);
   blocks.delete(key(x,y,z+d));blocks.delete(key(x,y-1,z+d));wire(x,y,z+d,'glass');
   lo.splice(3,3,...hi.slice(3));
   matches.push([t,u,hi[1],hi[2]]);used.add(t);used.add(u);break;
  }
 }
 return matches;
}
const shared=mode==='share'?shareVoices():[];
const offset=[studio?3:loop?9:0,0,-Math.min(...Array.from(blocks.values(),b=>b.z))];
const moved=p=>p.map((v,i)=>v+offset[i]);
const size=['x','y','z'].map((k,i)=>Math.max(...Array.from(blocks.values(),b=>b[k]))+1+offset[i]);
if(Math.max(...size)>50)throw Error('exceeds 50 '+size);
info.sort((a,b)=>a[0]-b[0]);const s=new Schematic(...size);s.dataVersion=4790;s.name=path.basename(out);s.description='Java 26.1.2 | '+layers+' layers | '+info.length+' notes';
const get=(x,y,z)=>blocks.get(key(x,y,z));
s.signs=signs.map(([a,b,c,lines])=>{let [x,y,z]=moved([a,b+(studio?midY-15:-delta),c+(studio?midZ-16:-delta)]);return {x,y,z,lines};});
const materials={};
for(const {x,y,z,name,props} of blocks.values()){
 if(name==='note_block'&&get(x,y+1,z))throw Error('covered '+key(x,y,z));
 if(name==='redstone_wire'){
  for(const [f,dx,dz] of [['north',0,-1],['south',0,1],['east',1,0],['west',-1,0]]){
   const n=get(x+dx,y,z+dz),up=get(x+dx,y+1,z+dz),down=get(x+dx,y-1,z+dz);
   const direct=n?.name==='redstone_wire'||n?.name==='stone_button'||n?.name==='comparator'||(n?.name==='repeater'&&(['west','east'].includes(n.props.facing)===!!dx));
   props[f]=direct?'side':up?.name==='redstone_wire'&&!get(x,y+1,z)?'up':!n&&down?.name==='redstone_wire'?'side':'none';
  }
  const ns=props.north!=='none'||props.south!=='none',ew=props.east!=='none'||props.west!=='none';
  for(const f of [...(!ns?['east','west']:[]),...(!ew?['north','south']:[])])if(props[f]==='none')props[f]='side';
 }
 materials[name]=(materials[name]||0)+1;
 s.set(...moved([x,y,z]),'minecraft:'+name,props);
}
const meta={shared,mode,sideRows:extraDeck?6:wings,repeat,style:process.argv[8]||'wood',seat:studio?moved([seatX,midY-1,midZ]):free?null:moved([seatX,14-delta,16-delta]),size,layers:free?Math.ceil((rows.length+wings)/count):layers,rows:rows.length,events:complete.length,notes:info.length,ticks:complete.at(-1)[0],period,onceGroups:plan?.once.length||0,button:moved(button),lamp:studio?moved([bx-1,midY,midZ+2]):free?null:moved([bx-1,15-delta,18-delta]),offset,materials,width:len,blocks:blocks.size};
return {s,meta,info:info.map(([t,n,i,...p])=>[t,n,i,...moved(p)])};
}
let chosen,reason;
for(let seed=+first;seed<+first+1;seed++){
 try{chosen=layout(+width,seed);chosen.meta.seed=seed;break;}
 catch(e){if(!/No isolated|^cut$|Overlap|covered/.test(e.message))throw e;reason=e;}
}
if(!chosen)throw reason;
const {s,meta,info}=chosen;
console.log(JSON.stringify(meta));s.save(out+'.litematic');
fs.writeFileSync(out+'_view.json',JSON.stringify({size:meta.size,grid:[...s.grid],pal:s.palette}));
fs.writeFileSync(out+'.json',JSON.stringify({...meta,info}));
