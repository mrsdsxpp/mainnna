"""KINETRA ranking spike. Python >=3.10, stdlib; no network, models or asset mutation."""
import argparse, array, collections, hashlib, json, math, statistics, sys, wave
from pathlib import Path

SECOND = 1_000_000
WEIGHTS = {"audio": .45, "visual": .20, "story": .35}
KEY = "intelligence-spike/1"

def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def audio(path):
    result = []
    with wave.open(str(path), "rb") as f:
        rate, frames = f.getframerate(), f.getnframes()
        if f.getnchannels()!=1 or f.getsampwidth()!=2 or not (1000 <= rate <= 48000):
            raise ValueError("use mono PCM16 WAV, 1000..48000 Hz")
        if not (0 < frames <= rate*86400): raise ValueError("source duration outside prototype limit")
        n=0
        while raw := f.readframes(rate):
            a = array.array("h"); a.frombytes(raw)
            if sys.byteorder!="little": a.byteswap()
            n+=len(a)
            rms=(sum(x*x for x in a)/len(a))**.5/32768
            result.append(20*math.log10(max(1e-6,rms)))
        if n!=frames: raise ValueError("truncated WAV")
        return (frames*SECOND+rate-1)//rate, result

def visual(path, seconds):
    values=[]; prev=None
    with Path(path).open("rb") as f:
        for _ in range(seconds):
            frame=f.read(32*18)
            if len(frame)!=32*18: raise ValueError("short 32x18 gray proxy")
            values.append(0 if prev is None else sum(abs(a-b) for a,b in zip(frame,prev))/(255*len(frame)))
            prev=frame
        if f.read(1): raise ValueError("extra proxy frames")
    return values

def robust(values, floor, absolute_min):
    prior=collections.deque(maxlen=120); out=[]
    for v in values:
        s=0.
        if len(prior)>=8 and v>=absolute_min:
            m=statistics.median(prior); mad=statistics.median(abs(x-m) for x in prior)
            s=min(1.,max(0.,(v-m)/(4*max(floor,1.4826*mad))))
        out.append(s); prior.append(v)
    return out

def clip(peg, dur, need, left=None, right=None):
    need=min(need,dur); lo=peg-need//2
    if left is not None and right is not None and right-left<=need:
        lo=min(left,max(right-need,lo))
    lo=max(0,min(lo,dur-need)); return lo,lo+need

