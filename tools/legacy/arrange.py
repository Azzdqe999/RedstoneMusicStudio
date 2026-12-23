"""Match a performance to redstone ticks, preserve the complete score, orchestrate selected voices."""
import numpy as np, json,sys,subprocess
from pathlib import Path
src=json.loads(Path('events.json').read_text())
fs=12000; hop=1200
wave=np.frombuffer(subprocess.check_output([sys.argv[1],'-loglevel','error','-i',sys.argv[2],'-ac','1','-ar',str(fs),'-f','f32le','-']),dtype='<f4')
frames=np.lib.stride_tricks.sliding_window_view(np.pad(wave,2400),4800)[::hop]
rms=np.sqrt((frames**2).mean(axis=1))
sp=abs(np.fft.rfft(frames*np.hanning(4800),8192))
freqs=440*2**((np.arange(33,103)-69)/12)
bins=np.rint(freqs*8192/fs).astype(int)
mags=np.maximum.reduce([sp[:,bins+d] for d in [-1,0,1]])
C=np.stack([np.sum(mags[:,(np.arange(33,103)%12)==k]**1.25,axis=1) for k in range(12)],axis=1)
C=C/np.maximum(1e-8,np.linalg.norm(C,axis=1,keepdims=True))
T=src[-1][0]+1
P=np.zeros((T,12))
for t,ns in src:
 for n,_ in ns:
  for h in range(min(10,T-t)):P[t+h,n%12]+=np.exp(-h/4)
P/=np.maximum(1e-8,np.linalg.norm(P,axis=1,keepdims=True))
# banded dynamic time warping
cost=1-P@C.T
M=len(C);D=np.full((T+1,M+1),1e8);D[0,0]=0
for i in range(1,T+1):
 for j in range(max(1,round(i*M/T)-110),min(M+1,round(i*M/T)+111)):
  D[i,j]=cost[i-1,j-1]+min(D[i-1,j-1],D[i-1,j]+.29,D[i,j-1]+.29)
i,j=T,M;pos=np.zeros(T,dtype=int)
while i*j>0:
 pos[i-1]=j-1
 d=np.argmin([D[i-1,j-1],D[i-1,j]+.29,D[i,j-1]+.29]);i-=int(d!=2);j-=int(d!=1)
level=np.clip((rms-np.percentile(rms,12))/(np.percentile(rms,92)-np.percentile(rms,12)),0,1)
print('aligned',[(i,round(pos[i]/10,1),round(float(level[pos[i]]),2)) for i in range(0,T,150)])
perf=[];added=[]
for t,ns in src:
 j=pos[t];s=j/10;v=level[j];top=max(n for n,_ in ns);low=min(n for n,_ in ns)
 rich=110<s<147 or 197<s<224
 out=[]
 for n,orig in ns:
  ins=orig
  if n<44:ins='bass'
  elif n<54:ins='guitar' if n>=48 else 'bass'
  elif s<20:ins='harp' if n<78 else 'pling'
  elif orig=='flute':ins='flute'
  elif 20<=s<60:ins='harp' if n!=top else 'pling'
  elif rich:
   if n==top and n>71:ins='flute' if t%3==0 else 'pling'
   elif orig=='xylophone':ins='harp' if n<78 else 'xylophone'
   elif n<=62:ins='guitar'
  elif s>225:ins='harp' if n<83 else 'pling'
  elif n==top and n>=78:ins='pling'
  elif n>=60:ins='harp'
  out.append([n,ins])
 def add(n,ins):
  if len(out)<5 and [n,ins] not in out:
   out.append([n,ins]);added.append([t,n,ins])
 if t and t%24==0 and top>=69 and (s<60 or s>=223) and len(out)<=3:
  add(top,'chime' if s>224 or s<20 else 'bell')
 if rich and t%3==0 and len(out)<=2 and v>.28:
  if low>=66: add(low-12,'guitar' if low<77 else 'harp')
  elif top>low: add(top,'flute')
 if rich and t%12==0 and v>.37 and len(out)<4:
  add(54,'basedrum')
 if not rich and 60<s<197 and v>.42 and t%6==0 and len(out)<=2:
  add(low if low<57 else low-12,'bass' if low<=58 else 'guitar')
 if t%12==0 and v>.6 and len(out)<=3 and top>=70: add(top,'xylophone' if rich else 'pling')
 if (s<20 or s>228) and t>0 and t%6==0 and len(out)==1:add(top-12,'harp')
 # Preserve each pitch but separate octaves folded onto identical blocks.
 used=set()
 for q in out:
  n=q[0]
  while n>78:n-=12
  while n<54:n+=12
  if (n,q[1]) in used:
   q[1]=next(i for i in ['harp','pling','guitar','flute','xylophone','bell'] if (n,i) not in used)
  used.add((n,q[1]))
 perf.append([t,out])
print('Added',len(added),'total',sum(len(x[1]) for x in perf))
Path('enhanced.json').write_text(json.dumps(perf))
Path('记录/对齐.json').write_text(json.dumps(dict(seconds=len(wave)/fs,scoreTickToAudioFrame=pos.tolist(),rms=rms.round(5).tolist(),added=added)))
