"""Offline stereo approximation at the central listening point, driven by the server event log."""
import numpy as np,subprocess,json,sys
from pathlib import Path
ff,assets,stem=sys.argv[1:4]
idx=json.loads((Path(assets)/'indexes/30.json').read_text())['objects']
def asset(n):
 h=idx['minecraft/'+n]['hash']
 return str(Path(assets)/'objects'/h[:2]/h)
sounds=json.loads(Path(asset('sounds.json')).read_text())
rate=44100;cache={};voices={}
def sample(inst,pitch):
 if (inst,pitch) in cache:return cache[inst,pitch]
 if inst not in voices:
  path=asset('sounds/'+sounds['block.note_block.'+inst]['sounds'][0]+'.ogg')
  voices[inst]=np.frombuffer(subprocess.check_output([ff,'-loglevel','error','-i',path,'-ac','1','-ar',str(rate),'-f','f32le','-']),dtype='<f4')
 raw=voices[inst]
 ix=np.arange(0,len(raw)-1,2**((pitch-12)/12))
 cache[inst,pitch]=np.interp(ix,np.arange(len(raw)),raw).astype(np.float32)
 return cache[inst,pitch]
meta=json.loads(Path(stem+'.json').read_text())
listener=np.array(meta['offset'])+[17,17.12,20]
if meta.get('mode')=='studio':listener=np.array(meta['seat'])+[0,1.62,0]
mix=np.zeros((int((meta['ticks']/10+5)*rate),2),np.float32)
for line in Path(stem+'_game.txt').read_text().splitlines():
 if line.startswith('END') or (line.startswith('NOTE ') and int(line.split()[-1])>meta['ticks']*2+20):break
 if not line.startswith('NOTE '):continue
 _,x,y,z,inst,n,t=line.split()
 p=np.array([int(x),int(y),int(z)])-listener
 dist=np.linalg.norm(p)
 pan=-.63*p[2]/max(dist,3)
 gain=(1-dist/48)*np.sqrt([1-pan,1+pan])
 start=round(int(t)/20*rate)
 v=sample(inst,int(n))
 mix[start:start+len(v)]+=v[:,None]*gain
mix*=.93/np.max(np.abs(mix))
subprocess.run([ff,'-loglevel','error','-y','-f','f32le','-ar',str(rate),'-ac','2','-i','pipe:0','-b:a','192k','-metadata','title='+sys.argv[5],sys.argv[4]],input=mix.tobytes(),check=True)
print('Rendered',len(cache),'sounds, peak',np.max(abs(mix)))
