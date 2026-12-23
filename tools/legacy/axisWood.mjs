// Corridor in pre-offset coordinates. Keep the 3 x 3 walking space clear.
export function decorate({put:place,blocks,key,R,start,repeat=false,style="wood"}){
 function put(x,y,z,name,props={}) {
   if (style==='wood' || name==='lantern') return place(x,y,z,name,props);
   const quartz=style==='quartz';
   const hash=Math.imul(x+31,73856093)^Math.imul(y+47,19349663)^Math.imul(Math.abs(z-16)+29,83492791);
   const index=(Math.imul(hash^(hash>>>16),0x45d9f3b)>>>0)%100;
   const stone=index<35?'deepslate_tile':index<70?'deepslate_brick':'polished_deepslate';
   if(name.endsWith('_glass')) return place(x,y,z,quartz?'light_blue_stained_glass':'gray_stained_glass');
   if(name.endsWith('_stairs')) return place(x,y,z,(quartz?'smooth_quartz':stone)+'_stairs',props);
   if(name.endsWith('_slab')||name.endsWith('_fence'))
     return place(x,y,z,(quartz?'quartz':stone)+'_slab',{type:'bottom',waterlogged:'false'});
   if(quartz){
     if(props.axis) return place(x,y,z,'quartz_pillar',props);
     return place(x,y,z,name==='dark_oak_planks'?'quartz_bricks':name==='oak_planks'?'quartz_block':'smooth_quartz');
   }
   const full=stone==='polished_deepslate'?stone:stone+'s';
   place(x,y,z,full);
 }
 const end=R+1, middle=16;
 const log=(x,y,z,axis='y')=>put(x,y,z,'stripped_spruce_log',{axis});
 const dark='dark_oak_planks', light='stripped_oak_wood', glass='gray_stained_glass';
 const bays=Math.max(1,Math.round((end-start)/4));
 const posts=Array.from({length:bays+1},(_,i)=>start+Math.round(i*(end-start)/bays));
 const lights=posts.slice(1).map((x,i)=>Math.floor((x+posts[i])/2));
 if(repeat&&posts[1]>start+3)lights[0]=start+3;
 for(let x=start;x<=end;x++){
  const post=posts.includes(x),lit=lights.includes(x);
  for(let z=14;z<=18;z++){
   const span=Math.abs(z-middle);
   if(x===start+1&&z===16)put(x,13,z,'stripped_oak_log',{axis:'y'});
   else put(x,13,z,span===2||post&&span===1?dark:span===1?'spruce_planks':'oak_planks');
   if(post)log(x,17,z,'z');
   else if(span===1)log(x,17,z,'x');
   else put(x,17,z,span===0?'birch_planks':dark);
  }
  for(const side of [-1,1]){
   const z=middle+2*side, facing=side<0?'north':'south';
   if(repeat&&x<=start+2){
    for(let y=14;y<=16;y++)log(x,y,z);
    continue;
   }
   if(post){for(let y=14;y<=16;y++)log(x,y,z);continue}
   for(let y=14;y<=16;y++)put(x,y,z+side,y===15?glass:dark);
   if(lit){
    put(x,14,z,'dark_oak_slab',{type:'bottom',waterlogged:'false'});
    put(x,15,z,'lantern',{hanging:'true',waterlogged:'false'});
    put(x,16,z,'spruce_planks');
   }else{
    put(x,14,z,'dark_oak_fence',{west:String(!lights.includes(x-1)),east:String(!lights.includes(x+1)),north:String(side<0),south:String(side>0),waterlogged:'false'});
    put(x,15,z,'brown_stained_glass');
    put(x,16,z,'spruce_stairs',{facing,half:'top',shape:'straight',waterlogged:'false'});
   }
  }
 }
 for(let z=15;z<=17;z++){
  put(start,14,z,dark);
  if(z!==16) log(start,15,z);
  log(start,16,z,'z');
 }
 if(repeat){
  place(start+1,16,17,'dark_oak_wall_sign',{facing:'north',waterlogged:'false'});
 }
 for(let x=start+1;x<=end;x++)for(let z=15;z<=17;z++)for(let y=14;y<=16;y++){
  const obj=blocks.get(key(x,y,z));
  if(repeat&&z===17&&x===start+1&&y===16)continue;
  if(obj&&!['stone_button','lever'].includes(obj.name))throw Error('walkway obstructed');
 }
 return repeat?[[start+1,16,17,['循环播放','↑ 开启','↓ 关闭','本曲结束生效']]]:[];
}
