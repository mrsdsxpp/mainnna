"""Original, deterministic motion graphics. No stock footage, downloads or fonts."""
import functools
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import threading

W, H, FPS, SECONDS = 432, 384, 24, 4
TAU = math.tau
_STYLES = ("neon", "orbit", "tiles")
_locks = {name: threading.Lock() for name in _STYLES}


def _mix(a, b, t):
    t = min(1.0, max(0.0, t))
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def _span(buf, y, x1, x2, color):
    x1, x2 = max(0, x1), min(W, x2)
    if 0 <= y < H and x1 < x2:
        offset = 3 * (y * W + x1)
        buf[offset:offset + 3 * (x2-x1)] = color * (x2-x1)


def _disc(buf, x, y, r, color):
    if r < .5:
        return
    c = bytes(color)
    for iy in range(max(0, math.ceil(y-r)), min(H, math.floor(y+r)+1)):
        dx = math.sqrt(max(0, r*r - (iy-y)**2))
        _span(buf, iy, math.ceil(x-dx), math.floor(x+dx)+1, c)


def _polygon(buf, pts, color):
    """Scan conversion at pixel centres; shared polygon edges meet cleanly."""
    c = bytes(color)
    edges = list(zip(pts, pts[1:] + pts[:1]))
    for y in range(max(0, math.ceil(min(p[1] for p in pts)-.5)),
                   min(H, math.ceil(max(p[1] for p in pts)-.5))):
        scan = y + .5
        xs = [x0 + (scan-y0)*(x1-x0)/(y1-y0)
              for (x0,y0),(x1,y1) in edges if (y0<=scan<y1 or y1<=scan<y0)]
        if len(xs) >= 2:
            _span(buf, y, math.ceil(min(xs)-.5), math.ceil(max(xs)-.5), c)


def _line(buf, ax, ay, bx, by, width, rgb):
    d = math.hypot(ax-bx, ay-by)
    if d < .1:
        return
    dx,dy = (ay-by)*width/(2*d), (bx-ax)*width/(2*d)
    _polygon(buf, [(ax+dx,ay+dy), (bx+dx,by+dy), (bx-dx,by-dy), (ax-dx,ay-dy)], rgb)


@functools.lru_cache(maxsize=3)
def _base(style):
    bg,light = {"neon": ((5,8,26),(30,14,59)),
                "orbit": ((7,9,24),(26,35,63)),
                "tiles": ((11,19,30),(25,56,66))}[style]
    buf = bytearray()
    for y in range(H):
        for x in range(W):
            t = max(0, 1-((x-W*.46)/(W*.72))**2-((y-H*.54)/(H*.8))**2)
            buf.extend(_mix(bg,light,t))
    if style == "orbit":
        rng = random.Random(3253)
        for _ in range(125):
            tone = rng.uniform(.14,.46)
            _disc(buf,rng.randrange(W),rng.randrange(H),rng.choice((.8,1,1.3,1.6)),
                  _mix(bg,(182,216,240),tone))
    return bytes(buf)


def _neon(buf, phase):
    # A comet's-eye journey through a curving hexagonal tunnel.
    cx,cy=W*.5+22*math.sin(phase), H*.48+15*math.cos(phase)
    count=13
    rings=[]
    for i in range(count):
        z=((i+phase/TAU)/count) % 1
        radius=6*math.exp(4.5*z)
        angle=.16*math.sin(TAU*z+phase) - .21
        x=cx+22*(1-z)*math.cos(TAU*z+phase)
        y=cy+16*(1-z)*math.sin(TAU*z+phase)
        pts=[(x+radius*math.cos(angle+j*TAU/6), y+radius*.93*math.sin(angle+j*TAU/6)) for j in range(6)]
        rings.append((z,pts))
    rings.sort()
    for (_,a),(_,b) in zip(rings,rings[1:]):
        for (x,y),(u,v) in zip(a,b):
            _line(buf,x,y,u,v,1.4,(39,39,76))
    for z,pts in rings:
        bright=min(1., z*5.)
        hue=.5-.5*math.cos(TAU*z)
        col=_mix((55,242,219),(242,87,187),hue)
        for width,factor in [(3+8*z,.16),(1+3*z,.82)]:
            c=_mix((19,15,43),col,bright*factor)
            for a,b in zip(pts,pts[1:]+pts[:1]):
                _line(buf,*a,*b,width,c)


