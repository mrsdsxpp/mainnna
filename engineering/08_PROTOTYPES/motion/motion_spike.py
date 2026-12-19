"""KINETRA motion spike, not the application. Pure-Python 2D solvers, fixed 120 Hz.
python motion_spike.py --test
python motion_spike.py --demo /new/directory   # also requires Pillow, FFmpeg and ffprobe
"""
import argparse, array, hashlib, json, math, os, platform, shutil, subprocess, sys, tempfile, time, wave
from pathlib import Path
from dataclasses import dataclass
from math import cos,sin,pi,hypot,sqrt
HZ=120; DT=1/HZ; TAU=2*pi
def sub(a,b): return (a[0]-b[0],a[1]-b[1])
def add(a,b): return (a[0]+b[0],a[1]+b[1])
def mul(a,b): return (a[0]*b,a[1]*b)
def dot(a,b): return a[0]*b[0]+a[1]*b[1]
def cross(a,b): return a[0]*b[1]-a[1]*b[0]
def perp(a): return (-a[1],a[0])
def unit(a): return mul(a,1/max(1e-14,hypot(*a)))
def wrap(a):return (a+pi)%TAU-pi
def digest(x):return hashlib.sha256(json.dumps(x,separators=(',',':'),allow_nan=False).encode()).hexdigest()
class RNG:
 def __init__(self,s):self.s=s&0xffffffff
 def number(self):
  self.s=(1664525*self.s+1013904223)&0xffffffff
  return self.s/4294967296
class Ring:
 def __init__(self,seed,closed=False):
  rr=RNG(seed); self.r=1.;self.ball=.048;self.thick=.015;self.omega=1.35;self.base=rr.number()*TAU
  self.gap=0 if closed else .54;self.p=(-.25,.20);self.v=(2.25+rr.number(),.4);self.gravity=1.35
  self.tick=0;self.ev=[];self.contacts=0;self.capped=0;self.escaped=False
 def geometry(self,p,t):
  a=math.atan2(p[1],p[0]);g=self.base+t*self.omega;d=wrap(a-g)
  # Closest point of solid circular arc: radial projection or nearest rounded endpoint.
  a=g+(self.gap if d>=0 else -self.gap) if abs(d)<self.gap else a
  q=(self.r*cos(a),self.r*sin(a)); delta=sub(p,q)
  return hypot(*delta)-self.ball-self.thick,unit(delta),q
 def advance(self):
  start=self.tick/HZ;self.v=add(self.v,(0,self.gravity*DT));elapsed=0.;last=False
  for _ in range(72):
   left=DT-elapsed
   if left<1.e-11:break
   dist,n,q=self.geometry(self.p,start+elapsed)
   if dist<=2.e-6:
    vn=dot(sub(self.v,mul(perp(q),self.omega)),n)
    if vn<0:
     j=-(1+.93)*vn; self.v=add(self.v,mul(n,j));self.contacts+=1
     if not last and j>.1:self.ev.append((self.tick,round(elapsed*HZ,7),'glass',round(self.p[0],5),round(j,5)))
    self.p=add(self.p,mul(n,6.e-5-min(dist,0)));last=True
   else:
    bound=hypot(*self.v)+self.r*abs(self.omega)
    h=min(left,.99*dist/max(bound,1.e-12));self.p=add(self.p,mul(self.v,h));elapsed+=h;last=False
  else:self.capped+=1 # Fail closed; do not jump through geometry on exhaustion.
  if hypot(*self.p)>self.r+self.ball+self.thick+.0003:self.escaped=True
  self.tick+=1
 def snapshot(self):return (self.tick,tuple(round(a,9) for a in self.p+self.v),self.escaped)
