#!/usr/bin/env python3
"""Source-generated audio QA for ducking, fades, LUFS and encoded peak (not a voice quality evaluation)."""
from pathlib import Path
import argparse, array, json, math, re, subprocess, sys
from probe_video import ff, check, probe

def measure(cwd,file):
    # loudnorm reports true peak of decoded programme, not sample peak of the input WAV.
    p=subprocess.run(["ffmpeg","-nostdin","-hide_banner","-i",file,"-af","loudnorm=I=-16:LRA=11:TP=-1.5:print_format=json","-f","null","-"],cwd=cwd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=60)
    match=re.findall(r'\{[^{}]*"input_i"[^{}]*\}',p.stderr.decode("utf-8","replace"))
    if not match: raise RuntimeError("loudnorm measurement missing")
    result=json.loads(match[-1])
    return {k:float(result[k]) for k in ["input_i","input_tp","input_lra","input_thresh","target_offset"]}
def main():
    a=argparse.ArgumentParser();a.add_argument("--out",type=Path,required=True);p=a.parse_args().out.resolve();p.mkdir(exist_ok=True,parents=True)
    if any(p.iterdir()): raise SystemExit("use empty output directory")
    # Speech surrogate and music deliberately differ in pitch. Speech is present in seconds 2..4 only.
    ff(p,"-f","lavfi","-i","aevalsrc='if(between(t,2,4),0.60*sin(2*PI*440*t),0)':s=48000:d=6","-f","lavfi","-i","aevalsrc='0.18*sin(2*PI*900*t)':s=48000:d=6","-filter_complex",
       "[0:a]acompressor=threshold=0.25:ratio=2:attack=10:release=100,asplit=2[sp][key];[1:a][key]sidechaincompress=threshold=0.04:ratio=8:attack=12:release=150[bed];[sp][bed]amix=inputs=2:normalize=0,afade=t=in:st=0:d=0.15,afade=t=out:st=5.8:d=0.2,alimiter=limit=0.85:level=0:latency=1,aresample=48000,aformat=channel_layouts=stereo[m]","-map","[m]","-c:a","pcm_f32le","mix.wav")
    m=measure(p,"mix.wav")
    filt="loudnorm=I=-16:LRA=11:TP=-1.5:linear=true:measured_I={input_i}:measured_LRA={input_lra}:measured_TP={input_tp}:measured_thresh={input_thresh}:offset={target_offset},aresample=48000".format(**m)
    ff(p,"-i","mix.wav","-af",filt,"-c:a","aac","-b:a","160k","-movflags","+faststart","tested.m4a")
    raw=array.array("f");raw.frombytes(ff(p,"-i","tested.m4a","-ac","1","-ar","48000","-f","f32le","-"))
    if sys.byteorder!="little": raw.byteswap()
    def band(start,f):
        start=int(start*48000); z=raw[start:start+4800]
        return abs(sum(v*complex(math.cos(2*math.pi*f*i/48000),math.sin(2*math.pi*f*i/48000)) for i,v in enumerate(z)))*2/len(z)
    quiet,active,after=(band(t,900) for t in (1,3,5)); duck_db=20*math.log10(active/quiet); recovery_db=20*math.log10(after/quiet)
    check(duck_db < -6 and abs(recovery_db)<1,"ducking or recovery failed")
    levels=measure(p,"tested.m4a"); check(abs(levels["input_i"]+16)<=1,"loudness outside tolerance");check(levels["input_tp"]<=-1.0,"AAC decoded peak too high")
    st=probe(p,"tested.m4a")["streams"][0];check(st["channels"]==2 and st["sample_rate"]=="48000","channel/rate")
    rms=lambda t: math.sqrt(sum(x*x for x in raw[t:t+480])/480)
    check(rms(0)<0.2*rms(48000) and rms(287520)<0.2*rms(240000),"fade gates")
    results={"status":"PASS","purpose":"6s 440 Hz gated speech surrogate + 900 Hz bed; no subjective speech/music assessment","duck_at_3s_db_vs_1s":round(duck_db,2),"bed_at_5s_db_vs_1s":round(recovery_db,2),"decoded_i_lufs":levels["input_i"],"decoded_tp_dbtp":levels["input_tp"],"channels":st["channels"],"sample_rate":st["sample_rate"],"lower_leak":"see separate video marker test","fade_endpoints":"PASS"}
    (p/"audio_results.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8");print(results)
if __name__=="__main__":main()
