"""Generate original signals in temp; exercise rank.py as an end user. No network."""
import array, json, math, os, platform, subprocess, sys, tempfile, time, wave
from pathlib import Path
from statistics import median
RANK=Path(__file__).with_name("rank.py")
def run(root):
    wav=root/"условная дорожка.wav"; gray=root/"proxy.gray"; cues=root/"реплики.json"
    rate=4000; seconds=120
    with wave.open(str(wav),"wb") as w:
        w.setparams((1,2,rate,0,"NONE","not compressed"))
        for t in range(seconds):
            amp=12000 if t in (24,25,26,82,83) else 160
            ar=array.array("h",(int(amp*math.sin(2*math.pi*71*i/rate)) for i in range(rate)))
            if sys.byteorder!="little": ar.byteswap()
            w.writeframes(ar.tobytes())
    gray.write_bytes(b"".join(bytes([224 if t>=102 else 20])*576 for t in range(seconds)))
    cu=[dict(id="r1",start_us=47_000_000,end_us=49_000_000,text="Почему зелёный?"),dict(id="r2",start_us=49_500_000,end_us=53_000_000,text="Потому что спектр изменился."),dict(id="e1",start_us=82_000_000,end_us=82_900_000,text="Why now?"),dict(id="e2",start_us=83_000_000,end_us=84_000_000,text="Look at the clock!")]
    cues.write_text(json.dumps(cu,ensure_ascii=False),encoding="utf-8")
    tests=[]; times=[]
    def invoke(*args,ok=True):
        t=time.perf_counter(); p=subprocess.run([sys.executable,str(RANK),*map(str,args)],capture_output=True,timeout=15); times.append(time.perf_counter()-t)
        if ok:
            if p.returncode: raise AssertionError(p.stderr.decode())
            return json.loads(p.stdout)
        return p.returncode
    def check(name,x):
        if not x: raise AssertionError(name)
        tests.append(name)
    args=("--wav",wav,"--gray",gray,"--cues",cues)
    out=invoke(*args); cc=out["candidates"]
    check("four disjoint events in synthetic 120 s",len(cc)==4)
    check("first seed has en pair evidence and audio",cc[0]["components"]["story"]==cc[0]["components"]["audio"]==1.)
    check("quiet ru pair kept with both cue IDs",any(e.get("cue_ids")==["r1","r2"] for x in cc for e in x["evidence"]))
    check("visual transition independently generates candidate",any(x["components"]["visual"]==1 for x in cc))
    check("proposals exclude overlaps",all(min(a["end_us"],b["end_us"])<=max(a["start_us"],b["start_us"]) for i,a in enumerate(cc) for b in cc[i+1:]))
    check("bounds/timing/length",all(x["end_us"]-x["start_us"]==12_000_000 and 0<=x["start_us"]<=x["peak_us"]<x["end_us"]<=out["duration_us"] for x in cc))
    check("requested quota upper bound",len(invoke(*args,"--limit",2)["candidates"])==2)
    check("deterministic repeated run",invoke(*args)==out)
    only=invoke("--wav",wav)
    check("missing models and transcript: two sound candidates",len(only["candidates"])==2 and all(x["components"]["story"] is None for x in only["candidates"]))
    empty=invoke("--duration-ms",120000)
    check("missing signals do not fabricate results",empty["status"]=="no_evidence" and not empty["candidates"])
    check("visual without audio",len(invoke("--duration-ms",120000,"--gray",gray)["candidates"])==1)
    check("duration/proxy mismatch explicit",invoke("--duration-ms",130000,"--gray",gray,ok=False)==2)
    cu[0]["end_us"]=121_000_000; cues.write_text(json.dumps(cu),encoding="utf-8")
    check("malformed cue rejected",invoke("--wav",wav,"--cues",cues,ok=False)==2)
    check("bad duration rejected",invoke("--duration-ms",-1,ok=False)==2)
    return dict(status="PASS",checks=tests,elapsed_s_heterogeneous_cli_median=round(median(times),4),python=platform.python_version(),platform=platform.system()+" "+platform.machine(),inputs="120s deterministic mono 4000Hz, 32x18 1fps proxy, 4 written cues; no real media / ASR",result=out)
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as d:
        print(json.dumps(run(Path(d)),ensure_ascii=False,indent=2))