@dataclass
class Box:
 p:tuple;w:float;h:float;mass:float=1.;angle:float=0.;v:tuple=(0.,0.);spin:float=0.
 @property
 def inv(self):return 1/self.mass if self.mass else 0
 @property
 def invI(self):return 12*self.inv/(self.w**2+self.h**2)
 def verts(self):
  u=(cos(self.angle),sin(self.angle));v=perp(u);a=mul(u,self.w/2);b=mul(v,self.h/2)
  return [add(self.p,add(mul(a,i),mul(b,j))) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
def clip(poly,a,b):
 out=[];edge=sub(b,a)
 for p,q in zip(poly,poly[1:]+poly[:1]):
  f=cross(edge,sub(p,a));s=cross(edge,sub(q,a))
  if f>=0:out.append(p)
  if (f>=0)!=(s>=0):out.append(add(p,mul(sub(q,p),f/(f-s))))
 return out
def contact(a,b,av,bv):
 normal=(0.,1.);pen=1e10
 for verts in (av,bv):
  for k in (0,1):
   n=unit(perp(sub(verts[k+1],verts[k])));aa=[dot(p,n) for p in av];bb=[dot(p,n) for p in bv]
   dep=min(max(aa),max(bb))-max(min(aa),min(bb))
   if dep<=0:return None
   if dep<pen:
    pen=dep;normal=n if dot(sub(b.p,a.p),n)>=0 else mul(n,-1)
 pts=av[:]
 for p,q in zip(bv,bv[1:]+bv[:1]):
  pts=clip(pts,p,q)
  if not pts:return None
 t=perp(normal);u=sorted(dot(p,t) for p in pts)
 m=(max(dot(p,normal) for p in av)+min(dot(p,normal) for p in bv))*.5
 us=[u[0],u[-1]] if u[-1]-u[0]>1.e-4 else [u[0]]
 return pen,normal,[add(mul(normal,m),mul(t,s)) for s in us]
def kick(a,b,ra,rb,d,j):
 imp=mul(d,j);a.v=sub(a.v,mul(imp,a.inv));b.v=add(b.v,mul(imp,b.inv))
 a.spin-=cross(ra,imp)*a.invI;b.spin+=cross(rb,imp)*b.invI
class Tower:
 def __init__(self,seed):
  self.tick=0;self.ev=[];self.maxpen=0.; self.rr=RNG(seed)
  self.boxes=[Box((0,-.25),8,.5,0)]+[Box(((self.rr.number()-.5)*.006,.1+i*.20),.47,.20) for i in range(8)]
  self.initial=self.boxes[-1].p[1];self.substeps=5;self.prior={}
 def advance(self):
  if self.tick==120:self.boxes[2].v=(-6.,0.);self.boxes[2].spin=8.
  for h in range(self.substeps):self._substep(h)
  self.tick+=1
 def _substep(self,h):
  dt=DT/self.substeps
  for b in self.boxes[1:]:
   b.v=add(b.v,(0,-9.81*dt));b.p=add(b.p,mul(b.v,dt));b.angle+=b.spin*dt
  vv=[b.verts() for b in self.boxes];cs=[]
  for i,a in enumerate(self.boxes):
   for j in range(i+1,len(self.boxes)):
    b=self.boxes[j]
    if i and hypot(*sub(a.p,b.p))>.52:continue
    c=contact(a,b,vv[i],vv[j])
    if not c:continue
    d,n,pts=c;self.maxpen=max(d,self.maxpen);t=perp(n)
    for p in pts:
     ra,rb=sub(p,a.p),sub(p,b.p)
     kn=a.inv+b.inv+cross(ra,n)**2*a.invI+cross(rb,n)**2*b.invI
     kt=a.inv+b.inv+cross(ra,t)**2*a.invI+cross(rb,t)**2*b.invI
     cs.append([a,b,ra,rb,n,t,min(.32,.23*max(0,d-.001)/dt),1/kn,1/kt,0.,0.])
  for _ in range(14):
   for c in cs:
    a,b,ra,rb,n,t,bias,mn,mt,jold,kold=c
    rv=sub(add(b.v,mul(perp(rb),b.spin)),add(a.v,mul(perp(ra),a.spin)))
    j=max(0,jold+(bias-dot(rv,n))*mn);kick(a,b,ra,rb,n,j-jold)
    rv=sub(add(b.v,mul(perp(rb),b.spin)),add(a.v,mul(perp(ra),a.spin)))
    k=max(-.55*j,min(.55*j,kold-dot(rv,t)*mt));kick(a,b,ra,rb,t,k-kold)
    c[9:]=j,k
  # Rising impulse on newly colliding/re-contacting pairs; sustained support is silent.
  bypair={}
  for c in cs:
   ai,bi=(next(i for i,v in enumerate(self.boxes) if v is b) for b in c[:2])
   k=(ai,bi); old=bypair.get(k,(0,0));bypair[k]=(old[0]+c[9],c[0].p[0]+c[2][0])
  for pair,(j,x) in sorted(bypair.items()):
   if j-self.prior.get(pair,0)>.17 and self.tick>=120:self.ev.append((self.tick,h/self.substeps,'wood',round(x/2,5),round(j,5)))
  self.prior={k:v[0] for k,v in bypair.items()}
 def snapshot(self):return self.tick,[[round(z,8) for z in (*b.p,b.angle,*b.v,b.spin)] for b in self.boxes[1:]]
def run(world,ticks):
 for _ in range(ticks):world.advance()
 return world
def checks():
 r={}
 # Ring: many independently seeded launch directions and fast rotating closed walls.
 max_r=0.;caps=0;contacts=0
 for s in range(64):
  w=Ring(s,True);rr=RNG(s+987);a=rr.number()*TAU;v=1+rr.number()*11
  w.v=(v*cos(a),v*sin(a));w.omega=-6+12*rr.number();w.p=(0.,0.)
  for _ in range(300):
   w.advance(); max_r=max(max_r,hypot(*w.p));assert hypot(*w.p)<=w.r-w.ball-w.thick+.0001
  contacts+=w.contacts;caps+=w.capped
 assert contacts>200
 r['closed_ring']={'seeds':64,'ticks_each':300,'contacts':contacts,'max_center_radius':round(max_r,8),'iteration_caps':caps}
 # Directed rotating endpoints and open/blocked launches; compare to static geometry at crossing.
 passes=blocks=0
 for s in range(40):
  w=Ring(s);w.gravity=0.;w.p=(0.,0.);w.omega=(.65+2.35*s/39)*(-1 if s%2 else 1);w.base=.2+s*TAU/40
  angle=w.base+w.omega/8+(0 if s<20 else pi)
  w.v=(8*cos(angle),8*sin(angle));run(w,20)
  if s<20:assert w.escaped;passes+=1
  else:assert not w.escaped and w.contacts;blocks+=1
 r['open_ring']={'directed_escapes':passes,'directed_solids':blocks}
 w=Ring(5);w.gravity=0.;w.p=(.91*cos(.46),.91*sin(.46));w.base=0.;w.omega=-4.;w.v=(3*cos(.46),3*sin(.46));run(w,12)
 assert w.contacts and not w.escaped;r['moving_lip_contacts']=w.contacts
 # Same simulation at differing preview ticks and independent instantiations.
 def sample(seed,fps):
  w=Ring(seed); snapshots={}
  for k in range(360+1):
   if k%max(1,HZ//fps)==0:snapshots[k]=w.snapshot()
   if k<360:w.advance()
  return snapshots
 x,y,z=sample(51,15),sample(51,30),sample(51,60)
 assert all(x[t]==y[t]==z[t] for t in x)
 r['preview_fps']={'tested':[15,30,60],'common_samples':len(x),'trace_sha256':digest(list(x.values()))}
 reports=[]
 for seed in [11,107]:
  def trial():
   w=Tower(seed);run(w,120);warm=w.boxes[-1].p[1]; assert warm>w.initial-.13
   run(w,360); end=w.boxes[-1].p; assert end[1]<warm-.35
   deepest=min(p[1] for b in w.boxes[1:] for p in b.verts());assert deepest>-.01 and w.maxpen<=.01
   displaced=sum(abs(b.p[0])>.24 or abs(b.angle)>.50 for b in w.boxes[1:]);assert displaced>=6
   assert all(math.isfinite(z) for b in w.boxes for z in (*b.p,*b.v,b.angle,b.spin))
   return [round(warm,7),tuple(round(i,7) for i in end),round(deepest,7),round(w.maxpen,7),len(w.ev),digest([w.snapshot(),w.ev]),displaced]
  a,b=trial(),trial();assert a==b;reports.append({'seed':seed,'warm_top_y_m':a[0],'end_top_xy_m':a[1],'min_final_vertex_y_m':a[2],'max_penetration_m':a[3],'audio_events_pre_filter':a[4],'digest':a[5],'displaced_of_8':a[6]})
 r['tower_four_runs']=reports;return r
def render_scene(world,kind,seed,out,duration=4):
 from PIL import Image,ImageDraw
 width,height,fps,rate=270,480,30,48000; frames=duration*fps
 with tempfile.TemporaryDirectory() as td:
  vfile=Path(td)/'silent.mp4';afile=Path(td)/'stem.wav';out=Path(out)
  p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}','-r',str(fps),'-i','pipe:0','-an','-c:v','libx264','-threads','1','-pix_fmt','yuv420p',str(vfile)],stdin=subprocess.PIPE)
  trace=hashlib.sha256();trail=[]
  for k in range(frames):
   while world.tick*fps<k*HZ:world.advance()
   img=Image.new('RGB',(width,height),(12,20,36));d=ImageDraw.Draw(img)
   for y in range(0,height,20):d.line((0,y,width,y),fill=(22,36,53))
   if kind=='ring':
    C=(width/2,height*.48);scale=101
    def at(q):return (round(C[0]+q[0]*scale),round(C[1]+q[1]*scale))
    t=world.tick/HZ;g=world.base+world.omega*t;pts=[at((cos(a),sin(a))) for a in [g+world.gap+(TAU-2*world.gap)*j/150 for j in range(151)]]
    d.line(pts,fill=(60,208,178),width=4)
    for xy in [pts[0],pts[-1]]:d.ellipse((xy[0]-2,xy[1]-2,xy[0]+2,xy[1]+2),fill=(252,195,98))
    x,y=at(world.p);trail=(trail+[(x,y)])[-10:]
    if len(trail)>1:d.line(trail,fill=(130,100,66),width=2)
    d.ellipse((x-5,y-5,x+5,y+5), fill=(255,217,120))
   else:
    def at(q):return (round(width*.5+q[0]*68),round(height*.78-q[1]*68))
    for j,b in enumerate(world.boxes):
     d.polygon([at(v) for v in b.verts()],fill=([(30,52,63),(212,105,73),(213,143,89),(177,176,139),(101,183,173)][1+(j-1)%4] if j else (53,87,88)),outline=(28,38,53))
   d.text((16,18),'KINETRA    /    MECHANICS LAB',fill=(141,186,192))
   d.text((16,40),'01    VESPER GATE' if kind=='ring' else '02    CLAY CASCADE',fill=(225,232,224))
   label=('GATE CLEARED' if world.escaped else 'ALIGNING ORBIT') if kind=='ring' else ('IN EQUILIBRIUM' if world.tick<120 else 'SUPPORT SHIFTED')
   d.text((16,height-49),label,fill=(245,197,120))
   d.line((16,height-21,width-16,height-21),fill=(59,81,90),width=2)
   d.line((16,height-21,16+(width-32)*k/(frames-1),height-21),fill=(80,204,182),width=2)
   raw=img.tobytes();trace.update(raw);p.stdin.write(raw)
  p.stdin.close();assert p.wait(timeout=60)==0
  while world.tick<duration*HZ:world.advance()
  # Tiny demonstrator, isolated WAV float mix, soft clip once. Full voice allocation in spec.
  channels=[array.array('f',[0.])*(duration*rate) for _ in range(2)]; last=-rate; audible=0
  for k,subtick,mat,x,imp in world.ev:
   start=round((k+subtick)*rate/HZ)
   if start-last<1200:continue
   last=start;audible+=1;pos=max(-1,min(1,x));g=(sqrt((1-pos)/2),sqrt((1+pos)/2));freq=690 if mat=='glass' else 185
   for n in range(min(rate//6,len(channels[0])-start)):
    t=n/rate;sig=min(.8,imp/5)*min(1,n/32)*math.exp(-t*(23 if mat=='glass' else 40))*(sin(TAU*freq*t)+.35*sin(TAU*freq*2.71*t))
    for c in (0,1):channels[c][start+n]+=sig*g[c]
  pcm=array.array('h',(round(29000*math.tanh(channels[c][i])) for i in range(len(channels[0])) for c in (0,1)))
  if sys.byteorder!='little':pcm.byteswap()
  with wave.open(str(afile),'wb') as f:f.setparams((2,2,rate,0,'NONE','not compressed'));f.writeframes(pcm.tobytes())
  subprocess.run(['ffmpeg','-v','error','-y','-i',str(vfile),'-i',str(afile),'-c:v','copy','-c:a','aac','-b:a','112k','-movflags','+faststart',str(out)],check=True,timeout=60)
  pr=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_name,nb_read_frames,width,height,sample_rate,channels,duration','-of','json',str(out)]))['streams']
  assert int(pr[0]['nb_read_frames'])==frames and pr[1]['channels']==2 and int(pr[1]['sample_rate'])==rate and abs(float(pr[1]['duration'])-duration)<.03
  subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out),'-f','null','-'],check=True,timeout=60)
  return {'scene':kind,'seed':seed,'raw_rgb_sha256':trace.hexdigest(),'source_pcm_sha256':hashlib.sha256(pcm.tobytes()).hexdigest(),'audible_events':audible,'streams':pr,'bytes':out.stat().st_size}
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);g=parser.add_mutually_exclusive_group(required=True);g.add_argument('--test',action='store_true');g.add_argument('--demo',type=Path);args=parser.parse_args()
 start=time.perf_counter()
 if args.test:result=checks()
 else:
  args.demo.mkdir(parents=True,exist_ok=True)
  if any((args.demo/f'{name}.mp4').exists() for name in ('ring','tower')):sys.exit('Output exists; choose an empty directory')
  result=[render_scene(Ring(107),'ring',107,args.demo/'ring.mp4'),render_scene(Tower(11),'tower',11,args.demo/'tower.mp4')]
 print(json.dumps({'system':f'{platform.system()} {platform.machine()} Python {platform.python_version()}','elapsed_s':round(time.perf_counter()-start,3),'results':result},indent=2))
