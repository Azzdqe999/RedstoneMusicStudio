import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
const [stem='s27',jar=process.env.MC_JAR,bin=process.env.MC_JAVA_BIN]=process.argv.slice(2);
const mc=path.resolve(path.dirname(jar),'../..');
const libs=JSON.parse(fs.readFileSync(jar.slice(0,-4)+'.json')).libraries.map(l=>l.downloads?.artifact?.path).filter(Boolean).map(n=>path.join(mc,'libraries',n)).filter(f=>fs.existsSync(f));
const cp=[jar,...libs,'.'].join(path.delimiter);
const cwd=path.resolve(path.dirname(stem),'vanilla_check');
fs.mkdirSync(cwd,{recursive:true});
function run(tool,args){
 const r=spawnSync(path.join(bin,tool+'.exe'),args,{cwd,stdio:'inherit'});
 if(r.error)throw r.error;
 if(r.status)process.exit(r.status);
}
run('javac',['-encoding','UTF-8','-cp',cp,'-d','.',path.resolve('Play26.java')]);
run('java',['-Xmx1800m','-XX:ActiveProcessorCount=5','-Dfile.encoding=UTF-8','-cp',cp,'Play26',path.resolve(stem+'.litematic'),path.resolve(stem+'_game.txt'),String(Number(JSON.parse(fs.readFileSync(stem+'.json')).ticks)*2+150)]);
