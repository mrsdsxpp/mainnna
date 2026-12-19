"""Benign independent controls: malformed input, missing tools, CFR rational clocks. No network."""
import hashlib, json, shutil, subprocess, tempfile
from pathlib import Path
from fractions import Fraction
from math import ceil
def main():
    ff=shutil.which("ffmpeg"); fp=shutil.which("ffprobe")
    if not (ff and fp): raise SystemExit("SKIP: FFmpeg + FFprobe required")
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"недокачан фрагмент.mp4";p.write_bytes(b"unfinished test media")
        before=hashlib.sha256(p.read_bytes()).digest()
        r=subprocess.run([fp,"-v","error","-show_format","-of","json",str(p)],capture_output=True,timeout=10)
        assert r.returncode != 0 and before==hashlib.sha256(p.read_bytes()).digest()
        try: subprocess.run([str(Path(d)/"nonexistent-tool")],timeout=5)
        except FileNotFoundError: pass
        else: raise AssertionError("incorrect control")
        pts=140; tb=Fraction(1,1000); assert pts*tb==Fraction(14,100)
        ncases=0
        for f in (Fraction(24),Fraction(30),Fraction(60),Fraction(30000,1001)):
            for ms in (1,17,40,1000,1001,1999,14000000):
                dur=Fraction(ms,1000); n=ceil(dur*f); vid=Fraction(n,1)/f
                assert 0<=vid-dur<1/f and (n-1)/f<dur<=n/f
                assert abs(round(vid*48000)/48000-float(vid)) <= 0.50001/48000
                ncases+=1
        print(json.dumps({"state":"PASS","invalid_input_rejected_by_ffprobe":True,"input_unchanged":True,"missing_process_control":True,"rational_cfr_vectors":ncases,"scope":"FFprobe/Python controls, not app fault recovery"},ensure_ascii=False))
if __name__=="__main__":main()
