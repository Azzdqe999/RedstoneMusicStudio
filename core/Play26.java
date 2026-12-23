import java.io.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.packs.repository.ServerPacksSource;
import net.minecraft.gametest.framework.GameTestServer;
import net.minecraft.world.level.storage.LevelStorageSource;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.BlockEventData;
import net.minecraft.nbt.*;
import it.unimi.dsi.fastutil.objects.ObjectLinkedOpenHashSet;

public class Play26 {
 static final BlockPos origin = new BlockPos(8,110,8);
 static class Trace extends ObjectLinkedOpenHashSet<BlockEventData> {
   final ServerLevel level;
   final PrintWriter file;
   int step=0,count=0;
   Trace(ServerLevel l,PrintWriter w){level=l;file=w;}
   public boolean add(BlockEventData event){
     boolean result=super.add(event);
     if(result&&event.block()==Blocks.NOTE_BLOCK){
       var p=event.pos(); var state=level.getBlockState(p);var q=p.subtract(origin);
       file.println("NOTE "+q.getX()+" "+q.getY()+" "+q.getZ()+" "+state.getValue(NoteBlock.INSTRUMENT).getSerializedName()+" "+state.getValue(NoteBlock.NOTE)+" "+step);
       count++;
     }
     return result;
   }
 }
 static void verify(String[] args) throws Exception {
   SharedConstants.tryDetectVersion();
   Bootstrap.bootStrap();
   var root=NbtIo.readCompressed(Path.of(args[0]),NbtAccounter.unlimitedHeap());
   var reg=root.getCompoundOrEmpty("Regions").getCompoundOrEmpty("Main");
   var size=reg.getCompoundOrEmpty("Size");
   int sx=size.getIntOr("x",0),sy=size.getIntOr("y",0),sz=size.getIntOr("z",0);
   var data=reg.getLongArray("BlockStates").orElseThrow();
   var pal=reg.getListOrEmpty("BlockStatePalette");
   var folder=Files.createTempDirectory(Path.of("."),"score-");
   var access=LevelStorageSource.createDefault(folder).createAccess("Score");
   var server=GameTestServer.create(Thread.currentThread(),access,ServerPacksSource.createPackRepository(access),Optional.empty(),false,1);
   var init=GameTestServer.class.getDeclaredMethod("initServer");
   init.setAccessible(true);init.invoke(server);
   ServerLevel l=server.overworld();
   var lookup=l.registryAccess().lookupOrThrow(Registries.BLOCK);
   var states=new BlockState[pal.size()];
   for(int i=0;i<states.length;i++)states[i]=NbtUtils.readBlockState(lookup,pal.getCompoundOrEmpty(i));
   int bits=Math.max(2,32-Integer.numberOfLeadingZeros(states.length-1));
   for(int x=0;x<=(sx+8)/16;x++)for(int z=0;z<=(sz+8)/16;z++){l.setChunkForced(x,z,true);l.getChunk(x,z);}
   var poll=net.minecraft.server.MinecraftServer.class.getDeclaredMethod("pollTask");
   poll.setAccessible(true);
   var counter=net.minecraft.server.MinecraftServer.class.getDeclaredField("tickCount");
   counter.setAccessible(true);
   long deadline=System.currentTimeMillis()+20000;
   for(int x=0;x<=(sx+8)/16;x++)for(int z=0;z<=(sz+8)/16;z++){
     long chunk=(x&0xffffffffL)|((long)z<<32);
     while(!l.isPositionTickingWithEntitiesLoaded(chunk)){
       if(System.currentTimeMillis()>deadline)throw new Error("chunk not ticking "+x+","+z+" range "+l.shouldTickBlocksAt(chunk));
       counter.setInt(server,counter.getInt(server)+1);
       for(int n=0;n<100&&(boolean)poll.invoke(server);n++){}
       l.getChunkSource().pollTask();
       l.tick(()->true);
       l.getChunkSource().tick(()->true,false);
     }
   }
   for(int i=0;i<15;i++){l.tick(()->true);}
   System.out.println("Loaded "+sx+"x"+sy+"x"+sz);
   BlockPos start=null,lamp=null,lever=null;
   var loaded=new LinkedHashMap<BlockPos,BlockState>();
   for(int i=0;i<sx*sy*sz;i++){
     int index=(i*bits)>>>6,shift=(i*bits)&63;
     long v=data[index]>>>shift;
     if(shift+bits>64)v|=data[index+1]<<(64-shift);
     var s=states[(int)v&((1<<bits)-1)];
     if(s.isAir())continue;
     var p=origin.offset(i%sx,i/(sx*sz),(i/sx)%sz);
     if(s.is(Blocks.STONE_BUTTON)){if(start!=null)throw new Error("extra button"); start=p;}
     if(s.is(Blocks.LEVER))lever=p;
     if(s.is(Blocks.WAXED_COPPER_BULB))lamp=p;
     l.setBlock(p,s,Block.UPDATE_ALL);
     loaded.put(p,s);
   }
   var tiles=reg.getListOrEmpty("TileEntities");
   for(int k=0;k<tiles.size();k++){
     var tag=tiles.getCompoundOrEmpty(k);var p=origin.offset(tag.getIntOr("x",0),tag.getIntOr("y",0),tag.getIntOr("z",0));
     var be=net.minecraft.world.level.block.entity.BlockEntity.loadStatic(p,l.getBlockState(p),tag,l.registryAccess());
     if(be==null)throw new Error("block entity not loaded");l.setBlockEntity(be);
   }
   for(int i=0;i<20;i++)l.tick(()->true);
   var lights=loaded.keySet().stream().filter(p->loaded.get(p).is(Blocks.REDSTONE_LAMP)).toList();
   if(lever!=null){
     if(!(l.getBlockEntity(lever.above()) instanceof net.minecraft.world.level.block.entity.SignBlockEntity sign)
        ||!sign.getFrontText().getMessage(0,false).getString().equals("循环播放"))throw new Error("Missing repeat label");
     for(var floor=start.below(2);l.getBlockState(floor).isCollisionShapeFullBlock(l,floor);floor=floor.east()){
       for(int h=1;h<=3;h++)if(!l.isEmptyBlock(floor.above(h))&&!floor.above(h).equals(start))throw new Error("Path blocked "+floor);
     }
   }else if(tiles.size()>0){
     for(int x=16;x<=39;x++)for(int z=18;z<=22;z++){
       var ground=origin.offset(x+5,17,z+5);
       if(!l.getBlockState(ground).isCollisionShapeFullBlock(l,ground))throw new Error("Missing floor "+ground);
       for(int h=1;h<=(x==35?3:4);h++)if(!l.isEmptyBlock(ground.above(h)))throw new Error("Path blocked "+ground.above(h));
     }
     for(int y=1;y<=17;y++)if(!l.getBlockState(origin.offset(45,y,25)).is(Blocks.LADDER))throw new Error("Access ladder");
     System.out.println("Placed: route clear, 5 wide, ladder 17");
   }
   var flashed=new HashSet<BlockPos>();
   int bad=0;
   for(var e:loaded.entrySet()){
     var p=e.getKey();var s=l.getBlockState(p);
     var correct=Block.updateFromNeighbourShapes(s,l,p);
     if(!s.canSurvive(l,p)||s!=e.getValue()||correct!=s||(s.is(Blocks.NOTE_BLOCK)&&!l.isEmptyBlock(p.above()))){
       if(++bad<12)System.out.println("Difference "+p.subtract(origin)+" expected "+e.getValue()+" actual "+s+" corrected "+correct);
     }
   }
   System.out.println("Placed "+loaded.size()+" mismatches "+bad);
   try(var out=new PrintWriter(Files.newBufferedWriter(Path.of(args[1])))){
     var f=ServerLevel.class.getDeclaredField("blockEvents"); f.setAccessible(true);
     var old=(Set<BlockEventData>)f.get(l);
     var trace=new Trace(l,out);trace.addAll(old);f.set(l,trace);
     int steps=Integer.parseInt(args[2]);
     for(int pass=lever==null?1:0;pass<=2;pass++){
       int duration=pass==0?2*steps:steps;
       int starts=0;
       out.println("PLAY "+pass);
       trace.step=0;trace.count=0;
       ((ButtonBlock)Blocks.STONE_BUTTON).press(l.getBlockState(start),l,start,null);
       long t=l.getGameTime();
       boolean busy=false;flashed.clear();
       for(int i=1;i<=duration;i++){
         trace.step=i;
         counter.setInt(server,counter.getInt(server)+1);
         if(i%10==0)for(int n=0;n<100&&(boolean)poll.invoke(server);n++){}
         if(i==10)System.out.println("tick "+l.getBlockTicks().count()+" active "+l.isPositionTickingWithEntitiesLoaded(4294967297L)+" debug "+l.isDebug());
         l.tick(()->true);
         boolean lit=lamp!=null&&l.getBlockState(lamp).getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.LIT);
         if(!busy&&lit)starts++;
         if(lever!=null&&((pass==0&&starts==2&&lit&&!busy)||(pass!=0&&i==20)||i==duration-25)){
           var state=l.getBlockState(lever);
           l.setBlock(lever,state.setValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.POWERED,i!=duration-25),Block.UPDATE_ALL);
           l.updateNeighborsAt(lever.south(),Blocks.LEVER);
         }
         if(busy!=lit){busy=lit;System.out.println("PLAYING "+lit+" "+i);out.println("STATE "+lit+" "+i);}
         if(lamp!=null&&pass==2&&i<steps-150&&(i==30||i==1000||i==2650||i==5060)) {
          ((ButtonBlock)Blocks.STONE_BUTTON).press(l.getBlockState(start),l,start,null);
          out.println("REPRESS "+i);
         }
         for(var p:lights)if(l.getBlockState(p).getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.LIT))flashed.add(p);
         if(i%500==0)out.flush();
       }
       System.out.println("PLAYING lights "+flashed.size()+"/"+lights.size());
       out.println("LIGHTS "+flashed.size()+"/"+lights.size());
       int changed=0;
       for(var e:loaded.entrySet())if(l.getBlockState(e.getKey())!=e.getValue()){
         if(++changed<14)System.out.println("Still active "+e.getKey().subtract(origin)+" "+l.getBlockState(e.getKey()));
       }
       out.println("END "+pass+" notes "+trace.count+" elapsed "+(l.getGameTime()-t)+" unrestored "+changed+" placementErrors "+bad);
       out.flush();
       System.out.println("Pass "+pass+" notes "+trace.count+" elapsed "+(l.getGameTime()-t)+" unrestored "+changed);
     }
   }
   server.close();
 }
 public static void main(String[] args) {
   try{verify(args);System.exit(0);}catch(Throwable e){e.printStackTrace();System.exit(1);}
 }
}