def _orbit(buf, phase):
    cx,cy=W*.5,H*.51
    tracks=[(73,25,-.28,(255,161,96),1.0,1.4),
            (123,45,.28,(110,232,224),-1.0,.2),
            (175,58,-.54,(169,143,255),1.0,3.8)]
    def pos(r,v,tilt,theta):
        x,y=r*math.cos(theta),v*math.sin(theta)
        return (cx+x*math.cos(tilt)-y*math.sin(tilt),
                cy+x*math.sin(tilt)+y*math.cos(tilt))
    for r,v,k,c,s,p in tracks:
        pts=[pos(r,v,k,j*TAU/100) for j in range(100)]
        for a,b in zip(pts,pts[1:]+pts[:1]):
            _line(buf,*a,*b,1.8,_mix((23,31,53),c,.32))
    def comet(r,v,k,c,s,p):
        for j in range(22,-1,-1):
            t=phase*s+p-j*.019*s
            x,y=pos(r,v,k,t)
            _disc(buf,x,y,1.2+4*(1-j/22),_mix((22,28,50),c,.10+.88*(1-j/22)))
        x,y=pos(r,v,k,phase*s+p)
        _disc(buf,x,y,2.1,(247,244,227))
    for tr in tracks:
        if math.sin(phase*tr[4]+tr[5]) < 0:
            comet(*tr)
    # A softly shaded star, shifting the highlight toward the upper left.
    for r in range(36,0,-1):
        frac=(36-r)/36
        _disc(buf,cx-7*frac,cy-7*frac,r,
              _mix((242,115,95),(255,237,164),frac**.7))
    for tr in tracks:
        if math.sin(phase*tr[4]+tr[5]) >= 0:
            comet(*tr)


def _tiles(buf,phase):
    # Isometric kinetic sculpture: each ceramic piston follows a travelling wave.
    dx,dy=28,13
    for row in range(-2, H//dy+8):
        y=row*dy
        for col in range(-1,W//(2*dx)+2):
            x=col*2*dx+(row%2)*dx
            if x+dx<0 or x-dx>=W:
                continue
            wave=(1+math.cos(phase + .017*x + .030*y))*.5
            ripple=(1+math.sin(phase - .024*x + .012*y))*.5
            amt=.74*wave+.26*ripple
            rise=6+38*amt
            l,t,r,b=(x-dx+1,y-rise),(x,y-rise-dy+1),(x+dx-1,y-rise),(x,y-rise+dy-1)
            c=_mix((28,108,129),(142,243,210),amt**1.25)
            if (col+2*row) % 7==0:
                c=_mix((140,79,49),(252,192,109),amt)
            _polygon(buf,[l,b,(b[0],y+dy), (l[0],y)],_mix((9,29,44),c,.48))
            _polygon(buf,[b,r,(r[0],y), (b[0],y+dy)],_mix((7,25,40),c,.28))
            _polygon(buf,[l,t,r,b],c)


def _frame(style, i):
    buf = bytearray(_base(style))
    phase = TAU*(i % (SECONDS*FPS))/(SECONDS*FPS)
    {"neon":_neon, "orbit":_orbit, "tiles":_tiles}[style](buf,phase)
    return buf


def _complete(path):
    # Validate outer boxes inexpensively; never reuse an empty or truncated cache.
    try:
        total=path.stat().st_size
        with path.open("rb") as f:
            seen=set()
            while f.tell()<total:
                offset=f.tell()
                head=f.read(8)
                if len(head)!=8:
                    return False
                n,kind=int.from_bytes(head[:4],"big"),head[4:]
                if n<8 or offset+n>total:
                    return False
                seen.add(kind)
                f.seek(offset+n)
            return {b"ftyp",b"moov",b"mdat"} <= seen
    except (OSError,ValueError):
        return False


def ensure_loop(name: str, directory: Path) -> Path:
    """Return a locally generated silent H.264 loop. Concurrent callers see only completed files."""
    if name not in _STYLES:
        raise ValueError("Неизвестная зацикленная сцена. Выберите neon, orbit или tiles.")
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    target=directory/f"{name}-v1.mp4"
    with _locks[name]:
        if _complete(target):
            return target
        ffmpeg=shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("Для создания анимации нужен FFmpeg в PATH.")
        fd,tmp=tempfile.mkstemp(prefix=f".{name}-",suffix=".mp4",dir=directory)
        os.close(fd)
        try:
            cmd=[ffmpeg,"-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
                 "-s:v",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-an","-c:v","libx264",
                 "-threads","1","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",
                 "-movflags","+faststart",tmp]
            with tempfile.TemporaryFile() as err:
                proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=err)
                try:
                    try:
                        for i in range(FPS*SECONDS):
                            proc.stdin.write(_frame(name,i))
                        proc.stdin.close()
                    except BrokenPipeError:
                        try:
                            proc.stdin.close()
                        except BrokenPipeError:
                            pass
                    if proc.wait()!=0:
                        err.seek(0)
                        detail=err.read(3000).decode("utf-8","replace")
                        raise RuntimeError(f"FFmpeg не смог создать сцену {name}: {detail.strip()}")
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait()
                    if not proc.stdin.closed:
                        proc.stdin.close()
            if not _complete(Path(tmp)):
                raise RuntimeError(f"FFmpeg не создал полноценный MP4 для {name}.")
            # A different process may have finished the identical scene meanwhile.
            if not _complete(target):
                try:
                    os.replace(tmp,target)
                except PermissionError:
                    # On Windows another process may already be decoding that cache.
                    if not _complete(target):
                        raise
            return target
        finally:
            try:
                os.unlink(tmp)
            except FileNotFoundError:
                pass
