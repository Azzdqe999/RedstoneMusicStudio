// Multiset intersection preserves doubled voices. Work in redstone ticks.
function common(left,right){
 const pool=right.slice(),both=[],rest=[];
 for(const n of left){
  const i=pool.findIndex(q=>q[0]===n[0]&&q[1]===n[1]);
  if(i<0)rest.push(n);else both.push(pool.splice(i,1)[0]);
 }
 return [both,rest,pool];
}
export function split(score){
 const stop=score.at(-1)[0],index=new Map(score);
 let best=null;
 for(const [p] of score){
  if(p<16||p>148||p*2<=stop)continue;
  const first=[],once=[];
  for(const t of new Set(score.map(([t])=>t%p))){
   const [both,a,b]=common(index.get(t)||[],index.get(t+p)||[]);
   if(both.length)first.push([t,both]);
   if(a.length)once.push([t,a]);
   if(b.length)once.push([t+p,b]);
  }
  first.sort((a,b)=>a[0]-b[0]);once.sort((a,b)=>a[0]-b[0]);
  if(first[0]?.[0]!==0||once.some(([t,n])=>!t||n.length>3))continue;
  const saved=first.reduce((n,e)=>n+e[1].length,0);
  const size=once.reduce((n,[t],i)=>n+1+Math.ceil((t-(once[i-1]?.[0]??0))/4),0);
  if(size+Math.ceil(p/8)>40||saved<4)continue;
  if(!best||saved>best.saved)best={p,first,once,saved};
 }
 return best;
}
export function patterns(score){
 const parts=['*',...new Set(score.flatMap(e=>e[1].map(q=>q[1])))];
 return parts.map(part=>{
 const a=score.map(([t,ns])=>[t,ns.filter(q=>part==='*'||q[1]===part).map(q=>q.join('/')).sort().join(',' )]).filter(e=>e[1]);
 const hist=new Map(),lookup=new Map(a);
 for(const [t,key] of a)for(const [u] of a){
  if(u<=t||u-t>400)continue;
  if(key===lookup.get(u))hist.set(u-t,1+(hist.get(u-t)||0));
 }
 const leaders=[...hist].sort((a,b)=>b[1]-a[1]).slice(0,4);
 let best={groups:0};
 for(let i=0;i<a.length;i++)for(let j=i+1;j<a.length;j++){
 if(Math.min(j-i,a.length-j)<=best.groups||a[i][1]!==a[j][1])continue;
 const delta=a[j][0]-a[i][0];let k=0;
 while(i+k<j&&j+k<a.length&&a[i+k][1]===a[j+k][1]&&a[j+k][0]-a[i+k][0]===delta)k++;
 if(k>best.groups)best={groups:k,start:a[i][0],second:a[j][0],end:a[i+k-1][0],notes:a.slice(i,i+k).reduce((n,q)=>n+q[1].split(',').length,0)};
 }
 return {part,events:a.length,leaders,best};
 });
}
