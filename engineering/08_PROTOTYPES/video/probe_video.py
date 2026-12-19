#!/usr/bin/env python3
"""KINETRA video-engine experiment, not the application. No network. Stdlib + FFmpeg with libass/libx264."""
import argparse, array, json, math, os, platform, shutil, statistics, subprocess, sys, tempfile, time
from pathlib import Path
from fractions import Fraction

def command(args,cwd,timeout=120):
    p=subprocess.run([str(x) for x in args],cwd=cwd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)
    if p.returncode: raise RuntimeError(f"{Path(args[0]).name} exit={p.returncode}: {p.stderr.decode('utf-8','replace')[-2400:]}")
    return p.stdout

def ff(cwd,*args):
    return command([shutil.which("ffmpeg") or "ffmpeg","-hide_banner","-nostdin","-loglevel","error","-xerror","-filter_complex_threads","1","-filter_threads","1",*args],cwd)
def probe(cwd,file):
    return json.loads(command(["ffprobe","-v","error","-show_streams","-show_format","-of","json",file],cwd))
def check(v,msg):
    if not v: raise AssertionError(msg)

def gen(cwd):
    # Source: red left stripe makes a +90 display matrix detectable; a bright flash coincides with a gated tone.
    ff(cwd,"-f","lavfi","-i","color=c=0x202020:s=320x180:r=30:d=2",
        "-f","lavfi","-i","aevalsrc='if(between(t,0.8,0.933333),0.50*sin(2*PI*440*t),0)':s=48000:d=2",
        "-vf",r"drawbox=x=0:y=0:w=60:h=180:color=red:t=fill,drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill:enable='between(t,0.8,0.91)',select='gte(t,0.7)+not(mod(n,2))'",
        "-fps_mode","vfr","-c:v","libx264","-threads:v","2","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","source.mp4")
    ff(cwd,"-display_rotation:v:0","90","-i","source.mp4","-map","0","-c","copy","Тест видео.mp4")
    ff(cwd,"-f","lavfi","-i","color=c=blue:s=180x120:r=24:d=0.5",
        "-f","lavfi","-i","sine=frequency=960:sample_rate=48000:duration=0.5",
        "-c:v","libx264","-threads:v","2","-pix_fmt","yuv420p","-c:a","aac","lower.mp4")
    (cwd/"song.ass").write_text("""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Base,DejaVu Sans,50,&H0000FFFF,&H00FFFFFF,&H000A0A0A,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,45,45,150,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.80,0:00:01.30,Base,,0,0,0,,{\\k25}Привет, {\\k25}мир!
""",encoding="utf-8")
    info=probe(cwd,"Тест видео.mp4")
    check(any(abs(d.get("rotation",0))==90 for s in info["streams"] for d in s.get("side_data_list",[])),"fixture lacks rotation metadata")
    frames=json.loads(command(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_entries","frame=best_effort_timestamp","-of","json","Тест видео.mp4"],cwd))["frames"]
    pts=[int(f["best_effort_timestamp"]) for f in frames]
    delta=sorted(set(b-a for a,b in zip(pts,pts[1:])))
    check(len(delta)>1,"not VFR")
    return {"pts_delta_ticks":delta,"time_base":info["streams"][0]["time_base"],"rotation_deg":90}

def render(cwd,mode,w,h,fps,captions=True,with_audio=True):
    n=(1400*fps+999)//1000; top=(h*65//100)//2*2; bw,bh=w//4//2*2,h//4//2*2
    cover=lambda x,y:f"scale={x}:{y}:force_original_aspect_ratio=increase,crop={x}:{y},setsar=1"
    fit=lambda x,y:f"scale={x}:{y}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={x}:{y}:(ow-iw)/2:(oh-ih)/2,setsar=1"
    # This spike's source SAR is 1. Production transforms over oriented DAR; see COMPOSITION_SCHEMA.
    normalized=f"[0:v]trim=start=0.2:end=1.6,setpts=PTS-0.2/TB,fps={fps}:start_time=0,tpad=stop_mode=clone:stop_duration=0.1,trim=end_frame={n}[m]"
    if mode=="split":
        layout=f"[m]{cover(w,top)}[a];[1:v]fps={fps},{cover(w,h-top)}[b];[a][b]vstack=shortest=1"
    elif mode=="pip":
        layout=f"[m]{cover(w,h)}[a];[1:v]fps={fps},{cover(bw,bh)}[b];[a][b]overlay=x=W-w-20:y=20:shortest=1"
    elif mode=="blur":
        layout=f"[m]split=2[a][b];[a]{cover(w//4//2*2,h//4//2*2)},gblur=sigma=6,scale={w}:{h}[bg];[b]scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1"
    elif mode=="fit":
        layout=f"[m]{fit(w,h)}"
    else:
        layout=f"[m]{cover(w,h)}"
    layout+=(",ass=filename=song.ass" if captions else "")+",format=yuv420p[v]"
    graph=normalized+";"+layout
    args=["-i","Тест видео.mp4"]
    if mode in {"pip","split"}: args+=["-stream_loop","-1","-i","lower.mp4"]
    if with_audio:
        graph+=";[0:a]atrim=start=0.2:end=1.6,asetpts=PTS-0.2/TB,aresample=48000,apad,atrim=end_sample=67200,aformat=channel_layouts=stereo[a]"
    file=f"{mode}-{w}-{fps}-{'caps' if captions else 'plain'}-{'av' if with_audio else 'v'}.mp4"
    out=["-map","[v]"]
    if with_audio: out+=["-map","[a]","-c:a","aac","-b:a","160k","-ar","48000"]
    else: out+=["-an"]
    start=time.monotonic()
    ff(cwd,*args,"-filter_complex",graph,*out,"-map_metadata","-1","-c:v","libx264","-threads:v","2","-preset","veryfast","-crf","20","-fps_mode","cfr","-movflags","+faststart",file)
    enc_s=time.monotonic()-start
    ff(cwd,"-i",file,"-map","0:v:0","-map","0:a:0?","-f","null","-")
    p=probe(cwd,file); vs=p["streams"][0]; aa=[s for s in p["streams"] if s["codec_type"]=="audio"]
    check((vs["codec_name"],vs["pix_fmt"],vs["width"],vs["height"],int(vs["nb_frames"]),Fraction(vs["avg_frame_rate"]))==("h264","yuv420p",w,h,n,fps),"bad video")
    check(not any(d.get("rotation",0) for d in vs.get("side_data_list",[])),"orientation not baked")
    check(len(aa)==int(with_audio),"wrong audio count")
    if aa: check((aa[0]["codec_name"],aa[0]["channels"],aa[0]["sample_rate"])==("aac",2,"48000"),"bad audio")
    check(abs(float(vs["duration"])-1.4)<=1/fps,"bad duration")
    # Sample centre of main area every video frame after decode. Flash tests relative video timing.
    vy=top//2 if mode=="split" else h//2
    ys=ff(cwd,"-i",file,"-map","0:v:0","-vf",f"crop=8:8:{w//2}:{vy},scale=1:1,format=gray","-an","-f","rawvideo","-")
    flashes=[i for i,y in enumerate(ys) if y>180]
    check(bool(flashes) and abs(flashes[0]/fps-.6)<=1/fps+1e-6,f"unexpected flash {flashes}")
    row={"file":file,"width":w,"height":h,"fps":fps,"frames":n,"full_decode":"PASS","flash_ms":round(1000*flashes[0]/fps,2),"bytes":(cwd/file).stat().st_size,"encode_s":round(enc_s,3),"audio":"aac 48000 stereo" if aa else "absent"}
    if aa:
        raw=array.array("h"); raw.frombytes(ff(cwd,"-i",file,"-map","0:a:0","-ac","1","-ar","48000","-f","s16le","-"))
        if sys.byteorder!="little": raw.byteswap()
        rms=lambda v: math.sqrt(sum(x*x for x in v)/max(len(v),1))
        onset=next((i/48000 for i in range(0,len(raw),240) if rms(raw[i:i+240])>1300),None)
        check(onset is not None and abs(onset-flashes[0]/fps)<=1/fps+.005,"A/V marker skew")
        check(rms(raw[4800:18000])<35,"audible lower track leaked")
        row.update(onset_ms=round(onset*1000,1),av_marker_skew_ms=round(1000*(onset-flashes[0]/fps),3))
    return row

def rgb(cwd,file,t,x,y):
    # Mean RGB over a tiny uniform patch; compare relative dominance, not codec-dependent exact bytes.
    b=ff(cwd,"-ss",str(t),"-i",file,"-frames:v","1","-vf",f"crop=8:8:{x}:{y},scale=1:1,format=rgb24","-an","-f","rawvideo","-")
    return tuple(b[:3])

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--out",type=Path,required=True,help="new or empty private directory; generates fixtures and report")
    a=parser.parse_args(); cwd=a.out.resolve(); cwd.mkdir(parents=True,exist_ok=True)
    if any(cwd.iterdir()): raise SystemExit("use a new or empty --out; no overwrite")
    lib=command(["ffmpeg","-version"],cwd).decode().splitlines()[0]
    fixture=gen(cwd)
    rows=[render(cwd,*params) for params in [
       ("split",360,640,30),("split",720,1280,30),("split",1080,1920,60),
       ("pip",720,1280,60),("blur",720,1280,30),("fit",720,1280,30,False,False),
       ("cover",1080,1920,30),("split",720,1280,30,False,True)]]
    samples=[]
    for row in rows[:3]:
        w,h=row["width"],row["height"]; f=row["file"]
        pix=[rgb(cwd,f,.2,int(w*.48),int(h*j)) for j in (.12,.8)]
        check(pix[1][2]>pix[1][0]+80 and pix[1][2]>pix[1][1]+80,"lower non-blue")
        samples.append(pix)
    for col in range(2):
        check(max(max(abs(samples[i][col][k]-samples[0][col][k]) for k in range(3)) for i in [1,2])<12,"proxy/layout mismatch")
    # Split cover can crop red stripe; cover a 9:16 rotated source without cropping, check stripe at bottom.
    f=rows[6]["file"]; bot=rgb(cwd,f,.2,540,1840); up=rgb(cwd,f,.2,540,110)
    check(bot[0]>bot[1]+100 and abs(up[0]-up[1])<20,"rotation visually incorrect")
    def sub_box(name):
        return ff(cwd,"-ss","0.95","-i",name,"-frames:v","1","-vf","crop=500:140:110:1000,format=gray","-an","-f","rawvideo","-")
    caps,nocaps=map(sub_box,[rows[1]["file"],rows[-1]["file"]])
    delta=sum(abs(a-b)>48 for a,b in zip(caps,nocaps)); check(delta>250,"missing subtitle pixels")
    report={"scope":"synthetic video engine spike; not Windows or product acceptance","ffmpeg":lib,"platform":platform.system()+" "+platform.machine(),"python":platform.python_version(),"fixture":fixture,"renders":rows,"caption_changed_pixels":delta,"preview_split_rgb_probes":samples,"rotation_rgb_bottom_top":[bot,up],"status":"PASS"}
    (cwd/"video_results.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8");print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__": main()
