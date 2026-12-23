import fs from "node:fs";
import zlib from "node:zlib";

const u16 = n => { const b = Buffer.alloc(2); b.writeUInt16BE(n, 0); return b; };
const i32 = n => { const b = Buffer.alloc(4); b.writeInt32BE(n, 0); return b; };
const i64 = n => { const b = Buffer.alloc(8); b.writeBigInt64BE(BigInt(n), 0); return b; };
const str = s => { const b = Buffer.from(s, "utf8"); return Buffer.concat([u16(b.length), b]); };
const head = (t, n) => Buffer.concat([Buffer.from([t]), str(n)]);
const body = kids => Buffer.concat([...kids, Buffer.from([0])]);
const comp = (n, kids) => Buffer.concat([head(10, n), body(kids)]);
const list = (n, bodies) => Buffer.concat([head(9, n), Buffer.from([10]), i32(bodies.length), ...bodies]);
const tint = (n, v) => Buffer.concat([head(3, n), i32(v)]);
const tlong = (n, v) => Buffer.concat([head(4, n), i64(v)]);
const tstr = (n, v) => Buffer.concat([head(8, n), str(v)]);
const pos = (n, x, y, z) => comp(n, [tint("x", x), tint("y", y), tint("z", z)]);

export class Schematic {
  /** grid[i] = palette index; index order is Litematica's (y*sizeZ + z)*sizeX + x */
  constructor(sx, sy, sz) {
    this.sx = sx; this.sy = sy; this.sz = sz;
    this.dataVersion = 3700;
    this.grid = new Int32Array(sx * sy * sz);      // 0 == air
    this.palette = [{ name: "minecraft:air", props: {} }];
    this.byKey = new Map([["minecraft:air|{}", 0]]);
  }
  stateId(name, props = {}) {
    const key = name + "|" + JSON.stringify(props, Object.keys(props).sort());
    if (this.byKey.has(key)) return this.byKey.get(key);
    const id = this.palette.length;
    this.palette.push({ name, props });
    this.byKey.set(key, id);
    return id;
  }
  set(x, y, z, name, props = {}) {
    if (x < 0 || y < 0 || z < 0 || x >= this.sx || y >= this.sy || z >= this.sz) throw new Error("out of bounds " + [x,y,z]);
    this.grid[(y * this.sz + z) * this.sx + x] = this.stateId(name, props);
  }
  fill(x0, y0, z0, x1, y1, z1, name, props = {}) {
    for (let y = y0; y <= y1; y++) for (let z = z0; z <= z1; z++) for (let x = x0; x <= x1; x++) this.set(x, y, z, name, props);
  }
  get bits() { return Math.max(2, 32 - Math.clz32(this.palette.length - 1)); }
  toNBT() {
    const bits = this.bits, V = this.sx * this.sy * this.sz, numLongs = Math.ceil(V * bits / 64);
    const words = new Uint32Array(numLongs * 2);
    let p = 0;
    for (let i = 0; i < V; i++) {
      const v = this.grid[i];
      const w = p >>> 5, s = p & 31;
      if (s + bits <= 32) words[w] |= v << s;
      else { words[w] |= v << s; words[w + 1] |= v >>> (32 - s); }
      p += bits;
    }
    const be = Buffer.alloc(numLongs * 8);
    for (let j = 0; j < numLongs; j++) { be.writeUInt32BE(words[2*j+1], j*8); be.writeUInt32BE(words[2*j], j*8+4); }
    const now = Date.now();
    const paletteBodies = this.palette.map(st => {
      const props = Object.keys(st.props).sort().map(k => tstr(k, String(st.props[k])));
      return body(props.length ? [tstr("Name", st.name), comp("Properties", props)] : [tstr("Name", st.name)]);
    });
    return Buffer.concat([
      head(10, ""), tint("MinecraftDataVersion", this.dataVersion), tint("Version", 6), tint("SubVersion", 1),
      comp("Metadata", [
        tstr("Name", this.name ?? "schematic"), tstr("Author", "DSH"), tstr("Description", this.description ?? ""),
        tint("RegionCount", 1), tint("TotalVolume", V), tint("TotalBlocks", this.countNonAir()),
        tlong("TimeCreated", now), tlong("TimeModified", now), pos("EnclosingSize", this.sx, this.sy, this.sz),
      ]),
      head(10, "Regions"), head(10, "Main"),
      list("BlockStatePalette", paletteBodies),
      head(12, "BlockStates"), i32(numLongs), be,
      list("TileEntities", (this.signs??[]).map(({x,y,z,lines})=>{
        const flag=(k,v)=>Buffer.concat([head(1,k),Buffer.from([v])]);
        const side=(k,a)=>comp(k,[tstr("color","yellow"),flag("has_glowing_text",1),
          Buffer.concat([head(9,"messages"),Buffer.from([8]),i32(4),...a.map(str)])]);
        return body([tstr("id","minecraft:sign"),tint("x",x),tint("y",y),tint("z",z),flag("is_waxed",1),
          side("front_text",lines),side("back_text",["","","",""]),comp("components",[])]);
      })), list("PendingBlockTicks", []), list("PendingFluidTicks", []), list("Entities", []),
      pos("Position", 0, 0, 0), pos("Size", this.sx, this.sy, this.sz),
      Buffer.from([0]), Buffer.from([0]), Buffer.from([0]),
    ]);
  }
  countNonAir() { let n = 0; for (let i = 0; i < this.grid.length; i++) if (this.grid[i] !== 0) n++; return n; }
  save(file) { fs.writeFileSync(file, zlib.gzipSync(this.toNBT(), { level: 9 })); return file; }
  dumpJSON(file) {
    const names = this.grid.length ? Array.from(this.grid, v => this.palette[v].name.replace("minecraft:", "")) : [];
    fs.writeFileSync(file, JSON.stringify({ size: [this.sx, this.sy, this.sz], blocks: names }));
  }
}