def rank(dur,db=None,delta=None,cues=(),length=12,limit=5,source="fixture"):
    n=(dur+SECOND-1)//SECOND
    if not (0 < dur <= 86400*SECOND and 1<=length<=180 and 1<=limit<=100): raise ValueError("bad duration/limits")
    for feat in [db,delta]:
        if feat is not None and len(feat)!=n: raise ValueError("feature timeline mismatch")
    a=robust(db,2.,-55) if db is not None else None
    v=robust(delta,.04,.08) if delta is not None else None
    c=sorted(cues,key=lambda x:(x["start_us"],x["end_us"],x["id"]))
    seen=set()
    for x in c:
        if not (isinstance(x["id"],str) and x["id"] and x["id"] not in seen and isinstance(x["text"],str)
                and type(x["start_us"]) is int and type(x["end_us"]) is int
                and 0<=x["start_us"]<x["end_us"]<=dur): raise ValueError("bad cue")
        seen.add(x["id"])
    seeds={}; pairs={}; preferred=length*SECOND
    for i in range(n):
        if (a is not None and a[i]>=.65) or (v is not None and v[i]>=.65):
            seeds[i]=min(i*SECOND+SECOND//2,dur-1)
    # Punctuation is a cheap, bilingual Q→A proxy, not a language model.
    for q,r in zip(c,c[1:]):
        if q["text"].rstrip().endswith("?") and r["text"].rstrip().endswith((".","!","…")) and 0<=r["start_us"]-q["end_us"]<=5*SECOND and r["end_us"]-q["start_us"]<=preferred:
            peg=(q["start_us"]+r["end_us"])//2; i=peg//SECOND
            pairs[i]=(q,r); seeds[i]=peg
    avail={k:w for k,w in WEIGHTS.items() if dict(audio=a is not None,visual=v is not None,story=bool(c))[k]}
    cov=sum(avail.values()); proposals=[]
    for i,peg in seeds.items():
        comp={"audio":None if a is None else round(a[i],4),"visual":None if v is None else round(v[i],4),"story":None if not c else float(i in pairs)}
        pair=pairs.get(i); start,end=clip(peg,dur,preferred, pair[0]["start_us"] if pair else None, pair[1]["end_us"] if pair else None)
        summ=sum(WEIGHTS[k]*comp[k] for k in avail)
        # Penalize missing modalities; preserve isolated textual / visual candidates.
        score=round(100*(.55*max(comp[k] for k in avail)+.45*summ),1)
        if score < 43: continue
        ev=[{"kind":k,"v":s,"at_us":peg} for k,s in comp.items() if s is not None and s>=.35]
        if pair:
            for e in ev:
                if e["kind"]=="story": e["cue_ids"]=[x["id"] for x in pair]
        idin=f"{KEY}/{source}/{start}/{end}/{peg}".encode()
        proposals.append({"id":"cand_"+hashlib.sha256(idin).hexdigest()[:16],"start_us":start,"end_us":end,"peak_us":peg,"score":score,"coverage":round(cov,2),"components":comp,"evidence":ev})
    accepted=[]
    for p in sorted(proposals,key=lambda x:(-x["score"],x["peak_us"],x["id"])):
        if all(min(p["end_us"],q["end_us"])<=max(p["start_us"],q["start_us"]) for q in accepted):
            accepted.append(p)
        if len(accepted)>=limit: break
    return {"algorithm":KEY,"time_unit":"source_relative_us","source_id":source,"duration_us":dur,"modalities":list(avail),"candidates":accepted,"status":"ok" if accepted else "no_evidence","title_mode":"none_in_spike"}

def main():
    p=argparse.ArgumentParser(description=__doc__); grp=p.add_mutually_exclusive_group(required=True)
    grp.add_argument("--wav",type=Path); grp.add_argument("--duration-ms",type=int)
    p.add_argument("--gray",type=Path,help="32x18 raw Y8, one frame per source second from t=0")
    p.add_argument("--cues",type=Path,help="JSON list of {id,start_us,end_us,text}")
    p.add_argument("--length",type=int,default=12,help="seconds"); p.add_argument("--limit",type=int,default=5)
    opts=p.parse_args()
    try:
        if opts.wav: dur,db=audio(opts.wav)
        else: dur,db=opts.duration_ms*1000,None
        if not 0<dur<=86400*SECOND: raise ValueError("bad duration")
        n=(dur+SECOND-1)//SECOND
        d=visual(opts.gray,n) if opts.gray else None
        if opts.cues and opts.cues.stat().st_size>8*(1<<20): raise ValueError("cue file > 8 MiB")
        cues=json.loads(opts.cues.read_text(encoding="utf-8")) if opts.cues else []
        if not isinstance(cues,list): raise ValueError("expected cue list")
        # Demo input bundle ID; in the product use immutable asset and analysis revision separately.
        source=hashlib.sha256(("|".join(digest(x) if x else "-" for x in (opts.wav,opts.gray,opts.cues))+f"/{dur}").encode()).hexdigest()[:20]
        print(json.dumps(rank(dur,db,d,cues,opts.length,opts.limit,source),ensure_ascii=False,indent=2))
    except (ValueError,TypeError,KeyError,OSError,EOFError,wave.Error) as e:
        print("input_error:",str(e),file=sys.stderr); return 2
    return 0
if __name__=="__main__": raise SystemExit(main())
