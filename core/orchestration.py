"""Translate concert pitch to note block keys before layout; JSON already uses block keys."""
import struct
from collections import Counter
SHIFT={'bass':-24,'guitar':-12,'flute':12,'bell':24,'chime':24,'xylophone':24}
DRUM={'click','basedrum','snare'}
KNOWN=set(SHIFT)|DRUM|{'harp','pling'}
def fold(p):
 while p<54:p+=12
 while p>78:p-=12
 return p
def arrange(raw,smart=True):
 score=[];lost=old=0;counts=Counter()
 for t,notes in raw:
  group=[]
  for pitch,inst in notes:
   if not isinstance(pitch,int) or isinstance(pitch,bool) or not 0<=pitch<=127:
    raise ValueError(f'非法 MIDI 音高: {pitch!r}')
   # Keep the core pipeline total. Inputs from MIDI or hand-authored JSON can
   # contain an absent/unknown program name. The layout engine only accepts
   # the instruments it knows, so use the neutral harp voice as a stable
   # fallback instead of emitting a score that fails much later in engine.mjs.
   if inst not in KNOWN:
    inst='harp'
   if inst not in DRUM:
    old+=int(fold(pitch)+SHIFT.get(inst,0)!=pitch)
    if smart:
     # Preserve existing instruments where they have enough register.
     key=pitch-SHIFT.get(inst,0)
     if not 54<=key<=78:
      if pitch<42:inst='bass'
      elif pitch<54:inst='guitar'
      elif pitch<=78:inst='harp'
      elif pitch<=90:inst='flute'
      else:inst='chime'
     elif inst=='harp' and pitch>=72:inst='pling'
     key=fold(pitch-SHIFT.get(inst,0))
    else:key=fold(pitch)
    lost+=int(key+SHIFT.get(inst,0)!=pitch)
   else:key=fold(pitch)
   counts[inst]+=1
   group.append((key,inst))
  score.append([t,group])
 return score,{'intelligent':smart,'oldOctaveChanges':old,'octaveChanges':lost,'voices':dict(counts)}
def var(n):
 out=[n&127];n>>=7
 while n:out.insert(0,(n&127)|128);n>>=7
 return bytes(out)
def write_midi(score,path):
 # 100 PPQ at 120 bpm: 20 ticks per redstone tick. No invented sustain pedal.
 programs={'harp':0,'pling':10,'guitar':24,'bass':32,'flute':73,'bell':14,'chime':14,'xylophone':13}
 names=list(dict.fromkeys(i for _,g in score for _,i in g if i not in DRUM))
 chans=dict(zip(names,[i for i in range(16) if i!=9]))
 events=[(0,0,bytes([192+c,programs.get(i,0)])) for i,c in chans.items()]
 last={}
 for t,notes in reversed(score):
  for key,i in notes:
   m=fold(key)+SHIFT.get(i,0); c=chans.get(i,9);start=t*20
   end=min(start+(18 if c==9 else 65),last.get((m,c),start+66)-1)
   last[m,c]=start
   events.extend([(start,2,bytes([144+c,m,94])),(max(start+1,end),1,bytes([128+c,m,0]))])
 body=bytearray.fromhex('00ff510307a120');tick=0
 for t,k,data in sorted(events):
  body+=var(t-tick)+data;tick=t
 body+=bytes.fromhex('00ff2f00')
 path.write_bytes(b'MThd'+struct.pack('>IHHH',6,0,1,100)+b'MTrk'+struct.pack('>I',len(body))+body)
